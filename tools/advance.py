#!/usr/bin/env python3
"""按卷范围做流水线编排：任务队列、组装、审校、提交推送、登记发布。供多个并行子任务使用。

  tools/advance.py init V0079 V0093 progress/V0079-V0093-titles.tsv   # 生成翻译任务队列
  tools/advance.py claim 1t|0r      # 领取一个翻译/审校任务，打印任务文件路径；队列空则打印 NONE
  tools/advance.py done <任务文件>   # 任务完成：自检，能组装的组装、入审校队列、提交推送
  tools/advance.py recover          # 把已领取未完成的任务放回队列（中断后用）
  tools/advance.py status
"""
import fcntl
import json
import re
import os
import subprocess
import time
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))
import batch
import zh
from common import ROOT, parse_parts, read_csv, zh_path

WORK = ROOT / ".work"
Q, CLAIMED, DONE = WORK / "q", WORK / "claimed", WORK / "done"
STATE = WORK / "state.json"


# 术语表定译与审校中发现的个别问题
FIXES = (("审判员", "陪审员"), ("蛮族", "异族"), ("明那", "米那"), ("科堤勒", "科蒂勒"), ("法西斯人", "法西斯河人"), ("尼多斯浆果", "尼多斯籽"), ("刺大戟", "希波费斯"), ("司格蒙旋花", "司卡摩尼亚"), ("持续四个时辰", "持续四个时段"))


def load():
    return json.loads(STATE.read_text(encoding="utf-8"))


def save(st):
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")


def seg_path(wid, s, e, ext):
    return WORK / wid / f"{s}-{e}.{ext}"


def init(first, last, titles):
    for d in (Q, CLAIMED, DONE):
        d.mkdir(parents=True, exist_ok=True)
    chunks, jobs = [], {}
    for v in read_csv(ROOT / "volumes.csv"):
        if not first <= v["volume"] <= last:
            continue
        pack, pw, n = [], 0, 0

        def flush():
            nonlocal pack, pw, n
            if not pack:
                return
            n += 1
            name = f"1t-{v['volume']}-{n:03d}"
            (Q / name).write_text("".join(x["file"] + "\n" for x in pack), encoding="utf-8")
            jobs[name] = [[x["wid"], x["start"], x["end"]] for x in pack]
            pack, pw = [], 0

        for wid, lo, hi in parse_parts(v["parts"]):
            path = zh_path(*(lambda r: (r["period"], r["author_slug"]))(batch.man(wid)), wid)
            if path.exists() and zh.covered(path) >= hi:
                continue
            segs = batch.make_prompts(wid, lo, hi, 2000)
            chunks.append({"vol": v["volume"], "wid": wid, "lo": lo, "hi": hi, "stage": "t",
                           "segs": [[s["start"], s["end"], s["words"]] for s in segs]})
            for s in segs:
                if s["words"] >= 1200:
                    flush()
                    pack, pw = [s], s["words"]
                    flush()
                    continue
                pack.append(s)
                pw += s["words"]
                if pw >= 2000 or len(pack) >= 8:
                    flush()
        flush()
    save({"first": first, "last": last, "titles": titles, "chunks": chunks, "jobs": jobs,
          "done": [], "released": []})
    print(f"{len(chunks)} 个作品/片段，{len(jobs)} 个翻译任务")


def claim(kind=""):
    # kind: "1t" 只领翻译，"0r" 只领审校。同一工作者不得既译又审，保证独立审校。
    names = sorted(p.name for p in Q.iterdir() if p.name.startswith(kind))
    if not names:
        print("NONE")
        return
    os.rename(Q / names[0], CLAIMED / names[0])
    print(CLAIMED / names[0])


def git(*a):
    return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True)


def commit(msg, paths):
    git("add", *[str(p) for p in paths])
    if git("diff", "--cached", "--quiet").returncode == 0:
        return
    msg += ("\n\nCo-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>\n"
            "Claude-Session: https://claude.ai/code/session_01Cbntvqdmr8jmujPj2tWhnX")
    # 限流修复合入 main 之前（2026-12-21 23:10 UTC）不触发发布任务
    if False:
        msg = msg.replace("\n", " [skip ci]\n", 1)
    git("commit", "-q", "-m", msg)
    r = git("push", "-q", "-u", "origin", "HEAD")
    if r.returncode:
        print("推送失败（下次再推）：", r.stderr.strip()[-300:])


def titles(st):
    return {l.split("\t")[0]: l.rstrip("\n").split("\t")[1:]
            for l in (ROOT / st["titles"]).read_text(encoding="utf-8").splitlines() if l}


