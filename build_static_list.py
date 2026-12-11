#!/usr/bin/env python3
"""notes-index.json と picture-index.json から、静的な一覧ページと sitemap.xml を書き出す。

画面（index.html・chizu.html）は今までどおり JSON を読んで動的に描く。
このスクリプトは同じ JSON から「JavaScript なしで読める」ページを作る。
検索エンジン・AI・ROBERTO bot が中身を読めるようにするための入口。

  python3 build_static_list.py                 # picture-index.json は picture.digiterior.net から取得
  python3 build_static_list.py --pictures FILE # ローカルの picture-index.json を使う

書き出すもの：
  ichiran.html  … 場所（漢字一字）ごと・色（認市語町）ごとの全ノートと写真の一覧
  sitemap.xml   … 全ノートと一覧ページの URL
"""
import argparse
import html
import json
import sys
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = "https://notes.digiterior.net/"
PIC = "https://picture.digiterior.net/"

# chizu.html の PLACES と同じ一字 → 名前
PLACE_NAMES = {
    "東": "東京", "沖": "沖縄", "近": "近江八幡", "京": "京都", "奈": "奈良", "賤": "賤ヶ岳",
    "阪": "大阪", "戸": "松戸", "幕": "幕張", "富": "富士", "松": "松江", "倫": "ロンドン",
    "那": "那須", "熱": "熱海", "横": "横浜", "長": "信州", "伊": "伊東", "軽": "軽井沢",
    "新": "新潟", "神": "神山",
}
CATS = {"認": "技術・認証", "市": "Marketing・市づくり", "語": "コラム・物語", "町": "文化・コミュニティ"}
SERIES_NAMES = {"旅": "旅するRe-Creator", "手向": "手向"}


def esc(s):
    return html.escape(str(s or ""), quote=True)


def load_pictures(src):
    try:
        if src.startswith("http"):
            with urllib.request.urlopen(src, timeout=30) as r:
                return json.load(r)
        return json.loads(Path(src).read_text(encoding="utf-8"))
    except Exception as e:  # 写真が読めなくてもノート一覧は作る
        print(f"::warning::picture-index.json を読めませんでした（{e}）。写真なしで書き出します", file=sys.stderr)
        return []


def note_url(n):
    return "./" + urllib.parse.quote(n["file"])


def pic_url(p):
    return PIC + urllib.parse.quote(p["file"])


def dots(cat):
    return "".join(f'<span class="dot dot-{c}" title="{esc(CATS.get(c, c))}">{esc(c)}</span>' for c in cat or "")


def note_li(n, pics_by_note):
    meta = [esc(n.get("created", ""))]
    if n.get("where"):
        meta.append(f'<a href="#where-{esc(n["where"])}">{esc(PLACE_NAMES.get(n["where"], n["where"]))}</a>')
    if n.get("series"):
        meta.append(esc(SERIES_NAMES.get(n["series"], n["series"])))
    kw = " ".join(n.get("keywords", ""))
    coined = f'<div class="coined">{esc(n["coined"])}</div>' if n.get("coined") else ""
    slug = n["file"].rsplit(".", 1)[0]
    related = pics_by_note.get(slug, [])
    pics = ""
    if related:
        pics = '<div class="rel">写真：' + "、".join(
            f'<a href="{pic_url(p)}">{esc(p.get("title"))}</a>' for p in related) + "</div>"
    return (f'<li>{dots(n.get("category"))} <a class="t" href="{note_url(n)}">{esc(n.get("title"))}</a>'
            f'<div class="m">{" ・ ".join(meta)}　<span class="kw">{esc(kw)}</span></div>{coined}{pics}</li>')


def pic_fig(p):
    note = ""
    if p.get("note", "").startswith("http"):
        note = f'<a class="pn" href="{esc(p["note"])}">コラムへ</a>'
    elif p.get("note"):
        note = f'<a class="pn" href="./{urllib.parse.quote(p["note"])}.html">コラムへ</a>'
    return (f'<figure><a href="{pic_url(p)}"><img loading="lazy" src="{pic_url(p)}" alt="{esc(p.get("title"))}"></a>'
            f'<figcaption>{esc(p.get("title"))}<br><span>{esc(p.get("date", ""))}</span> {note}</figcaption></figure>')


