"""Publish a distinct URL for each version of the calendar and stats."""
from hashlib import sha256
from pathlib import Path
import re

readme = Path('README.md')
source = readme.read_text(encoding='utf-8')
for name, directory in [('activity', 'race-data'), ('stats', 'pit-wall')]:
    svg = Path(f'assets/{name}.svg').read_bytes()
    folder = Path('assets') / directory
    folder.mkdir(exist_ok=True)
    image = folder / (sha256(svg).hexdigest()[:16] + '.svg')
    pattern = rf'src="assets/(?:{name}|{directory}/[0-9a-f]{{16}})\.svg"'
    source, count = re.subn(pattern, f'src="{image.as_posix()}"', source)
    if count != 1:
        raise ValueError(f'Expected one {name} panel')
    image.write_bytes(svg)
    for old in folder.glob('*.svg'):
        if old != image and re.fullmatch('[0-9a-f]{16}', old.stem):
            old.unlink()
readme.write_text(source, encoding='utf-8')
