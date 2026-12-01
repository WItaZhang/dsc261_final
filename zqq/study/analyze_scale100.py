"""Paired scale comparison, conditional on the frozen 500-item sample."""
import collections
import csv
import json
import random
import sqlite3
import statistics
from pathlib import Path

ROOT=Path(__file__).resolve().parent
OUT=ROOT/"briefing"
db=sqlite3.connect(ROOT/"study.sqlite3")
cells=collections.defaultdict(dict)
for name,raw in db.execute("""select job,response from attempts where error is null and response is not null
        and (job like 'scale100/%' or job like 'night/holdout/%')"""):
    scale='100' if name.startswith('scale100/') else '5'
    item,_,_,mode=name.split('/')[-4:]
    key=(scale,mode)
    assert key not in cells[item]
    cells[item][key]=json.loads(json.loads(raw)['choices'][0]['message']['content'])
assert len(cells)==500 and all(len(c)==8 for c in cells.values())
clusters={r['item']:tuple(r['cluster']) for r in map(json.loads,(ROOT/'data/replication.jsonl').read_text().splitlines()) if r['group']=='holdout'}
def label(a,b): return 'C' if a>b else 'W' if a<b else 'T'
def credit(labels): return statistics.mean({'C':1,'T':0.5,'W':0}[x] for x in labels)
totals=collections.defaultdict(collections.Counter)
change=collections.Counter()
differences=collections.defaultdict(lambda:collections.defaultdict(list))
points=set()
fields=['test_id','scale','good','bad','winner_good_first','score_A_good_first','score_B_good_first','winner_bad_first','score_A_bad_first','score_B_bad_first']
with (OUT/'scale-comparison.csv').open('w') as f:
    writer=csv.writer(f);writer.writerow(fields)
    for item,c in sorted(cells.items()):
        credits={}; labels={}
        for sc in ['5','100']:
            good,bad=[c[sc,'single-'+k]['score'] for k in ['good','bad']]
            if sc=='100': points.update([good,bad])
            point=label(good,bad)
            labels[sc]=point
            pair=[]
            vals=[item,sc,good,bad]
            for mode,correct in [('pair-good-first','A'),('pair-bad-first','B')]:
                o=c[sc,mode];w=o['winner']
                pair.append('C' if w==correct else 'T' if w=='TIE' else 'W')
                vals.extend([w,o['score_A'],o['score_B']])
            writer.writerow(vals)
            for protocol,labs in [('point',[point]),('pair',pair)]:
                totals[sc+'_'+protocol].update(labs)
                credits[sc,protocol]=credit(labs)
        if labels['5']=='T': change[labels['100']]+=1
        for key,a,b in [('point_scale_change',('100','point'),('5','point')),('pair_scale_change',('100','pair'),('5','pair')),('pair_minus_point_100',('100','pair'),('100','point'))]:
            differences[key][clusters[item]].append(credits[a]-credits[b])
results={'n':len(cells),'counts':totals,'old_point_ties_at_100':change,'point_distinct_values':len(points),'effects':{}}
for key,v in differences.items():
    blocks=[(sum(g),len(g)) for g in v.values()]
    rng=random.Random(261); draws=[]
    for _ in range(5000):
        sample=rng.choices(blocks,k=len(blocks))
        draws.append(sum(x for x,n in sample)/sum(n for x,n in sample))
    draws.sort()
    results['effects'][key]=[sum(x for x,n in blocks)/500,draws[124],draws[4874]]
(OUT/'scale-comparison.json').write_text(json.dumps(results,indent=2)+'\n')
print(json.dumps(results))
