---
title: BFS のまとめ
date: 2026-12-10
tags: グラフ, BFS
summary: 迷路の最短距離を求めるときの考え方
---
<!--
  書き方の見本。このファイルは記事にならない（名前が _ で始まるため）。
  新しい記事は、このファイルをコピーして「2026-12-10-bfs.md」のような名前にする。
  ↑ の --- で囲んだ部分: title（タイトル）, date（日付）, tags（カンマ区切り）, summary（一覧に出る一言）
  書いたら、リポジトリの一番上で  python3 tools/md2html.py
-->

<div class="box" markdown="1">
**この記事で分かること**
迷路の最短距離を BFS で求める方法。
</div>

## 要点

- 距離を `-1` で初期化して、未訪問の目印にする
- キューから取り出した順に、隣のマスを見ていく

## 考え方

ふつうの文章はそのまま書く。**太字** や `コード` も使える。

## コード

```cpp
#include <bits/stdc++.h>
using namespace std;
int main() {
    // ここにコード
}
```

<div class="box warn" markdown="1">
**ハマったところ**
次に同じミスをしないためのメモ。
</div>

## 参考

- [AtCoder](https://atcoder.jp/)
