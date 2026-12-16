from hashlib import sha256
from pathlib import Path
import re

# Change the public image URL only when the rendered panel changes.
svg = Path('assets/stats.svg').read_bytes()
folder = Path('assets/pit-wall')
folder.mkdir(exist_ok=True)
image = folder / (sha256(svg).hexdigest()[:16] + '.svg')
readme = Path('README.md')
source = readme.read_text(encoding='utf-8')
pattern = r'src="assets/(?:stats|pit-wall/[0-9a-f]{16})\.svg"'
updated, count = re.subn(pattern, f'src="{image.as_posix()}"', source)
if count != 1:
    raise ValueError('Expected one Pit Wall panel')
image.write_bytes(svg)
readme.write_text(updated, encoding='utf-8')
for old in folder.glob('*.svg'):
    if old != image and re.fullmatch('[0-9a-f]{16}', old.stem):
        old.unlink()
