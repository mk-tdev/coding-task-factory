import hashlib,json
from pathlib import Path
for item in json.loads(Path('/opt/base-manifest.json').read_text()):
    assert hashlib.sha256((Path('/app') / item['path']).read_bytes()).hexdigest() == item['sha256'], 'base commit source differs'
