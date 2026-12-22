import glob
from pathlib import Path
T={'tro-aj':'《和善女神》古注','tro-ak':'神话目录','tro-al':'《波斯人》旧古注','tro-am':'《波斯人》古注','tro-an':'马吉斯特《波斯人》注疏','tro-ao':'《波斯人》页边古注',
'vrw-aa':'格言诗残篇','vrw-ab':'饮宴诗残篇',
'vmw-aa':'《颂歌》一、二提要（古代古注）','vmw-ab':'位置不明的古注残篇','vmw-ac':'小型叙事诗与哀歌古注','vmw-ad':'《赫卡勒》提要','vmw-ae':'《长短格诗》提要','vmw-af':'抒情诗提要','vmw-ag':'《起源》提要','vmw-ah':'《颂歌》二、三古注','vmw-ai':'抒情诗古注','vmw-aj':'《起源》卷一注疏','vmw-ak':'神话提要','vmw-al':'《颂歌》三古注（奥克西林库斯纸草残篇）','vmw-am':'《颂歌》三古注（抄本）','vmw-an':'《赫卡勒》提要（引言）','vmw-ao':'《起源》卷一古注（一）','vmw-ap':'《起源》卷一古注（二）','vmw-aq':'《起源》卷一古注（三）','vmw-ar':'《长短格诗》古注（叙事提要）','vmw-as':'《长短格诗》页边古注','vmw-at':'《起源》古注','vmw-au':'《颂歌》连续古注','vmw-av':'《颂歌》页边古注',
'vky-aa':'德摩斯梯尼古注','vta-aa':'《奥德赛》题记与内容提要','vta-ab':'《奥德赛》1.1–309古注','vta-ac':'《伊利亚特》内容提要','vta-ad':'《奥德赛》古注','vta-ae':'《伊利亚特》古注'}
for f in glob.glob('texts/5-late-antique/*/*.zh.md'):
    w=Path(f).name[:-6]
    if w in T:
        s=Path(f).read_text(encoding='utf-8').split('\n')
        Path(f).write_text('\n'.join(f'title_zh: {T[w]}' if l.startswith('title_zh:') else l for l in s),encoding='utf-8')
