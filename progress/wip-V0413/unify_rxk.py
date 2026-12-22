import sys,glob,re,unicodedata
sys.path.insert(0,'tools')
import parse_greek,zh
def plain(s): return ''.join(c for c in unicodedata.normalize('NFD',s) if not unicodedata.combining(c)).lower()
src={u.seq:plain(u.text) for u in parse_greek.load('rxk-aa').units}
R=[('帕莱奥洛戈斯','帕列奥列格'),('巴列奥略','帕列奥列格'),('狄杜摩泰孔','狄迪莫蒂霍'),('狄迪摩泰孔','狄迪莫蒂霍'),('狄狄摩泰孔','狄迪莫蒂霍'),('迪迪莫忒孔','狄迪莫蒂霍'),('大统领','大统帅'),('首席司马','首席御马官'),('首席马政官','首席御马官'),('赫瑞莱斯','赫雷利斯'),('赫雷利亚','赫雷利斯'),('阿萨内斯','阿桑'),('克拉尔','克拉勒斯')]
n=0
for f in glob.glob('.work/rxk-aa/*.zh.md')+glob.glob('.work/rxk-aa/rv/*.zh.md'):
    s=open(f).read()
    parts=re.split(r'(?m)^(?=### @)',s)
    for i,p in enumerate(parts):
        q=p
        for a,b in R: q=q.replace(a,b)
        m=re.match(r'### @(\d+)(?:-(\d+))?',q)
        if m:
            g=' '.join(src[k] for k in range(int(m[1]),int(m[2] or m[1])+1))
            if 'δομεστικ' in g and not re.search(r'μεγ\w* (δε )?(\w+ )?δου[κξ]',g): q=q.replace('大都督','大统帅').replace('大统军','大统帅')
        n+=q!=p; parts[i]=q
    open(f,'w').write(''.join(parts))
print(n)
