#!/usr/bin/env python3
"""挑选扩充语料并分卷（V0713 起），写 extra_manifest.csv，追加 manifest.csv、volumes.csv。一次性脚本。

  python3 tools/extra_select.py <open-greek-corpus 克隆目录> <Eulogikon grc 目录>

去重：按词的 4 元组（去声调）比对，一部作品有一半以上见于 Eulogikon 或先收的版本即视为重复；
20%–50% 之间的暂缓待核。只收原本用希腊语写成的作品。清单见 omissions/扩充语料缺口清单.md。
"""
import collections
import csv
import glob
import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import parse_greek
from build_manifest import split_points
from common import GROUP_ORDER, MANIFEST, PERIODS, ROOT, VOLUMES, read_csv, write_csv
from extra_source import nwords, read_jsonl, units

OGC, EUL = Path(sys.argv[1]), Path(sys.argv[2])
TARGET, MAX_FILL, SPLIT_OVER, NEW_GROUP_AT = 75_000, 82_500, 110_000, 30_000
GR = re.compile(r"[α-ω]+")

# 七十士只收原本用希腊语写的书卷
LXX_ORIGINAL = ["sapientia-salomonis", "machabaeorum-ii", "machabaeorum-iii", "machabaeorum-iv"]
LXX_UNSURE = {"baruch", "epistula-jeremiae"}
TRANSLATED = {  # slug 片段 -> 理由
    "augustus.res-gestae": "译自拉丁文", "passio-perpetuae": "译自拉丁文", "liber-enoch": "译自亚兰文",
    "acta-thomae": "原文为叙利亚文", "aquila.": "希伯来圣经的希腊译本", "symmachus.": "希伯来圣经的希腊译本",
    "theodotion.": "希伯来圣经的希腊译本", "syntipas.": "译自叙利亚文", "agathange": "译自亚美尼亚文",
}
UNSURE = {"dositheus-magister": "希腊—拉丁双语教材", "horapollo": "自称译自埃及语",
          "vitae-prophetarum": "原文语言有争议", "testamentum-abrahae": "原文语言有争议",
          "joannes-damascenus.vita-barlaam": "据格鲁吉亚文本改编"}
CONTAINER = ["volume-witness", "paratexta", "jacobs-anthologia", "cougny", "dindorf-"]
NT_ORDER = ["evangelium-secundum-matthaeum", "evangelium-secundum-marcum", "evangelium-secundum-lucam",
            "evangelium-secundum-joannem", "acta-apostolorum", "romanos", "corinthios-i", "corinthios-ii",
            "galatas", "ephesios", "philippenses", "colossenses", "thessalonicenses-i", "thessalonicenses-ii",
            "timotheum-i", "timotheum-ii", "titum", "philemonem", "hebraeos", "jacobi", "petri-i", "petri-ii",
            "joannis-i", "joannis-ii", "joannis-iii", "juda", "apocalypsis"]
FATHERS = ["didache", "clemens-romanus-et-clementina.epistula-i-ad", "clemens-romanus-et-clementina.epistula-ii-ad",
           "ignatius-scr-eccl.epistulae-vii", "polycarpus.", "martyrium-polycarpi", "hermas.", "papias.",
           "quadratus-apologeta", "pseudo-justinus-martyr.epistula-ad-diognetum"]
SOURCE_RANK = ["first1k", "perseus", "pta", "byzantium_gr", "cgpg", "dfhg", "saws"]
SUFFIX_GROUP = {"theology": "Christian", "eccl": "Christian", "philosophy": "Philosophy", "history": "History",
                "medicine": "Medicine", "grammar": "Grammar", "lexicography": "Lexicography",
                "rhetoric": "Oratory", "oratory": "Oratory", "comedy": "Comedy", "tragedy": "Drama",
                "poetry": "Poetry", "epic": "Epic", "mathematics": "Mathematics", "biography": "Biography",
                "geography": "Geography", "law": "Law"}


def grams(text):
    s = unicodedata.normalize("NFD", text.lower())
    s = "".join(c for c in s if not unicodedata.combining(c)).replace("ς", "σ").replace("ϲ", "σ")
    w = GR.findall(re.sub(r"-\s*\n\s*", "", s))
    return [hash(tuple(w[i:i + 4])) for i in range(len(w) - 3)]


