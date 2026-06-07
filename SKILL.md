---
name: loom-transcribe
description: Loomの共有URLから文字起こし（テキスト）を取り出す。LoomがあらかじめAI自動生成している字幕(captions)を取得し、タイムスタンプや重複を除いた読みやすいMarkdownに整形して保存する。Whisper・yt-dlp・APIキー不要、Python標準ライブラリだけで動く。「Loomを文字起こしして」「このLoomのテキストちょうだい」「Loomの内容まとめて」などで使う。複数URLまとめてOK。
allowed-tools: Read, Write, Bash
---

# Loom 文字起こしスキル

`$ARGUMENTS` に渡された Loom の共有URL（または32桁ID）を文字起こしする。
URLが渡されていなければ「どのLoomを文字起こしする？URLをください」と尋ねる。

## 仕組み（なぜWhisper不要か）

Loomは動画アップロード時に**自動で字幕(captions)を生成**している
（共有ページHTMLに `transcription_status: success` と署名付きの `captions_source_url` が埋め込まれている）。
このスキルはその字幕を直接取得するので、**動画ダウンロードも音声認識も不要**。速くて正確。

> 補足: 以前この環境にあった `loom_summarizer`（Whisper方式）は、`yt-dlp` のLoom対応が
> 壊れている（GraphQLが400エラー）ため動かない。本スキルの字幕方式が現状の正攻法。

## 使い方

1本でも複数本でもまとめて渡せる。同じURLが重複していても自動で1本にまとめる。

```bash
# 単体
python3 .claude/skills/loom-transcribe/loom_transcribe.py "https://www.loom.com/share/<ID>"

# 複数まとめて（保存先を指定）
python3 .claude/skills/loom-transcribe/loom_transcribe.py \
  "https://www.loom.com/share/<ID1>" \
  "https://www.loom.com/share/<ID2>" \
  --out ./loom_transcripts
```

- 引数: LoomのURL を1つ以上。URLの代わりに32桁IDでも可。
- `--out DIR`: 保存先ディレクトリ（省略時はカレントの `loom_transcripts/`）。
- 出力: `NN_<動画タイトル>.md`（複数本のときだけ `NN_` 連番が付く）。
  各ファイル先頭にタイトル・元URL・行数/文字数のヘッダ、その下に整形済み本文。

## 進め方（このスキルが呼ばれたとき）

1. 渡されたURLを確認（なければ尋ねる）。
2. 上記コマンドで `loom_transcribe.py` を実行する。
   - 実行前に、ユーザーに「Loomの公開ページを取得してテキスト化するだけ（外部送信・パッケージ導入・秘密情報アクセスなし）」と一言伝える。リスクは「大きな問題はなさそう」レベル。
3. 結果（保存先・本数・各ファイルの行数）を報告する。
4. ユーザーが望めば、保存した `.md` を読んで要約・誤字整形・1ファイル統合などを行う。

## 注意点

- **字幕は自動生成**なので固有名詞・専門用語に誤認識が混じる（例: 「リサーチツール」→「リサーツ」）。
  正確さが要る場面では元動画と照合して直す旨を伝える。
- 字幕URLの署名は短時間で失効する。スクリプトは毎回ページから取り直すので通常は問題ないが、
  「署名が無効」エラーが出たら単に再実行すればよい。
- `transcription_status` が `success` でない動画は字幕が未生成。その場合はNGとして報告する
  （Loom側で字幕生成が終わるのを待つか、別途Whisper等が必要）。
- 限定公開・パスワード付きLoomは取得できないことがある。

## 動作要件

- Python 3.9+（標準ライブラリのみ。`pip install` 不要）
- ネットワーク接続（loom.com / cdn.loom.com へアクセス）
