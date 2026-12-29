#!/usr/bin/env python3
"""V0713–V0727 合稿：tools/assemble_v713.py V0713 …

由 .work/<wid>/ 的段文件组装译文与审校记录，登记新专名（只增不改，圣经通行译名不被名表回填覆盖），
汇总 cuts.json 与发布说明。缺段的卷报错退出。
"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import batch
import omissions
import parse_greek
import zh
from common import MANIFEST, ROOT, VOLUMES, parse_parts, read_csv, zh_path

AUTHORS = {
    "Septuaginta": "七十士译本", "Novum Testamentum": "新约", "Didache XII Apostolorum": "十二使徒遗训",
    "Clemens Romanus Et Clementina": "罗马的克莱门及克莱门文献", "Ignatius": "伊格纳提奥斯", "Polycarpus": "波利卡普",
    "Martyrium Polycarpi": "波利卡普殉道记", "Hermas": "赫尔马斯", "Papias": "帕皮亚", "quadratus-apologeta": "护教士夸德拉图斯",
    "Pseudo-Justinus Martyr": "伪游斯丁", "serapion": "塞拉皮翁", "Hermias": "赫尔米亚斯", "Nicomachus": "尼科马科斯",
    "Origenes": "奥利金", "Clemens Alexandrinus": "亚历山大里亚的克莱门", "Plutarchus": "普鲁塔克",
    "Pseudo-Apollodorus": "伪阿波罗多洛斯", "Amphilochius": "安菲洛基乌斯", "Athanasius": "阿塔纳修",
    "athanasius-of-alexandria": "阿塔纳修", "Basilius": "巴西尔",
}
TITLES = {"ogc000809": "克莱门讲道集（托名）"}
CUTS = ROOT / "tools" / "cuts-V0713-V0727.json"


# 合稿时统一的异译（圣经通行译名如哥林多、亚该亚、安提阿保留，不在此列）
VARIANTS = {"米诺斯": "弥诺斯", "珀耳修斯": "珀尔修斯", "珀琉斯": "佩琉斯", "盖亚": "盖娅", "俄利根": "奥利金",
            "凯撒(?!利)": "恺撒", "阿卡迪亚": "阿卡狄亚", "革利免": "克莱门", "耶和华": "主",
            "叙马库斯": "辛马库", "狄奥多提翁": "狄奥多田"}


def unify(t):
    for k, v in VARIANTS.items():
        t = re.sub(k, v, t)
    return t


def seg_files(d, lo, hi, suffix):
    out = []
    for f in d.glob(f"*{suffix}"):
        a, b = map(int, f.name.split(".")[0].split("-"))
        if a >= lo and b <= hi:
            out.append((a, b, f))
    return sorted(out)


def main(vids):
    man = {r["eul_wid"]: r for r in read_csv(MANIFEST)}
    vols = {r["volume"]: r for r in read_csv(VOLUMES)}
    cuts = json.loads(CUTS.read_text()) if CUTS.exists() else []
    for vid in vids:
        parts = parse_parts(vols[vid]["parts"])
        for wid, lo, hi in parts:  # 先查缺段
            have = {n for a, b, _ in seg_files(ROOT / ".work" / wid, lo, hi, ".zh.md") for n in range(a, b + 1)}
            miss = sorted(set(range(lo, hi + 1)) - have)
            if miss:
                raise SystemExit(f"{vid} {wid} 缺 @{miss[0]}…@{miss[-1]}")
        notes, files = [], []
        for wid, lo, hi in parts:
            r, d = man[wid], ROOT / ".work" / wid
            units, metas = [], []
            for a, b, f in seg_files(d, lo, hi, ".zh.md"):
                units += zh.parse(f.read_text(encoding="utf-8"))[1]
                m = d / f"{a}-{b}.meta.json"
                metas.append(json.loads(m.read_text(encoding="utf-8")) if m.exists() else {})
            names = batch.read_names()
            grc = {batch.norm(x["希腊文"]) for x in names}
            zhs = {x["中文"] for x in names}
            for m in metas:
                for n in m.get("new_names", []):
                    g, z = n.get("grc", "").strip(), n.get("zh", "").strip()
                    if g and z and batch.norm(g) not in grc and z not in zhs:
                        names.append({"希腊文": g, "中文": z, "类别": n.get("type", ""),
                                      "来源": n.get("source", "音译"), "首见作品": wid, "异译": ""})
                        grc.add(batch.norm(g)); zhs.add(z)
            batch.write_names(names)
            path = zh_path(r["period"], r["author_slug"], wid)
            if path.exists():  # 跨卷作品：保留另一卷已合的单元
                units += [u for u in zh.load(path)[1] if u[1] < lo or u[0] > hi]
            units.sort()
            title = TITLES.get(wid) or next((m["title_zh"] for m in metas if m.get("title_zh")), r["work_en"])
            if path.exists():
                title = zh.load(path)[0].get("title_zh", title)
            meta = {"eul_wid": wid, "title_zh": title, "author_zh": AUTHORS[r["author_en"]],
                    "source_commit": next(l.split("=", 1)[1] for l in (ROOT / "source.lock").read_text().splitlines()
                                          if l.startswith("ogc_commit="))[:7],
                    "status": "reviewed", "translator": "Claude (AI)", "reviewer": "Claude (AI, 独立审校)"}
            import punct
            units = [(x, y, unify(punct.fix_quotes(t))) for x, y, t in units]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(zh.render(meta, units), encoding="utf-8")
            rv = path.with_name(f"{wid}.review.md")
            text = rv.read_text(encoding="utf-8") if rv.exists() else \
                f"# 审校记录：{meta['author_zh']}《{title}》（{wid}）\n"
            for a, b, f in seg_files(d, lo, hi, ".review.md"):
                head = f"\n## @{a}–{b}（审校）\n"
                if head not in text:
                    body = [l for l in f.read_text(encoding="utf-8").split("\n") if not l.startswith("#")]
                    text += head + "\n".join(body).strip() + "\n"
                    m = d / f"{a}-{b}.meta.json"
                    ds = json.loads(m.read_text(encoding="utf-8")).get("doubts", []) if m.exists() else []
                    if ds:
                        text += "\n翻译时的存疑：\n" + "".join(f"- @{x.get('unit')}：{x.get('note')}\n" for x in ds)
            rv.write_text(text, encoding="utf-8")
            files.append(path)
            for a, b, f in seg_files(d, lo, hi, ".cuts.json"):
                cuts += [c for c in json.loads(f.read_text(encoding="utf-8")) if c not in cuts]
            for x, y, t in units:
                if y < lo or x > hi:
                    continue
                part = omissions.is_partial(t)
                if omissions.is_omitted(t) or part or "〔此处暂缺译文。〕" in t:
                    what = "暂缺译文" if "暂缺译文" in t else ("单元内部分语句从略" if part else "整段从略")
                    ref = f"@{x}" if x == y else f"@{x}–{y}"
                    notes.append(f"- {meta['author_zh']}《{title}》（{wid}）{ref}：{what}")
        note = ROOT / "release-notes" / f"{vid}.md"
        if notes:
            note.write_text("**未翻译部分**：以下各处涉及未成年人、亲属之间或强迫情形的性内容（原文与译文均从略），"
                            "或另有说明，书中原位置注明。\n\n" + "\n".join(notes) + "\n", encoding="utf-8")
        CUTS.write_text(json.dumps(cuts, ensure_ascii=False) + "\n", encoding="utf-8")
        subprocess.run([sys.executable, str(ROOT / "tools/check.py"), *map(str, files)])
        print(vid, "合稿完成", len(files), "部，从略/暂缺", len(notes))


if __name__ == "__main__":
    main(sys.argv[1:])