def period_of(r, auth):
    a = auth.get((r["tlg"] or "").split(".")[0], {})
    y = a.get("floruit") or a.get("death") or (a["birth"] + 40 if "birth" in a else None)
    if y is None:
        return {"cgpg": "Byzantine", "byzantium_gr": "Byzantine", "byzantine_vernacular": "Byzantine"}.get(
            r["source"], "Uncertain")
    for p, end in zip(PERIODS, [-480, -323, -31, 300, 600, 99999]):
        if y < end:
            return p


def group_of(r):
    head = r["slug"].split(".")[0]
    g = SUFFIX_GROUP.get(head.rsplit("-", 1)[-1])
    if g:
        return g
    s = head + " " + r["slug"]
    for key, grp in (("scholia", "Scholia"), ("etymologicum", "Lexicography"), ("lexicon", "Lexicography"),
                     ("septuaginta", "Jewish"), ("catena", "Christian"), ("concilium", "Christian"),
                     ("chrysostom", "Christian"), ("nyssenus", "Christian"), ("nazianzen", "Christian"),
                     ("novum-testamentum", "Christian"), ("hermas", "Christian"), ("didache", "Christian")):
        if key in s:
            return grp
    return {"cgpg": "Christian", "pta": "Christian", "byzantium_gr": "History"}.get(r["source"], "")


def tier(r):
    s = r["slug"]
    if s.startswith("septuaginta."):
        return 0, LXX_ORIGINAL.index(s.split(".", 1)[1])
    if s.startswith("novum-testamentum."):
        name = s.split(".", 1)[1].replace("epistula-pauli-ad-", "").replace("epistula-", "")
        return 1, next(i for i, k in enumerate(NT_ORDER) if name == k or name.startswith(k + "-joannis"))
    for i, k in enumerate(FATHERS):
        if s.startswith(k):
            return 2, i
    if r["source"] == "byzantine_vernacular":
        return 5, 0
    return (3, 0) if r["source"] in SOURCE_RANK else (4, 0)


def held(s):
    if s.startswith("septuaginta."):
        b = s.split(".", 1)[1]
        if b in LXX_UNSURE:
            return "unsure", "原文语言有争议"
        if b not in LXX_ORIGINAL:
            return "translated", "七十士中译自希伯来文或亚兰文"
    for k, why in TRANSLATED.items():
        if k in s:
            return "translated", why
    for k, why in UNSURE.items():
        if k in s:
            return "unsure", why
    if s.startswith("ocr."):
        return "container", "整册未拆分的 OCR"
    if any(k in s for k in CONTAINER):
        return "container", "近代编纂的合集或附录"


