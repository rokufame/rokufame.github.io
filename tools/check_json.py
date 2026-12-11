#!/usr/bin/env python3
"""サイト内の JSON がすべて正しく読めるか確かめる。

使い方:
    python3 tools/check_json.py

壊れているファイルがあると、ファイル名・行・列と、
その行の中身を表示して、終了コード 1 で終わる。
pre-commit フックから呼べば、壊れた JSON は commit できなくなる。
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", "node_modules"}


def find_json_files():
    for path in sorted(ROOT.rglob("*.json")):
        if not SKIP_DIRS.intersection(path.relative_to(ROOT).parts):
            yield path


def check(path):
    text = path.read_text(encoding="utf-8")
    try:
        json.loads(text)
        return None
    except json.JSONDecodeError as e:
        lines = text.split("\n")
        msg = [f"✗ {path.relative_to(ROOT)}  {e.lineno}行目 {e.colno}列目: {e.msg}"]
        # "Expecting ',' delimiter" は、ひとつ前の要素の行末にカンマが無いことが多い
        if e.msg.startswith("Expecting ',' delimiter"):
            i = e.lineno - 2
            while i >= 0 and not lines[i].strip():
                i -= 1
            if i >= 0:
                msg.append(f"    → {i + 1}行目の行末にカンマが抜けていないか確認:")
                msg.append(f"      {lines[i].strip()[:80]}")
        else:
            msg.append(f"      {lines[e.lineno - 1].strip()[:80]}")
        return "\n".join(msg)


def main():
    errors = [m for m in (check(p) for p in find_json_files()) if m]
    if errors:
        print("JSON が壊れています。直してから commit してください。\n")
        print("\n\n".join(errors))
        return 1
    print("✓ JSON はすべて正常です。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
