#!/usr/bin/env python3
"""V0893–V0907：合稿、切原文、写发布说明、排版检查、提交、合并 main、排入发布队列、推送。用法：tools/pub893.py <卷>"""
import json, re, shutil, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import ROOT, VOLUMES, MANIFEST, read_csv, parse_parts, zh_path
import zh

TRAILER = ("\n\nCo-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>\n"
           "Claude-Session: https://claude.ai/code/session_01Cbntvqiqgz58ZpmKno3Sy9")
def sh(*c, check=True):
    r = subprocess.run(c, cwd=ROOT, capture_output=True, text=True)
    if check and r.returncode:
        sys.exit(f"失败 {c}\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}")
    return r.stdout

vol = sys.argv[1]
titles = json.loads((ROOT / "tools/titles-V0893-V0907.json").read_text(encoding="utf-8"))
man = {r["eul_wid"]: r for r in read_csv(MANIFEST)}
parts = parse_parts({r["volume"]: r for r in read_csv(VOLUMES)}[vol]["parts"])
omitted = []
for wid, lo, hi in parts:
    d = ROOT / ".work" / wid
    segs = [p for p in d.glob("*.zh.md") if lo <= int(p.name.split("-")[0]) <= hi]
    cover = sorted(u for p in segs for x in zh.parse(p.read_text(encoding="utf-8"))[1] for u in range(x[0], x[1] + 1))
    assert cover == list(range(lo, hi + 1)), (wid, "覆盖不全", set(range(lo, hi + 1)) - set(cover))
    hold = ROOT / ".work/hold" / wid
    hold.mkdir(parents=True, exist_ok=True)
    for p in d.glob("*.*"):
        m = re.match(r"(\d+)-", p.name)
        if m and not lo <= int(m.group(1)) <= hi and p.name.endswith((".zh.md", ".meta.json", ".review.md")):
            shutil.move(str(p), str(hold / p.name))
    sh("python3", "tools/batch.py", "names", wid)
    sh("python3", "tools/batch.py", "assemble", wid, "--title-zh", titles[wid], "--author-zh", "金口约翰", "--status", "reviewed")
    r = man[wid]
    path = zh_path(r["period"], r["author_slug"], wid)
    rv = path.with_name(f"{wid}.review.md")
    with open(rv, "a", encoding="utf-8") as f:
        for p in sorted(d.glob("*.review.md"), key=lambda p: int(p.name.split("-")[0])):
            if lo <= int(p.name.split("-")[0]) <= hi:
                f.write("\n" + p.read_text(encoding="utf-8"))
    print(sh("python3", "tools/check.py", str(path), check=False)[-600:])
    print(sh("python3", "tools/mk_cuts_v893.py", wid)[-600:])
    for x, y, t in zh.load(path)[1]:
        if lo <= x <= hi and "本书从略" in t:
            omitted.append(f"《{titles[wid]}》@{x}" + (f"-{y}" if y != x else ""))
notes = ["未译部分说明：" if omitted else "说明："]
if omitted:
    notes.append("- 下列单元中涉及本书从略范围内性内容的语句未译，对应的希腊原文一并不收（原位置有说明）：" + "、".join(omitted) + "。")
notes.append("- 底本为《希腊教父文库》的 OCR 识别文本，讹损、两栏错行和重复处按文意译出并以〔 〕或注释标示；底本混入的页码、栏号和拉丁文校记未译。")
extra = {"V0899": "- 底本若干处重出或并入他篇（如《论圣殉道主教福卡斯》后半实为《诸圣人颂》，《德罗西斯》篇末重出且结尾似缺），照录照译。",
         "V0897": "- 底本个别篇章混入他篇文字（如《论基督的祈祷》开头），照录照译。",
         "V0898": "- 底本若干篇章混入前后他篇讲道（如《论拉撒路》首篇、《论不可再婚》《论祈祷》《论犹大的出卖》的部分单元），照录照译。",
         "V0896": "- 《论哈拿》@106 起一段内容为大卫与扫罗事，与题名不合（底本如此，照录照译）。",
         "V0895": "- 《驳犹太人》是四世纪安条克的论争讲道，含对犹太人的激烈攻击言辞；本书作为历史文献照原文直译，不代表译者或本项目的立场。"}
if vol in extra:
    notes.append(extra[vol])
(ROOT / "release-notes" / f"{vol}.md").write_text("\n".join(notes) + "\n", encoding="utf-8")
print(sh("python3", "tools/build_volume.py", vol, "--out", f"/tmp/out-{vol}")[-600:])
for wid, lo, hi in parts:
    for p in (ROOT / ".work/hold" / wid).glob("*"):
        shutil.move(str(p), str(ROOT / ".work" / wid / p.name))
    done = ROOT / ".work/done" / wid
    done.mkdir(parents=True, exist_ok=True)
    for p in (ROOT / ".work" / wid).glob("*"):
        m = re.match(r"(\d+)-\d+\.(zh\.md|meta\.json|review\.md)$", p.name)
        if m and lo <= int(m.group(1)) <= hi:
            shutil.move(str(p), str(done / p.name))
sh("git", "add", "texts", "release-notes", "tools", "glossary")
sh("git", "commit", "-qm", f"译：金口约翰（{vol}）{TRAILER}")
sh("git", "fetch", "-q", "origin", "main")
if subprocess.run(["git", "merge", "-q", "--no-edit", "origin/main"], cwd=ROOT, capture_output=True).returncode:
    files = sh("git", "diff", "--name-only", "--diff-filter=U").split()
    bad = [f for f in files if not (f == "releases.txt" or f.startswith("glossary/") and f.endswith(".tsv"))]
    if bad:
        sys.exit(f"需手工解决: {bad}")
    sh("python3", "tools/resolve_union.py", *files)
    sh("git", "commit", "-qm", "合并 main" + TRAILER)
rel = (ROOT / "releases.txt").read_text().split("\n")
if vol not in rel:
    with open(ROOT / "releases.txt", "a") as f:
        f.write(vol + "\n")
assert len((ROOT / "releases.txt").read_text().split()) > 800
sh("git", "add", "releases.txt")
sh("git", "commit", "-qm", f"{vol} 排入发布队列{TRAILER}")
sh("git", "push", "-q", "-u", "origin", "claude/project-thread-1k7lqz")
print(vol, "已推送")