def main():
    seen = set()
    for f in sorted(glob.glob(str(EUL / "*.grc.md"))):
        t = Path(f).read_text(encoding="utf-8").split("\n## Text", 1)[-1]
        seen.update(grams(re.sub(r"(?m)^###.*$", "", t)))
    cat = list(csv.DictReader(open(OGC / "data" / "corpus_catalog.tsv", encoding="utf-8"), delimiter="\t"))
    auth = json.load(open(OGC / "data" / "author_authority.json", encoding="utf-8"))
    rank = {s: i for i, s in enumerate(SOURCE_RANK)}
    cat.sort(key=lambda r: (tier(r)[0] if not held(r["slug"]) else 9, rank.get(r["source"], 99), -int(r["tokens"])))
    take, report = [], []
    for r in cat:
        ps = read_jsonl(OGC / "data" / "corpus" / f"{r['slug']}.jsonl")
        us = units(ps)
        words = sum(nwords(t) for _, t in us)
        g = grams("\n".join(t for _, t in ps))
        cov = sum(x in seen for x in g) / len(g) if g else 0
        h = held(r["slug"])
        if cov >= 0.5:
            h = ("dup", "与现有或先收版本重复")
        elif not h and cov >= 0.2 and tier(r)[0] > 2:
            h = ("partial", f"部分重复（{cov:.0%}），待核")
        if not words:
            h = ("empty", "无希腊文")
        if h:
            report.append((h[0], h[1], r["slug"], words))
            continue
        seen.update(g)
        take.append(dict(eul_wid=r["work_id"], slug=r["slug"], source=r["source"], license=r["license"],
                         edition=r["edition"], author_en=r["author"], work_en=r["title"],
                         period={0: "Hellenistic", 1: "Roman", 2: "Roman"}.get(tier(r)[0]) or period_of(r, auth), group=group_of(r), words=words, units=len(us),
                         _t=tier(r), _u=us))
    take.sort(key=lambda w: (w["_t"][0], w["_t"][1] if w["_t"][0] < 3 else 0, PERIODS.index(w["period"]),
                             GROUP_ORDER[w["group"]], w["author_en"].lower(), w["slug"]))

    old_m, old_v = read_csv(MANIFEST), read_csv(VOLUMES)
    old_m = [r for r in old_m if not r["eul_wid"].startswith("ogc")]
    old_v = [v for v in old_v if int(v["volume"][1:]) <= 712]
    vols, cur = [], None

    def new_vol(w):
        nonlocal cur
        cur = dict(period=w["period"], group=w["group"], tier=w["_t"][0], parts=[], words=0)
        vols.append(cur)

    for w in take:
        t = w["_t"][0]
        if cur is None or cur["tier"] != t and (t < 3 or cur["tier"] >= 3):
            new_vol(w)
        elif t >= 3 and (cur["period"] != w["period"] or cur["group"] != w["group"] and cur["words"] >= NEW_GROUP_AT):
            new_vol(w)
        if w["words"] > SPLIT_OVER:
            if cur["words"]:
                new_vol(w)
            us = [parse_greek.Unit(i + 1, l, x, nwords(x)) for i, (l, x) in enumerate(w["_u"])]
            for i, (lo, hi) in enumerate(split_points(us, -(-w["words"] // TARGET))):
                if i:
                    new_vol(w)
                cur["parts"].append((w["eul_wid"], lo, hi))
                cur["words"] += sum(u.words for u in us[lo - 1:hi])
            continue
        if cur["words"] and cur["words"] + w["words"] > MAX_FILL:
            new_vol(w)
        cur["parts"].append((w["eul_wid"], 1, w["units"]))
        cur["words"] += w["words"]

    vol_of = collections.defaultdict(list)
    for i, v in enumerate(vols, 713):
        v["volume"] = f"V{i:04d}"
        for wid, _, _ in v["parts"]:
            vol_of[wid].append(v["volume"])
    fields = list(old_m[0])
    start = max(int(r["order"]) for r in old_m)
    for i, w in enumerate(take, start + 1):
        old_m.append({k: "" for k in fields} | dict(
            order=i, eul_wid=w["eul_wid"], eul_aid="ogc", author_slug=w["slug"].split(".")[0],
            author_en=w["author_en"], work_en=w["work_en"], period=w["period"], group=w["group"],
            words=w["words"], units=w["units"], volumes=";".join(vol_of[w["eul_wid"]])))
    write_csv(MANIFEST, old_m, fields)
    write_csv(VOLUMES, old_v + [dict(volume=v["volume"], period=v["period"], group=v["group"], title="",
              parts=";".join(f"{a}@{b}-{c}" for a, b, c in v["parts"]), words=v["words"]) for v in vols],
              list(old_v[0]))
    write_csv(ROOT / "extra_manifest.csv", [{k: v for k, v in w.items() if not k.startswith("_")} for w in take],
              ["eul_wid", "slug", "source", "license", "edition", "author_en", "work_en", "period", "group",
               "words", "units"])
    write_csv(ROOT / "omissions" / "扩充语料未收.csv",
              [dict(kind=k, reason=why, slug=s, words=n) for k, why, s, n in sorted(report)],
              ["kind", "reason", "slug", "words"])
    s = collections.Counter()
    n = collections.Counter()
    for k, _, _, words in report:
        s[k] += words
        n[k] += 1
    print("收", len(take), sum(w["words"] for w in take), "卷", len(vols))
    for t in range(6):
        v = [x for x in vols if x["tier"] == t]
        if v:
            print("层", t, v[0]["volume"], v[-1]["volume"], sum(x["words"] for x in v))
    print("未收", {k: (n[k], s[k]) for k in n})


if __name__ == "__main__":
    main()
