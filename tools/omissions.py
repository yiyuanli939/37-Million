#!/usr/bin/env python3
"""从略处的统一标记、学者说明和总表。

  tools/omissions.py table [分支…]   汇总各分支的从略处，写 omissions/从略总表.md 和 .tsv
  tools/omissions.py notes V0098     打印某卷发布说明用的从略清单

只处理位置和出处，不读出、不转写任何被从略的内容。
"""
import csv
import io
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import MANIFEST, ROOT, VOLUMES, parse_parts, read_csv, zh_path
import parse_greek
import zh

REASON = ("涉及未成年人、亲属之间或强迫下的性内容，编者选择不复制原文、不翻译；并非原文残缺、辨读困难或漏译。"
          "研究者可据所列出处查阅学术版本")
# V0007 的整段从略（原文与译文都从缺），单元里没有占位行
BLOCKS = {"ajg-aa": [(16517, 17790)]}
# 单元里只删去个别语句的几处（记在各分支 build_volume.py 的切割表里）
CUT_TABLE = re.compile(r"^(?:GREEK_CUTS|SENTENCE_CUTS) = \{\n(.*?)^\}", re.M | re.S)
CUT_KEY = re.compile(r'\("([a-z0-9]+-[a-z0-9]+)", (\d+)\):')


def is_omitted(text):
    """整单元从略的占位行（各批次措辞略有出入）。"""
    return text.startswith("〔此处原") and text.endswith("本书从略。〕") and "\n" not in text


def is_partial(text):
    """单元内部分从略：译者在页下注里说明了原因。"""
    return any(l.startswith("> ") and "从略" in l and re.search("未成年|少年|情色|性行为|性企图|亲属间|乱伦|性暴力|孩童|亲属|少女|死者|性内容|性事|性结合|性关系", l)
               for l in text.split("\n"))


def span(labels):
    if len(labels) == 1274 and labels[0] == "book 1.1.1" and labels[-1] == "book 258":
        return "AP 卷十二全卷（AP 12.1–258；语料编号 book 1.1.1 – book 258）"
    if not labels:
        return ""
    return labels[0] if len(labels) == 1 else f"{labels[0]} – {labels[-1]}"


def units_ref(a, b):
    return f"@{a}" if a == b else f"@{a}–{b}"


def note(author, title, wid, a, b, labels):
    """书中原位置的学者说明。"""
    return (f"〔此处从略。出处：{author}《{title}》，{span(labels)}"
<<<<<<< HEAD
            f"（{'Open Greek Corpus' if wid.startswith('ogc') else 'Eulogikon'} 语料 {wid} {units_ref(a, b)}）。原因：{REASON}。〕")
=======
            f"（{"Open Greek Corpus" if wid.startswith("ogc") else "Eulogikon"} 语料 {wid} {units_ref(a, b)}）。原因：{REASON}。〕")
>>>>>>> origin/main


def volume_lines(works):
    """发布说明用：works = [(作者, 作品, wid, [(起, 止, [标签], 整单元?)])]"""
    out = []
    for author, title, wid, spans in works:
        refs = "；".join(f"{span(l)}（{units_ref(a, b)}{'' if full else '，单元内部分语句'}）"
                        for a, b, l, full in spans)
        out.append(f"- {author}《{title}》（{wid}）：{refs}")
    if not out:
        return ""
    return f"从略处说明（书中原位置另有注）：以下各处{REASON}。\n" + "\n".join(out)


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout


def merge(found):
    """{单元: 整单元?} → 连续区间。"""
    out = []
    for n in sorted(found):
        full = found[n]
        if out and out[-1][1] == n - 1 and out[-1][2] == full:
            out[-1][1] = n
        else:
            out.append([n, n, full])
    return out


def scan(refs):
    found, meta_of, filtered = {}, {}, []
    for ref in refs:
        short = ref.removeprefix("origin/claude/").removeprefix("origin/")
        r = subprocess.run(["git", "grep", "-lE", "从略|未翻译|未收入", ref, "--", "texts/*.zh.md"],
                           cwd=ROOT, capture_output=True, text=True)
        for line in r.stdout.splitlines():
            path = line.split(":", 1)[1]
            wid = Path(path).name.removesuffix(".zh.md")
            meta, units = zh.parse(git("show", f"{ref}:{path}"))
            meta_of.setdefault(wid, meta)
            for a, b, t in units:
                if "内容安全过滤" in t:
                    filtered.append((short, wid, a, b))
                full = is_omitted(t)
                if full or is_partial(t):
                    for n in range(a, b + 1):
                        x = found.setdefault(wid, {}).setdefault(n, [full, set()])
                        x[0] |= full
                        x[1].add(short)
        build = subprocess.run(["git", "show", f"{ref}:tools/build_volume.py"],
                               cwd=ROOT, capture_output=True, text=True).stdout
        for block in CUT_TABLE.findall(build):
            for wid, n in CUT_KEY.findall(block):
                found.setdefault(wid, {}).setdefault(int(n), [False, set()])[1].add(short)
    for wid, blocks in BLOCKS.items():
        for a, b in blocks:
            for n in range(a, b + 1):
                x = found.setdefault(wid, {}).setdefault(n, [True, set()])
                x[0] = True
                x[1].add("main")
    return found, meta_of, filtered


