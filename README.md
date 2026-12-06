# rokufame.github.io
## 記事の書き方

AtCoder のまとめ記事と自己分析の深掘り記事は Markdown で書く。

1. `projects/atcoder/articles/` か `projects/self-analysis/entries/` にある `_example.md` をコピーして、`2026-12-10-bfs.md` のような名前にする
2. 中身を書く
3. リポジトリの一番上で `python3 tools/md2html.py` を実行する（初回だけ `pip install markdown`）
4. できた `.html` と一覧の変更ごと push する

記事を消すときは `.md` を消してから同じスクリプトを実行すると、`.html` と一覧からも消える。

`.nojekyll` は GitHub Pages に Jekyll を使わせないためのファイル（`.md` が勝手に変換されるのを防ぐ）。