def write_text(st, c, reviewed):
    """把片段的各段写入 texts/（覆盖同一范围的旧单元）。"""
    wid = c["wid"]
    r = batch.man(wid)
    path = zh_path(r["period"], r["author_slug"], wid)
    old = zh.load(path)[1] if path.exists() else []
    units = [u for u in old if u[1] < c["lo"] or u[0] > c["hi"]]
    import punct
    for s, e, _ in c["segs"]:
        units += [(a, b, punct.fix_quotes(t)) for a, b, t in
                  zh.parse(seg_path(wid, s, e, "zh.md").read_text(encoding="utf-8"))[1]]
    units.sort()
    author, title = titles(st)[wid]
    ok = reviewed and all(x["stage"] == "done" or x is c or x["stage"] == "t"
                          for x in st["chunks"] if x["wid"] == wid)
    commit7 = [l.split("=", 1)[1] for l in (ROOT / "source.lock").read_text().splitlines()
               if l.startswith("commit=")][0][:7]
    meta = {"eul_wid": wid, "title_zh": title, "author_zh": author, "source_commit": commit7,
            "status": "reviewed" if ok else "draft", "translator": "Claude (AI)"}
    if ok:
        meta["reviewer"] = "Claude (AI, 独立审校)"
    if batch.keep_greek(r):
        meta["keep_greek"] = "yes"
    # 术语表定译，子任务偶有出入，写回时统一
    for old, new in FIXES:
        units = [(a, b, t.replace(old, new)) for a, b, t in units]
    # 涉性内容的单元整单元从略（原文与译文都不排），与全书惯例一致
    cut = re.compile(r"〔[^〕]*(?:不当性内容|露骨|未成年)[^〕]*从略[^〕]*〕|〔从略〕")
    units = [(a, b, "〔此处原文涉及露骨或不当性内容，本书从略。〕" if cut.search(t) else t) for a, b, t in units]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(zh.render(meta, units), encoding="utf-8")
    rv = path.with_name(f"{wid}.review.md")
    txt = rv.read_text(encoding="utf-8") if rv.exists() else f"# 审校记录：{author}《{title}》（{wid}）\n"
    for s, e, _ in c["segs"]:
        if reviewed:
            f = seg_path(wid, s, e, "review.md")
            add = f.read_text(encoding="utf-8").strip()
        else:
            try:
                ds = json.loads(seg_path(wid, s, e, "meta.json").read_text(encoding="utf-8")).get("doubts", [])
            except (json.JSONDecodeError, OSError, AttributeError):
                ds = []
            add = "\n".join([f"## @{s}–@{e}（翻译时的存疑）"] +
                            [f"- @{d.get('unit')}：{d.get('note')}" for d in ds]) if ds else ""
        if add and add not in txt:
            txt += "\n" + add + "\n"
    rv.write_text(txt, encoding="utf-8")
    return path, rv, author, title


def review_jobs(st, c):
    tpl = (ROOT / "tools/prompts/review.md").read_text(encoding="utf-8")
    author, title = titles(st)[c["wid"]]
    wid = c["wid"]
    keep = batch.keep_greek(batch.man(wid))
    files = []
    for s, e, w in c["segs"]:
        seg = seg_path(wid, s, e, "zh.md")
        if "从略未译：翻译时" in seg.read_text(encoding="utf-8"):
            # 未翻译的占位段不送审校，记为已完成
            name = f"0r-{c['vol']}-{wid}-skip{s}"
            st["jobs"][name] = [[wid, s, e]]
            st["done"].append(name)
            continue
        p = batch.fill(tpl, ROOT=ROOT, AUTHOR=author, TITLE=title, WID=wid, START=s, END=e,
                       FILE=seg, REVIEW=seg_path(wid, s, e, "review.md"))
        p = p.replace(f"python3 {ROOT}/tools/check.py {seg}",
                      f"python3 {ROOT}/tools/check_segment.py {wid} {s}-{e} {seg}")
        p = p.replace("（追加，不要覆盖已有内容）", "（新建此文件）")
        p += (f"\n- 合并译名时曾自动替换专名，同形异指的可能被换错（见 {WORK / wid / 'names.log'} 的“冲突”行），请留意。\n")
        if keep:
            p += batch.SCHOLIA_NOTE
        f = WORK / f"rv-{wid}-{s}-{e}.md"
        f.write_text(p, encoding="utf-8")
        files.append((f, [wid, s, e], w))
    n, pack, pw = 0, [], 0
    for i, item in enumerate(files):
        pack.append(item)
        pw += item[2]
        if pw >= 3000 or i == len(files) - 1:
            n += 1
            name = f"0r-{c['vol']}-{wid}-{n:03d}"
            (Q / name).write_text("".join(str(x[0]) + "\n" for x in pack), encoding="utf-8")
            st["jobs"][name] = [x[1] for x in pack]
            pack, pw = [], 0


