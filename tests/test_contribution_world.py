import copy
import datetime as dt
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import urllib.error
import xml.etree.ElementTree as ET

spec = importlib.util.spec_from_file_location('world', Path(__file__).resolve().parents[1]/'scripts/contribution_world.py')
w = importlib.util.module_from_spec(spec)
spec.loader.exec_module(w)


class WorldTests(unittest.TestCase):
    def test_calendar_and_leap_bounds(self):
        self.assertEqual(w.bounds(dt.date(2024,2,29)), (dt.date(2023,3,1),dt.date(2024,2,29)))
        self.assertEqual(w.bounds(dt.date(2025,2,28))[0],dt.date(2024,2,29))
        self.assertEqual(len(w.validate(w.demo())),365)

    def test_bar_height_is_linear_visible_and_flat_for_zero(self):
        self.assertEqual(w.bar_height(0,50,100),0)
        self.assertEqual(w.bar_height(50,50,100),100)
        self.assertEqual(w.bar_height(25,50,100),50)
        self.assertGreaterEqual(w.bar_height(1,1000,100),3)

    def test_stats_come_only_from_daily_counts(self):
        data=w.demo(); days=w.validate(data); info=w.stats(days)
        counts=[d['contributionCount'] for d in days]
        self.assertEqual(info['total'],sum(counts)); self.assertEqual(info['active'],sum(1 for c in counts if c))
        self.assertEqual(info['best']['contributionCount'],max(counts)); self.assertEqual(info['last30'],sum(counts[-30:]))
        longest=run=0
        for c in counts:
            run=run+1 if c else 0; longest=max(longest,run)
        self.assertEqual(info['streak'],longest)
        for day in days: day.update(contributionCount=0,contributionLevel='NONE')
        self.assertIsNone(w.stats(days)['best']); self.assertEqual(w.stats(days)['streak'],0)

    def test_svg_data_integrity_and_themes(self):
        data=w.demo(); days=w.validate(data)
        for theme in ('dark','light'):
            for mobile in (False,True):
                svg=w.render(data,theme,mobile); root=ET.fromstring(svg)
                self.assertEqual(root.attrib['width'],'420' if mobile else '900')
                bars=[e for e in root.iter() if 'data-week-start' in e.attrib]
                self.assertEqual(len(bars),len(data['calendar']['weeks']))
                self.assertEqual(sum(int(b.attrib['data-count']) for b in bars),data['calendar']['totalContributions'])
                self.assertEqual([b.attrib['data-week-start'] for b in bars],sorted(b.attrib['data-week-start'] for b in bars))
                self.assertEqual(bars[0].attrib['data-week-start'],days[0]['date']); self.assertEqual(bars[-1].attrib['data-week-end'],days[-1]['date'])
                self.assertIn('SYNTHETIC DEMO',svg); self.assertIn('prefers-reduced-motion',svg); self.assertNotIn('<script',svg)
                self.assertEqual(svg,w.render(data,theme,mobile))
        self.assertNotEqual(w.render(data,'dark'),w.render(data,'light'))
        self.assertNotEqual(w.render(data,'dark'),w.render(data,'dark',True))

    def test_bars_scale_with_real_weekly_totals(self):
        data=w.demo(); ns='{http://www.w3.org/2000/svg}'
        for mobile in (False,True):
            root=ET.fromstring(w.render(data,'dark',mobile))
            bars=[e for e in root.iter() if 'data-week-start' in e.attrib]
            heights={}
            for bar in bars:
                count=int(bar.attrib['data-count']); height=float(bar.attrib['data-height'])
                self.assertEqual(height==0,count==0)
                self.assertEqual(len(bar.findall(ns+'rect')),1)
                if count in heights: self.assertEqual(height,heights[count])
                heights[count]=height
            ordered=[heights[n] for n in sorted(heights)]
            self.assertEqual(ordered,sorted(ordered))  # never decreases; tiny weeks share the 3px minimum
            self.assertEqual(ordered[-1],max(ordered))
            text=' '.join(e.text or '' for e in root.iter(ns+'text'))
            self.assertIn(f"{data['calendar']['totalContributions']:,}",text); self.assertIn('peak week',text)
            self.assertIn('one bar per week',text)

    def test_month_labels_stay_apart_and_ordered(self):
        for data in (w.demo(),):
            labels=w.month_labels(w.weekly(data))
            self.assertGreaterEqual(len(labels),11)
            self.assertEqual([i for i,_ in labels],sorted(i for i,_ in labels))
            self.assertTrue(all(b[0]-a[0]>=3 for a,b in zip(labels,labels[1:])))

    def test_zero_and_sparse_calendars(self):
        data=w.demo()
        for week in data['calendar']['weeks']:
            for day in week['contributionDays']:
                day.update(contributionCount=0,contributionLevel='NONE')
        data['calendar']['totalContributions']=0
        ET.fromstring(w.render(data,'light'))
        data['calendar']['weeks']=[{'contributionDays': data['calendar']['weeks'][0]['contributionDays'][:1]}]
        ET.fromstring(w.render(data,'dark'))

    def test_reject_bad_data(self):
        for mutation in ('negative','duplicate','gap','weekday','total','level','source'):
            data=copy.deepcopy(w.demo()); days=data['calendar']['weeks'][0]['contributionDays']
            if mutation=='negative': days[0]['contributionCount']=-1
            if mutation=='duplicate': days[1]=days[0]
            if mutation=='gap': days.pop(1)
            if mutation=='weekday': days[0]['weekday']=99
            if mutation=='total': data['calendar']['totalContributions']+=1
            if mutation=='level': days[0]['contributionLevel']='BOGUS'
            if mutation=='source': data['source']='unknown'
            with self.subTest(mutation=mutation), self.assertRaises(ValueError): w.validate(data)

    def test_graphql_request_and_real_label(self):
        calendar=w.demo()['calendar']
        payload={'data':{'user':{'login':'gdfaler','contributionsCollection':{'contributionCalendar':calendar}}}}
        with patch.object(w.urllib.request,'urlopen',return_value=io.BytesIO(json.dumps(payload).encode())) as call:
            data=w.fetch('gdfaler',dt.date(2026,11,27),'test-only')
        request=call.call_args.args[0]; body=json.loads(request.data)
        self.assertIn('contributionCalendar',body['query'])
        self.assertEqual(body['variables']['from'],'2025-11-28T00:00:00Z')
        self.assertIn('GITHUB GRAPHQL · SNAPSHOT',w.render(data,'dark'))
        self.assertNotIn('SYNTHETIC DEMO',w.render(data,'dark'))

    def test_api_errors_and_retry(self):
        for payload in ({'errors':[{'message':'denied'}]}, {'data':{'user':None}}):
            with patch.object(w.urllib.request,'urlopen',return_value=io.BytesIO(json.dumps(payload).encode())):
                with self.assertRaises(ValueError): w.fetch('gdfaler',dt.date.today(),'test-only')
        for code,attempts in ((401,1),(403,1),(502,3)):
            with patch.object(w.urllib.request,'urlopen',side_effect=urllib.error.HTTPError('url',code,'error',{},None)) as call, patch.object(w.time,'sleep'):
                with self.assertRaises(ValueError): w.fetch('gdfaler',dt.date.today(),'test-only')
                self.assertEqual(call.call_count,attempts)

    def test_failure_preserves_existing_output(self):
        with tempfile.TemporaryDirectory() as temp:
            target=Path(temp)/'world-dark.svg'; target.write_text('existing')
            with patch.dict(w.os.environ,{},clear=True):
                self.assertEqual(w.main(['--output-dir',temp]),1)
            self.assertEqual(target.read_text(),'existing')
            self.assertEqual(list(Path(temp).iterdir()),[target])

    def test_cli_roundtrip_and_mismatch(self):
        with tempfile.TemporaryDirectory() as temp:
            self.assertEqual(w.main(['--demo','--output-dir',temp]),0)
            self.assertEqual(sorted(p.name for p in Path(temp).iterdir()),['calendar.json','world-dark-mobile.svg','world-dark.svg','world-light-mobile.svg','world-light.svg'])
            datafile=Path(temp)/'calendar.json'
            self.assertEqual(w.main(['--input',str(datafile),'--output-dir',temp]),0)
            self.assertEqual(w.main(['--input',str(datafile),'--login','someone-else','--output-dir',temp]),1)


if __name__=='__main__': unittest.main()
