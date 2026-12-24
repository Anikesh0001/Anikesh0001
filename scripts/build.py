"""Build the profile: the SVGs in assets/ and the pull request list in README.md.

Runs daily in GitHub Actions, or locally with `GITHUB_TOKEN=$(gh auth token) python scripts/build.py`.
Uses only the standard library.
"""

import json
import os
import re
import urllib.request
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
USER = 'Anikesh0001'
MIN_STARS = 100  # Leaves out class and test repositories.
MAX_PRS_PER_REPO = 3

# Plain descriptions of merged pull requests. Others are listed with their title.
SUMMARIES = {
    'django-guardian/django-guardian#1059': 'Stop a global permission on one model from exposing the objects of another',
    'django-guardian/django-guardian#1058': 'Accept any of the required permissions in the global check when `any_perm` is set',
    'django-guardian/django-guardian#1057': 'Fix batched cleanup that skipped orphaned permission rows',
    'AlaSQL/alasql#2620': 'Recompile cached statements and views after any schema change',
    'AlaSQL/alasql#2614': 'Create the index declared inside `CREATE TABLE`',
    'AlaSQL/alasql#2611': 'Fix wrong `UNION`, `INTERSECT` and `EXCEPT` results with `ORDER BY`',
    'AlaSQL/alasql#2609': 'Stop cached statements from using the columns of a dropped table',
    'AlaSQL/alasql#2608': 'Keep `ORDER BY` and `LIMIT` in repeated set operations',
}

PROJECTS = [
    ('trading-agent', 'Trading Agent', 'Python', '#3776AB',
     ['Stock research and paper trading for the', 'Indian market, with explainable signals,', 'risk limits and honest backtests.'],
     ['FastAPI', 'SQLite', 'Telegram']),
    ('gmapsx', 'gmapsx', 'Python', '#3776AB',
     ['Google Maps scraper with a web UI, REST API', 'and CLI. Plain HTTP, no browser, and 60+', 'fields per place.'],
     ['FastAPI', 'Leaflet', 'SQLite']),
    ('animusic', 'AniMusic', 'Kotlin', '#A97BFF',
     ['Music player for Android and desktop with', 'synced lyrics and playlist import. Built on', 'the open-source BitChord.'],
     ['Android', 'Desktop', 'GPL-3.0']),
    ('account-hub', 'Claude Account Hub', 'JavaScript', '#F1E05A',
     ['VS Code extension to switch Claude Code', 'accounts per project and see the live usage', 'of each one.'],
     ['VS Code', 'Node.js', 'MIT']),
]

STACK = [
    ('Languages', ['Python', 'JavaScript', 'SQL', 'Java', 'C']),
    ('Backend', ['Flask', 'FastAPI', 'Node.js', 'Celery', 'RabbitMQ', 'Redis']),
    ('Frontend', ['React', 'Vue.js', 'Tailwind CSS', 'HTML', 'CSS']),
    ('Data and tools', ['NumPy', 'Pandas', 'SQLite', 'MongoDB', 'Git', 'Linux']),
]

THEMES = {
    'dark': dict(bg='#07061a', card='#0e0d24', line='#2a2850', text='#f4f4ff', muted='#a3a6c8', chip='#191838',
                 cat='#17162e', cat_line='#6d6aa8', ear='#5b4a8a', c1='#22d3ee', c2='#3b82f6', c3='#a855f7', glow='.38'),
    'light': dict(bg='#f7f8ff', card='#ffffff', line='#d9dcf0', text='#14132b', muted='#565a7c', chip='#eef0fc',
                  cat='#1b1a2e', cat_line='#1b1a2e', ear='#6d5b9c', c1='#0891b2', c2='#2563eb', c3='#9333ea', glow='.16'),
}
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"


