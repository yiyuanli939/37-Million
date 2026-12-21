#!/usr/bin/env python3
"""用当前排版模板重排已发布的卷。

每一卷的译文、译名表和分卷表取自该卷发布标签（v0001 …）指向的提交，
只有 build/volume.typ 和 tools/build_volume.py 用当前版本，所以文字不变、只换版式。

  tools/relayout.py v0001 v0002 … [--out out] [--upload]

重排出的对齐数据与已发布的 JSONL 逐字节比对，不一致就不上传并报错。
--upload 用新 PDF 覆盖 Release 里的旧 PDF。
"""
import argparse
import csv
import io
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LAYOUT = ["build/volume.typ", "tools/build_volume.py", "tools/omissions.py"]
# 这些卷有段落不收入（build_volume.NOT_TRANSLATED）：对齐数据随之更新，发布说明里注明
REVISED = {"v0007"}


def run(*cmd, cwd=ROOT):
    return subprocess.run(cmd, cwd=cwd, check=True, capture_output=True).stdout


def wids_of(tag):
    text = run("git", "show", f"{tag}:volumes.csv").decode("utf-8")
    v = {r["volume"]: r for r in csv.DictReader(io.StringIO(text))}["V" + tag[1:]]
    return sorted({p.split("@")[0] for p in v["parts"].split(";") if p})


def annotate(tag, jsonl):
    """把未收入的段落写进发布说明。"""
    rows = [json.loads(l) for l in jsonl.read_text(encoding="utf-8").splitlines()]
    body = run("gh", "release", "view", tag, "--json", "body", "-q", ".body").decode("utf-8").rstrip()
    for r in rows:
        if r["status"] == "not-translated" and r["zh"] not in body:
            body += "\n\n" + r["zh"]
    run("gh", "release", "edit", tag, "--notes", body)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tags", nargs="+")
    ap.add_argument("--out", default=str(ROOT / "out"))
    ap.add_argument("--upload", action="store_true")
    ap.add_argument("--no-verify", action="store_true", help="不与已发布的 JSONL 比对（本地试排用）")
    a = ap.parse_args()
    if a.upload and a.no_verify:
        ap.error("上传前必须比对，不能同时用 --no-verify")
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    wids = sorted({w for t in a.tags for w in wids_of(t)})
    subprocess.run([sys.executable, "tools/fetch_source.py", *wids], cwd=ROOT, check=True)
    failed = []
    for tag in a.tags:
        vol = "V" + tag[1:]
        tree = Path(tempfile.mkdtemp()) / tag
        try:
            run("git", "worktree", "add", "--detach", str(tree), tag)
            for f in LAYOUT:
                shutil.copy(ROOT / f, tree / f)
            (tree / ".source").symlink_to(ROOT / ".source")
            run(sys.executable, "tools/build_volume.py", vol, "--out", str(out), cwd=tree)
            with tempfile.TemporaryDirectory() as old:
              if not a.no_verify and tag not in REVISED:
                run("gh", "release", "download", tag, "-p", f"{vol}.jsonl", "-D", old)
                if (Path(old) / f"{vol}.jsonl").read_bytes() != (out / f"{vol}.jsonl").read_bytes():
                    raise RuntimeError("对齐数据与已发布版本不一致")
            files = [str(out / f"{vol}.pdf")]
            if tag in REVISED:
                files.append(str(out / f"{vol}.jsonl"))
            else:
                (out / f"{vol}.jsonl").unlink()  # 没有变化，不必再传
            if a.upload:
                run("gh", "release", "upload", tag, *files, "--clobber")
                if tag in REVISED:
                    annotate(tag, out / f"{vol}.jsonl")
            print(f"{vol} 完成（{(out / f'{vol}.pdf').stat().st_size / 1e6:.1f} MB）", flush=True)
        except Exception as e:
            err = getattr(e, "stderr", b"") or b""
            print(f"{vol} 失败：{e} {err.decode(errors='replace')[-800:]}", flush=True)
            failed.append(vol)
            (out / f"{vol}.pdf").unlink(missing_ok=True)
        finally:
            subprocess.run(["git", "worktree", "remove", "--force", str(tree)], cwd=ROOT)
    if failed:
        sys.exit("失败的卷：" + " ".join(failed))


if __name__ == "__main__":
    main()
