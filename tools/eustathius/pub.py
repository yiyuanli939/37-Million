import sys,json,re
sys.path.insert(0,'tools'); sys.path.insert(0,'.work')
from fin import vols,ROOT
from common import parse_parts
import zh,omissions
CF=json.loads((ROOT/"tools/cuts-V0664-V0678.json").read_text())
vid=sys.argv[1]; lines=[]
for wid,lo,hi in parse_parts(vols[vid]["parts"]):
    p=next(ROOT.glob(f"texts/6-byzantine/*/{wid}.zh.md")); meta,units=zh.load(p)
    units=[u for u in units if lo<=u[0]<=hi]
    assert units[0][0]==lo and units[-1][1]==hi,(units[0][:2],units[-1][:2])
    name=f"{meta['author_zh']}{meta['title_zh']}（{wid}）"
    tag=lambda x:"、".join(f"@{n}" for n in x)
    whole=[a for a,b,t in units if omissions.is_omitted(t)]
    part=sorted({c[1] for c in CF if c[0]==wid and lo<=c[1]<=hi})
    miss=[a for a,b,t in units if "暂缺译文" in t]
    noted=[a for a,b,t in units if "〔从略〕" in t]
    if set(noted)-set(part): print("有从略记号但无希腊文切取",sorted(set(noted)-set(part)))
    if set(part)-set(noted): print("有切取但译文无从略记号",sorted(set(part)-set(noted)))
    for a,b,t in units:
        if "〔从略〕" in t and not omissions.is_partial(t): print("缺从略注",a)
    if whole: lines.append(f"- {name} {tag(whole)}：整单元从略。")
    if part: lines.append(f"- {name} {tag(part)}：单元内部分语句从略，原文与译文均不收。")
    if miss: lines.append(f"- {name} {tag(miss)}：暂缺译文。")
f=ROOT/"release-notes"/f"{vid}.md"
if lines: f.write_text("未翻译部分说明（涉及未成年人或年龄不明者、亲属之间、强迫或无法同意情形的性内容，不译；书中原位置另有注）：\n"+"\n".join(lines)+"\n")
print(vid,len(lines))
