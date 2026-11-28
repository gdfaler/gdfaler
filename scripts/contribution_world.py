#!/usr/bin/env python3
"""Contribution World: dependency-free GitHub GraphQL → accessible animated SVG."""
import argparse
import calendar
import datetime as dt
import html
import json
import math
import os
from pathlib import Path
import re
import sys
import time
import urllib.error
import urllib.request

QUERY = '''query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    login
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date weekday contributionCount contributionLevel } }
      }
    }
  }
}'''
LEVELS = ['NONE', 'FIRST_QUARTILE', 'SECOND_QUARTILE', 'THIRD_QUARTILE', 'FOURTH_QUARTILE']


def bounds(end):
    # Inclusive 365/366-day interval, including the current UTC date.
    year = end.year - 1
    start = dt.date(year, end.month, min(end.day, calendar.monthrange(year, end.month)[1])) + dt.timedelta(days=1)
    return start, end


def fetch(login, end, token):
    start, end = bounds(end)
    variables = dict(login=login, **{'from': start.isoformat()+'T00:00:00Z', 'to': end.isoformat()+'T23:59:59Z'})
    request = urllib.request.Request('https://api.github.com/graphql',
        data=json.dumps(dict(query=QUERY, variables=variables)).encode(),
        headers={'Authorization': 'Bearer '+token, 'Content-Type': 'application/json',
                 'User-Agent': 'contribution-world/1.0'})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                payload = json.load(response)
            if payload.get('errors'):
                raise ValueError('GitHub GraphQL returned errors; no output updated')
            user = payload.get('data', {}).get('user')
            if not user or user['login'].lower() != login.lower():
                raise ValueError('GitHub user not found or mismatched')
            return {'login': user['login'], 'source': 'github-graphql',
                    'calendar': user['contributionsCollection']['contributionCalendar']}
        except urllib.error.HTTPError as error:
            if error.code < 500 or attempt == 2:
                raise ValueError('GitHub HTTP %s; check token permissions/rate limit' % error.code) from None
        except (urllib.error.URLError, TimeoutError):
            if attempt == 2:
                raise ValueError('GitHub network request failed; no output updated') from None
        time.sleep(2 ** attempt)


def demo():
    start, end = bounds(dt.date(2026, 11, 27))
    days = []
    for i in range((end-start).days+1):
        date = start + dt.timedelta(days=i)
        n = int(24 * max(0, math.sin(i*.043)+.25*math.sin(i*.31)) ** 2)
        if i % 11 < 3:
            n = 0
        level = 0 if not n else min(4, 1+int(math.log2(n+1)/1.4))
        days.append(dict(date=date.isoformat(), weekday=(date.weekday()+1)%7,
                         contributionCount=n, contributionLevel=LEVELS[level]))
    weeks = []
    for day in days:
        if not weeks or day['weekday'] == 0:
            weeks.append(dict(contributionDays=[]))
        weeks[-1]['contributionDays'].append(day)
    return dict(login='gdfaler', source='synthetic-demo', calendar=dict(
        totalContributions=sum(d['contributionCount'] for d in days), weeks=weeks))


def validate(data):
    if data.get('source') not in ('github-graphql', 'synthetic-demo'):
        raise ValueError('Missing or unsupported data source')
    if not re.fullmatch(r'[A-Za-z0-9-]{1,39}', data.get('login', '')):
        raise ValueError('Invalid login')
    days = [d for w in data['calendar']['weeks'] for d in w['contributionDays']]
    if not 1 <= len(days) <= 366:
        raise ValueError('Expected 1–366 calendar days')
    dates = []
    for day in days:
        date = dt.date.fromisoformat(day['date'])
        count = day['contributionCount']
        if type(count) is not int or count < 0 or day['contributionLevel'] not in LEVELS:
            raise ValueError('Invalid count or contribution level')
        if day['weekday'] != (date.weekday()+1)%7:
            raise ValueError('Invalid weekday')
        if (count == 0) != (day['contributionLevel'] == 'NONE'):
            raise ValueError('Count and level disagree')
        dates.append(date)
    if dates != sorted(set(dates)) or any((b-a).days != 1 for a,b in zip(dates,dates[1:])):
        raise ValueError('Dates must be unique, consecutive, and ascending')
    if data['calendar']['totalContributions'] != sum(d['contributionCount'] for d in days):
        raise ValueError('Calendar total does not match daily counts')
    return days


def stats(days):
    """Honest summary numbers computed only from the daily counts."""
    counts = [d['contributionCount'] for d in days]
    best = min(days, key=lambda d: (-d['contributionCount'], d['date']))
    streak = run = 0
    for count in counts:
        run = run + 1 if count else 0
        streak = max(streak, run)
    return dict(total=sum(counts), active=sum(1 for c in counts if c), best=best if best['contributionCount'] else None,
                streak=streak, last30=sum(counts[-30:]), days=len(days))


def weekly(data):
    """One entry per calendar week: (first date, last date, contributions)."""
    return [(w['contributionDays'][0]['date'], w['contributionDays'][-1]['date'],
             sum(d['contributionCount'] for d in w['contributionDays'])) for w in data['calendar']['weeks']]


