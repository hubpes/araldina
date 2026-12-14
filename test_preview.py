from pathlib import Path
from urllib.parse import urlsplit,unquote
from bs4 import BeautifulSoup
import json
from playwright.sync_api import sync_playwright
root=Path("preview").resolve()
pages=list(root.rglob("*.html"))
broken=[]
for p in pages:
    soup=BeautifulSoup(p.read_text(encoding="utf-8"),"html.parser")
    for tag in soup.find_all(True):
        for attr in ("href","src","data-src","poster","xlink:href"):
            v=tag.get(attr,"")
            if not isinstance(v,str) or not v or v.startswith(("#","//")): continue
            u=urlsplit(v)
            if u.scheme or not u.path: continue
            dest=(p.parent/unquote(u.path)).resolve()
            if not dest.is_relative_to(root) or not dest.is_file():
                broken.append([str(p.relative_to(root)),attr,v])
        if tag.name=="form" and tag.get("action")!="#": broken.append([str(p),"form","active action"])
tests=[]
Path("qa").mkdir(exist_ok=True)
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    for lang in ("it","de","en"):
        for width,height in ((1440,900),(390,844)):
            page=browser.new_page(viewport={"width":width,"height":height})
            failed=[]
            page.on("response",lambda r: failed.append(r.url) if r.status>=400 and r.url.startswith("http://127.0.0.1") else None)
            page.goto("http://127.0.0.1:8765/"+lang+"/residence-alta-badia.html",wait_until="domcontentloaded")
            page.wait_for_timeout(1500)
            ok=page.locator("body").count()==1 and page.locator("svg#logo-araldina").count()>0
            css=page.locator('link[rel="stylesheet"]').evaluate_all("(els)=>els.some(e=>e.href.includes('/css/style.css') && !!e.sheet)")
            page.screenshot(path=f"qa/{lang}-{width}.png",full_page=False)
            tests.append({"language":lang,"width":width,"logo":ok,"css_loaded":css,"local_http_errors":failed,"title":page.title()})
            page.close()
    browser.close()
report={"pages":len(pages),"broken_local_references":broken,"browser_tests":tests}
Path("qa/report.json").write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
assert not broken, "Broken local references"
assert all(t["logo"] and t["css_loaded"] and not t["local_http_errors"] for t in tests), "Browser smoke test failed"
