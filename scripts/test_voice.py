
import asyncio
import edge_tts

async def main():
    text = (
        "Muraho neza! Murakaza neza kuri Duhuze. "
        "Ni iyihe serivisi y'ubuhinzi mwifuza?"
    )

    communicate = edge_tts.Communicate(
        text,
        voice="rw-RW"  # Tuzabanza kugenzura niba iri jwi rihari
    )

    await communicate.save("duhuze_greeting.mp3")

asyncio.run(main())
