# Recorded walkthrough

[Download the 4 minute 32 second MP4](https://github.com/mk-tdev/coding-task-factory/releases/download/v0.6.0/coding-task-factory-demo.mp4).

The video renders actual CLI output from five recorded segments: fresh generation,
first recovery, the two-cycle Duration repair, stricter final verification, and
an actual zero-call resume/checksum audit. Failed attempts remain visible. No
success output is fabricated. Segments are concatenated for explanation; idle
waits are shortened to at most 1.5 seconds. The displayed timeline is the combined
recording timeline, not an unedited continuous wall-clock capture.

- `recordings/`: unmodified original per-run asciicast files with timestamps.
- `coding-task-factory-demo.cast`: concatenated terminal output.
- `coding-task-factory-demo.sources.json`: segment headers, hashes and time offsets.
- `coding-task-factory-demo.timeline.json`: video/event mapping and media hash.

The MP4 is a GitHub release asset to keep the source checkout small. A local copy
is also prepared here. There is no audio. Re-render with Pillow, ffmpeg and a
monospaced font:

```bash
uv run --with pillow python scripts/render_demo.py \
  submission/demo/coding-task-factory-demo.cast artifacts/recreated-demo.mp4 \
  --idle-limit 1.5 --font /absolute/path/to/monospace.ttf
```

`Menlo.ttc` is the default on macOS. The source recordings and public JSON reports
allow reviewing exact steps without watching the video.
