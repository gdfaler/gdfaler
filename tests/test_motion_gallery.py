"""Check the profile gallery without a browser or network access."""

import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'assets' / 'motion'
README = (ROOT / 'README.md').read_text(encoding='utf-8')
SVG = '{http://www.w3.org/2000/svg}'
PROJECTS = {
    'burmalstu': 'akkne/dobrobmstu',
    'hwmonitor': 'gdfaler/HWMonitor',
    'torrentplayer': 'gdfaler/TorrentPlayer',
    'dynamicisland': 'gdfaler/DynamicIsland',
    'vpotoke': 'AndrewStrizhevskiy/vpotoke-case3-tips',
    'gdf-ai': 'gdfaler/gdf_ai',
}


class GalleryTests(unittest.TestCase):
    def test_links_and_responsive_images(self):
        for slug, target in PROJECTS.items():
            with self.subTest(project=slug):
                link = f'<a href="https://github.com/{target}"><img src="assets/motion/{slug}.svg?'
                self.assertEqual(README.count(link), 1)
                self.assertEqual(ET.parse(ART / f'{slug}.svg').getroot().get('viewBox'), '0 0 800 560')
        for group in ('activity', 'cover'):
            self.assertIn(f'srcset="assets/motion/{group}-mobile.svg?', README)
            self.assertIn(f'src="assets/motion/{group}.svg?', README)

    def test_accessibility_and_local_references(self):
        for path in ART.glob('*.svg'):
            with self.subTest(image=path.name):
                source = path.read_text(encoding='utf-8')
                root = ET.fromstring(source)
                self.assertEqual(root.get('role'), 'img')
                self.assertTrue(root.findtext(SVG + 'title'))
                self.assertTrue(root.findtext(SVG + 'desc'))
                self.assertIn('@keyframes', source)
                self.assertRegex(source, r'prefers-reduced-motion:\s*reduce[^}]*animation:\s*none\s*!important')
                self.assertNotRegex(source, r'<(?:script|foreignObject|image)\b|@import')
                ids = [el.get('id') for el in root.iter() if el.get('id')]
                self.assertEqual(len(set(ids)), len(ids))
                for ref in re.findall(r'(?:href="|url\()([^")]+)', source):
                    self.assertIn(ref, {'#' + name for name in ids})

    def test_activity_matches_in_both_sizes(self):
        series = []
        for name in ('activity.svg', 'activity-mobile.svg'):
            doc = ET.parse(ART / name)
            totals = [int(bar.get('data-total')) for bar in doc.findall('.//*[@data-total]')]
            self.assertEqual(len(totals), 53)
            label = f'{sum(totals)} contributions'
            self.assertIn(label, [el.text for el in doc.iter(SVG + 'text')])
            self.assertIn(label, doc.findtext(SVG + 'desc'))
            self.assertIn(f'{sum(totals)} GitHub contributions', README)
            series.append(totals)
        self.assertEqual(*series)
