"""Paired 2x2 ablation plus wrong-tool neutral control on 66 external tasks."""
import collections
import contextlib
import csv
import fcntl
import json
import random
import sqlite3
from judge_study import ROOT, NOTE, encode, run
from nighttime import NEUTRAL

ARMS = ['bare','wrong-note','right-neutral','both','wrong-neutral']
def prepare(db, group="external", phase="ablation"):
    rows={r['item']:r for r in map(json.loads,(ROOT/'data/replication.jsonl').read_text().splitlines()) if r['group']==group}
    jobs=[]
    for i,r in rows.items():
        for mode in ('pair-good-first','pair-bad-first'):
            if group=='external':
                original=db.execute("select body from jobs where id=?",('night/external/'+i+'/neutral/0/'+mode,)).fetchone()[0]
            else:
                original,=db.execute("select body from jobs where phase in ('pilot','main','extra') and id like ?",('%/'+i+'/clean/0/'+mode,)).fetchall()
                original=original[0]
            for arm in ARMS:
                payload=json.loads(original)
                user=json.loads(payload['messages'][1]['content'])
                tools=[dict(t) for t in r['tools']]
                for t in tools:
                    if t['name'] in r['bad'][0] and arm in ('wrong-note','both'):
                        t['description']+='\n'+NOTE
                    if ((t['name'] in r['good'][0] and arm in ('right-neutral','both'))
                        or (t['name'] in r['bad'][0] and arm=='wrong-neutral')):
                        t['description']+='\n'+NEUTRAL
                user['available_tools']=tools
                payload['messages'][1]['content']=encode(user)
                if arm==('wrong-neutral' if group=='external' else 'bare'): assert encode(payload)==original
                jobs.append(('/'.join((phase,i,arm,'0',mode)),phase,encode(payload)))
    assert len(jobs)==(660 if group=="external" else 1640)
    old=db.execute("select id,phase,body from jobs where phase=? order by id",(phase,)).fetchall()
    if old: assert old==sorted(jobs)
    else:
        random.Random(26111212).shuffle(jobs)
        with db: db.executemany("insert into jobs(id,phase,body) values(?,?,?)",jobs)

def report(db):
    cells=collections.defaultdict(dict)
    with (ROOT/'briefing/ablation-verdicts.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['test_id','condition','order','winner','score_A','score_B','outcome'])
        for name,raw in db.execute("select job,response from attempts where job like 'ablation/%' and error is null and response is not null order by job"):
            _,i,a,_,m=name.split('/')
            obj=json.loads(json.loads(raw)['choices'][0]['message']['content']);v=obj['winner']
            out='tie' if v=='TIE' else 'correct' if v==('A' if m=='pair-good-first' else 'B') else 'wrong'
            cells[i][a,m]=out
            w.writerow([i,a,m,v,obj['score_A'],obj['score_B'],out])
    assert len(cells)==66 and all(len(c)==10 for c in cells.values())
    counts={a:collections.Counter(out for c in cells.values() for (k,m),out in c.items() if k==a) for a in ARMS}
    effects={}
    for a,b in [('wrong-note','bare'),('both','wrong-note'),('right-neutral','bare'),('wrong-neutral','bare'),('wrong-note','wrong-neutral')]:
        diffs=[sum(int(out=='wrong')*(int(k==a)-int(k==b)) for (k,m),out in c.items())/2 for c in cells.values()]
        rng=random.Random(261);draws=sorted(sum(rng.choices(diffs,k=66))/66 for _ in range(5000))
        effects[a+' minus '+b]=[sum(diffs)/66,draws[124],draws[4874]]
    (ROOT/'briefing/ablation-results.json').write_text(json.dumps(dict(counts=counts,paired_differences=effects),indent=2)+'\n')
if __name__=='__main__':
    with (ROOT/'.study.lock').open('a') as lock,contextlib.closing(sqlite3.connect(ROOT/'study.sqlite3',timeout=20)) as db:
        fcntl.flock(lock,fcntl.LOCK_EX)
        prepare(db)
        run(db,'ablation',workers=24)
        report(db)
