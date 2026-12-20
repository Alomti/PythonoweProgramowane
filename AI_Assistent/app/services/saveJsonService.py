import json
from pathlib import Path
from google.genai import types
import aiofiles

async def read_json(file: Path | str):
    file = Path(file)
    if not file.exists():
        file.touch()
    if file.stat().st_size == 0:
        async with aiofiles.open(file, 'w', encoding='utf-8') as f:
            await f.write('[]')
    async with aiofiles.open(file, 'r', encoding='utf-8') as f:
        content = await f.read()
        content = json.loads(content)
        return content

async def save_json(file: Path | str, content: str | list):
    file = Path(file)
    async with aiofiles.open(file, 'w', encoding='utf-8') as f:
        content = json.dumps(content, indent=4, ensure_ascii=False)
        await f.write(content)

def load_history_from_json(data: list):
    deserialized = []
    for i in data:
        parts = []
        if i.get('text'):
            parts.append(
                types.Part.from_text(
                    text=i['text']
                )
            )
        if i.get('file_data'):
            names = ', '.join(f['file_name'] for f in i['file_data'])
            parts.append(
                types.Part.from_text(
                    text=f'Użyto plików: {names}'
                )
            )
        content = types.Content(
            role=i['role'],
            parts=parts
        )
        deserialized.append(content)
    return deserialized