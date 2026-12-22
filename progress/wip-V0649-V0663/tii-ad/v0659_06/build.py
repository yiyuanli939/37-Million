import re,sys
sys.path.insert(0,'/home/claude/37-Million/tools')
import parse_greek
src=parse_greek.load('tii-ad').units
lines=open('tr.txt').read().split('\n')
ents=[]
for l in lines:
    m=re.match(r'(\d{5})\|(.*)$',l)
    if m: ents.append([int(m[1]),[m[2]]])
    elif l.strip(): ents[-1][1].append(l)
ents.sort()
out=[]
D=str.maketrans('٠١٢٣٤٥٦٧٨٩','0123456789')
raw=open('/home/claude/37-Million/.work/tii-ad/src_06.txt').read()
U={int(m[1]):m[2].strip() for m in re.finditer(r'^@(\d+) \[[^\]]*\]\n(.*?)(?=\n\n@|\Z)',raw,re.M|re.S)}
assert ents[0][0]==11524
for i,(a,t) in enumerate(ents):
    b=ents[i+1][0]-1 if i+1<len(ents) else 13330
    if '{n}' in t[0]:
        toks=[w for k in range(a,b+1) for w in U[k].split() if re.fullmatch(r'\[?[٠-٩⸎]+\]?',w)]
        assert toks,a
        t[0]=t[0].replace('{n}',' '.join(toks).translate(D))
    out.append(f"### @{a}" + (f"-{b}" if b>a else "") + "\n" + '\n'.join(t))
open('/home/claude/37-Million/.work/tii-ad/11524-13330.zh.md','w').write('\n\n'.join(out)+'\n')
# 核对：纯数字表列中遗漏的阿拉伯数字
for i,(a,t) in enumerate(ents):
    b=ents[i+1][0]-1 if i+1<len(ents) else 13330
    s=' '.join(U[k] for k in range(a,b+1))
    if re.search('[٠-٩]',s):
        for d in re.findall('[٠-٩]+',s):
            if d.translate(D) not in re.findall(r'\d+',t[0]): print('缺数',a,d)
        rest=[w for w in s.split() if not re.fullmatch(r'\[?[٠-٩⸎]+\]?',w)]
        print(a,b,' '.join(rest),'=>',t[0])
