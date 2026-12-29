import sys; sys.path.insert(0,'tools')
import segments
from common import VOLUMES, read_csv, parse_parts, ROOT
vols={r["volume"]:r for r in read_csv(VOLUMES)}
for vid in [f"V{n:04d}" for n in range(664,679)]:
    jobs=[]
    for wid,lo,hi in parse_parts(vols[vid]["parts"]):
        (ROOT/".work"/wid).mkdir(parents=True,exist_ok=True)
        jobs+=[(wid,s,e,n) for s,e,n in segments.cut(wid,lo,hi,5600)]
    for i,(w,s,e,n) in enumerate(jobs,1):
        (ROOT/".work/jobs"/f"{vid}-{i:02d}.txt").write_text(f"{w} {s}-{e} {n} {ROOT}/.work/{w}/{s}-{e}\n")
    print(vid,len(jobs),max(j[3] for j in jobs),min(j[3] for j in jobs))
