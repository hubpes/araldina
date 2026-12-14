from pathlib import Path
from urllib.parse import urlsplit, unquote, urljoin, quote
from urllib.request import Request,urlopen
import shutil,re,json,os,posixpath
from bs4 import BeautifulSoup
src=Path("site"); dst=Path("preview")
if dst.exists(): shutil.rmtree(dst)
shutil.copytree(src,dst)
origin="https://www.araldina.it/"
hosts={"www.araldina.it","araldina.it"}
if not (dst/"en/residence-alta-badia.html").exists():
    (dst/"en").mkdir(exist_ok=True)
    shutil.copyfile(dst/"index.html",dst/"en/residence-alta-badia.html")
missing=set(); fetched=set(); pages=list(dst.rglob("*.html"))
def rewrite(value, current, fetch=True):
    if not value or value.startswith(("#","data:","mailto:","tel:","javascript:","blob:")): return value
    u=urlsplit(urljoin(origin+current.relative_to(dst).as_posix(),value))
    if u.hostname not in hosts: return value
    p=posixpath.normpath(unquote(u.path)).lstrip("/")
    if not p or p==".": p="index.html"
    target=dst/p
    if not target.resolve().is_relative_to(dst.resolve()): return value
    candidates=[target, dst/(p+".html"),target/"index.html"]
    found=next((x for x in candidates if x.is_file()),None)
    if not found and fetch and target.suffix.lower() in {".css",".js",".png",".jpg",".jpeg",".webp",".gif",".svg",".ico",".woff",".woff2",".ttf",".webmanifest",".pdf"}:
        try:
            with urlopen(Request(origin.rstrip("/")+u.path+("?" + u.query if u.query else ""),headers={"User-Agent":"Araldina owner preview"}),timeout=15) as response:
                if urlsplit(response.geturl()).hostname not in hosts: raise ValueError("external redirect")
                data=response.read(25_000_001)
                if len(data)>25_000_000 or ("text/html" in response.headers.get("Content-Type","") and target.suffix!=".html"): raise ValueError("unexpected resource")
            target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data);found=target;fetched.add(p)
        except Exception: pass
    if not found:
        missing.add(p); return value
    return quote(os.path.relpath(found,current.parent).replace(os.sep,"/"),safe="/")+("#"+u.fragment if u.fragment else "")
for page in pages:
    soup=BeautifulSoup(page.read_text(encoding="utf-8",errors="replace"),"html.parser")
    for tag in soup.find_all(True):
        for attr in ["href","src","data-src","poster","xlink:href","data-href","data-url"]:
            if tag.has_attr(attr) and isinstance(tag[attr],str): tag[attr]=rewrite(tag[attr],page)
        for attr in ["srcset","data-srcset"]:
            if tag.has_attr(attr):
                tag[attr]=", ".join(" ".join([rewrite(bits[0],page)]+bits[1:]) for item in tag[attr].split(",") if (bits:=item.strip().split()))
        if tag.name=="form":
            tag["action"]="#";tag["onsubmit"]="return false;"
            for field in tag.find_all(["input","button","textarea","select"]): field["disabled"]="disabled"
        if tag.name=="iframe":
            tag["data-preview-original"]=tag.get("src","");tag.attrs.pop("src",None);tag.attrs.pop("srcdoc",None)
        if tag.name=="meta" and tag.get("name","").lower()=="robots": tag.decompose()
    if soup.body:
        notice=soup.new_tag("div",attrs={"style":"position:fixed;bottom:0;left:0;right:0;z-index:2147483647;background:#222;color:white;text-align:center;padding:8px;font:14px sans-serif;pointer-events:none"})
        notice.string="DEMO / TEST — Static website preview · No reservations / Keine Buchungen / Nessuna prenotazione"
        soup.body.append(notice)
    if soup.head:
        soup.head.insert(0,soup.new_tag("meta",attrs={"name":"robots","content":"noindex,nofollow"}))
        soup.head.insert(0,soup.new_tag("meta",attrs={"http-equiv":"Content-Security-Policy","content":"form-action 'none'; connect-src 'none'; frame-src 'none'; object-src 'none'; base-uri 'none'"}))
    page.write_text(str(soup),encoding="utf-8")
for css in dst.rglob("*.css"):
    s=css.read_text(encoding="utf-8",errors="replace")
    s=re.sub(r"url\(\s*(['\"]?)([^)'\"\s]+)\1\s*\)",lambda m:'url("'+rewrite(m[2],css)+'")',s)
    css.write_text(s,encoding="utf-8")
(dst/"robots.txt").write_text("User-agent: *\nDisallow: /\n")
report={"html_pages":len(pages),"languages":{x:len(list((dst/x).rglob("*.html"))) for x in ["it","de","en"]},"recovered_assets":sorted(fetched),"unresolved_internal_paths":sorted(missing)}
(dst/"preview-report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False))
print(json.dumps(report,indent=2,ensure_ascii=False))
assert (dst/"index.html").is_file()
