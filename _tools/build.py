"""Build GitHub Pages in place using Python's standard library; --check never writes."""
import argparse
import hashlib
import json
import re
from html import escape
from pathlib import Path
from string import Template
from textwrap import indent

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / '_src'
NAV = [('home', 'Home'), ('services', 'Services'), ('about', 'About'), ('work', 'Work'), ('contact', 'Contact')]
DIALOG = '''  <dialog class="lightbox" id="lightbox" aria-label="Enlarged project image">
    <button class="lightbox-close" id="lightboxClose" aria-label="Close" autofocus>&times;</button>
    <img class="lightbox-img" id="lightboxImg" alt="" />
  </dialog>'''


def template(name):
    return Template((SRC / (name + '.html')).read_text(encoding='utf-8'))


def versioned(path):
    return path + '?v=' + hashlib.sha256((ROOT / path).read_bytes()).hexdigest()[:12]


def picture(project):
    cover = escape(project['cover'])
    stem = cover.rsplit('.', 1)[0]
    return (f'<picture><source type="image/webp" srcset="{stem}-360.webp 360w, {stem}-720.webp 720w" '
            f'sizes="(max-width: 480px) 100vw, (max-width: 1100px) 48vw, 280px" />'
            f'<img src="{cover}" width="720" height="720" alt="{escape(project["cover_alt"])}" '
            'loading="lazy" decoding="async" /></picture>')


def render():
    site = json.loads((SRC / 'site.json').read_text(encoding='utf-8'))
    projects = json.loads((SRC / 'projects.json').read_text(encoding='utf-8'))
    origin = 'https://' + (ROOT / 'CNAME').read_text(encoding='utf-8').strip() + '/'
    shell, detail, card = map(template, ('layout', 'project', 'card'))
    style, script = map(versioned, ('css/style.css', 'js/script.js'))
    pages, cards, earlier = {}, [], []
    urls = [('', site['lastmod'], '1.0')]

    def page(content, name, title, description, social_desc, image):
        home = not name
        links = []
        for anchor, label in NAV:
            href = ('#' + anchor) if home else 'index.html' + ('' if anchor == 'home' else '#' + anchor)
            links.append(f'        <li><a href="{href}" class="nav-link">{label}</a></li>')
        return shell.substitute(title=escape(title), description=escape(description),
            social_description=escape(social_desc), social_image=escape(origin + image),
            canonical=escape(origin + name), style=style, script=script, home_link='#home' if home else 'index.html',
            nav_class='' if home else ' scrolled', nav_links='\n'.join(links),
            main_class='' if home else ' class="portfolio-detail"', content=indent(content.rstrip(), '    '),
            dialog='' if home else DIALOG)

    for p in projects:
        slug = p['slug']
        name = slug + '.html'
        if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', slug) or slug == 'index' or name in pages:
            raise ValueError(f'Invalid or duplicate project slug: {slug!r}')
        body = (SRC / 'projects' / name).read_text(encoding='utf-8').rstrip()
        # Only the checked-in body fragment is HTML. Escape all catalog text/attributes.
        content = detail.substitute(eyebrow=escape(p['eyebrow']), title=escape(p['title']), repo=escape(p['repo']),
                                    lead=escape(p.get('lead', p['description'])), body=indent(body, '  '))
        pages[name] = page(content, name, p['title'] + ' — Davinder Verma', p['description'], p['description'],
                           p.get('cover', site['social_image']))
        if 'cover' in p:
            cards.append(card.substitute(url=name, title=escape(p['title']), eyebrow=escape(p['eyebrow']),
                                         summary=escape(p['summary']), picture=picture(p)).rstrip())
        else:
            earlier.append(f'<li><a href="{name}">{escape(p["title"])} <span>{escape(p["list_tags"])}</span></a></li>')
        urls.append((name, p['lastmod'], '0.9' if 'cover' in p else '0.8'))

    home = template('home').substitute(cards=indent('\n'.join(cards), '      '),
        earlier=indent('\n'.join(earlier), '        '), project_count=len(projects))
    pages['index.html'] = page(home, '', site['title'], site['description'], site['social_description'], site['social_image'])
    entries = [f'  <url>\n    <loc>{escape(origin + n)}</loc>\n    <lastmod>{escape(date)}</lastmod>\n'
               f'    <changefreq>monthly</changefreq>\n    <priority>{pri}</priority>\n  </url>' for n,date,pri in urls]
    pages['sitemap.xml'] = ('<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + '\n'.join(entries) + '\n</urlset>\n')
    return pages


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='fail if a published file differs from source')
    args = parser.parse_args()
    changed = []
    pages = render()
    for name, text in pages.items():
        path, data = ROOT / name, text.encode('utf-8')
        if not path.exists() or path.read_bytes() != data:
            changed.append(name)
            if not args.check:
                path.write_bytes(data)
    if args.check and changed:
        print('Stale outputs: ' + ', '.join(changed)); return 1
    print(f'{len(pages)} static outputs; {len(changed)} updated.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
