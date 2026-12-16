"""Build only the marked Starting Grid section. Run from the repository root."""
from datetime import date
from html import escape
from pathlib import Path
import re
import unicodedata
import xml.etree.ElementTree as ET
from refresh import api

OWNER = 'Urbesh'
GRID = Path('assets/grid')
GROUPS = [('AI + MACHINE LEARNING', '#ff6356'), ('PYTHON TOOLS + GAMES', '#ffcb6b'),
          ('WEB DEVELOPMENT', '#62d8cd'), ('OTHER PROJECTS', '#b99bff')]
# Public repository IDs keep hand-written captions stable across renames.
FEATURED = {
    1097019343: (0, 'Car Price Prediction', 'Python', 'Estimates car prices from make, model, year and mileage.'),
    1241245623: (0, 'Offline Study RAG', 'Python', 'Answers lecture questions offline and links to video timestamps.'),
    1057018150: (0, 'Python ML', 'Jupyter', 'Notebooks covering Python fundamentals and data analysis for ML.'),
    1180556201: (1, 'Small Python Projects', 'Python', 'A file organizer, a password manager and a water reminder.'),
    766051506: (1, 'Brick Breaker', 'Python', 'Bounce the ball off your paddle to clear the bricks.'),
    875542494: (2, 'Web Dev Projects', 'HTML / CSS / JS', 'Browser apps for notes, quizzes, weather and daily tasks.'),
    765656003: (2, 'Portfolio Website', 'HTML', 'My personal portfolio site.'),
}


def discover():
    repos = {}
    page = 1
    while True:
        batch = api(f'users/{OWNER}/repos?type=owner&sort=created&direction=desc&per_page=100&page={page}')
        if not isinstance(batch, list):
            raise ValueError('Invalid repository response')
        for repo in batch:
            if (repo['owner']['login'].lower() == OWNER.lower() and repo['private'] is False
                    and repo['visibility'] == 'public' and repo['name'].lower() != OWNER.lower()):
                repos[repo['id']] = repo
        if len(batch) < 100:
            return repos
        page += 1


def details(repo):
    if repo['id'] in FEATURED:
        return FEATURED[repo['id']]
    lang = repo['language'] or 'New repo'
    tags = set(repo.get('topics', []))
    if lang == 'Jupyter Notebook' or tags & {'ai', 'machine-learning', 'deep-learning', 'llm', 'rag', 'pytorch'}:
        group = 0
    elif lang in {'HTML', 'CSS', 'JavaScript', 'TypeScript', 'Vue', 'Svelte'} or tags & {'web', 'react', 'django', 'website'}:
        group = 2
    elif lang == 'Python':
        group = 1
    else:
        group = 3
    return group, repo['name'], lang, repo['description'] or 'View this project on GitHub.'


def fit(value, limit):
    value = ' '.join(''.join(c for c in value if c.isprintable() or c.isspace()).split())
    width = 0
    for i, c in enumerate(value):
        width += 2 if unicodedata.east_asian_width(c) in 'WF' else 1
        if width > limit:
            return value[:max(0, i-1)] + '…'
    return value


