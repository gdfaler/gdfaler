import importlib.util
from pathlib import Path
import re
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('profile_showcase',ROOT/'scripts/profile_showcase.py')
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
NS='{http://www.w3.org/2000/svg}'

class ShowcaseTests(unittest.TestCase):
    def test_reproduction_and_self_contained_xml(self):
        with tempfile.TemporaryDirectory() as temp:
            out=Path(temp);p.generate(out)
            self.assertEqual(len(list(out.glob('*.svg'))),12)
            for f in out.glob('*.svg'):
                self.assertEqual(f.read_bytes(),(ROOT/'assets/showcase'/f.name).read_bytes(),f.name)
                root=ET.fromstring(f.read_text())
                self.assertEqual(root.attrib['role'],'img')
                self.assertIsNotNone(root.find(NS+'title'))
                self.assertNotIn('<script',f.read_text())
                self.assertNotIn('foreignObject',f.read_text())
                for image in root.iter(NS+'image'):
                    self.assertTrue(image.attrib['href'].startswith('data:image/png;base64,'))
    def test_scene_content_and_accessibility(self):
        for theme in ('dark','light'):
            for mobile in (False,True):
                source=p.render(theme,mobile);root=ET.fromstring(source)
                scenes=[x for x in root.findall(NS+'g') if 'scene' in x.attrib.get('class','').split()]
                self.assertEqual(len(scenes),7)
                self.assertIsNotNone(root.find(NS+'desc'))
                self.assertIn('prefers-reduced-motion:reduce',source)
                for label in ('Burmalstu','DynamicIsland','HWMonitor','TorrentPlayer','BMSTU','EARLY MVP','GDF AI','Activity'):
                    self.assertIn(label,source)
                self.assertEqual(root.attrib['width'],'420' if mobile else '900')
    def test_corrupt_icon_preserves_last_good_output(self):
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp);icons=base/'icons';icons.mkdir();out=base/'out';out.mkdir()
            (out/'showcase-dark.svg').write_text('last good output')
            (icons/'dynamic-island.png').write_text('not a PNG')
            with self.assertRaises(ValueError):p.generate(out,icons)
            self.assertEqual((out/'showcase-dark.svg').read_text(),'last good output')
            self.assertEqual(len(list(out.iterdir())),1)

class ReadmeVersionTests(unittest.TestCase):
    def test_readme_image_versions_match_files(self):
        refs=p.VERSION_REF.findall((ROOT/'README.md').read_text(encoding='utf-8'))
        self.assertGreaterEqual(len(refs),8)
        stale=[r for r in refs if f'{r}?v={p.content_version(ROOT/r)}' not in (ROOT/'README.md').read_text(encoding='utf-8')]
        self.assertEqual(stale,[],'README ?v= hashes are stale; run: python3 scripts/profile_showcase.py')
    def test_sync_rewrites_only_stale_references(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'assets').mkdir();(root/'assets/a.svg').write_text('one');(root/'assets/b.svg').write_text('two')
            readme=root/'README.md'
            readme.write_text(f'![](assets/a.svg?v={p.content_version(root/"assets/a.svg")}) ![](assets/b.svg?v=000000000000) keep ?v=abc')
            self.assertEqual(p.sync_readme_versions(readme,root),1)
            self.assertIn('assets/b.svg?v='+p.content_version(root/'assets/b.svg'),readme.read_text())
            self.assertIn('keep ?v=abc',readme.read_text())
            self.assertEqual(p.sync_readme_versions(readme,root),0)