def build(notes, pics):
    notes = sorted(notes, key=lambda n: n.get("created", ""), reverse=True)
    pics = sorted(pics, key=lambda p: p.get("date", ""), reverse=True)
    pics_by_note = defaultdict(list)
    for p in pics:
        if p.get("note"):
            pics_by_note[p["note"]].append(p)

    n_by_where, p_by_where = defaultdict(list), defaultdict(list)
    for n in notes:
        n_by_where[n.get("where") or "他"].append(n)
    for p in pics:
        p_by_where[p.get("where") or "他"].append(p)
    count = Counter({k: len(v) for k, v in n_by_where.items()})
    for k, v in p_by_where.items():
        count[k] += 0
    places = sorted(count, key=lambda k: (-len(n_by_where[k]), -len(p_by_where[k]), k))

    nav = " ".join(
        f'<a href="#where-{esc(k)}">{esc(k)}<small>{esc(PLACE_NAMES.get(k, k))} {len(n_by_where[k])}・{len(p_by_where[k])}</small></a>'
        for k in places)
    catnav = " ".join(f'<a href="#cat-{c}">{dots(c)} {esc(name)}</a>' for c, name in CATS.items())

    secs = []
    for k in places:
        name = PLACE_NAMES.get(k, k)
        body = ""
        if n_by_where[k]:
            body += "<h3>コラム</h3><ul>" + "".join(note_li(n, pics_by_note) for n in n_by_where[k]) + "</ul>"
        if p_by_where[k]:
            body += '<h3>写真</h3><div class="pics">' + "".join(pic_fig(p) for p in p_by_where[k]) + "</div>"
        links = (f'<a href="./?where={urllib.parse.quote(k)}">notes で開く</a> ・ '
                 f'<a href="{PIC}?where={urllib.parse.quote(k)}">picture で開く</a> ・ '
                 f'<a href="./chizu?where={urllib.parse.quote(k)}">地図で開く</a>')
        secs.append(f'<section id="where-{esc(k)}"><h2><b>{esc(k)}</b>{esc(name)}'
                    f'<small>コラム {len(n_by_where[k])} ・ 写真 {len(p_by_where[k])}</small></h2>'
                    f'<p class="links">{links}</p>{body}</section>')

    series_secs = []
    for s, sname in SERIES_NAMES.items():
        items = [n for n in notes if n.get("series") == s]
        if items:
            series_secs.append(f'<section id="series-{esc(s)}"><h2><b>{esc(s)}</b>{esc(sname)}<small>{len(items)} 本</small></h2>'
                               f'<ul>{"".join(note_li(n, pics_by_note) for n in items)}</ul></section>')

    cat_secs = []
    for c, cname in CATS.items():
        items = [n for n in notes if c in (n.get("category") or "")]
        lis = "".join(f'<li><a href="{note_url(n)}">{esc(n.get("title"))}</a> <span class="m">{esc(n.get("created", ""))}</span></li>'
                      for n in items)
        cat_secs.append(f'<section id="cat-{c}"><h2>{dots(c)} {esc(cname)}<small>{len(items)} 本</small></h2>'
                        f'<ul class="plain">{lis}</ul></section>')

    return TEMPLATE.format(
        n_notes=len(notes), n_pics=len(pics), n_places=len(places),
        nav=nav, catnav=catnav, places="".join(secs), series="".join(series_secs), cats="".join(cat_secs),
        site=SITE,
    )


