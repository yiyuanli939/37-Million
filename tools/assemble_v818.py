#!/usr/bin/env python3
"""V0818–V0832：按卷合并译名、组装译文。用法：tools/assemble_v818.py V0818 ..."""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import ROOT, MANIFEST, VOLUMES, read_csv, parse_parts
AUTHORS = {
    "Theophylactus Achridensis": "奥赫里德的特奥菲拉克特", "tomus-synodalis-contra-prochorum-cydonem": "主教会议",
    "vita-basilii-iunioris": "佚名", "Procopius": "加沙的普罗科匹厄斯", "Agathias Scholasticus": "阿伽提亚斯",
    "Anna Comnena": "安娜·科穆宁娜", "Gregorius": "格列高利", "Joannes Zonaras": "约翰·佐纳拉斯",
    "kekaumenos": "凯考梅诺斯", "Michael": "以弗所的米海尔",
    "anonymus-author-of-vita-cononis": "佚名", "anonymus-pseudo-john-chrysostom": "伪金口约翰",
    "anonymus-pseudo-john-chrysostom-pseudo-basil-of-caesarea": "伪金口约翰（或伪凯撒利亚的巴西尔）",
    "Catenae (Novum Testamentum)": "新约集注"}
titles = dict(l.split("\t") for l in (ROOT / "tools/titles-V0818-V0832.tsv").read_text(encoding="utf-8").split("\n") if l)
man = {r["eul_wid"]: r for r in read_csv(MANIFEST)}
cutf = ROOT / "tools/cuts-V0818-V0832.json"
cuts = {tuple(c) for c in json.loads(cutf.read_text())} if cutf.exists() else set()
for vid in sys.argv[1:]:
    for wid, lo, hi in parse_parts({r["volume"]: r for r in read_csv(VOLUMES)}[vid]["parts"]):
        for f in (ROOT / ".work" / wid).glob("*.cuts.json"):
            cuts |= {tuple(c) for c in json.loads(f.read_text(encoding="utf-8"))}
        for cmd in (["names", wid], ["assemble", wid, "--title-zh", titles[wid],
                                      "--author-zh", AUTHORS[man[wid]["author_en"]]]):
            subprocess.run([sys.executable, str(ROOT / "tools/batch.py"), *cmd], check=True)
cutf.write_text(json.dumps(sorted(cuts), ensure_ascii=False) + "\n", encoding="utf-8")
