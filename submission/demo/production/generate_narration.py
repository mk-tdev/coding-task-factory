"""Generate generic neural narration and word timestamps. Requires edge-tts."""
import asyncio
import json
from pathlib import Path
import edge_tts

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "output/playwright/demo-3min"
CHAPTERS = json.loads(Path(__file__).with_name("narration.json").read_text())

async def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for chapter in CHAPTERS:
        dest = OUT / (chapter["id"] + ".mp3")
        timings = OUT / (chapter["id"] + ".words.json")
        if dest.exists() and timings.exists():
            continue
        words = []
        stream = edge_tts.Communicate(chapter["text"], "en-US-AndrewNeural", boundary="WordBoundary")
        with dest.open("wb") as audio:
            async for chunk in stream.stream():
                if chunk["type"] == "audio":
                    audio.write(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    words.append({key: chunk[key] for key in ("offset", "duration", "text")})
        timings.write_text(json.dumps(words, indent=2) + "\n")
        print(chapter["id"], len(words), "words", flush=True)

if __name__ == "__main__":
    asyncio.run(main())
