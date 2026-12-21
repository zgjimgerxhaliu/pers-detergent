#!/usr/bin/env python3
"""Render Pers posts and their alert Stories from a posts.json file.

    python3 tools/render_posts.py posts/2027-01/posts.json [n ...]

Each item in posts.json: n, date, time, template, ground (red|blue|sun), pack or packs
(cut-out name without "-cutout.png"), head, file (without extension) and optionally
head_size, head_width, support, num, steps, word, mascot, expression, note fields.
Writes <file>.jpg (1080 x 1350) beside posts.json and stories/<file>-story.jpg (1080 x 1920).
Templates: HeroPost, QuestionPost, SplitPost, DuoPost, BigWordPost, TipPost, CloseUpPost,
RangePost, KeshillaCard. Reports text that overlaps a pack, mascot, logo or other text,
and text outside the 64 px margin. Every report line must be fixed before use.
"""
import json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
A = ROOT / "design-system/assets"
COL = {"red": "#dd0108", "blue": "#0f3a8a", "sun": "#ffd100"}
STORY = {"red": "blue", "blue": "sun", "sun": "red"}

def faces():
    out = []
    for fam, slug, w, st in [("Barlow Condensed", "barlow-condensed", 700, "normal"), ("Barlow Condensed", "barlow-condensed", 800, "normal"),
                             ("Barlow Condensed", "barlow-condensed", 800, "italic"), ("Barlow", "barlow", 700, "normal")]:
        for r, u in (("latin", "U+0000-00FF,U+2000-206F,U+20AC"), ("latin-ext", "U+0100-02BA,U+1E00-1E9F")):
            p = (ROOT / f"tools/fonts/{slug}-{r}-{w}-{st}.woff2").as_uri()
            out.append(f"@font-face{{font-family:'{fam}';font-weight:{w};font-style:{st};src:url('{p}');unicode-range:{u}}}")
    return "".join(out)

CSS = faces() + """
:root{--red:#dd0108;--red-deep:#a8000a;--blue:#0f3a8a;--sun:#ffd100;--ink:#1a1612;--white:#fff;--shade:rgba(26,22,18,.28);
--font-display:'Barlow Condensed';--font-body:'Barlow';--space-1:8px;--space-3:32px;--space-4:64px;--radius-pill:999px}
body{margin:0}.pp-post{width:1080px;height:1350px}
""" + (ROOT / "design-system/components/bundle.css").read_text()

def img(name): return (A / "Cutouts" / f"{name}-cutout.png").as_uri()
def logo(kind): return (A / "Logos" / {"white": "pers-homecare-white.png", "red": "pers-homecare-red.png", "care": "pers-personal-care-logo.png"}[kind]).as_uri()

def head(p, size, width, top=72, cls="pp-head"):
    return f'<h2 class="{cls} tx" style="left:64px;top:{top}px;width:{p.get("head_width", width)}px;font-size:{p.get("head_size", size)}px">{p["head"]}</h2>'

def kick(p, text):
    return f'<span class="pp-kick tx {"k-dark" if p["ground"] == "sun" else "k-light"}" style="left:64px;top:64px">{text}</span>'

def mascot(p, style):
    if not p.get("mascot"): return ""
    return f'<img class="mascot" src="{(A / "Mascots" / (p["mascot"] + "-" + p.get("expression", "happy") + ".png")).as_uri()}" style="position:absolute;{p.get("mascot_style", style)}">'

def pack(p, style): return f'<img class="pp-pack" src="{img(p["pack"])}" style="{p.get("pack_style", style)}">' if p.get("pack") else ""

def row(p, h, gap, plus=False):
    ims = [f'<img class="pk" src="{img(k)}" style="height:{h}px;width:auto;filter:drop-shadow(0 40px 30px var(--shade))">' for k in p["packs"]]
    sep = '<div class="pp-num n-sun" style="font-size:180px;font-style:normal;line-height:1;padding-bottom:300px">+</div>' if plus else ""
    return f'<div style="position:absolute;left:40px;right:40px;bottom:180px;display:flex;align-items:flex-end;justify-content:center;gap:{gap}px">{sep.join(ims)}</div>'

def body(p):
    t = p["template"]
    if t == "HeroPost": return head(p, 142, 460) + pack(p, "right:60px;bottom:-40px;max-width:520px;max-height:1120px") + mascot(p, "left:70px;top:640px;width:360px")
    if t == "QuestionPost": return kick(p, "Pyetje") + head(p, 134, 620, 140) + pack(p, "right:90px;bottom:-30px;height:1000px;transform:rotate(-8deg)") + mascot(p, "left:80px;top:700px;width:360px")
    if t == "SplitPost": return '<div style="position:absolute;inset:0;background:var(--blue);clip-path:polygon(100% 22%,100% 100%,0 100%,0 78%)"></div>' + head(p, 142, 560) + pack(p, "right:110px;bottom:40px;height:1000px;transform:rotate(6deg)") + mascot(p, "left:70px;top:640px;width:320px")
    if t == "DuoPost": return head(p, 140, 952) + row(p, 740, 40, True)
    if t == "RangePost": return head(p, 140, 952) + row(p, 800, 48)
    if t == "BigWordPost": return f'<div style="position:absolute;left:0;right:0;top:{p.get("word_top", 330)}px;text-align:center;font-family:var(--font-display);font-weight:800;font-size:{p.get("word_size", 440)}px;line-height:.8;letter-spacing:-8px;color:var(--red-deep)">{p["word"]}</div>' + head(p, 110, 952, 64, "pp-head-s") + pack(p, "left:50%;bottom:-30px;height:1000px;transform:translateX(-50%)")
    if t == "TipPost": return kick(p, "Këshillë") + head(p, 110, 560, 140, "pp-head-s") + '<ol class="pp-steps" style="left:64px;top:470px;width:560px">' + "".join(f'<li><span class="tx">{s}</span></li>' for s in p["steps"]) + "</ol>" + pack(p, "right:40px;bottom:-30px;max-width:420px;max-height:1100px")
    if t == "CloseUpPost": return pack(p, "left:380px;top:380px;height:1200px;transform:rotate(-14deg);transform-origin:top left") + head(p, 124, 560)
    if t == "KeshillaCard":
        num = f'<span style="color:var(--{"sun" if p["ground"] == "sun" else "red"})">#{p["num"]}</span>'
        return ('<div style="position:absolute;left:0;right:0;bottom:0;top:720px;background:#fff;border-radius:64px 64px 0 0"></div>' + kick(p, "Këshillë Pers&nbsp;" + num)
                + f'<div style="position:absolute;left:64px;top:150px;width:952px;display:flex;flex-direction:column;align-items:flex-start;gap:28px"><h2 class="pp-head tx" style="position:relative;max-width:{p.get("head_width", 952)}px;font-size:{p.get("head_size", 140)}px">{p["head"]}</h2>'
                + f'<div class="tx" style="font-family:var(--font-display);font-weight:700;font-size:52px;line-height:1.1;max-width:{p.get("support_width", 600)}px">{p["support"]}</div></div>'
                + pack(p, "right:90px;bottom:36px;height:840px") + mascot(p, "left:110px;top:790px;width:360px" if p.get("pack") else "left:340px;top:775px;width:440px"))
    raise SystemExit(f"unknown template {t}")

