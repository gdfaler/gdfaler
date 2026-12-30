"""Offline checks for the desktop and the three expandable examples."""

import base64
from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'assets' / 'motion'
README = (ROOT / 'README.md').read_text(encoding='utf-8')
SVG = '{http://www.w3.org/2000/svg}'
HREF = '{http://www.w3.org/1999/xlink}href'
EXAMPLES = ('planner', 'parallel', 'cache')


class MotionTests(unittest.TestCase):
    def test_readme_assets(self):
        files = {'mac', 'mac-small'}
        for example in EXAMPLES:
            files.update((example, example + '-dark'))
        self.assertEqual(files, {p.stem for p in ART.glob('*.svg')})
        for name in files:
            self.assertEqual(README.count(f'assets/motion/{name}.svg?v='), 1)
        for test in ('assistant-planning.spec.ts', 'test_http.py', 'test_model.py'):
            self.assertIn(test + '#L', README)

    def test_accessibility_and_embedded_artwork(self):
        for path in ART.glob('*.svg'):
            with self.subTest(image=path.name):
                source = path.read_text(encoding='utf-8')
                root = ET.fromstring(source)
                self.assertEqual(root.get('role'), 'img')
                self.assertTrue(root.findtext(SVG + 'title'))
                self.assertTrue(root.findtext(SVG + 'desc'))
                self.assertIn('@keyframes', source)
                self.assertRegex(source, r'prefers-reduced-motion:\s*reduce[^}]*animation:\s*none\s*!important')
                self.assertNotRegex(source, r'<(?:script|foreignObject)\b|@import')
                ids = [el.get('id') for el in root.iter() if el.get('id')]
                self.assertEqual(len(set(ids)), len(ids))
                for ref in re.findall(r'url\(([^)]+)\)', source):
                    self.assertIn(ref, {'#' + name for name in ids})
                images = list(root.iter(SVG + 'image'))
                self.assertEqual(len(images), 2 if path.stem.startswith('mac') else 0)
                for el in images:
                    mime, data = el.get(HREF).split(',', 1)
                    self.assertEqual(mime, 'data:image/png;base64')
                    self.assertTrue(base64.b64decode(data, validate=True).startswith(b'\x89PNG\r\n\x1a\n'))

    def test_same_examples_in_both_themes(self):
        def labels(name):
            root = ET.parse(ART / (name + '.svg'))
            return [node.text for node in root.iter(SVG + 'text')]

        for name in EXAMPLES:
            self.assertEqual(labels(name), labels(name + '-dark'))
        self.assertEqual(labels('parallel').count('201'), 1)
        self.assertEqual(labels('parallel').count('409'), 11)
        self.assertIn('18:00 – 19:30', labels('planner'))
        self.assertIn('10 + 22 single steps', labels('cache'))