def table(refs):
    found, meta_of, filtered = scan(refs)
    man = {r["eul_wid"]: r for r in read_csv(MANIFEST)}
    vols = [(v["volume"], parse_parts(v["parts"])) for v in read_csv(VOLUMES)]
    lock = dict(l.split("=", 1) for l in (ROOT / "source.lock").read_text().split() if "=" in l)
    subprocess.run([sys.executable, "tools/fetch_source.py", *sorted(found)], cwd=ROOT, check=True,
                   stdout=subprocess.DEVNULL)
    rows = []
    for wid in sorted(found, key=lambda w: int(man[w]["order"])):
        src = parse_greek.load(wid).units
        r, meta = man[wid], meta_of.get(wid, {})
        for a, b, full in merge({n: x[0] for n, x in found[wid].items()}):
            vol = "、".join(v for v, parts in vols if any(w == wid and a <= hi and b >= lo for w, lo, hi in parts))
            branches = sorted(set().union(*(found[wid][n][1] for n in range(a, b + 1))))
            f = parse_greek.path_for(wid)
            path = f.relative_to(parse_greek.SRC if f.is_relative_to(parse_greek.SRC) else ROOT)
            rows.append({"volume": vol, "author": meta.get("author_zh", r["author_en"]), "author_en": r["author_en"],
                         "title": meta.get("title_zh", r["work_en"]), "title_grc": r["work_grc"], "eul_wid": wid,
                         "units": units_ref(a, b), "count": b - a + 1,
                         "citation": span([u.label for u in src[a - 1:b]]),
                         "extent": "整单元" if full else "单元内部分语句", "file": str(path),
                         "branches": " ".join(branches)})
    rows.sort(key=lambda x: (x["volume"], x["eul_wid"], int(re.search(r"\d+", x["units"])[0])))
    out = ROOT / "omissions"
    out.mkdir(exist_ok=True)
    buf = io.StringIO()
    w = csv.DictWriter(buf, list(rows[0]), delimiter="\t", lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    (out / "从略总表.tsv").write_text(buf.getvalue(), encoding="utf-8")
    n_units, n_vols = sum(x["count"] for x in rows), len({x["volume"] for x in rows})
    md = ["# 从略处总表（致古典学研究者）", "",
          f"本书以下各处{REASON}。出处的含义：", "",
          f"- **所据版本**：Eulogikon 开放语料（github.com/eulogikon/ancient-greek-texts），固定提交 `{lock['commit']}`。"
          "语料未注明所据的印本，本书不作推断。",
          "- **行号/编号**：语料中该单元的原标签（如卷.首.行）；`@n` 是单元在语料文件中的顺序号（从 1 起）。",
          "- **语料文件**与仍在进行中的分支见同目录 `从略总表.tsv`。",
          "- 从略以对齐单元为单位，整单元从略时，同单元内的少量无关文字也随之从缺。", "",
          f"共 {len(rows)} 处、{n_units} 个单元，涉及 {n_vols} 卷。翻译仍在进行，本表会随之增补。"]
    last = None
    for x in rows:
        if (x["volume"], x["eul_wid"]) != last:
            if not last or last[0] != x["volume"]:
                md += ["", f"## {x['volume']}"]
            last = (x["volume"], x["eul_wid"])
            md += ["", f"**{x['author']}《{x['title']}》**（{x['author_en']}，{x['title_grc']}；`{x['eul_wid']}`）", ""]
        part = "" if x["extent"] == "整单元" else "，单元内部分语句"
        md.append(f"- {x['citation']}（{x['units']}{part}）")
    (out / "从略总表.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"{len(rows)} 处，{n_units} 单元，{n_vols} 卷")
    for f in filtered:
        print("另需核对（翻译被过滤中止、原文照排）：", *f)


if __name__ == "__main__":
    if sys.argv[1] == "table":
        table(sys.argv[2:] or ["origin/main"])
    elif sys.argv[1] == "notes":
        p = ROOT / "out" / f"{sys.argv[2]}.omissions.txt"
        if p.exists():
            print(p.read_text(encoding="utf-8"))
