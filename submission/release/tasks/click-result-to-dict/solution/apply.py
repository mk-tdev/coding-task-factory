import hashlib,json
from pathlib import Path
base = json.loads(Path('/solution/base-hashes.json').read_text())
for path, checksum in base.items():
    target = Path('/app') / path
    if hashlib.sha256(target.read_bytes()).hexdigest() != checksum:
        raise SystemExit('oracle requires the exact base repository')
for path in base:
    (Path('/app') / path).write_bytes((Path('/solution/files') / path).read_bytes())
