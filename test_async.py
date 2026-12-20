import asyncio
import random
import httpx

async def f():
    await asyncio.sleep(3)
    return 'wynik'

async def main():
    print('Rozpoczęcie funkcji głównej')
    task = asyncio.create_task(f())
    print('Wykonywanie ciągle funkcji głównej')
    # Dowolny await
    await asyncio.sleep(1)
    print('Przez całą sekundę task się wykonywał a jeżeli doszło do momentu w którym czeka na coś z zewnątrz to teraz czeka piery to się wykonuje.')
    task_result = await task
    print('Przy await task kod poczekał aż task się wykona lub jeżeli sie zdążyło wykonać całe to po prostu przypisze zwróconą wartość do zmiennej.')
    return task_result
