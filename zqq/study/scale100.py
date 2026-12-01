"""Re-evaluate the exact 500 holdout items using a 101-point integer scale."""
import contextlib
import fcntl
import json
import random
import sqlite3
from judge_study import ROOT, RUBRIC, encode, run

def prepare(db):
    old = "Use integer scores from 0 to 5.\n" + RUBRIC
    new = "Use any integer score from 0 to 100, including values between these anchors.\n" + "\n".join(
        str(int(line[0])*20) + line[1:] for line in RUBRIC.splitlines())
    jobs=[]
    for name,body in db.execute("select id,body from jobs where id like 'night/holdout/%' and state='done' order by id"):
        payload=json.loads(body)
        prompt=payload["messages"][0]["content"]
        assert prompt.count(old)==1
        payload["messages"][0]["content"]=prompt.replace(old,new)
        jobs.append((name.replace("night/holdout/","scale100/",1),"scale100",encode(payload)))
    assert len(jobs)==2000
    saved=db.execute("select id,phase,body from jobs where phase='scale100' order by id").fetchall()
    if saved:
        assert saved==sorted(jobs)
    else:
        random.Random(2611121).shuffle(jobs)
        with db:
            db.executemany("insert into jobs(id,phase,body) values(?,?,?)",jobs)

if __name__=="__main__":
    with (ROOT/".study.lock").open("a") as lock, contextlib.closing(sqlite3.connect(ROOT/"study.sqlite3",timeout=20)) as db:
        fcntl.flock(lock,fcntl.LOCK_EX)
        prepare(db)
        run(db,"scale100",workers=32,max_score=100)
