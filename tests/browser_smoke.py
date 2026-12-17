"""Check English and French searches, source changes and filters at a project subpath."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import os, tempfile
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

def main():
    shots=ROOT/'browser-checks'
    shots.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder)/'programshelf').symlink_to(ROOT/'dist',target_is_directory=True)
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=folder))
        Thread(target=server.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'))
                for width,label in [(320,'narrow'),(390,'mobile'),(1280,'desktop')]:
                    page=browser.new_page(viewport={'width':width,'height':850})
                    page.goto(f'http://127.0.0.1:{server.server_port}/programshelf/')
                    expect(page.locator('#more')).to_be_visible()
                    page.locator('button[value="research"]').click()
                    page.select_option('#help','tax')
                    page.click('#sred')
                    first=page.locator('#records article').first
                    expect(first).to_contain_text('Scientific Research and Experimental Development')
                    assert 'sred' not in page.url.lower()
                    page.fill('#q','RS&DE')
                    expect(first).to_contain_text('Scientific Research and Experimental Development')
                    page.check('#compact')
                    expect(first.locator('.summary')).to_be_hidden()
                    first.locator('.read').click()
                    expect(first.locator('.summary')).to_be_visible()
                    first.locator('.keep').click()
                    page.click('#clear')
                    page.click('#kept-link')
                    expect(page.locator('#kept')).to_contain_text('Scientific Research and Experimental Development')
                    page.locator('#kept .keep').click()
                    expect(page.locator('#shortlist')).to_be_hidden()
                    page.uncheck('#compact')
                    page.locator('button[value="hire"]').click()
                    page.select_option('#help','wages')
                    expect(page.locator('#records')).to_contain_text('Apprenticeship Wage Subsidy')
                    assert 'goal=hire' in page.url and 'help=wages' in page.url
                    page.reload()
                    expect(page.locator('#help')).to_have_value('wages')
                    page.locator('#records details summary').first.click()
                    expect(page.locator('#records details p').first).to_be_visible()
                    page.check('#expand')
                    page.fill('#q','apprentice')
                    assert 'apprentice' not in page.url and 'full=1' in page.url
                    page.locator('#clear').click()
                    assert 'goal=' not in page.url and not page.is_checked('#expand')
                    page.locator('#options summary').click()
                    page.locator('[data-topic="apprenticeship-support"]').click()
                    expect(page.locator('#records')).to_contain_text('Apprenticeship')
                    page.locator('#lang').select_option('fr')
                    expect(page.locator('#records h3').first).to_have_attribute('lang','fr')
                    page.locator('#clear').click()
                    page.locator('#q').fill('CanExport')
                    expect(page.locator('#records')).to_contain_text('CanExport')
                    page.locator('#edition').select_option('2023-11')
                    expect(page.locator('#status')).to_contain_text('November 2023 · Showing')
                    expect(page.locator('#records')).to_contain_text('CanExport')
                    page.locator('#org').fill('unmatched-test-provider')
                    expect(page.locator('#status')).to_contain_text('No matches')
                    page.locator('#clear').click()
                    expect(page.locator('#more')).to_be_visible()
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                    page.screenshot(path=str(shots/(label+'.png')))
                    page.close()
                browser.close()
        finally:
            server.shutdown()
    print("Program search, editions, issuer scope and language passed at phone and desktop widths.")
if __name__=='__main__':main()
