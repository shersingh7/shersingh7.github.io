"""Optional browser regression test (Playwright). Never uses a personal profile."""
import json
import os
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def verify(browser, origin):
    failures = []

    def context(**options):
        ctx = browser.new_context(**options)
        def route(r):
            if r.request.url.startswith(origin):
                return r.continue_()
            failures.append('Unexpected external request: ' + r.request.url)
            r.abort()
        ctx.route('**/*', route)
        page = ctx.new_page()
        page.on('pageerror', lambda error: failures.append(str(error)))
        page.on('console', lambda message: failures.append(message.text) if message.type == 'error' else None)
        page.on('response', lambda r: failures.append(f'{r.status}: {r.url}') if r.status >= 400 else None)
        return ctx, page

    desktop, page = context(viewport={'width': 1280, 'height': 800}, device_scale_factor=1)
    page.goto(origin)
    page.get_by_role('link', name='View Work').click()
    page.wait_for_url('**/#work')
    page.wait_for_function('Math.abs(work.getBoundingClientRect().top - 72) < 4')
    cards = page.locator('.portfolio-card img')
    chosen = []
    for img in cards.all():
        img.scroll_into_view_if_needed()
        path = img.evaluate('async el => {await el.decode(); return new URL(el.currentSrc).pathname}')
        assert path.endswith('-360.webp'), path
        chosen.append(path)
    urls = page.locator('#work a[href$=".html"]').evaluate_all('(a) => a.map(x => x.getAttribute("href"))')
    catalog = json.loads((ROOT / '_src/projects.json').read_text(encoding='utf-8'))
    assert urls == [p['slug'] + '.html' for p in catalog]
    cards.first.click()
    page.wait_for_url(origin + urls[0]); page.locator('.image-zoom').first.click()
    assert page.locator('dialog').evaluate('d => d.open')
    page.keyboard.press('Escape')
    assert not page.locator('dialog').evaluate('d => d.open')
    assert page.locator('.image-zoom').first.evaluate('b => b === document.activeElement')
    page.get_by_role('link', name='All Projects').click(); page.wait_for_url('**/index.html#work')
    for p in catalog:
        assert page.goto(origin + p['slug'] + '.html').status == 200
        assert page.locator('h1').inner_text() == p['title']
        for img in page.locator('.portfolio-detail-body img').all():
            img.scroll_into_view_if_needed(); img.evaluate('async el => { await el.decode() }')
    desktop.close()

    mobile, page = context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, device_scale_factor=2)
    page.goto(origin); page.evaluate('document.fonts.ready')
    # Reserve the offscreen portrait's box before lazy decode. Without it Work
    # shifts by the portrait height during the browser's native anchor scroll.
    assert page.locator('.about-image-frame img').bounding_box()['height'] > 300
    page.locator('#navToggle').click(); assert page.locator('#navToggle').get_attribute('aria-expanded') == 'true'
    page.locator('#navLinks a', has_text='Work').click()
    page.wait_for_url('**/#work'); assert page.locator('#navToggle').get_attribute('aria-expanded') == 'false'
    page.wait_for_function('Math.abs(work.getBoundingClientRect().top - 72) < 4')
    cover = page.locator('.portfolio-card img').first
    cover.scroll_into_view_if_needed()
    assert cover.evaluate('async i => {await i.decode(); return i.currentSrc}').endswith('-720.webp')
    mobile.close()

    static, page = context(viewport={'width': 390, 'height': 844}, java_script_enabled=False)
    page.goto(origin)
    for part in ('#work .portfolio-card', '#navLinks a'):
        assert page.locator(part).first.evaluate('e => getComputedStyle(e).opacity') == '1'
    page.locator('#navLinks a', has_text='Work').click(); page.wait_for_url('**/#work')
    # The hash changes before native smooth scrolling finishes. With page JS off,
    # wait on the actual geometry, then hit-test and click with the real pointer.
    until = time.monotonic() + 5
    while abs(page.locator('#work').bounding_box()['y'] - page.locator('#nav').bounding_box()['height']) > 4:
        assert time.monotonic() < until, 'native navigation did not settle at Work'
        page.wait_for_timeout(50)
    box = page.locator('.portfolio-card').first.bounding_box()
    x, y = box['x'] + box['width'] / 2, box['y'] + 40
    assert page.evaluate('(p) => document.elementFromPoint(...p)?.closest("a")?.getAttribute("href")', [x,y]) == urls[0]
    page.mouse.click(x,y); page.wait_for_url(origin + urls[0])
    assert page.locator('.portfolio-detail-body').evaluate('e => getComputedStyle(e).opacity') == '1'
    static.close()
    assert not failures, failures
    return {'project_routes': len(urls), 'desktop_covers': chosen, 'mobile_2x': '720w',
            'menu_anchor': 'pass', 'keyboard_lightbox': 'pass', 'no_js_navigation': 'pass',
            'external_requests_or_errors': failures}


if __name__ == '__main__':
    with ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(headless=True, executable_path=os.getenv('PORTFOLIO_CHROME'))
                try:
                    print(json.dumps(verify(browser, f'http://127.0.0.1:{server.server_port}/'), indent=2))
                finally:
                    browser.close()
        finally:
            server.shutdown(); thread.join()
