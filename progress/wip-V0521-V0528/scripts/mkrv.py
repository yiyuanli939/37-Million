import sys,subprocess,csv,re
sys.path.insert(0,'tools')
import parse_greek
vol=sys.argv[1]; T=int(sys.argv[2])
v={r['volume']:r for r in csv.DictReader(open('volumes.csv'))}
files=[]
for p in v[vol]['parts'].split(';'):
    w=p.split('@')[0]
    subprocess.run(['python3','tools/review_split.py','split',w,'--words','6000']+(['--from',sys.argv[3]] if len(sys.argv)>3 else [])+(['--to',sys.argv[4]] if len(sys.argv)>4 else []),check=True,capture_output=True)
    src=parse_greek.load(w).units
    for f in open(f'.work/rvqueue-{w}.txt').read().split():
        s,e=map(int,re.search(r'-(\d+)-(\d+)\.md$',f).groups())
        files.append((f,sum(u.words for u in src[s-1:e])))
jobs=[];cur=[];n=0
for f,w in files:
    if cur and n+w>T*1.2: jobs.append((cur,n));cur=[];n=0
    cur.append(f);n+=w
    if n>=T*0.85: jobs.append((cur,n));cur=[];n=0
if cur: jobs.append((cur,n))
for i,(j,n) in enumerate(jobs,1):
    open(f'.work/rvjob-{vol}-{i}.txt','w').write('\n'.join(j)+'\n'); print(i,n,end='; ')