class ActivitySceneTests(unittest.TestCase):
    def test_activity_scene_uses_the_saved_calendar(self):
        calendar=p.load_calendar(); cw=p.contribution_module(); days=cw.validate(calendar); info=cw.stats(days)
        for theme in ('dark','light'):
            for mobile in (False,True):
                source=p.render(theme,mobile,calendar=calendar); root=ET.fromstring(source)
                scene=[g for g in root.findall(NS+'g') if 's6' in g.attrib.get('class','').split()][0]
                bars=[e for e in scene.iter(NS+'rect') if e.attrib.get('class')=='act-bar']
                weeks=[w for w in cw.weekly(calendar) if w[2]]
                self.assertEqual(len(bars),len(weeks))
                texts=' '.join(e.text or '' for e in scene.iter(NS+'text'))
                self.assertIn(f"{info['total']:,}",texts); self.assertIn(f"{info['active']} active days",texts)
                self.assertIn('peak week',texts)
                self.assertIn(f"{info['total']} contributions",source)
    def test_demo_calendar_is_labelled_and_changes_output(self):
        demo=p.contribution_module().demo()
        source=p.render('dark',False,calendar=demo)
        self.assertIn('synthetic demo',source); self.assertNotEqual(source,p.render('dark',False))
    def test_zero_and_sparse_calendars_still_render(self):
        cw=p.contribution_module()
        zero=cw.demo()
        for week in zero['calendar']['weeks']:
            for day in week['contributionDays']: day.update(contributionCount=0,contributionLevel='NONE')
        zero['calendar']['totalContributions']=0
        sparse=cw.demo(); sparse['calendar']['weeks']=[{'contributionDays':sparse['calendar']['weeks'][0]['contributionDays'][:1]}]
        sparse['calendar']['totalContributions']=sparse['calendar']['weeks'][0]['contributionDays'][0]['contributionCount']
        for calendar in (zero,sparse):
            for mobile in (False,True):
                source=p.render('dark',mobile,calendar=calendar); ET.fromstring(source)
                self.assertNotIn('peak week',source) if calendar is zero else None
    def test_project_order_and_diagrams(self):
        for mobile in (False, True):
            root = ET.fromstring(p.render('dark', mobile))
            scenes = [g for g in root.findall(NS+'g') if 'scene' in g.get('class', '').split()]
            names = ['Egor', 'Burmalstu', 'HWMonitor', 'TorrentPlayer', 'DynamicIsland', 'GDF AI', 'Activity']
            self.assertEqual(len(scenes), len(names))
            for i, (scene, name) in enumerate(zip(scenes, names)):
                self.assertEqual(scene.get('class'), f'scene s{i}')
                self.assertIn(name, ' '.join(scene.itertext()))
                self.assertIsNotNone(scene.find(f".//*[@class='chapter-progress p{i}']"))
            self.assertEqual(len(scenes[1].findall(".//*[@class='outline catalog-node']")), 4)
            self.assertEqual(len(scenes[1].findall(".//*[@class='catalog-hop']")), 6)
            self.assertEqual(len(scenes[5].findall(".//*[@class='token-cell']")), 15+5)
            self.assertIn('Elasticsearch', ' '.join(scenes[1].itertext()))
            self.assertIn('128-token context', ' '.join(scenes[5].itertext()))
            self.assertIn('notch-morph', p.timing_css())
            self.assertIn(f'{p.SCENE_STARTS[4]}s both infinite', p.timing_css())
            self.assertIn(f'.s6{{animation-name:scene-6;animation-delay:{p.SCENE_STARTS[6]:g}s}}', p.timing_css())

    def test_app_animations_share_the_chapter_clock(self):
        examples = {
            1: ('catalog-query-0', 'catalog-scan', 'catalog-return-0'),
            2: ('hw-wave-0', 'hw-trace-3', 'hw-icon'),
            3: ('tp-slot-1', 'tp-film', 'tp-head'),
            4: ('di-pause', 'di-complete', 'di-connected'),
            5: ('prefix-1-1', 'prefix-read-4', 'prediction-4'),
        }
        for mobile in (False, True):
            root = ET.fromstring(p.render('dark', mobile))
            css = root.findtext(NS + 'style')
            for index, names in examples.items():
                scene = root.find(f"{NS}g[@class='scene s{index}']")
                classes = {c for node in scene.iter() for c in node.get('class', '').split()}
                for name in names:
                    with self.subTest(mobile=mobile, cue=name):
                        self.assertIn(name, classes)
                        pattern = (rf'\.{name}\{{animation:{name} {p.CYCLE:g}s '
                                   rf'[^;{{}}]+ {p.SCENE_STARTS[index]:g}s both infinite\}}')
                        self.assertRegex(css, pattern)
                        rule = next(s for s in css.splitlines() if s.startswith('@keyframes ' + name + '{'))
                        times = [float(t) for t in re.findall(r'([\d.]+)%\{', rule)]
                        self.assertEqual(times[0], 0)
                        self.assertEqual(times[-1], 100)
                        self.assertLessEqual(times[-2] * p.CYCLE / 100, p.SCENE_LENGTHS[index]+1e-5)
                        self.assertEqual(times, sorted(set(times)))

    def test_timer_check_holds_before_the_mode_fades(self):
        css = ET.fromstring(p.render('dark')).findtext(NS+'style')
        rule = next(line for line in css.splitlines() if line.startswith('@keyframes di-complete{'))
        complete = float(re.search(r'([\d.]+)%\{stroke-dashoffset:0\}', rule).group(1))
        fade = p.ISLAND_SLOT + p.EXPAND + p.WAIT + p.REVEAL + p.ISLAND_HOLD
        self.assertGreaterEqual(fade - complete*p.CYCLE/100, .3)

    def test_incoming_tokens_clear_the_previous_row(self):
        for mobile in (False, True):
            root = ET.fromstring(p.render('dark', mobile))
            css = root.findtext(NS+'style')
            previous_bottom = None
            for row in range(5):
                for col in range(row+1):
                    name = f'prefix-{row}-{col}'
                    cell = root.find(f".//{NS}g[@class='{name}']/{NS}rect[@class='token-cell']")
                    rule = next(line for line in css.splitlines() if line.startswith('@keyframes '+name+'{'))
                    offsets = re.findall(r'translate\([^,]+,(-?[\d.]+)px\)', rule)
                    self.assertTrue(offsets)
                    if previous_bottom is not None:
                        self.assertGreater(float(cell.get('y')) + min(map(float, offsets)), previous_bottom)
                previous_bottom = float(cell.get('y')) + float(cell.get('height'))

    def test_scene_timeline_covers_the_cycle_without_overlap(self):
        self.assertEqual(p.SCENE_STARTS[0],0)
        for a,b,length in zip(p.SCENE_STARTS,p.SCENE_STARTS[1:],p.SCENE_LENGTHS): self.assertEqual(a+length,b)
        self.assertEqual(p.SCENE_STARTS[-1]+p.SCENE_LENGTHS[-1],p.CYCLE)
