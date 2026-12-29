import sys,json,subprocess,glob,re,pathlib
sys.path.insert(0,'tools')
from common import VOLUMES,read_csv,parse_parts,MANIFEST,zh_path,ROOT
import parse_greek
vols={r["volume"]:r for r in read_csv(VOLUMES)}
T={"xpw-ac":"荷马〈奥德赛〉注","xpw-ad":"荷马〈伊利亚特〉注"}
CF=ROOT/"tools/cuts-V0664-V0678.json"
def jobs(vid):
    return [open(f).read().split() for f in sorted(glob.glob(f".work/jobs/{vid}-*.txt"))]
def add_cuts(items,cuts):
    bad=[]
    for wid,unit,start,end in items:
        t=parse_greek.load(wid).units[unit-1].text
        i=t.find(start); j=t.find(end,i) if i>=0 else -1
        if i<0 or j<0: bad.append((wid,unit,start,end)); continue
        x=[wid,unit,i,j+len(end)]
        if not any(c[0]==wid and c[1]==unit and c[2]<x[3] and x[2]<c[3] for c in cuts): cuts.append(x)
    return bad
def run(vid,review=False):
    cuts=json.loads(CF.read_text()) if CF.exists() else []
    items=[]; wids=[]
    for wid,rng,n,pre in jobs(vid):
        if wid not in wids: wids.append(wid)
        if review:
            f=ROOT/".work"/wid/f"{rng}.rvcuts.json"
            if f.exists(): items+=[c[:4] for c in json.loads(f.read_text())]
        else:
            if not pathlib.Path(pre+".meta.json").exists(): continue
            m=json.load(open(pre+".meta.json"))
            items+=[(wid,c["unit"],c["start"],c["end"]) for c in m.get("cuts",[])]
            for r in [pre+".zh.md"]: assert open(r).read().strip()
    bad=add_cuts(items,cuts)
    CF.write_text(json.dumps(cuts,ensure_ascii=False)+"\n")
    for b in bad: print("切取串对不上",b)
    if not review:
        for wid in wids:
            for cmd in (["names",wid],["assemble",wid,"--title-zh",T[wid],"--author-zh","忒萨洛尼基的欧斯塔提奥斯"]):
                subprocess.run([sys.executable,"tools/batch.py",*cmd],check=True,stdout=subprocess.DEVNULL)
if __name__=="__main__":
    run(sys.argv[1], len(sys.argv)>2)
