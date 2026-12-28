import sys,glob,re
sys.path.insert(0,'tools')
import omissions
for p in glob.glob('texts/6-byzantine/*/xpw-a*.zh.md'):
    out=[]
    for l in open(p).read().split("\n"):
        if l.startswith("> ") and "从略" in l and not omissions.is_partial(l):
            l=l.rstrip()+"（属未成年人或年龄不明、亲属间或性暴力情形）"
        out.append(l)
    open(p,'w').write("\n".join(out))
