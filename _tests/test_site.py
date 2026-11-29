"""Static contract of the deployed root (no third-party test dependencies)."""
from html.parser import HTMLParser
from pathlib import Path
import subprocess
import sys
import unittest
from urllib.parse import urlsplit
import json
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


class Document(HTMLParser):
    def __init__(self, text):
        super().__init__(); self.nodes = []; self.feed(text); self.close()

    def handle_starttag(self, tag, attrs):
        self.nodes.append((tag, dict(attrs)))


class PublishedSite(unittest.TestCase):
    def test_generated_files_are_current(self):
        result = subprocess.run([sys.executable, str(ROOT / '_tools/build.py'), '--check'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_all_routes_assets_and_fragments_exist(self):
        projects = json.loads((ROOT / '_src/projects.json').read_text(encoding='utf-8'))
        pages = {p.name: Document(p.read_text(encoding='utf-8')) for p in ROOT.glob('*.html')}
        ids = {name: {a['id'] for _, a in doc.nodes if 'id' in a} for name, doc in pages.items()}
        required = {'index.html', *(row['slug'] + '.html' for row in projects)}
        self.assertEqual(set(pages), required)
        # This is our own checked-in build output, not XML from a request or remote source.
        sitemap = ET.parse(ROOT / 'sitemap.xml').findall('.//{*}loc')
        self.assertEqual({urlsplit(n.text or '').path.strip('/') or 'index.html' for n in sitemap}, required)
        home_links = {a.get('href') for tag,a in pages['index.html'].nodes if tag == 'a'}
        self.assertTrue(required - {'index.html'} <= home_links)
        for name, doc in pages.items():
            self.assertEqual(sum(tag == 'h1' for tag,_ in doc.nodes), 1, name)
            for tag, attrs in doc.nodes:
                targets = [attrs[k] for k in ('src','href') if attrs.get(k)]
                targets += [v.strip().split()[0] for v in attrs.get('srcset','').split(',') if v.strip()]
                for target in targets:
                    u = urlsplit(target)
                    if u.scheme or u.netloc:
                        self.assertIn(tag, ('a','link'), (name, target))
                        if tag == 'link': self.assertEqual(attrs.get('rel'), 'canonical', (name,target))
                        continue
                    path = u.path or name
                    self.assertTrue((ROOT / path).is_file(), (name,target))
                    if u.fragment: self.assertIn(u.fragment, ids[path], (name,target))
                if tag == 'img' and attrs.get('src'):
                    self.assertTrue(attrs.get('alt'), (name,attrs))
                    self.assertTrue(attrs.get('width') and attrs.get('height'), (name,attrs))

    def test_cards_have_responsive_covers_and_native_navigation(self):
        home = Document((ROOT / 'index.html').read_text(encoding='utf-8'))
        projects = json.loads((ROOT / '_src/projects.json').read_text(encoding='utf-8'))
        covers = [p['cover'] for p in projects if 'cover' in p]
        sources = [a for tag,a in home.nodes if tag == 'source' and a.get('type') == 'image/webp']
        self.assertEqual(len(sources), len(covers))
        for src in sources:
            self.assertIn('360w', src['srcset']); self.assertIn('720w', src['srcset'])
        self.assertFalse(any(tag == 'canvas' for tag,_ in home.nodes))


if __name__ == '__main__':
    unittest.main()