def bar_height(count, peak, maximum):
    """Linear in the weekly total; any activity stays visible, zero weeks are flat."""
    return 0 if not count else max(3.0, maximum * count / peak)


def month_labels(weeks):
    labels = []
    for index, (first, last, _) in enumerate(weeks):
        start, end = dt.date.fromisoformat(first), dt.date.fromisoformat(last)
        month_start = end.replace(day=1)
        if start <= month_start <= end and (index or start.day == 1 or start.month != end.month):
            labels.append((index, month_start.strftime('%b')))
        elif index == 0:
            labels.append((0, start.strftime('%b')))
    if len(labels) > 1 and labels[1][0] - labels[0][0] < 3:
        labels.pop(0)
    return labels


CYCLE = 16


def render(data, theme, mobile=False):
    days = validate(data)
    weeks = weekly(data)
    info = stats(days)
    dark = theme == 'dark'
    # Same palette, frame, grid and typography as scripts/profile_showcase.py.
    bg, panel, fg, muted, line, accent = (
        ('#0d1017', '#141924', '#e8eaf2', '#9aa4b8', '#30384b', '#a69bf7') if dark else
        ('#f4f5fa', '#e9edf5', '#202638', '#59677b', '#bfc9dc', '#6756b3'))
    levels = ['#252c3c', '#6b6397', '#8175bb', '#a69bf7', '#d6cffb'] if dark else ['#dde2ed', '#b6acd9', '#9b8cc9', '#7c69b7', '#6756b3']
    w, h = (420, 600) if mobile else (900, 430)
    x = 28 if mobile else 48
    demo_source = data['source'] == 'synthetic-demo'
    source = 'SYNTHETIC DEMO · NOT REAL ACTIVITY' if demo_source else 'GITHUB GRAPHQL · SNAPSHOT'
    def text(tx, ty, value, size, cls='', extra=''):
        return f'<text x="{tx}" y="{ty}" font-size="{size}" class="{cls}" {extra}>{html.escape(str(value))}</text>'
    peak = max((total for *_, total in weeks), default=0)
    # Chart geometry.
    x0, x1, base, maxh = (28, w - 28, 505, 100) if mobile else (430, w - 44, 330, 175)
    n = len(weeks)
    pitch = (x1 - x0) / n
    barw = max(2.0, pitch * .64)
    bars = []
    for index, (first, last, total) in enumerate(weeks):
        bx = x0 + index * pitch + (pitch - barw) / 2
        bh = bar_height(total, peak, maxh) if peak else 0
        level = 0 if not total else min(4, 1 + int(4 * (total - 1) / peak)) if peak else 0
        label = f'{first} — {last}: {total} contributions'
        if total:
            shape = f'<rect class="bar" x="{bx:.2f}" y="{base - bh:.2f}" width="{barw:.2f}" height="{bh:.2f}" rx="1.6" fill="{levels[level]}" style="animation-delay:{index * .03:.2f}s"/>'
        else:
            shape = f'<rect x="{bx:.2f}" y="{base - 1.2:.2f}" width="{barw:.2f}" height="1.2" fill="{line}"/>'
        bars.append(f'<g data-week-start="{first}" data-week-end="{last}" data-count="{total}" data-height="{bh:.3f}"><title>{label}</title>{shape}</g>')
    ticks = ''.join(f'<path d="M{x0 + i * pitch + pitch / 2:.2f} {base + 4}v4" stroke="{line}"/>' + text(f'{x0 + i * pitch:.2f}', base + 22, name, 9, 'mono muted') for i, name in month_labels(weeks))
    peak_label = ''
    if peak:
        pi = next(i for i, (*_, t) in enumerate(weeks) if t == peak)
        px = min(max(x0 + pi * pitch + pitch / 2, x0 + 52), x1 - 52)
        py = base - bar_height(peak, peak, maxh) - 10
        peak_label = f'<g class="peak">{text(f"{px:.2f}", f"{py:.2f}", f"peak week · {peak}", 10, "mono accent", "text-anchor=\"middle\"")}</g>'
    # Left column, laid out like the showcase identity scene.
    best = info['best']
    facts = [('active days', f"{info['active']} of {info['days']}"),
             ('best day', f"{best['contributionCount']} · {dt.date.fromisoformat(best['date']).strftime('%b %d')}" if best else '—'),
             ('streak', f"{info['streak']} day{'s' if info['streak'] != 1 else ''}"),
             ('last 30 days', str(info['last30']))]
    subtitle = 'contributions in the last year' if info['days'] >= 360 else f"contributions in {info['days']} days"
    left = text(x, 79, 'ACTIVITY / GITHUB', 10, 'mono accent', 'letter-spacing="2"')
    left += text(x, 145, f"{info['total']:,}", 54 if mobile else 66, 'strong')
    left += f'<path d="M{x} 168h{220 if mobile else 290}" class="accent-stroke" stroke-width="1.5"/>'
    if mobile:
        left += text(x, 202, subtitle, 18, 'muted')
        start, gap, keyx, valx = 252, 31, 28, 120
    else:
        left += text(x, 208, subtitle, 23, 'muted')
        start, gap, keyx, valx = 269, 32, 48, 157
    for i, (key, value) in enumerate(facts):
        left += text(keyx, start + i * gap, key, 11, 'mono muted') + text(valx, start + i * gap, value, 11 if mobile else 13, 'mono')
    corners = ''.join(f'<path d="M{cx} {cy + 18 * sy}V{cy}h{18 * sx}" class="line" fill="none" stroke-width="1.2"/>' for cx, cy, sx, sy in [(16, 16, 1, 1), (w - 16, 16, -1, 1), (16, h - 16, 1, -1), (w - 16, h - 16, -1, -1)])
    desc = (('SYNTHETIC DEMO, not real activity. ' if demo_source else 'GitHub GraphQL contribution calendar. ')
            + f"{info['total']} contributions between {days[0]['date']} and {days[-1]['date']}: {info['active']} active days of {info['days']}, "
            + (f"best day {best['contributionCount']} on {best['date']}, " if best else '')
            + f"longest streak {info['streak']} days, {info['last30']} in the last 30 days. Weekly bars, one per calendar week, left to right; bar height is linear in the weekly total.")
    style = f""":root{{--fg:{fg};--muted:{muted};--line:{line};--accent:{accent};--panel:{panel};--bg:{bg}}}
text{{font-family:-apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;fill:var(--fg)}}
.mono{{font-family:ui-monospace,SFMono-Regular,Consolas,monospace}}.strong{{font-weight:650}}
.muted{{fill:var(--muted)}}.accent{{fill:var(--accent)}}.line{{stroke:var(--line)}}.accent-stroke{{stroke:var(--accent)}}
.bar{{transform-box:fill-box;transform-origin:50% 100%;animation:grow {CYCLE}s cubic-bezier(.2,.7,.2,1) both infinite}}
@keyframes grow{{0%{{opacity:0;transform:scaleY(.02)}}1.5%{{opacity:1}}10%,92%{{opacity:1;transform:scaleY(1)}}97%,100%{{opacity:0;transform:scaleY(1)}}}}
.peak{{animation:peak {CYCLE}s ease both infinite}}
@keyframes peak{{0%,12%{{opacity:0}}16%,92%{{opacity:1}}97%,100%{{opacity:0}}}}
@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}.bar,.peak{{opacity:1!important;transform:none!important}}}}"""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title desc"><title id="title">{html.escape(data['login'])} / Contribution activity</title><desc id="desc">{html.escape(desc)}</desc><defs><pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" fill="none" stroke="{line}" stroke-width=".45"/></pattern></defs><style>{style}</style>
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="16" fill="{bg}" stroke="{line}"/>
<rect x="18" y="52" width="{w - 36}" height="{h - 110}" fill="url(#grid)" opacity=".35"/>{corners}
{text(w - 28, 32, source, 10 if mobile else 11, 'mono muted', 'text-anchor="end"')}
{left}
<path d="M{x0} {base + .5}H{x1}" class="line" fill="none"/>{''.join(bars)}{ticks}{peak_label}
<path d="M28 {h - 37}h{w - 56}" class="line" fill="none" stroke-width="2"/>{text(44, h - 18, f"{days[0]['date']} — {days[-1]['date']} / one bar per week", 9 if mobile else 10, 'mono muted')}</svg>"""


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--login',default='gdfaler')
    source=p.add_mutually_exclusive_group()
    source.add_argument('--demo',action='store_true')
    source.add_argument('--input',type=Path,help='Previously saved normalized calendar JSON')
    p.add_argument('--end',type=dt.date.fromisoformat,default=dt.datetime.now(dt.timezone.utc).date())
    p.add_argument('--output-dir',type=Path,default=Path('assets/contribution-world'))
    args=p.parse_args(argv)
    try:
        if not re.fullmatch(r'[A-Za-z0-9-]{1,39}',args.login):
            raise ValueError('Invalid login')
        if args.demo:
            data=demo()
        elif args.input:
            data=json.loads(args.input.read_text())
        else:
            token=os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN')
            if not token:
                raise ValueError('Set GH_TOKEN or GITHUB_TOKEN; use --demo only for synthetic previews')
            data=fetch(args.login,args.end,token)
        if data['login'].lower()!=args.login.lower():
            raise ValueError('Input login does not match --login')
        validate(data)
        outputs={f'world-{theme}{"-mobile" if mobile else ""}.svg':render(data,theme,mobile) for theme in ('dark','light') for mobile in (False,True)}
        outputs['calendar.json']=json.dumps(data,indent=2)+'\n'
        args.output_dir.mkdir(parents=True,exist_ok=True)
        for name,content in outputs.items():
            temporary=args.output_dir/(name+'.tmp')
            temporary.write_text(content,encoding='utf-8')
            temporary.replace(args.output_dir/name)
        print(f'Generated {data["source"]} world in {args.output_dir}')
        return 0
    except (ValueError,KeyError,TypeError,OSError) as error:
        print(f'Contribution World: {error}',file=sys.stderr)
        return 1


if __name__=='__main__':
    sys.exit(main())
