import subprocess,re
def show(i,f):
    return subprocess.run(['git','show',f':{i}:{f}'],capture_output=True,text=True,check=True).stdout.rstrip('\n').split('\n')
u=subprocess.run(['git','diff','--name-only','--diff-filter=U'],capture_output=True,text=True).stdout.split()
assert set(u)<={'glossary/names.tsv','releases.txt'},u
if 'glossary/names.tsv' in u:
    base,ours,theirs=(show(i,'glossary/names.tsv') for i in (1,2,3))
    bs=set(base); tk={l.split('\t')[0] for l in theirs}
    open('glossary/names.tsv','w').write('\n'.join(theirs+[l for l in ours if l not in bs and l.split('\t')[0] not in tk])+'\n')
if 'releases.txt' in u:
    s=open('releases.txt').read()
    open('releases.txt','w').write(re.sub(r'^(<<<<<<< .*|=======|>>>>>>> .*)\n','',s,flags=re.M))
