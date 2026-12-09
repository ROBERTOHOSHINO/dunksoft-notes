#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_notes_index.py — notes-index.json の自動メンテナンス（星C）

哲学: notes-index.json は唯一の真実（インデックスソート）。
このスクリプトは編集を奪わない。やることは3つだけ:
  1. リポジトリ内の新しい *.html を見つけて雛形エントリを追加
  2. 整合チェック（消えたファイル / 重複 / 不正カテゴリ / picture参照切れ）
  3. picture リポジトリとの連携検証（＋任意で空pictureの自動割当）

使い方:
  python3 build_notes_index.py               # ドライラン（レポートのみ）
  python3 build_notes_index.py --write       # 変更をnotes-index.jsonに保存
  python3 build_notes_index.py --write --assign-pictures  # 空pictureも自動割当
依存: 標準ライブラリのみ。GitHub Actions でそのまま動く。
"""
import json, re, sys, hashlib, datetime, urllib.request, os

INDEX = "notes-index.json"
PICTURE_INDEX_URL = "https://raw.githubusercontent.com/ROBERTOHOSHINO/picture/main/picture-index.json"
PICTURE_RAW = "https://raw.githubusercontent.com/ROBERTOHOSHINO/picture/main/"
VALID_CATS = set("認市語町")
# インデックスに載せない表示用・部品ページ
EXCLUDE = {"index.html", "map.html", "picture-index.html",
           "notes-header-snippet.html", "slideshow-snippet.html",
           "hero-replacement.html"}

def today(): return datetime.date.today().isoformat()

def load_index():
    with open(INDEX, encoding="utf-8") as f: return json.load(f)

def html_title(path):
    try:
        head = open(path, encoding="utf-8", errors="ignore").read(4000)
        m = re.search(r"<title>(.*?)</title>", head, re.S)
        if m: return re.sub(r"\s+", " ", m.group(1)).strip()
    except OSError: pass
    return path

def fetch_picture_index(no_network=False):
    if os.path.exists("picture-index.json"):
        return json.load(open("picture-index.json", encoding="utf-8")), "local"
    if no_network: return [], "none"
    try:
        with urllib.request.urlopen(PICTURE_INDEX_URL, timeout=15) as r:
            return json.loads(r.read().decode("utf-8")), "remote"
    except Exception as e:
        return [], f"error:{e}"

def stable_pick(candidates, seed):
    """毎回同じ結果になる決定的な選択（ランダムだが再現可能）"""
    if not candidates: return ""
    h = int(hashlib.md5(seed.encode("utf-8")).hexdigest(), 16)
    return sorted(candidates)[h % len(candidates)]

def main():
    write = "--write" in sys.argv
    assign = "--assign-pictures" in sys.argv
    no_net = "--no-network" in sys.argv
    report, changed = [], False

    notes = load_index()
    by_file = {}
    for n in notes: by_file.setdefault(n["file"], []).append(n)

    # ── 1. 重複・拡張子抜けの検出 ─────────────────────
    for f, es in by_file.items():
        if len(es) > 1:
            report.append(f"⚠ 重複エントリ: {f} が{len(es)}件")
    for n in list(notes):
        f = n["file"]
        if not f.endswith(".html") and (f + ".html") in by_file:
            report.append(f"⚠ 拡張子抜けの重複: \"{f}\" → \"{f}.html\" が既存。"
                          f" picture等の固有情報は手動マージ推奨。")

    # ── 2. ディスク照合: 消えたファイル / 新しいファイル ──
    disk = {p for p in os.listdir(".") if p.endswith(".html")} - EXCLUDE
    indexed = {n["file"] for n in notes}
    for f in sorted(indexed - disk):
        report.append(f"⚠ ファイルが見当たらない: {f}（削除済み？ GitHub履歴がアーカイブ）")
    next_no = max([n.get("no", 0) for n in notes] + [0]) + 1
    for f in sorted(disk - indexed):
        stub = {"file": f, "title": html_title(f), "created": today(),
                "updated": today(), "category": "", "author": "星C",
                "where": "東", "keywords": "", "coined": "", "picture": ""}
        # 通し番号（No.）：html-notes-* の新規ノートにだけ次の番号を振る
        if f.startswith("html-notes-"):
            stub["no"] = next_no; next_no += 1
        notes.append(stub); changed = True
        report.append(f"＋ 新規ファイルを雛形登録: {f} —「{stub['title']}」"
                      f"（category/keywords は星Cが記入）")

    # ── 3. カテゴリ検証 ──────────────────────────────
    for n in notes:
        bad = [c for c in n.get("category", "") if c not in VALID_CATS]
        if bad:
            report.append(f"⚠ 不正カテゴリ {bad} in {n['file']}（認市語町のみ有効）")

    # ── 4. picture連携 ───────────────────────────────
    pics, src = fetch_picture_index(no_net)
    if pics:
        pic_files = {p["file"] for p in pics}
        for n in notes:
            pv = n.get("picture", "")
            if pv and pv not in pic_files:
                report.append(f"⚠ picture-index未登録のpicture: \"{pv}\" in {n['file']}"
                              f"（画像はアップ済みでもindex未更新の可能性）")
        used = {n.get("picture") for n in notes if n.get("picture")}
        unused = sorted(pic_files - used)
        if unused:
            report.append(f"ℹ 未使用のpicture {len(unused)}枚: " + "、".join(unused[:6])
                          + ("…" if len(unused) > 6 else ""))
        if assign:
            for n in notes:
                if not n.get("picture"):
                    mycats = set(n.get("category", ""))
                    cands = [p["file"] for p in pics
                             if mycats & set(p.get("category", ""))]
                    pick = stable_pick(cands, n["file"])
                    if pick:
                        n["picture"] = pick; changed = True
                        report.append(f"＋ picture自動割当: {n['file']} ← {pick}")
    else:
        report.append(f"ℹ picture-index取得スキップ（{src}）")

    # ── 5. 保存 ─────────────────────────────────────
    if changed and write:
        json.dump(notes, open(INDEX, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=2)
        report.append(f"✔ {INDEX} を更新しました（{len(notes)}エントリ）")
    elif changed:
        report.append("ℹ 変更ありますが --write 未指定のため保存していません")
    else:
        report.append("✔ 変更なし。indexは健全です")

    print("\n".join(report) if report else "✔ 問題なし")

if __name__ == "__main__":
    main()
