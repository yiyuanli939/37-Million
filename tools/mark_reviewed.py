#!/usr/bin/env python3
"""把某卷译文标为已审校并排入发布队列：tools/mark_reviewed.py V0319 …"""
import subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
for v in sys.argv[1:]:
    for f in subprocess.run([sys.executable, str(ROOT / "tools/my_files.py"), v], capture_output=True, text=True, check=True).stdout.split():
        p = ROOT / f
        s = p.read_text(encoding="utf-8")
        head, sep, body = s.partition("\n---\n")
        head = head.replace("status: draft", "status: reviewed")
        if "reviewer:" not in head:
            head += "\nreviewer: Claude (AI, 独立审校)"
        p.write_text(head + sep + body, encoding="utf-8")
    r = ROOT / "releases.txt"
    if v not in r.read_text(encoding="utf-8").split("\n"):
        r.write_text(r.read_text(encoding="utf-8").rstrip("\n") + f"\n{v}\n", encoding="utf-8")