def fetch_merged_prs():
    query = """query($q:String!){search(query:$q,type:ISSUE,first:100){nodes{... on PullRequest{
      number title url mergedAt repository{nameWithOwner url stargazerCount}}}}}"""
    body = {'query': query, 'variables': {'q': f'author:{USER} is:pr is:merged is:public -user:{USER} sort:updated-desc'}}
    request = urllib.request.Request(
        'https://api.github.com/graphql',
        data=json.dumps(body).encode(),
        headers={'Authorization': f'Bearer {os.environ["GITHUB_TOKEN"]}', 'User-Agent': 'profile-readme'},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get('errors'):
        raise SystemExit(f'GitHub API error: {result["errors"]}')
    prs = [pr for pr in result['data']['search']['nodes'] if pr['repository']['stargazerCount'] >= MIN_STARS]
    if not prs:
        raise SystemExit('No merged pull requests found, keeping the current files')
    return sorted(prs, key=lambda pr: pr['mergedAt'], reverse=True)


def gradient(t, gid='g'):
    return (f'<linearGradient id="{gid}" x1="0" x2="1"><stop offset="0" stop-color="{t["c1"]}"/>'
            f'<stop offset=".5" stop-color="{t["c2"]}"/><stop offset="1" stop-color="{t["c3"]}"/></linearGradient>')


def text_width(text, size):
    return sum(.32 if c in "iljtf.,' I" else .88 if c in 'mwMW' else .7 if c.isupper() else .57 for c in text) * size


def cat(t):
    """The black cat from the profile picture, sitting. It blinks and moves its tail."""
    return f'''<g transform="translate(850 58)" fill="{t['cat']}" stroke="{t['cat_line']}" stroke-width="2" stroke-linejoin="round">
<path class="tail" d="M112 210c46 6 66-26 54-58-6-18 4-32 14-36" fill="none" stroke="{t['cat_line']}" stroke-width="20" stroke-linecap="round"/>
<path class="tail" d="M112 210c46 6 66-26 54-58-6-18 4-32 14-36" fill="none" stroke="{t['cat']}" stroke-width="16" stroke-linecap="round"/>
<path d="M34 222c-14-52 0-98 46-104 46 6 60 52 46 104z"/>
<path d="M22 58 16-4 58 26q22-7 44 0L144-4l-6 62c10 46-20 74-58 74S12 104 22 58z"/>
<path d="M27 40 25 12l19 16zM133 40l2-28-19 16z" fill="{t['ear']}" stroke="none"/>
<g class="eyes" stroke="none"><ellipse cx="54" cy="72" rx="16" ry="18" fill="#fff"/><ellipse cx="106" cy="72" rx="16" ry="18" fill="#fff"/>
<circle cx="57" cy="73" r="11" fill="#0b0a18"/><circle cx="103" cy="73" r="11" fill="#0b0a18"/>
<circle cx="61" cy="68" r="4" fill="{t['c1']}"/><circle cx="107" cy="68" r="4" fill="{t['c1']}"/></g>
<path d="M75 94h10l-5 6z" fill="{t['c3']}" stroke="none"/>
<path d="M80 100q-6 9-13 4M80 100q6 9 13 4M20 88-14 80M20 98l-34 4M140 88l34-8M140 98l34 4" fill="none" stroke="#8d8bb8" stroke-linecap="round"/>
<ellipse cx="58" cy="222" rx="19" ry="9"/><ellipse cx="102" cy="222" rx="19" ry="9"/></g>'''


def hero(t, prs):
    repos = len({pr['repository']['nameWithOwner'] for pr in prs})
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 340" role="img" aria-label="Anikesh Kumar, Full Stack Developer at DataWeave. {len(prs)} pull requests merged in {repos} open-source projects.">
<defs>{gradient(t)}
<radialGradient id="a"><stop stop-color="{t['c3']}" stop-opacity="{t['glow']}"/><stop offset="1" stop-color="{t['c3']}" stop-opacity="0"/></radialGradient>
<radialGradient id="b"><stop stop-color="{t['c1']}" stop-opacity="{t['glow']}"/><stop offset="1" stop-color="{t['c1']}" stop-opacity="0"/></radialGradient>
<pattern id="d" width="26" height="26" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1" fill="{t['line']}"/></pattern>
<clipPath id="r"><rect width="1100" height="340" rx="22"/></clipPath></defs>
<style>
text{{font-family:{SANS}}} .m{{font-family:{MONO}}}
.eyes{{transform-origin:80px 72px;animation:blink 5s infinite}}
.tail{{transform-origin:112px 210px;animation:tail 4s ease-in-out infinite}}
.ga{{animation:drift 14s ease-in-out infinite}} .gb{{animation:drift 18s ease-in-out infinite reverse}}
.cur{{animation:cur 1.1s steps(2,start) infinite}}
@keyframes blink{{0%,94%,100%{{transform:scaleY(1)}}97%{{transform:scaleY(.08)}}}}
@keyframes tail{{0%,100%{{transform:rotate(0)}}50%{{transform:rotate(7deg)}}}}
@keyframes drift{{0%,100%{{transform:translate(0,0)}}50%{{transform:translate(50px,18px)}}}}
@keyframes cur{{to{{visibility:hidden}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<g clip-path="url(#r)"><rect width="1100" height="340" fill="{t['bg']}"/><rect width="1100" height="340" fill="url(#d)"/>
<ellipse class="ga" cx="120" cy="40" rx="380" ry="260" fill="url(#a)"/><ellipse class="gb" cx="930" cy="250" rx="360" ry="260" fill="url(#b)"/></g>
<rect x="1" y="1" width="1098" height="338" rx="21" fill="none" stroke="{t['line']}" stroke-width="2"/>
<text class="m" x="60" y="82" font-size="19" fill="{t['c1']}">~/anikesh<tspan fill="{t['muted']}"> $ whoami</tspan><tspan class="cur" fill="{t['c1']}"> _</tspan></text>
<text x="57" y="156" font-size="68" font-weight="800" letter-spacing="-1.5" fill="{t['text']}">Anikesh <tspan fill="url(#g)">Kumar</tspan></text>
<text x="60" y="204" font-size="27" font-weight="600" fill="{t['text']}">Full Stack Developer at DataWeave</text>
<text x="60" y="240" font-size="21" fill="{t['muted']}">Python backends, data pipelines and open-source bug fixes</text>
<circle cx="68" cy="284" r="6" fill="#22c55e"/>
<text x="84" y="291" font-size="20" fill="{t['text']}"><tspan font-weight="700">{len(prs)} pull requests merged</tspan><tspan fill="{t['muted']}"> in {repos} open-source projects</tspan></text>
{cat(t)}
</svg>'''


def chips(items, x, y, t, size=17):
    out = []
    for item in items:
        width = text_width(item, size) + 28
        out.append(f'<rect x="{x:.0f}" y="{y}" width="{width:.0f}" height="34" rx="17" fill="{t["chip"]}" stroke="{t["line"]}"/>'
                   f'<text x="{x + width / 2:.0f}" y="{y + 23}" font-size="{size}" text-anchor="middle" fill="{t["text"]}">{escape(item)}</text>')
        x += width + 10
    return ''.join(out)


def project(t, name, language, color, lines, tags):
    label = escape(f'{name}: {" ".join(lines)}')
    body = ''.join(f'<text x="30" y="{104 + i * 29}" font-size="20" fill="{t["muted"]}">{escape(line)}</text>' for i, line in enumerate(lines))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 540 250" role="img" aria-label="{label}"><defs>{gradient(t)}<clipPath id="r"><rect width="540" height="250" rx="18"/></clipPath></defs>
<style>text{{font-family:{SANS}}}</style>
<g clip-path="url(#r)"><rect width="540" height="250" fill="{t['card']}"/><rect width="540" height="5" fill="url(#g)"/></g>
<rect x="1" y="1" width="538" height="248" rx="17" fill="none" stroke="{t['line']}" stroke-width="2"/>
<text x="30" y="60" font-size="28" font-weight="700" fill="{t['text']}">{escape(name)}</text>
<circle cx="504" cy="52" r="6" fill="{color}"/><text x="488" y="58" font-size="17" text-anchor="end" fill="{t['muted']}">{language}</text>
{body}{chips(tags, 30, 192, t)}
</svg>'''


def stack(t):
    rows = ''.join(f'<text x="36" y="{58 + i * 54}" font-size="18" font-weight="600" fill="{t["muted"]}">{escape(name)}</text>'
                   + chips(items, 210, 35 + i * 54, t, 18) for i, (name, items) in enumerate(STACK))
    label = escape('; '.join(f'{name}: {", ".join(items)}' for name, items in STACK))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 266" role="img" aria-label="{label}"><style>text{{font-family:{SANS}}}</style>
<rect x="1" y="1" width="1098" height="264" rx="20" fill="{t['card']}" stroke="{t['line']}" stroke-width="2"/>{rows}</svg>'''


def pr_list(prs):
    by_repo = {}
    for pr in prs:
        by_repo.setdefault(pr['repository']['nameWithOwner'], []).append(pr)
    out = []
    for name, items in sorted(by_repo.items(), key=lambda entry: -entry[1][0]['repository']['stargazerCount']):
        repo = items[0]['repository']
        out.append(f'**[{name}]({repo["url"]})** &nbsp;★ {repo["stargazerCount"] / 1000:.1f}k &nbsp;·&nbsp; {len(items)} merged\n')
        for pr in items[:MAX_PRS_PER_REPO]:
            title = re.sub(r'\s+to close #\d+$', '', pr['title'])
            summary = SUMMARIES.get(f'{name}#{pr["number"]}') or re.sub(r'([\\`*_\[\]<>|])', r'\\\1', title)
            out.append(f'- {summary} ([#{pr["number"]}]({pr["url"]}))')
        out.append('')
    return '\n'.join(out)


def main():
    prs = fetch_merged_prs()
    for theme, t in THEMES.items():
        files = {'hero': hero(t, prs), 'stack': stack(t)}
        files |= {slug: project(t, *rest) for slug, *rest in PROJECTS}
        for name, svg in files.items():
            (ROOT / 'assets' / f'{name}-{theme}.svg').write_text(svg + '\n', encoding='utf-8')

    readme = ROOT / 'README.md'
    start, end = '<!-- prs:start -->', '<!-- prs:end -->'
    before, rest = readme.read_text(encoding='utf-8').split(start)
    after = rest.split(end)[1]
    readme.write_text(f'{before}{start}\n\n{pr_list(prs)}\n{end}{after}', encoding='utf-8')
    print(f'{len(prs)} merged pull requests')


if __name__ == '__main__':
    main()
