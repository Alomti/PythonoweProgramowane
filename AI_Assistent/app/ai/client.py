import sys
from pathlib import Path
pp = Path(__file__).resolve().parents[3]
if str(pp) not in sys.path:
    sys.path.insert(0,str(pp))
    

from google import genai
from google.genai.errors import APIError
from AI_Assistent.config.loadenv import API_KEY
from AI_Assistent.app.ai.response_models import AIResponse, SummaryResponse
from AI_Assistent.app.services.saveJsonService import save_json, load_history_from_json, read_json
from AI_Assistent.app.ai.embeddings_RAG import rag_search
import json
import httpx
from asyncio import sleep
from datetime import datetime

historydir = Path(__file__).parents[1] / 'history'
corrupted = Path(historydir / 'corrupted')
class AiChat():
    def __init__(self, ai_model: str, instructions: str, chatname: str, history: list, history_serialized: list):
        self.model = ai_model
        self.chatfile = historydir / (chatname + '.json')
        self.history = history
        # historia zserializowana do obiektów czystego pythona żeby json potrafił na niej robić operacje
        self.history_serialized = history_serialized
        self.instructions = instructions
        self.config = genai.types.GenerateContentConfig(
            system_instruction=self.instructions,
            response_mime_type='application/json',
            response_schema=AIResponse,
            max_output_tokens=3000,
            tools=[rag_search]
        )
        self.client = genai.Client(api_key=API_KEY).aio
        self.chat = self.client.chats.create(
            model=self.model,
            config=self.config,
            history=self.history
        )

    @classmethod
    async def create_AiChat(cls, ai_model, instructions, chatname):
        chatfile = historydir / (chatname + '.json')
        history_serialized = []
        history =[]
        try:
            history_serialized = await read_json(chatfile)
            history = load_history_from_json(history_serialized)
            # próba naprawy pliku historii gdy coś nie tak
        except FileNotFoundError as e:
            history = []
        except json.JSONDecodeError as e:
            try:
                print(f'Error {e}. With loading chat history.')
                new_corrupted = Path(historydir / f'{chatname}.json').replace(Path(corrupted / f'{chatname}_{datetime.now().strftime("%Y-%m-%d %H-%M")}.json'))
                filetext = new_corrupted.read_text(encoding='utf-8')
                filelines = filetext.splitlines()
                error_line = e.lineno
                start = max(0, error_line - 3)
                end = min(len(filelines), error_line + 2)
                for i in range(start, end):
                    print(f'{i + 1}: {filelines[i]}')
                recovered_history = []
                index = 0
                while True:
                    try:
                        if index >= len(filetext):
                            break
                        while filetext[index].isspace():
                            index += 1
                        if index >= len(filetext):
                            break
                        match filetext[index]:
                            case '[':
                                index += 1
                                continue
                            case ',':
                                index += 1
                                continue
                            case ']':
                                break
                        if index >= len(filetext):
                            break
                        part, index = json.JSONDecoder().raw_decode(filetext, index)
                        recovered_history.append(part)
                    except json.JSONDecodeError:
                        break 
                await save_json(chatfile, recovered_history)
                history_serialized = recovered_history
                history = load_history_from_json(history_serialized)
            except UnicodeDecodeError as e:
                print(f'Error {e} with attempt of recover chat data.')
        except PermissionError as e:
            Path(historydir / f'{chatname}.json').replace(Path(corrupted / f'{chatname}_{datetime.now().strftime("%Y-%m-%d %H-%M")}.json'))
            print(f'Error {e} when trying to load chat.')
        except OSError as e:
            Path(historydir / f'{chatname}.json').replace(Path(corrupted / f'{chatname}_{datetime.now().strftime("%Y-%m-%d %H-%M")}.json'))
            print(f'Error {e} when trying to load chat.')
        except Exception as e:
            Path(historydir / f'{chatname}.json').replace(Path(corrupted / f'{chatname}_{datetime.now().strftime("%Y-%m-%d %H-%M")}.json'))
            print(f'Unexpected error: {e} with loading history.')
        return cls(ai_model, instructions, chatname, history, history_serialized)

    async def add_file(self, user_file):
        try:
            file = Path(user_file)
            self.file = await self.client.files.upload(file=file)
            return {
                'file_name': file.name,
                'mime_type': self.file.mime_type,
                'file_uri': self.file.uri
            }
        except APIError as e:
            match e.code:
                case 429:
                    return 'Reached 20 GB limit on google servers. Wait 48h since sending first file to free space on servers.'
                case 400:
                    return 'File exceeds 2GB or is empty or has an unrecognized or unsupported type.'
                case 401 | 403:
                    return 'Wrong API key or insufficient permissions'
                case 500 | 503:
                    return 'Temporary problem on servers side. Try again later.'
                case _:
                    return 'Unpredicted error with adding file.'
        except (httpx.TimeoutException, httpx.ConnectError, httpx.NetworkError) as e:
            return 'Temporary problem on servers side. Try again later.'
        except Exception as e:
            return 'Unpredicted error with adding file.'
            

    async def save_history(self, files: list[Path] | None = None):
        entire_history = self.chat.get_history()
        last_user_msg = None
        last_model_msg = None

        for i in reversed(entire_history):
            if not any((p.text and not p.thought) for p in i.parts):
                continue
            if i.role == 'user' and last_user_msg is None:
                last_user_msg = i
            if i.role == 'model' and last_model_msg is None:
                last_model_msg = i

            if last_user_msg and last_model_msg:
                self.history.append(last_user_msg)
                self.history.append(last_model_msg)
                break
        if len(self.history) >= 2:
            for i in self.history[-2:]:
                message = {
                    'role': i.role,
                    'text': '',
                    'file_data': None,
                    'date': datetime.now().strftime("%Y-%m-%d %H:%M")
                }
                for p in i.parts:
                    if p.text and not p.thought:
                        message['text'] += p.text
                if message['role'] == 'user' and files is not None:
                    message['file_data'] = files
                if i.role == 'model' and message['text']:
                    message['response_to_client'] = AIResponse.model_validate_json(message['text']).response_to_client
                self.history_serialized.append(message)
        else:
            raise ValueError('Brak elementów historii')
        await save_json(self.chatfile, self.history_serialized)

    async def summary_history(self):
        summary_config = genai.types.GenerateContentConfig(
            system_instruction='Your task is to summary conversation between AI assitent and the client. You have to tell about what product conversation is, clients intent about its order, clients reason and facts that might be helpful with getting to the couses of whole thing or none in any of that if user did not told anything useful. Try to allow all important informations concise and avoid unimportant informations.',
            response_mime_type='application/json',
            response_schema=SummaryResponse,
            max_output_tokens=500
        )
        summary = self.client.chats.create(
            model='gemini-3.5-flash-lite',
            config=summary_config,
        )
        result = await summary.send_message(json.dumps(self.history_serialized, ensure_ascii=False, indent=4))
        raw_json = ''
        if result.candidates and result.candidates[0].content and result.candidates[0].content.parts:
            raw_json = ''.join(part.text for part in result.candidates[0].content.parts if part.text and not part.thought)
        print(raw_json)
        return SummaryResponse.model_validate_json(raw_json)

    async def new_message(self, content, files: list[Path]):
        summary_used = False
        if self.history != []:
            # podsumowanie historii przy odpowiedniej ilości tokenów w historii
            if (await self.client.models.count_tokens(model=self.model, contents=self.history)).total_tokens > 4000:
                long_story_short = await self.summary_history()
                historybutt = self.history
                while (await self.client.models.count_tokens(model=self.model, contents=historybutt)).total_tokens > 1500:
                    historybutt = historybutt[1:]
                if historybutt == []:
                    historybutt = self.history[-1:]
                self.config.system_instruction = self.instructions + '\n\n' + f'Intent established earlier: {long_story_short.intent}. Product established earlier: {long_story_short.product}. Reason established earlier: {long_story_short.reason}. Helpful informations with this client: {long_story_short.helpful_informations}'
                self.chat = self.client.chats.create(
                    model=self.model,
                    config=self.config,
                    history=historybutt
                )
                summary_used = True
        countdown_this_chat = 0
        countdown_new_chat = 0
        while countdown_this_chat < 5 and countdown_new_chat < 5:
            files_to_send = []
            file_datas = []
            try:
                if files != []:
                    for i in files:
                        file_response = await self.add_file(i)
                        if not isinstance(file_response, dict):
                            return file_response
                        else:
                            file_datas.append(file_response)
                            files_to_send.append(self.file)
                    print('Sending message')
                    result = await self.chat.send_message([content, *files_to_send])
                else:
                    print('Sending message')
                    result = await self.chat.send_message(content)
                raw_json = ''
                if result.candidates and result.candidates[0].content and result.candidates[0].content.parts:
                    raw_json = ''.join(part.text for part in result.candidates[0].content.parts if part.text and not part.thought)
                if not raw_json:
                    print('Opening new chat')
                    countdown_new_chat += 1
                    if summary_used:
                        self.chat = self.client.chats.create(
                            model=self.model,
                            config=self.config,
                            history=historybutt
                        )
                    else:
                        self.chat = self.client.chats.create(
                            model=self.model,
                            config=self.config,
                            history=self.history
                        )
                else:
                    break
            except (APIError, httpx.TimeoutException, httpx.ConnectError, httpx.NetworkError) as e:
                print(e)
                if isinstance(e, (httpx.TimeoutException, httpx.ConnectError, httpx.NetworkError)) or (hasattr(e, 'code') and e.code in [500, 502, 503, 504, 429]):
                    countdown_this_chat += 1
                    print('Retrying with same chat')
                    if hasattr(e, 'code') and e.code == 429:
                        await sleep(5)
                    continue
                elif hasattr(e, 'code'):
                    print(e.code)
                    match e.code:
                        case 400:
                            return f'Error {e.code} with request.'
                        case 401:
                            return f'Error {e.code} with authentication.'
                        case 402:
                            return f'Error {e.code}. AI service is currently unavilable.'
                        case 403:
                            return f'Error {e.code}. Lack of required permissions.'
                        case 404:
                            return f'Error {e.code}. Requiered resource was not found.'
                        case 501:
                            return f'Error {e.code}. This function is not aviable right now.'
                        case _:
                            return f'Error {e.code}. Unexpected error'
            except Exception as e:
                print(f'Unexpected error: "{e}" with generating response')
                return 'This action can not be executed right now. Please try again later.'
        if countdown_this_chat == 5 or countdown_new_chat == 5:
            return 'This action can not be executed right now. Please try again later.'
        if files != []:
            await self.save_history(file_datas)
        else:
            await self.save_history()
#         print(f'''Tokeny na odpowiedź: {result.usage_metadata.candidates_token_count}
# Tokeny na myślenie: {result.usage_metadata.thoughts_token_count}
# Łącznie: {result.usage_metadata.candidates_token_count + result.usage_metadata.thoughts_token_count}''')
        return AIResponse.model_validate_json(raw_json)