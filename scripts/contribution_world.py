#!/usr/bin/env python3
"""Contribution data: dependency-free GitHub GraphQL fetch, validation and summaries.

The header scene that draws this data lives in scripts/profile_showcase.py.
"""
import argparse
import calendar
import datetime as dt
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
        outputs={'calendar.json':json.dumps(data,indent=2)+'\n'}
        args.output_dir.mkdir(parents=True,exist_ok=True)
        for name,content in outputs.items():
            temporary=args.output_dir/(name+'.tmp')
            temporary.write_text(content,encoding='utf-8')
            temporary.replace(args.output_dir/name)
        print(f'Saved {data["source"]} contribution calendar to {args.output_dir}')
        return 0
    except (ValueError,KeyError,TypeError,OSError) as error:
        print(f'Contribution World: {error}',file=sys.stderr)
        return 1


if __name__=='__main__':
    sys.exit(main())
