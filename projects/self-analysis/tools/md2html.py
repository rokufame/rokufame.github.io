#!/usr/bin/env python3
"""md2html.py — Markdown で書いた記事を HTML にする。

使い方（リポジトリの一番上で）:
    python3 tools/md2html.py

やること:
  1. 下の FOLDERS にあるフォルダの *.md を、同じ名前の *.html にする
     （見た目はそのフォルダの _template.html を使う）
  2. 記事の一覧を更新する
       AtCoder  … projects/atcoder/articles.json
       自己分析 … projects/self-analysis/index.html の「深掘り」と「週ごとの考え」
     週ごとの考え（projects/self-analysis/weeks/）は、.md の bg・tone・accent でページの背景も決まる
  3. 読書（projects/reading/）の本ごとのページ・章のページ・本棚を作る
  4. .md を消した記事の .html も消す（このスクリプトが作った .html だけ）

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
    "weeks": ROOT / "projects/self-analysis/weeks",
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


MATH = re.compile(r"\$\$.+?\$\$|(?<![\\$])\$(?![\s$])[^$\n]+?(?<!\s)\$", re.S)


def to_html(body, math=False):
    """Markdown を HTML にする。math=True なら $...$ の数式を Markdown に崩されないよう退避する"""
    saved = []
    if math:
        def keep(m):
            saved.append(m.group(0))
            return f"MATHSTASH{len(saved) - 1}END"
        body = MATH.sub(keep, body)
    out = markdown.markdown(
        body,
        extensions=["fenced_code", "tables", "md_in_html", "sane_lists"],
        output_format="html5",
    )
    for i, m in enumerate(saved):
        out = out.replace(f"MATHSTASH{i}END", html.escape(m, quote=False))
    # ![説明](画像 "キャプション") だけの段落は、キャプション付きの図にする
    out = re.sub(r'<p>(<img [^>]*?title="([^"]*)"[^>]*>)</p>',
                 lambda m: f"<figure>{m.group(1)}<figcaption>{m.group(2)}</figcaption></figure>", out)
    return out


def write_generated(out, page, src_name):
    page = page.replace("<!DOCTYPE html>", "<!DOCTYPE html>\n" + MARK.format(src=src_name), 1)
    out.write_text(page, encoding="utf-8")
    print(f"  作成  {out.relative_to(ROOT)}")


def remove_orphans(folder, keep=()):
    """.md がなくなった、このスクリプト製の .html を消す"""
    for h in folder.glob("*.html"):
        if h.name.startswith("_") or h.name in keep or h.with_suffix(".md").exists():
            continue
        if "<!-- md2html:" in h.read_text(encoding="utf-8")[:400]:
            h.unlink()
            print(f"  削除  {h.relative_to(ROOT)}（.md がないため）")


def warn_big_images(folder):
    for img in folder.iterdir():
        if img.suffix.lower() in (".jpg", ".jpeg", ".png", ".gif", ".webp") and img.stat().st_size > 1_000_000:
            mb = img.stat().st_size / 1_000_000
            print(f"  ！ {img.relative_to(ROOT)} が {mb:.1f}MB ある。重いので縮小をおすすめ")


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
        out = md_path.with_suffix(".html")
        write_generated(out, page, md_path.name)
        articles.append({**meta, "file": out.name})

    remove_orphans(folder)
    warn_big_images(folder)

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


# ---------------------------------------------------------------- 週ごとの考え（projects/self-analysis/weeks/）
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".gif", ".webp")
WEEKDAY = "月火水木金土日"


def clean_css(v):
    """背景の指定から、HTML や CSS を壊す文字を取り除く"""
    return re.sub(r"[<>{};\\]", "", v).strip()


def week_bg(meta):
    """(CSS の background の値, 画像かどうか)"""
    bg = meta.get("bg", "").strip()
    if bg.lower().endswith(IMAGE_EXT):
        return f'url("{clean_css(bg).replace(chr(34), "")}") center / cover', True
    return clean_css(bg), False


def week_style(meta):
    bg, is_img = week_bg(meta)
    tone = meta.get("tone", "dark" if is_img else "light").lower()
    accent = clean_css(meta.get("accent", ""))
    css = []
    if bg:
        if is_img:  # 写真の上でも字が読めるように、少し暗くする
            css.append(f"body {{ background: linear-gradient(rgba(0,0,0,.5), rgba(0,0,0,.5)), {bg}; background-attachment: fixed; }}")
        else:
            css.append(f"body {{ background: {bg}; background-attachment: fixed; }}")
    if tone == "dark":
        css.append(".en-page { color-scheme: dark; --ink: #ece7df; --sub: #b9b0a5; "
                   "--line: rgba(255,255,255,.2); --accent: #e3b38f; --paper: rgba(0,0,0,.35); }")
    elif bg:
        css.append(".en-page { --paper: rgba(255,255,255,.55); }")
    if accent:
        css.append(f".en-page {{ --accent: {accent}; }}")
    return "\n".join(css)


def week_period(start):
    import datetime
    try:
        d = datetime.date.fromisoformat(start)
    except ValueError:
        return start
    e = d + datetime.timedelta(days=6)
    return f"{d.year}年 {d.month}/{d.day}（{WEEKDAY[d.weekday()]}）〜 {e.month}/{e.day}（{WEEKDAY[e.weekday()]}）"


def build_weeks():
    folder = FOLDERS["weeks"]
    template = (folder / "_template.html").read_text(encoding="utf-8")
    weeks = []
    for md_path in sorted(folder.glob("*.md")):
        if md_path.name.startswith("_"):
            continue
        meta, body = read_article(md_path)
        mood = meta.get("mood", "")
        page = (
            template.replace("{{title}}", html.escape(meta["title"]))
            .replace("{{date}}", html.escape(meta["date"]))
            .replace("{{period}}", html.escape(week_period(meta["date"])))
            .replace("{{mood}}", f'<p class="mood">{html.escape(mood)}</p>' if mood else "")
            .replace("{{week_style}}", week_style(meta))
            .replace("{{content}}", to_html(body))
        )
        out = md_path.with_suffix(".html")
        write_generated(out, page, md_path.name)
        weeks.append({**meta, "file": out.name})
    remove_orphans(folder)
    warn_big_images(folder)
    weeks.sort(key=lambda a: a["date"], reverse=True)
    return weeks


def update_weeks_list(weeks):
    path = ROOT / "projects/self-analysis/index.html"
    page = path.read_text(encoding="utf-8")
    if weeks:
        rows = []
        for w in weeks:
            bg, is_img = week_bg(w)
            if is_img:
                bg = bg.replace('url("', 'url("weeks/', 1)
            sw = f' style="background: {html.escape(bg)}"' if bg else ""
            rows.append(
                f'          <li><a href="weeks/{w["file"]}"><span class="sw"{sw} aria-hidden="true"></span>'
                f'<time datetime="{html.escape(w["date"])}">{html.escape(w["date"])}</time>'
                f'<span class="t">{html.escape(w["title"])}</span><span class="go" aria-hidden="true">→</span></a></li>'
            )
        items = "\n".join(rows)
    else:
        items = '          <li class="none">まだ記事なし</li>'
    new, n = re.subn(
        r"(<!-- weeks:start[^>]*-->\n).*?(\n\s*<!-- weeks:end -->)",
        lambda m: m.group(1) + items + m.group(2),
        page,
        flags=re.S,
    )
    if not n:
        print("  ！ projects/self-analysis/index.html に <!-- weeks:start --> が見つからないので一覧は更新しなかった")
        return
    path.write_text(new, encoding="utf-8")
    print(f"  更新  {path.relative_to(ROOT)}（週ごとの考え {len(weeks)} 件）")


# ---------------------------------------------------------------- 3. 読書
READING = ROOT / "projects/reading"
STATUS_CLASS = {"読書中": "reading", "読了": "done"}
STATUS_ORDER = {"読書中": 0, "読了": 1}


def chapter_key(meta, md_path):
    nums = re.findall(r"\d+", meta.get("chapter", ""))
    return (0, [int(n) for n in nums], md_path.name) if nums else (1, [], md_path.name)


def chapter_label(meta):
    c = meta.get("chapter", "")
    return f"第{c}章" if re.fullmatch(r"\d+", c) else c


def cover_html(meta, prefix=""):
    if meta.get("cover"):
        return f'<img src="{html.escape(prefix + meta["cover"])}" alt="{html.escape(meta["title"])} の表紙">'
    return (f'<div class="plain"><b>{html.escape(meta["title"])}</b>'
            f'<span>{html.escape(meta.get("author", ""))}</span></div>')


def build_book(book_dir, book_tpl, ch_tpl):
    book, overview = read_article(book_dir / "index.md")
    chapters = []
    for md_path in book_dir.glob("*.md"):
        if md_path.name.startswith("_") or md_path.name == "index.md":
            continue
        meta, body = read_article(md_path)
        chapters.append((chapter_key(meta, md_path), md_path, meta, body))
    chapters.sort(key=lambda c: c[0])

    # 章のページ
    for i, (_, md_path, meta, body) in enumerate(chapters):
        links = []
        if i > 0:
            p = chapters[i - 1]
            links.append(f'    <a class="prev" href="{p[1].stem}.html"><small>← 前の章</small>{html.escape(p[2]["title"])}</a>')
        if i + 1 < len(chapters):
            n = chapters[i + 1]
            links.append(f'    <a class="next" href="{n[1].stem}.html"><small>次の章 →</small>{html.escape(n[2]["title"])}</a>')
        links.append('    <a class="up" href="index.html">目次に戻る</a>')
        page = (ch_tpl.replace("{{book_title}}", html.escape(book["title"]))
                .replace("{{chapter_label}}", html.escape(chapter_label(meta)))
                .replace("{{title}}", html.escape(meta["title"]))
                .replace("{{date}}", html.escape(meta["date"]))
                .replace("{{pager}}", "\n".join(links))
                .replace("{{content}}", to_html(body, math=True)))
        write_generated(md_path.with_suffix(".html"), page, md_path.name)

    # 本のページ
    if chapters:
        items = "\n".join(
            f'      <li><a href="{md.stem}.html"><span class="no">{html.escape(chapter_label(m))}</span>'
            f'<span class="ct">{html.escape(m["title"])}</span><time>{html.escape(m["date"])}</time></a></li>'
            for _, md, m, _b in chapters)
    else:
        items = '      <li class="none">まだまとめた章はなし</li>'
    info = "".join(
        f"<dt>{label}</dt><dd>{html.escape(book[key])}</dd>"
        for key, label in (("author", "著者"), ("publisher", "出版社"), ("started", "読み始め"), ("finished", "読み終わり"))
        if book.get(key))
    status = book.get("status", "")
    page = (book_tpl.replace("{{title}}", html.escape(book["title"]))
            .replace("{{status}}", html.escape(status))
            .replace("{{status_class}}", STATUS_CLASS.get(status, ""))
            .replace("{{cover}}", cover_html(book))
            .replace("{{info}}", info)
            .replace("{{chapters}}", items)
            .replace("{{content}}", to_html(overview, math=True)))
    write_generated(book_dir / "index.html", page, "index.md")

    remove_orphans(book_dir, keep=("index.html",))
    warn_big_images(book_dir)
    return {**book, "slug": book_dir.name, "count": len(chapters)}


def build_reading():
    if not READING.exists():
        return
    book_tpl = (READING / "_book.html").read_text(encoding="utf-8")
    ch_tpl = (READING / "_chapter.html").read_text(encoding="utf-8")
    books = []
    for book_dir in sorted(p for p in READING.iterdir() if p.is_dir()):
        if book_dir.name.startswith("_") or book_dir.name.startswith("."):
            continue
        if not (book_dir / "index.md").exists():
            print(f"  ！ {book_dir.relative_to(ROOT)} に index.md がないので飛ばした")
            continue
        books.append(build_book(book_dir, book_tpl, ch_tpl))

    # 読書中 → 読了 → その他 の順。同じ状態の中では読み始めが新しい順
    books.sort(key=lambda b: b.get("started", ""), reverse=True)
    books.sort(key=lambda b: STATUS_ORDER.get(b.get("status", ""), 2))
    if books:
        cards = []
        for b in books:
            status = b.get("status", "")
            badge = f'<span class="badge {STATUS_CLASS.get(status, "")}">{html.escape(status)}</span>' if status else ""
            cards.append(
                f'    <li class="book"><a href="{b["slug"]}/index.html">'
                f'<div class="cover">{cover_html(b, b["slug"] + "/")}</div>'
                f'<p class="t">{html.escape(b["title"])}</p>'
                f'<div class="m">{badge}<span>{b["count"]}章まとめ</span></div></a></li>')
        items = "\n".join(cards)
    else:
        items = '    <li class="empty">まだ本なし</li>'
    path = READING / "index.html"
    page = path.read_text(encoding="utf-8")
    new, n = re.subn(r"(<!-- books:start[^>]*-->\n).*?(\n\s*<!-- books:end -->)",
                     lambda m: m.group(1) + items + m.group(2), page, flags=re.S)
    if n:
        path.write_text(new, encoding="utf-8")
        print(f"  更新  {path.relative_to(ROOT)}（{len(books)} 冊）")
    else:
        print("  ！ reading/index.html に <!-- books:start --> が見つからないので本棚は更新しなかった")


def main():
    print("AtCoder まとめ記事")
    update_atcoder_list(build_folder(FOLDERS["atcoder"]))
    print("自己分析 深掘り")
    update_self_list(build_folder(FOLDERS["self"]))
    print("自己分析 週ごとの考え")
    update_weeks_list(build_weeks())
    print("読書")
    build_reading()
    print("完了")


if __name__ == "__main__":
    main()
