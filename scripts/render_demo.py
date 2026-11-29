"""Render recorded asciicast output to MP4; preserve event timing in a sidecar.

Uses Pillow and ffmpeg, with no synthetic terminal output. Long idle periods
are shortened explicitly; each frame contains the original recording timestamp.
"""

import argparse
from collections import deque
import hashlib
import json
from pathlib import Path
import re
import subprocess
import textwrap

from PIL import Image, ImageDraw, ImageFont


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("recording", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--font", default="/System/Library/Fonts/Menlo.ttc")
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--idle-limit", type=float, default=2.0)
    args = parser.parse_args()
    lines = args.recording.read_text().splitlines()
    header = json.loads(lines[0])
    assert header["version"] == 2
    events = [json.loads(line) for line in lines[1:]]
    assert events and all(event[1] == "o" for event in events)
    assert all(a[0] <= b[0] for a, b in zip(events, events[1:]))
    assert args.idle_limit > 0
    frames = args.output.parent / (args.output.stem + "-frames")
    frames.mkdir(parents=True, exist_ok=False)
    font = ImageFont.truetype(args.font, 22)
    title_font = ImageFont.truetype(args.font, 30)
    small = ImageFont.truetype(args.font, 19)
    terminal = deque(maxlen=28)
    pending = ""
    ansi = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
    timeline = []
    concat = []
    video_at = 0.0
    for index, (timestamp, _, output) in enumerate(events):
        # The recorder emits plain output. Strip formatting, never add results.
        output = ansi.sub("", output).replace("\r\n", "\n").replace("\r", "")
        pending += output
        complete = pending.split("\n")
        pending = complete.pop()
        for line in complete:
            terminal.extend(textwrap.wrap(line, width=132, replace_whitespace=False,
                                          drop_whitespace=False) or [""])
        visible = list(terminal)
        if pending:
            visible += textwrap.wrap(pending, width=132) or [""]
        visible = visible[-28:]
        canvas = Image.new("RGB", (1920, 1080), "#10191f")
        draw = ImageDraw.Draw(canvas)
        draw.text((44, 28), "PixelTrendAnalytics | Coding Task Factory", font=title_font, fill="#f4f6f6")
        draw.text((44, 78), "ACTUAL CLI RECORDING  |  Idle waits shortened  |  Original time: %.1fs" % timestamp,
                  font=small, fill="#91d6c9")
        draw.line((44, 120, 1876, 120), fill="#38675f", width=2)
        for row, line in enumerate(visible):
            draw.text((44, 144 + row * 30), line, font=font, fill="#e2e8eb")
        draw.text((44, 1025), "Recorded output only. Full timestamps and unedited transcript accompany this video.",
                  font=small, fill="#a6b1b7")
        frame = frames / f"frame-{index:05d}.png"
        canvas.save(frame)
        gap = events[index+1][0] - timestamp if index+1 < len(events) else 5.0
        duration = max(0.25, min(gap, args.idle_limit)) if index+1 < len(events) else 5.0
        concat.extend([f"file '{frame.name}'", f"duration {duration:.6f}"])
        timeline.append({"event": index, "recording_seconds": timestamp,
                         "video_seconds": round(video_at, 6), "duration": duration})
        video_at += duration
    concat.append(f"file '{frame.name}'")
    playlist = frames / "frames.txt"
    playlist.write_text("\n".join(concat) + "\n")
    subprocess.run([args.ffmpeg, "-v", "error", "-n", "-f", "concat", "-safe", "0", "-i", str(playlist),
                    "-vf", "fps=20", "-t", str(video_at), "-c:v", "libx264", "-preset", "fast", "-crf", "22",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(args.output)], check=True)
    args.output.with_suffix(".timeline.json").write_text(json.dumps({
        "recording_sha256": hashlib.sha256(args.recording.read_bytes()).hexdigest(),
        "video_sha256": hashlib.sha256(args.output.read_bytes()).hexdigest(),
        "idle_limit_seconds": args.idle_limit, "events": timeline,
        "duration_seconds": round(video_at, 6),
        "description": "Actual recorded CLI output; idle waits shortened. No synthetic results or audio."
    }, indent=2) + "\n")
    print(json.dumps({"output": str(args.output), "duration_seconds": video_at, "events": len(events)}))


if __name__ == "__main__":
    main()
