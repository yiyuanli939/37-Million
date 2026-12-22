import csv,sys,json,re
sys.path.insert(0,'tools')
import batch
v={r['volume']:r for r in csv.DictReader(open('volumes.csv'))}
JOB=int(sys.argv[2])
for vol in sys.argv[1].split(','):
    segs=[]
    for p in v[vol]['parts'].split(';'):
        wid,rg=p.split('@'); lo,hi=map(int,rg.split('-'))
        segs+=batch.make_prompts(wid,lo,hi,2000)
    jobs=[];cur=[];w=0
    for s in segs:
        if cur and w+s['words']>JOB*1.15: jobs.append(cur);cur=[];w=0
        cur.append(s);w+=s['words']
        if w>=JOB*0.85: jobs.append(cur);cur=[];w=0
    if cur: jobs.append(cur)
    for i,j in enumerate(jobs,1):
        f=f'.work/job-{vol}-{i}.txt'
        open(f,'w').write('\n'.join(s['file'] for s in j)+'\n')
        print(f,sum(s['words'] for s in j),' '.join(f"{s['wid']}@{s['start']}-{s['end']}" for s in j))
