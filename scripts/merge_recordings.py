"""Join actual CLI recordings chronologically without adding terminal output."""

import argparse
import hashlib
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("recordings", nargs="+", type=Path)
    args = parser.parse_args()
    sources = []
    merged = []
    epoch = None
    previous_end = -1.0
    for path in args.recordings:
        lines = path.read_text().splitlines()
        header = json.loads(lines[0])
        assert header["version"] == 2
        events = [json.loads(line) for line in lines[1:]]
        assert events and all(event[1] == "o" for event in events)
        if epoch is None:
            epoch = header["timestamp"]
            combined_header = {**header, "title": "Coding Task Factory: actual generation and explicit recovery"}
        offset = max(header["timestamp"] - epoch, previous_end + 1.0)
        merged.extend([[round(event[0] + offset, 6), event[1], event[2]] for event in events])
        previous_end = merged[-1][0]
        sources.append({"recording": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                        "original_header": header, "offset_seconds": offset,
                        "events": len(events)})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as stream:
        stream.write(json.dumps(combined_header) + "\n")
        for event in merged:
            stream.write(json.dumps(event) + "\n")
    args.output.with_suffix(".sources.json").write_text(json.dumps({
        "description": "Concatenated actual recordings. Gaps retained; no synthetic terminal output.",
        "sources": sources}, indent=2) + "\n")
    print(json.dumps({"events": len(merged), "source_recordings": len(sources)}))


if __name__ == "__main__":
    main()