def build(repos):
    files, lines = {}, []
    groups = [[] for _ in GROUPS]
    for key in dict.fromkeys([*FEATURED, *repos]):
        if key in repos:
            group, title, lang, desc = details(repos[key])
            groups[group].append((repos[key], title, lang, desc))

    def add(name, height, body, alt, url=None):
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="{height}" viewBox="0 0 960 {height}">'
               f'<title>{escape(alt)}</title><rect width="960" height="{height}" fill="#151522"/>'
               '<g font-family="DejaVu Sans Mono,Consolas,monospace" font-weight="700" fill="#fff1d9">'
               f'{body}</g></svg>\n')
        ET.fromstring(svg)
        files[name] = svg
        image = f'<img src="assets/grid/{name}" width="100%" alt="{escape(alt)}">'
        lines.append(f'<a href="{url}">{image}</a>' if url else image)

    n = len(repos)
    label = f'{n} public project' + ('s' if n != 1 else '')
    add('start.svg', 76,
        '<rect x="32" y="26" width="8" height="26" fill="#ff5148"/>'
        '<text x="55" y="48" font-size="26">STARTING GRID</text>'
        '<path d="M276 26h12v12h-12zM300 26h12v12h-12zM324 26h12v12h-12zM288 38h12v12h-12zM312 38h12v12h-12zM336 38h12v12h-12z"/>'
        f'<text x="925" y="46" text-anchor="end" font-size="21" fill="#ffcb6b">{label.upper()}</text>',
        'Starting Grid — ' + label)
    pos = 0
    for i, rows in enumerate(groups):
        if not rows:
            continue
        heading, color = GROUPS[i]
        count = f'{len(rows)} repo' + ('s' if len(rows) != 1 else '')
        add(f'group-{pos}.svg', 58,
            f'<path fill="{color}" d="M33 18h13l5 5h14v22H33Z"/>'
            '<path fill="#151522" d="M36 21h9l5 5h12v16H36Z"/>'
            f'<rect x="35" y="28" width="28" height="3" fill="{color}"/>'
            f'<text x="82" y="41" font-size="21" fill="{color}">{heading}</text>'
            f'<text x="925" y="40" text-anchor="end" font-size="19" fill="#bebbd1">{count}</text>',
            f'{heading} — {count}')
        for repo, title, lang, desc in rows:
            pos += 1
            name = repo['name']
            if not re.fullmatch(r'[\w.-]+', name, re.ASCII):
                raise ValueError('Unexpected repository name')
            filename = name + '.svg' if repo['id'] in FEATURED else f"repo-{repo['id']}.svg"
            url = 'https://urbesh.github.io/Urbesh_Wesite/' if name == 'Urbesh_Wesite' and repo['id'] == 765656003 else f'https://github.com/{OWNER}/{name}'
            month = date.fromisoformat(repo['created_at'][:10]).strftime('%b %Y')
            add(filename, 98,
                '<rect x="32" y="5" width="896" height="88" rx="10" fill="#242236" stroke="#38354c"/>'
                f'<rect x="32" y="12" width="5" height="74" fill="{color}"/>'
                f'<text x="68" y="57" text-anchor="middle" font-size="{25 if pos < 100 else 19}" fill="{color}">{pos:02}</text>'
                '<rect x="101" y="22" width="2" height="54" fill="#484356"/>'
                f'<text x="124" y="41" font-size="24">{escape(fit(title, 30))}</text>'
                f'<text x="124" y="73" font-size="18" fill="#d0cede" font-weight="400">{escape(fit(desc, 68))}</text>'
                f'<text x="874" y="40" text-anchor="end" font-size="18" fill="{color}">{escape(fit(lang, 15))} · {month}</text>'
                '<path d="M893 43l14-14m-13 0h13v13" stroke="#fff1d9" stroke-width="3" fill="none"/>',
                f'{pos:02} {title} — {lang}, {month}. {fit(desc, 160)}', url)
    return files, '<p>\n' + '<br>\n'.join(lines) + '\n</p>'


def main():
    readme = Path('README.md')
    source = readme.read_text(encoding='utf-8')
    start, end = '<!-- starting-grid:start -->', '<!-- starting-grid:end -->'
    if source.count(start) != 1 or source.count(end) != 1 or source.index(start) >= source.index(end):
        raise ValueError('Check README grid markers')
    before, after = source.split(start)[0], source.split(end)[1]
    repos = discover()
    files, block = build(repos)
    old = source.split(start)[1].split(end)[0]
    for filename in re.findall(r'src="assets/grid/([\w.-]+\.svg)"', old):
        if filename not in files:
            (GRID / filename).unlink(missing_ok=True)
    for filename, svg in files.items():
        (GRID / filename).write_text(svg, encoding='utf-8')
    readme.write_text(before + start + '\n' + block + '\n' + end + after, encoding='utf-8')
    print(f'Synced {len(repos)} public projects')


if __name__ == '__main__':
    main()
