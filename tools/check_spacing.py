"""Run from the project root with Playwright and a Chromium installation."""
import os
import shutil
import subprocess
import sys
from wait_ready import wait_ready
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright

PAGES = ("Overview", "Insights", "Integrity", "Engagement", "Assets", "Methodology", "Findings", "Evidence",
         "Risk", "Advisories", "Knowledge base", "Remediation", "Retesting",
         "Reports", "Activity log")
WIDTHS = (320, 390, 768, 1024, 1280, 1440)
CHECK = """() => {
 const errors = [];
 const visible = x => x.getClientRects().length && x.getBoundingClientRect().height;
 if (document.body.scrollWidth > innerWidth) errors.push('page overflow');
 for(const x of document.querySelectorAll('dialog,dialog form,.gridCards>.box,.activityLog,.reportLayout>.box,.board>section')) {
   if(visible(x) && x.scrollWidth > x.clientWidth + 2) errors.push('overflow '+x.className);
 }
 for(const x of document.querySelectorAll('dialog form,dialog form details[open],dialog form .pair,.gridCards>.box,.activityLog')) {
   let prev;
   for(const el of Array.from(x.children).filter(visible)){
     const rect = el.getBoundingClientRect();
     if(prev && rect.left < prev.right && rect.right > prev.left && rect.top-prev.bottom < 7 &&
        !el.matches('.stickySave') && !el.previousElementSibling?.matches('.stickySave'))
       errors.push([x.className,el.tagName,el.className,Math.round(rect.top-prev.bottom)]);
     prev = rect;
   }
 }
 return errors;
}"""


def run(page):
    page.set_default_timeout(15000)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    def click(name):
        page.get_by_role('button',name=name,exact=True).last.click()
    def field(name, value):
        page.locator(f'[name="{name}"]').fill(value)
    def inspect(label):
        for width in WIDTHS:
            page.set_viewport_size({'width':width,'height':900})
            for error in page.evaluate(CHECK):
                errors.append((label,width,error))
    def capture(name,selector):
        path = os.getenv("VF_SCREEN_DIR")
        if path:
            page.set_viewport_size({'width':1440,'height':1230})
            page.mouse.move(1,1)
            page.locator(selector).first.screenshot(path=str(Path(path)/(name+".png")))
    def close():
        page.locator('dialog [aria-label="Close"]').click()
    page.goto('http://127.0.0.1:8965')
    click('Unlock vault')
    inspect('Unlock')
    click('Forgot passphrase?')
    inspect('Recovery unavailable')
    click('Back to unlock')
    field('actor','Reviewer')
    field('password','Training-only-4!')
    click('Unlock vault')
    page.locator('aside').wait_for()
    page.keyboard.press('Control+k')
    inspect('Quick find')
    close()
    click('New workspace')
    inspect('New workspace')
    for w in WIDTHS:
        page.set_viewport_size({'width':w,'height':820})
        gap = page.evaluate('''()=>document.querySelector('dialog details').getBoundingClientRect().top-
                                 document.querySelector('[name=scope]').getBoundingClientRect().bottom''')
        assert gap >= 14, (w,gap)
    capture('workspace','dialog')
    page.locator('dialog summary').first.click()
    inspect('Expanded scope')
    close()
    def scope_gap():
        return page.evaluate("""()=>document.querySelector('dialog details').getBoundingClientRect().top-
                          document.querySelector('[name=scope]').getBoundingClientRect().bottom""")
    for name in PAGES:
        page.locator('aside').get_by_role('button',name=name,exact=True).click()
        page.locator('h1').get_by_text(name,exact=True).wait_for()
        inspect(name)
        if name=="Insights":
            capture("insights","body")
            for width in WIDTHS:
                page.set_viewport_size({"width":width,"height":900})
                assert page.evaluate("""() => {
                  const panels = Array.from(document.querySelectorAll(".vfStats,.vfStats ~ .vfCard"));
                  return panels.length===4 && panels.slice(1).every((el,i)=>el.getBoundingClientRect().top-panels[i].getBoundingClientRect().bottom>=14);
                }"""),width
            page.set_viewport_size({"width":1440,"height":900})
        if name in ('Engagement','Assets','Methodology','Advisories'):
            click({'Engagement':'Edit engagement','Assets':'Add asset',
                   'Methodology':'Add check','Advisories':'Load catalog'}[name])
            inspect(name+' editor')
            if name == 'Engagement':
                assert scope_gap() >= 14
            close()
        if name == "Integrity":
            click("Verify workspace")
            page.get_by_text("Checks passed",exact=True).wait_for()
            inspect("Integrity results")
        if name == 'Evidence':
            click('Attach image')
            inspect('Add image')
            close()
        if name == 'Findings':
            page.locator('tbody tr').first.click()
            inspect('Finding')
            page.get_by_text('Risk, CVSS and classification',exact=True).click()
            page.get_by_text('Build a base vector',exact=True).click()
            inspect('Expanded classification')
            close()
        if name == 'Knowledge base':
            click('New template')
            inspect('New template')
            capture('new-template','dialog')
            click('Save changes')
            inspect('Template validation')
            field('title','Document retention period')
            field('remedy','Set the approved retention period and record the review date.')
            click('Save changes')
            page.locator('.templateCard').first.get_by_text('Document retention period').wait_for()
            inspect('Saved template')
            assert page.evaluate('''()=>[...document.querySelectorAll('.templateCard')].every(card=>
               card.querySelector('button').getBoundingClientRect().top-
               card.querySelector('details').getBoundingClientRect().bottom>=14)''')
            page.locator('.templateCard summary').first.click()
            inspect('Expanded guidance')
            page.locator('[role=status]').wait_for(state='hidden')
            capture('templates','.gridCards')
            page.locator('.templateCard button').first.click()
            assert page.input_value('[name=title]') == 'Document retention period'
            inspect('Use template')
            close()
    for name in ['Add finding','Import report','Settings']:
        click(name)
        inspect(name)
        close()
    for name in ['Encrypted backup','Change passphrase','Set up recovery','Auto-lock']:
        click('Settings')
        click(name)
        inspect(name)
        close()
    assert not errors, errors
    print('Spacing checks passed for 15 pages, editors and template lifecycle at',WIDTHS)


if __name__ == '__main__':
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        vault = Path(tmp)/'forge.vf4'
        shutil.copyfile('case-studies/training.vf4',vault)
        proc = subprocess.Popen([sys.executable,'-m','vaptforge','--db',str(vault),'serve','--port','8965'])
        try:
            browser = pw.chromium.launch(executable_path=os.getenv("VAPT_CHROMIUM"))
            wait_ready(proc,8965)
            assert proc.poll() is None
            run(browser.new_page(reduced_motion='reduce',viewport={'width':1440,'height':900}))
            browser.close()
        finally:
            proc.terminate()
            proc.wait()