def sitemap(notes):
    urls = [(SITE, None), (SITE + "ichiran.html", None), (SITE + "chizu", None)]
    for n in sorted(notes, key=lambda n: n["file"]):
        urls.append((SITE + urllib.parse.quote(n["file"]), n.get("updated") or n.get("created")))
    rows = []
    for loc, lastmod in urls:
        lm = f"<lastmod>{esc(lastmod)}</lastmod>" if lastmod and len(lastmod) == 10 else ""
        rows.append(f"  <url><loc>{esc(loc)}</loc>{lm}</url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(rows) + "\n</urlset>\n")


TEMPLATE = """<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>一覧 — 場所と色で引く｜DIGITERIOR notes</title>
<meta name="description" content="DIGITERIOR notes の全コラム {n_notes} 本と写真 {n_pics} 枚を、行った場所（漢字一字）と色（認・市・語・町）で引ける一覧。">
<link rel="canonical" href="{site}ichiran.html">
<link rel="icon" href="favicon.svg">
<!-- このページは build_static_list.py が notes-index.json / picture-index.json から自動で書き出します。手で直さないでください。 -->
<style>
  :root {{ --認:#378ADD; --市:#BA7517; --語:#534AB7; --町:#3B6D11; --bg:#FAFAF8; --text:#1a1a18; --muted:#6b6b66; --border:rgba(0,0,0,.08); }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--text); font-family:'Hiragino Kaku Gothic ProN','Hiragino Sans','Yu Gothic',sans-serif; line-height:1.7; }}
  header, main, footer {{ max-width:1100px; margin:0 auto; padding:0 1.5rem; }}
  header {{ padding-top:2rem; padding-bottom:1rem; border-bottom:.5px solid var(--border); }}
  .site-title {{ font-size:11px; letter-spacing:.2em; color:var(--muted); }}
  h1 {{ font-size:22px; font-weight:500; margin:.2rem 0 .4rem; }}
  .lead {{ font-size:13px; color:var(--muted); margin:0; }}
  .lead a, .links a, footer a {{ color:inherit; }}
  nav {{ display:flex; flex-wrap:wrap; gap:6px; margin:1rem 0 .4rem; }}
  nav a {{ text-decoration:none; color:var(--text); border:.5px solid rgba(0,0,0,.18); border-radius:16px; padding:3px 11px; font-size:14px; background:#fff; }}
  nav a small {{ font-size:10px; color:var(--muted); margin-left:4px; }}
  section {{ padding:1.6rem 0 1rem; border-bottom:.5px solid var(--border); }}
  h2 {{ font-size:15px; font-weight:500; margin:0 0 .3rem; display:flex; align-items:baseline; gap:.6rem; flex-wrap:wrap; }}
  h2 b {{ font-family:'Hiragino Mincho ProN','Yu Mincho',serif; font-size:28px; font-weight:600; }}
  h2 small {{ font-size:11px; color:var(--muted); letter-spacing:.08em; }}
  h3 {{ font-size:11px; letter-spacing:.2em; color:var(--muted); font-weight:500; margin:1rem 0 .4rem; }}
  .links {{ font-size:12px; color:var(--muted); margin:0; }}
  ul {{ list-style:none; padding:0; margin:0; }}
  li {{ padding:.55rem 0; border-top:.5px solid var(--border); }}
  li:first-child {{ border-top:none; }}
  .t {{ color:var(--text); text-decoration:none; font-size:14px; font-weight:500; }}
  .t:hover {{ text-decoration:underline; }}
  .m {{ font-size:11px; color:var(--muted); }}
  .m a {{ color:inherit; }}
  .kw {{ letter-spacing:.08em; }}
  .coined {{ display:inline-block; font-size:11px; padding:1px 9px; border-radius:10px; background:#EEEDFE; color:#3C3489; margin-top:3px; }}
  .rel {{ font-size:11px; color:var(--muted); margin-top:2px; }}
  .rel a {{ color:inherit; }}
  .dot {{ display:inline-flex; width:19px; height:19px; border-radius:50%; align-items:center; justify-content:center; font-size:10px; vertical-align:2px; }}
  .dot-認 {{ background:var(--認); color:#E6F1FB; }} .dot-市 {{ background:var(--市); color:#FAEEDA; }}
  .dot-語 {{ background:var(--語); color:#EEEDFE; }} .dot-町 {{ background:var(--町); color:#EAF3DE; }}
  .pics {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(150px,1fr)); gap:10px; }}
  figure {{ margin:0; font-size:11px; color:var(--muted); }}
  figure img {{ width:100%; aspect-ratio:4/3; object-fit:cover; display:block; background:#eee; border-radius:2px; }}
  figcaption {{ margin-top:4px; line-height:1.5; color:var(--text); }}
  figcaption span, .pn {{ color:var(--muted); }}
  .plain li {{ padding:.3rem 0; }}
  .plain a {{ color:var(--text); font-size:13px; }}
  .part {{ font-size:11px; letter-spacing:.25em; color:var(--muted); margin:2.4rem 0 0; }}
  footer {{ padding:2rem 1.5rem 3rem; font-size:11px; color:var(--muted); }}
</style>
</head>
<body>
<header>
  <div class="site-title">DIGITERIOR notes</div>
  <h1>一覧 — 場所と色で引く</h1>
  <p class="lead">コラム {n_notes} 本・写真 {n_pics} 枚・{n_places} か所。<a href="./">notes</a> ／ <a href="https://picture.digiterior.net/">picture</a> ／ <a href="./chizu">行った場所の地図</a> ／ <a href="./html-notes-re-creator.html">旅するRe-Creator</a></p>
  <nav aria-label="場所">{nav}</nav>
  <nav aria-label="色">{catnav}</nav>
</header>
<main>
  <p class="part">場所で引く</p>
  {places}
  <p class="part">連載</p>
  {series}
  <p class="part">色で引く</p>
  {cats}
</main>
<footer>notes.digiterior.net ・ COLOURFUL JAPAN™ ・ Love your life, love your time®</footer>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pictures", default=PIC + "picture-index.json", help="picture-index.json の URL かパス")
    args = ap.parse_args()
    notes = json.loads((ROOT / "notes-index.json").read_text(encoding="utf-8"))
    pics = load_pictures(args.pictures)
    (ROOT / "ichiran.html").write_text(build(notes, pics), encoding="utf-8")
    (ROOT / "sitemap.xml").write_text(sitemap(notes), encoding="utf-8")
    print(f"ichiran.html と sitemap.xml を書き出しました（コラム {len(notes)} 本・写真 {len(pics)} 枚）")


if __name__ == "__main__":
    main()
