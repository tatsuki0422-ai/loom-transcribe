# loom-transcribe — Loom 文字起こしスキル

Loomの共有URLから、Loomが自動生成した字幕を取得して読みやすいテキスト(.md)にするツール。
**Whisper・yt-dlp・APIキー・pip install すべて不要。Python標準ライブラリだけで動く。**

## 配布・インストール

このフォルダ（`loom-transcribe/`）ごとコピーして、相手の環境の以下のどちらかに置く：

- プロジェクトで使う: `<プロジェクト>/.claude/skills/loom-transcribe/`
- 全プロジェクトで使う: `~/.claude/skills/loom-transcribe/`

置くだけで、Claude Code に「Loomを文字起こしして」と頼めば自動で呼ばれる。

## スクリプト単体での使い方（Claude Code なしでもOK）

```bash
python3 loom_transcribe.py "https://www.loom.com/share/<ID>"

# 複数まとめて＋保存先指定
python3 loom_transcribe.py "URL1" "URL2" "URL3" --out ./out
```

## 含まれるファイル

| ファイル | 役割 |
| --- | --- |
| `SKILL.md` | Claude Code 用のスキル定義（呼び出し条件・手順） |
| `loom_transcribe.py` | 本体スクリプト（標準ライブラリのみ） |
| `README.md` | この説明 |

## 仕組み

Loomは動画アップロード時に字幕を自動生成し、共有ページHTMLに署名付きの字幕URLを埋め込んでいる。
このツールはそのページを取得 → 字幕URLを抽出 → 字幕(VTT)をDL → タイムスタンプ・重複を除去、という流れ。

## 制限

- 自動生成字幕のため固有名詞に誤認識が混じることがある。
- 限定公開・パスワード付き、または字幕未生成の動画は取得できないことがある。
