import sys,glob
sys.path.insert(0,'tools')
import zh,punct
import pathlib; p=pathlib.Path(glob.glob('texts/6-byzantine/*/xpw-ac.zh.md')[0])
meta,units=zh.load(p); d={u[0]:u for u in units}
for rng in sys.argv[1:]:
    _,u=zh.parse(open(f'.work/xpw-ac/{rng}.zh.md').read())
    for a,b,t in u:
        if d[a][2]!=punct.fix_quotes(t): d[a]=(a,b,punct.fix_quotes(t))
p.write_text(zh.render(meta,[d[k] for k in sorted(d)]))
