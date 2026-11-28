import importlib.util
from pathlib import Path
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
                self.assertEqual(len(scenes),4)
                self.assertIsNotNone(root.find(NS+'desc'))
                self.assertIn('prefers-reduced-motion:reduce',source)
                for label in ('DynamicIsland','HWMonitor','TorrentPlayer','BMSTU','EARLY MVP'):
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