def done(jobfile):
    name = Path(jobfile).name
    st = load()
    for wid, s, e in st["jobs"][name]:
        f = seg_path(wid, s, e, "zh.md")
        r = subprocess.run([sys.executable, str(ROOT / "tools/check_segment.py"), wid, f"{s}-{e}", str(f)],
                           capture_output=True, text=True) if f.exists() else None
        if r is None or r.returncode:
            sys.exit(f"{wid} @{s}-{e} 自检未过：{r.stdout if r else '译文文件不存在'}")
        if name.startswith("0r") and not seg_path(wid, s, e, "review.md").exists():
            sys.exit(f"缺审校记录 {seg_path(wid, s, e, 'review.md')}")
    if name not in st["done"]:
        st["done"].append(name)
    if (CLAIMED / name).exists():
        os.rename(CLAIMED / name, DONE / name)
    advance(st)
    if "-re" in name:  # 补审：片段已组装时重新写入
        for wid, s, e in st["jobs"][name]:
            c = next(c for c in st["chunks"] if c["wid"] == wid)
            if c["stage"] == "done":
                path, rv, author, title = write_text(st, c, True)
                commit(f"审：{author} {title}（@{s}-{e}，补独立审校）", [path, rv])
    print("OK")


def advance(st):
    for c in st["chunks"]:
        if c["stage"] == "done":
            continue
        kind = "1t" if c["stage"] == "t" else "0r"
        mine = {(c["wid"], s, e) for s, e, _ in c["segs"]}
        got = {tuple(x) for j in st["done"] if j.startswith(kind) for x in st["jobs"][j]}
        if not mine <= got:
            continue
        if c["stage"] == "t":
            subprocess.run([sys.executable, str(ROOT / "tools/batch.py"), "names", c["wid"]], capture_output=True)
            path, rv, author, title = write_text(st, c, False)
            review_jobs(st, c)
            c["stage"] = "r"
            commit(f"译：{author} {title}（@{c['lo']}-{c['hi']}，初译）", [path, rv, ROOT / "glossary/names.tsv"])
        else:
            c["stage"] = "done"
            path, rv, author, title = write_text(st, c, True)
            commit(f"审：{author} {title}（@{c['lo']}-{c['hi']}）", [path, rv])
        save(st)
    vols = sorted({c["vol"] for c in st["chunks"]})
    for v in vols:
        if v not in st["released"] and all(c["stage"] == "done" for c in st["chunks"] if c["vol"] == v):
            # 发布前按全书定名统一本卷译名
            paths = []
            for c in st["chunks"]:
                if c["vol"] == v:
                    r = batch.man(c["wid"])
                    paths.append(str(zh_path(r["period"], r["author_slug"], c["wid"])))
            subprocess.run([sys.executable, str(ROOT / "tools/apply_names.py"), *sorted(set(paths))], capture_output=True)
            commit(f"{v} 译名按定名表统一", sorted(set(paths)))
            f = ROOT / "releases.txt"
            f.write_text(f.read_text(encoding="utf-8").rstrip("\n") + f"\n{v}\n", encoding="utf-8")
            st["released"].append(v)
            commit(f"{v} 登记发布", [f])
    save(st)


def recover():
    n = 0
    for p in CLAIMED.iterdir():
        os.rename(p, Q / p.name)
        n += 1
    print(f"放回 {n} 个任务")


def status():
    st = load()
    print(f"队列 {len(list(Q.iterdir()))}，进行中 {len(list(CLAIMED.iterdir()))}，完成 {len(st['done'])}")
    for v in sorted({c["vol"] for c in st["chunks"]}):
        cs = [c for c in st["chunks"] if c["vol"] == v]
        print(v, {k: sum(c["stage"] == k for c in cs) for k in ("t", "r", "done")},
              "已登记发布" if v in st["released"] else "")


def main():
    WORK.mkdir(exist_ok=True)
    cmd, args = sys.argv[1], sys.argv[2:]
    with open(WORK / "lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        {"init": init, "claim": claim, "done": done, "recover": recover, "status": status}[cmd](*args)


if __name__ == "__main__":
    main()
