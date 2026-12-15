# rokufame.github.io
## 記事の書き方

AtCoder のまとめ記事と自己分析の深掘り記事は Markdown で書く。

1. `projects/atcoder/articles/` か `projects/self-analysis/entries/` にある `_example.md` をコピーして、`2026-12-10-bfs.md` のような名前にする
2. 中身を書く
3. リポジトリの一番上で `python3 tools/md2html.py` を実行する（初回だけ `pip install markdown`）
4. できた `.html` と一覧の変更ごと push する

記事を消すときは `.md` を消してから同じスクリプトを実行すると、`.html` と一覧からも消える。

## 週ごとの考え（自己分析）

`projects/self-analysis/weeks/` に 1 週 1 ファイルで書く。

1. `weeks/_example.md` をコピーして、その週の月曜の日付で `2026-12-07.md` のような名前にする
2. 先頭の `---` の中で、その週の背景を決める（`bg`・`tone`・`accent`・`mood`。書き方は `_example.md` の中）
3. 背景に写真を使うなら、`weeks/` に置いて `bg: ファイル名.jpg` と書く
4. `python3 tools/md2html.py` を実行すると、ページと自己分析のページの一覧ができる

`.nojekyll` は GitHub Pages に Jekyll を使わせないためのファイル（`.md` が勝手に変換されるのを防ぐ）。

## 読書（Books）

`books/` に 1 冊 1 フォルダで書く。中身は本の要約ではなく、学習の記録（いつ・どこまで・詰まったところ・自分で出した問題）。

1. `books/_example/` をフォルダごとコピーして、本のタイトルの名前にする（例: `数理論理学-鹿島`）。洋書は英数字（例: `ostep`）。空白や記号は `-` にする
2. `index.md` に本の情報（タイトル・著者・状態など）を書く。表紙の写真を置くなら `cover:` にファイル名を書く
3. 章ごとに `01.md`, `02.md` … を作る
4. `python3 tools/md2html.py` を実行する

写真や図は `.md` と同じフォルダに置いて `![説明](ファイル名.png "キャプション")` と書く。
数式は `$...$`（文中）と `$$...$$`（独立した行）で書ける（読書のページだけ）。
