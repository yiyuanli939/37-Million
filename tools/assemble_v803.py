#!/usr/bin/env python3
"""V0803–V0817：按卷合并译名、组装译文（题名取 titles-V0803-V0817.tsv）。用法：tools/assemble_v803.py V0803 ..."""
import subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import ROOT, MANIFEST, VOLUMES, read_csv, parse_parts
AUTHORS = {
    "philotheus-constantinopolitanus": "君士坦丁堡的菲洛泰奥斯", "Photius": "佛提乌",
    "Pseudo-Codinus": "伪科迪诺斯", "Pseudo-Justinus Martyr": "伪查士丁", "Pseudo-Symeon": "伪西缅",
    "Symeon Thessalonicensis": "帖撒罗尼迦的西缅", "theodorus-agallianus": "狄奥多罗·阿加利阿诺斯",
    "Theophanes Continuatus": "续忒奥法涅斯", "Theophylactus Achridensis": "奥赫里德的特奥菲拉克特"}
titles = dict(l.split("\t") for l in (ROOT / "tools/titles-V0803-V0817.tsv").read_text(encoding="utf-8").split("\n") if l)
man = {r["eul_wid"]: r for r in read_csv(MANIFEST)}
for vid in sys.argv[1:]:
    for wid, lo, hi in parse_parts({r["volume"]: r for r in read_csv(VOLUMES)}[vid]["parts"]):
        for cmd in (["names", wid], ["assemble", wid, "--title-zh", titles[wid],
                                      "--author-zh", AUTHORS[man[wid]["author_en"]]]):
            subprocess.run([sys.executable, str(ROOT / "tools/batch.py"), *cmd], check=True)
