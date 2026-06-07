#!/usr/bin/env python3
"""Loom文字起こし: 共有URL → Loom自動生成字幕(VTT) → 整形テキスト(.md)

Whisper も yt-dlp も不要。Python標準ライブラリのみで動く。
Loomが自動生成した字幕(captions)を署名付きURL経由で取得して整形する。

使い方:
    python3 loom_transcribe.py <LoomのURL or ID> [URL2 ...] [--out DIR]

例:
    python3 loom_transcribe.py https://www.loom.com/share/8ca4f280811a47baa9fe6e9b232ce640
    python3 loom_transcribe.py url1 url2 url3 --out ./transcripts
"""
import sys
import re
import html
import gzip
import urllib.request
from pathlib import Path

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36")


def fetch(url: str) -> str:
    """URLを取得して文字列で返す（gzip対応）。"""
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept-Encoding": "gzip",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            data = gzip.decompress(data)
    return data.decode("utf-8", errors="replace")


def extract_id(s: str) -> str:
    """URLでもIDでも、32桁hexのセッションIDを取り出す。"""
    m = re.search(r"([0-9a-f]{32})", s)
    if not m:
        raise ValueError(f"LoomのIDが見つかりません: {s}")
    return m.group(1)


def get_title(page: str, fallback: str) -> str:
    m = re.search(r'<meta property="og:title" content="([^"]*)"', page)
    return html.unescape(m.group(1)) if m else fallback


def get_captions_url(page: str) -> str | None:
    """ページHTMLから署名付き字幕URLを取り出す。"""
    m = re.search(r'"captions_source_url":"([^"]+)"', page)
    if m:
        return m.group(1).encode().decode("unicode_escape")
    return None


def get_status(page: str) -> str:
    m = re.search(r'"transcription_status":"([^"]+)"', page)
    return m.group(1) if m else "unknown"


def vtt_to_lines(vtt: str) -> list[str]:
    """VTT字幕 → タイムスタンプ・タグ・重複を除いた本文行。"""
    out: list[str] = []
    for ln in vtt.splitlines():
        s = ln.strip()
        if not s or s == "WEBVTT" or "-->" in s:
            continue
        if re.fullmatch(r"\d+", s):                 # cue番号
            continue
        if s.startswith(("NOTE", "STYLE", "Kind:", "Language:")):
            continue
        s = re.sub(r"<[^>]+>", "", s)               # <c>等のタグ除去
        s = html.unescape(s).strip()
        if not s or (out and out[-1] == s):         # 空・連続重複を除去
            continue
        out.append(s)
    return out


def safe_name(name: str) -> str:
    return re.sub(r'[/\\:*?"<>|]+', "_", name).strip()[:80]


def transcribe_one(url_or_id: str, out_dir: Path, index: int | None) -> dict:
    vid = extract_id(url_or_id)
    share_url = f"https://www.loom.com/share/{vid}"
    page = fetch(share_url)
    title = get_title(page, vid)
    status = get_status(page)
    cap_url = get_captions_url(page)

    if not cap_url:
        return {"id": vid, "title": title, "status": status, "ok": False,
                "reason": "字幕URLが見つかりません（文字起こし未生成の可能性）"}

    vtt = fetch(cap_url)
    if "<Error>" in vtt[:200] or vtt.startswith("<?xml"):
        return {"id": vid, "title": title, "status": status, "ok": False,
                "reason": "字幕URLの署名が無効（ページ取得からやり直してください）"}

    lines = vtt_to_lines(vtt)
    body = "\n".join(lines)
    prefix = f"{index:02d}_" if index is not None else ""
    fn = out_dir / f"{prefix}{safe_name(title)}.md"
    header = (f"# {title}\n\n"
              f"Loom: {share_url}\n"
              f"字幕行数: {len(lines)} / 文字数: {len(body)}\n\n---\n\n")
    fn.write_text(header + body + "\n", encoding="utf-8")
    return {"id": vid, "title": title, "status": status, "ok": True,
            "file": str(fn), "lines": len(lines), "chars": len(body)}


def main(argv: list[str]) -> int:
    out_dir = Path("loom_transcripts")
    args = []
    skip_next = False
    for i, a in enumerate(argv):
        if skip_next:
            skip_next = False
            continue
        if a == "--out":
            out_dir = Path(argv[i + 1])
            skip_next = True
        elif a.startswith("--"):
            continue
        else:
            args.append(a)
    if not args:
        print(__doc__)
        return 1

    # 重複URL（同一ID）を除去しつつ順序維持
    seen, urls = set(), []
    for a in args:
        try:
            vid = extract_id(a)
        except ValueError:
            print(f"  スキップ（ID不明）: {a}")
            continue
        if vid in seen:
            continue
        seen.add(vid)
        urls.append(a)

    out_dir.mkdir(parents=True, exist_ok=True)
    multi = len(urls) > 1
    results = []
    for i, u in enumerate(urls, 1):
        idx = i if multi else None
        try:
            r = transcribe_one(u, out_dir, idx)
        except Exception as e:  # noqa: BLE001
            r = {"id": extract_id(u), "ok": False, "reason": str(e)}
        results.append(r)
        if r["ok"]:
            print(f"[{i}] OK 「{r['title']}」 -> {Path(r['file']).name}  "
                  f"({r['lines']}行/{r['chars']}字)")
        else:
            print(f"[{i}] NG {r.get('title', r['id'])}: {r['reason']}")

    ok = sum(1 for r in results if r["ok"])
    print(f"\n完了: {ok}/{len(results)} 本  保存先: {out_dir.resolve()}")
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
