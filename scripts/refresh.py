"""Refresh Urbesh's public profile graphics. Run from the repository root."""
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import json
import os
import re
import time
import urllib.request
import xml.etree.ElementTree as ET

DAY = timedelta(days=1)
today = datetime.now(timezone.utc).date()
assets = Path('assets')


def get(url, *, token=None):
    req = urllib.request.Request(url, headers={'User-Agent': 'Urbesh-profile', 'Accept-Language': 'en'})
    if token:
        req.add_unredirected_header('Authorization', f'Bearer {token}')
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                return response.read().decode()
        except OSError:
            if attempt == 2:
                raise
            time.sleep(4)


def api(path):
    return json.loads(get('https://api.github.com/' + path, token=os.getenv('GITHUB_TOKEN')))


def calendar():
    counts = {}
    for year in range(2024, today.year + 1):
        last = min(today, date(year, 12, 31))
        html = get(f'https://github.com/users/Urbesh/contributions?from={year}-01-01&to={last}')
        tips = dict(re.findall(r'for="(contribution-day[^"]+)"[^>]*>\s*(No|[\d,]+) contributions? on', html))
        for tag in re.findall(r'<td\b[^>]*data-date="[^"]+"[^>]*>', html):
            attrs = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
            day = date.fromisoformat(attrs['data-date'])
            if day.year == year and day <= last:
                value = tips[attrs['id']]
                counts[day] = 0 if value == 'No' else int(value.replace(',', ''))
    if len(counts) != (today - date(2024, 1, 1)).days + 1:
        raise ValueError('Incomplete GitHub calendar. Keeping the previous graphics.')
    return counts


def streaks(counts):
    current = longest = 0
    for day in sorted(counts):
        if day == today and not counts[day]:
            break  # Today is still in progress.
        current = current + 1 if counts[day] else 0
        longest = max(longest, current)
    return current, longest


def graph(counts, current):
    start = today - DAY * (104 * 7 + (today.weekday() + 1) % 7)
    total = sum(n for d, n in counts.items() if d >= start)
    colors = ['#343247', '#a14564', '#f16154', '#ff9945', '#ffdc76']
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="510" viewBox="0 0 960 510">',
           f'<title>{total} contributions from {start} to {today}. {current}-day streak.</title>',
           '<rect width="960" height="510" rx="16" fill="#151522"/>',
           '<g font-family="DejaVu Sans Mono,Consolas,monospace" font-weight="bold">']

    def text(x, y, label, size=16, color='#bebbd1', anchor='start'):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}">{label}</text>')

    def box(x, y, w, h, color, radius=0):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{color}"/>')

    box(28, 23, 8, 26, '#ff5148')
    text(50, 45, 'RACE DATA  /  GITHUB', 24, '#fff1d9')
    text(858, 43, f'{start:%d %b %Y} - {today:%d %b %Y}'.upper(), 19, '#ffcb6b', 'end')
    for i in range(6):
        for j in range(4):
            if (i+j) % 2 == 0:
                box(875+i*9, 18+j*9, 9, 9, '#fff1d9')
    for row, weeks in enumerate([52, 53]):
        first = start + DAY * 364 * row
        y = 103 + 188 * row
        end = min(today, first + DAY * (weeks*7-1))
        years = f'{first:%y}→{end:%y}' if first.year != end.year else str(first.year)
        text(23, y-13, years, 16, '#ffcb6b')
        for k, label in [(1, 'Mon'), (3, 'Wed'), (5, 'Fri')]:
            text(30, y+k*16+12, label)
        last_label = -10
        for col in range(weeks):
            x = 84 + col*16
            sunday = first + DAY * (col*7)
            for weekday in range(7):
                d = sunday + DAY * weekday
                if d > today:
                    continue
                if d.day == 1 and col-last_label >= 3 and col <= 50:
                    text(x, y-13, d.strftime('%b'), 16, '#ffcb6b' if d.month == 1 else '#fff1d9')
                    last_label = col
                n = counts[d]
                level = sum(n >= threshold for threshold in (1, 2, 4, 8))
                box(x, y+weekday*16, 13, 13, colors[level], 2)
        if not row:
            box(28, 234, 904, 2, '#353247')
    box(28, 426, 904, 2, '#353247')
    text(28, 476, f'{total:,} contributions', 21, '#fff1d9')
    text(323, 476, f'{current}-day streak', 21, '#ffcb6b')
    text(608, 475, 'LESS')
    for i, color in enumerate(colors):
        box(665+i*42, 456, 34, 25, color, 4)
        text(682+i*42, 474, ['0','1','2+','4+','8+'][i], 15, '#151522' if i > 1 else '#ffffff', 'middle')
    text(886, 475, 'MORE')
    return '\n'.join(out + ['</g></svg>'])


def counters():
    user = api('users/Urbesh')
    repos = []
    while len(repos) < user['public_repos']:
        page = api(f'users/Urbesh/repos?per_page=100&page={len(repos)//100+1}')
        if not page:
            raise ValueError('Missing repository data')
        repos.extend(page)
    def search(path):
        result = api('search/' + path + '&per_page=1')
        if result['incomplete_results']:
            raise ValueError('Incomplete search')
        return result['total_count']
    values = [user['public_repos'], search('commits?q=author:Urbesh+is:public'),
              sum(r['stargazers_count'] for r in repos), search('issues?q=author:Urbesh+is:pr+is:public'), user['followers']]
    return values


def stats(current, longest, values):
    svg = (assets / 'stats.svg').read_text(encoding='utf-8')
    def replace(pattern, value):
        nonlocal svg
        svg, n = re.subn(pattern, lambda m: m[1] + str(value), svg)
        if n != 1:
            raise ValueError('Unexpected stats layout')
    if current is not None:
        replace(r'(PUBLIC  •  )[^<]+', today.strftime('%d %b %Y').upper())
    for i, value in enumerate(values or []):
        replace(fr'(<text text-anchor="end" x="435" y="{156+36*i}"[^>]*>)[^<]+', value)
    if current is None:
        return svg
    for x, value in [(595, current), (816, longest)]:
        replace(fr'(translate\({x} 168\)"><text [^>]+>)[^<]+', f'{value} day' + ('s' if value != 1 else ''))
    return svg


def save(filename, svg):
    ET.fromstring(svg)
    target = assets / filename
    temp = target.with_suffix('.tmp')
    temp.write_bytes(svg.encode())
    temp.replace(target)


def refresh():
    errors = []
    current = longest = values = None
    try:
        data = calendar()
        pair = streaks(data)
        save('activity.svg', graph(data, pair[0]))
        current, longest = pair
        print('Updated through', today, 'current streak', current, 'longest', longest)
    except Exception as exc:
        errors.append('calendar')
        print(f'::warning::Calendar unavailable ({type(exc).__name__}). Keeping previous streaks.')
    try:
        values = counters()
        print('Public counters:', values)
    except Exception as exc:
        errors.append('counters')
        print(f'::warning::Counters unavailable ({type(exc).__name__}). Keeping prior values.')
    save('stats.svg', stats(current, longest, values))
    if errors:
        raise RuntimeError('Incomplete refresh: ' + ', '.join(errors))


if __name__ == '__main__':
    refresh()
