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

    def test_month_labels_stay_apart_and_ordered(self):
        for data in (w.demo(),):
            labels=w.month_labels(w.weekly(data))
            self.assertGreaterEqual(len(labels),11)
            self.assertEqual([i for i,_ in labels],sorted(i for i,_ in labels))
            self.assertTrue(all(b[0]-a[0]>=3 for a,b in zip(labels,labels[1:])))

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

    def test_graphql_request_and_source(self):
        calendar=w.demo()['calendar']
        payload={'data':{'user':{'login':'gdfaler','contributionsCollection':{'contributionCalendar':calendar}}}}
        with patch.object(w.urllib.request,'urlopen',return_value=io.BytesIO(json.dumps(payload).encode())) as call:
            data=w.fetch('gdfaler',dt.date(2026,11,27),'test-only')
        request=call.call_args.args[0]; body=json.loads(request.data)
        self.assertIn('contributionCalendar',body['query'])
        self.assertEqual(body['variables']['from'],'2025-11-28T00:00:00Z')
        self.assertEqual(data['source'],'github-graphql'); self.assertEqual(data['login'],'gdfaler')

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
            self.assertEqual(sorted(p.name for p in Path(temp).iterdir()),['calendar.json'])
            datafile=Path(temp)/'calendar.json'
            self.assertEqual(w.main(['--input',str(datafile),'--output-dir',temp]),0)
            self.assertEqual(w.main(['--input',str(datafile),'--login','someone-else','--output-dir',temp]),1)


if __name__=='__main__': unittest.main()