def page(p):
    kind = p.get("logo") or ("red" if p["ground"] == "sun" or p["template"] == "KeshillaCard" else "white")
    return f'<style>{CSS}</style><div class="pp-root pp-post g-{p["ground"]}">{body(p)}<img class="pp-logo" src="{logo(kind)}" style="{"height:110px" if kind == "care" else ""}"></div>'

def story(p, post):
    g = p.get("story_ground") or STORY[p["ground"]]
    ink = "#1a1612" if g == "sun" else "#fff"
    care = p.get("logo") == "care" and g != "blue"  # the personal-care badge never sits on blue
    top = f'<img src="{logo("care")}" style="position:absolute;top:264px;left:420px;width:240px">' if care else f'<img src="{logo("red" if g == "sun" else "white")}" style="position:absolute;top:264px;left:472px;width:136px">'
    return f"""<style>{CSS}</style><div style="position:relative;width:1080px;height:1920px;background:{COL[g]};color:{ink};font-family:'Barlow Condensed';font-weight:800;text-transform:uppercase;text-align:center">
{top}
<div style="position:absolute;top:390px;left:0;right:0"><span style="display:inline-block;padding:8px 24px;border-radius:999px;background:{'#1a1612' if g == 'sun' else '#fff'};color:{'#fff' if g == 'sun' else '#1a1612'};font-size:34px;line-height:1;letter-spacing:.04em">{p.get('story_pill', 'Postim i ri')}</span></div>
<img src="{post.as_uri()}" style="position:absolute;left:160px;top:470px;width:760px;height:950px;border-radius:32px;box-shadow:0 30px 60px rgba(26,22,18,.35)">
<div style="position:absolute;left:0;right:0;top:1478px;font-size:68px;line-height:1">Shikojeni në profil</div></div>"""

CHECK = """()=>{const r=e=>e.getBoundingClientRect(),hit=(a,b,m)=>a.left<b.right-m&&b.left<a.right-m&&a.top<b.bottom-m&&b.top<a.bottom-m,o=[];
const line=e=>{const g=document.createRange();g.selectNodeContents(e);return [...g.getClientRects()]};
const tx=[...document.querySelectorAll('.tx')],ob=[...document.querySelectorAll('.pp-pack,.pk,.mascot,.pp-logo')];
tx.forEach((t,i)=>{line(t).forEach(b=>{if(b.right>1017||b.left<62)o.push('margin: '+t.textContent);ob.forEach(p=>{if(hit(b,r(p),6))o.push('overlap: '+t.textContent+' / '+(p.className||'pack'))});
tx.slice(i+1).forEach(u=>{if(!u.contains(t)&&!t.contains(u))line(u).forEach(c=>{if(hit(b,c,14))o.push('text on text: '+t.textContent+' / '+u.textContent)})})})});
const l=document.querySelector('.pp-logo');ob.forEach(p=>{if(p!==l&&hit(r(l),r(p),4))o.push('logo / '+(p.className||'pack'))});
document.querySelectorAll('img').forEach(i=>{if(!i.naturalWidth)o.push('missing image '+i.src)});return [...new Set(o)]}"""

def main():
    src = Path(sys.argv[1]).resolve(); want = {int(x) for x in sys.argv[2:]}
    (src.parent / "stories").mkdir(exist_ok=True); tmp = src.parent / ".render.html"
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for p in json.loads(src.read_text()):
            if (want and p["n"] not in want) or p["template"] == "Reel": continue
            out = src.parent / f'{p["file"]}.jpg'
            for html, h, dest in ((lambda: page(p), 1350, out), (lambda: story(p, out), 1920, src.parent / "stories" / f'{p["file"]}-story.jpg')):
                tmp.write_text('<!doctype html><meta charset="utf-8">' + html())
                pg = b.new_page(viewport={"width": 1080, "height": h}); pg.goto(tmp.as_uri()); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(150)
                if dest == out:
                    for line in pg.evaluate(CHECK): print(p["n"], line)
                pg.screenshot(path=str(dest), type="jpeg", quality=92); pg.close()
            print(p["n"], out.name)
        b.close()
    tmp.unlink(missing_ok=True)

if __name__ == "__main__": main()
