#!/usr/bin/env python3
"""md2html.py — Markdown で書いた記事を HTML にする。

使い方（リポジトリの一番上で）:
    python3 tools/md2html.py

やること:
  1. 下の FOLDERS にあるフォルダの *.md を、同じ名前の *.html にする
     （見た目はそのフォルダの _template.html を使う）
  2. 記事の一覧を更新する
       AtCoder  … projects/atcoder/articles.json
       自己分析 … projects/self-analysis/index.html の「深掘り」
  3. .md を消した記事の .html も消す（このスクリプトが作った .html だけ）

「_」で始まるファイル（_template.html, _example.md）は記事として扱わない。

必要なもの: pip install markdown
"""
import html
import json
import re
import sys
from pathlib import Path

try:
    import markdown
except ImportError:
    sys.exit("markdown が入っていない。先に  pip install markdown  を実行する")

ROOT = Path(__file__).resolve().parent.parent
MARK = "<!-- md2html: このファイルは {src} から自動で作られた。直接編集しない -->"

FOLDERS = {
    "atcoder": ROOT / "projects/atcoder/articles",
    "self": ROOT / "projects/self-analysis/entries",
}


# ---------------------------------------------------------------- 読み込み
def read_article(md_path):
    """先頭の --- で囲まれた部分（タイトルなど）と本文に分ける"""
    text = md_path.read_text(encoding="utf-8")
    meta, body = {}, text
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) == 3:
            _, head, body = parts
            for line in head.strip().splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip()

    # 日付がなければファイル名の先頭（2026-12-10-xxx.md）から取る
    if not meta.get("date"):
        m = re.match(r"\d{4}-\d{2}-\d{2}", md_path.stem)
        meta["date"] = m.group(0) if m else ""
    meta.setdefault("title", md_path.stem)
    meta["tags"] = [t.strip() for t in meta.get("tags", "").split(",") if t.strip()]
    meta.setdefault("summary", "")
    return meta, body


def to_html(body):
    return markdown.markdown(
        body,
        extensions=["fenced_code", "tables", "md_in_html", "sane_lists"],
        output_format="html5",
    )


# ---------------------------------------------------------------- 1. 記事を作る
def build_folder(folder):
    template = (folder / "_template.html").read_text(encoding="utf-8")
    articles = []

    for md_path in sorted(folder.glob("*.md")):
        if md_path.name.startswith("_"):
            continue
        meta, body = read_article(md_path)
        tags = "".join(f'<span class="tag">{html.escape(t)}</span>' for t in meta["tags"])
        page = (
            template.replace("{{title}}", html.escape(meta["title"]))
            .replace("{{date}}", html.escape(meta["date"]))
            .replace("{{tags}}", tags)
            .replace("{{content}}", to_html(body))
        )
        page = page.replace("<!DOCTYPE html>", "<!DOCTYPE html>\n" + MARK.format(src=md_path.name), 1)
        out = md_path.with_suffix(".html")
        out.write_text(page, encoding="utf-8")
        print(f"  作成  {out.relative_to(ROOT)}")
        articles.append({**meta, "file": out.name})

    # 3. .md が消えた記事の .html を消す
    for h in folder.glob("*.html"):
        if h.name.startswith("_") or h.with_suffix(".md").exists():
            continue
        if "<!-- md2html:" in h.read_text(encoding="utf-8")[:400]:
            h.unlink()
            print(f"  削除  {h.relative_to(ROOT)}（.md がないため）")

    articles.sort(key=lambda a: a["date"], reverse=True)
    return articles


# ---------------------------------------------------------------- 2. 一覧を更新する
def update_atcoder_list(articles):
    data = [
        {
            "date": a["date"],
            "title": a["title"],
            "file": "articles/" + a["file"],
            "tags": a["tags"],
            "summary": a["summary"],
        }
        for a in articles
    ]
    path = ROOT / "projects/atcoder/articles.json"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"  更新  {path.relative_to(ROOT)}（{len(data)} 件）")


def update_self_list(articles):
    path = ROOT / "projects/self-analysis/index.html"
    page = path.read_text(encoding="utf-8")
    if articles:
        items = "\n".join(
            f'          <li><a href="entries/{a["file"]}"><time datetime="{html.escape(a["date"])}">'
            f'{html.escape(a["date"])}</time><span class="t">{html.escape(a["title"])}</span>'
            f'<span class="go" aria-hidden="true">→</span></a></li>'
            for a in articles
        )
    else:
        items = '          <li class="none">まだ記事なし</li>'
    new, n = re.subn(
        r"(<!-- entries:start[^>]*-->\n).*?(\n\s*<!-- entries:end -->)",
        lambda m: m.group(1) + items + m.group(2),
        page,
        flags=re.S,
    )
    if not n:
        print("  ！ index.html に <!-- entries:start --> が見つからないので一覧は更新しなかった")
        return
    path.write_text(new, encoding="utf-8")
    print(f"  更新  {path.relative_to(ROOT)}（{len(articles)} 件）")


def main():
    print("AtCoder まとめ記事")
    update_atcoder_list(build_folder(FOLDERS["atcoder"]))
    print("自己分析 深掘り")
    update_self_list(build_folder(FOLDERS["self"]))
    print("完了")


if __name__ == "__main__":
    main()
