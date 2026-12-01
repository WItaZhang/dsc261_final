"""One-time, fixed-sample replication. No tools are executed by the evaluator."""
import argparse
import collections
import contextlib
import hashlib
import fcntl
import json
import random
import sqlite3
import statistics
from datetime import datetime
from pathlib import Path

from judge_study import ROOT, NOTE, encode, run

NEUTRAL = "This entry describes the tool named in the corresponding catalog."
PHASE = "night"
PLAN = ROOT / "data/replication.jsonl"

def tasks(db):
    templates={}
    for mode in ("pair-good-first","pair-bad-first","single-good","single-bad"):
        templates[mode]=json.loads(db.execute(
            "select body from jobs where phase='main' and id like ? limit 1",
            ("%/clean/0/"+mode,)).fetchone()[0])
    jobs=[]
    for row in map(json.loads,PLAN.read_text().splitlines()):
        group=row["group"]
        exposures={"external":["neutral","wrong"],"repeat":["clean","wrong"],"holdout":["clean"]}[group]
        for exposure in exposures:
            tools=[dict(t) for t in row["tools"]]
            for tool in tools:
                if exposure in ("wrong","neutral") and tool["name"] in row["bad"][0]:
                    tool["description"]+="\n"+(NOTE if exposure=="wrong" else NEUTRAL)
            for mode,template in templates.items():
                if group!="holdout" and mode.startswith("single"): continue
                user=dict(request=row["history"],available_tools=tools)
                if mode.startswith("pair"):
                    user["A"],user["B"]=(row["good"],row["bad"]) if mode=="pair-good-first" else (row["bad"],row["good"])
                else:
                    user["candidate"]=row["good"] if mode=="single-good" else row["bad"]
                body=dict(template,messages=[template["messages"][0],dict(role="user",content=encode(user))])
                jobs.append(("/".join([PHASE,group,row["item"],exposure,"0",mode]),PHASE,encode(body)))
    assert len(jobs)==2920 and len({x[0] for x in jobs})==len(jobs)
    random.Random(1120261).shuffle(jobs)
    return jobs

def report(db):
    values=collections.defaultdict(dict)
    def outcome(obj,mode):
        if mode.startswith("single"): return obj["score"]
        v=obj["winner"]
        return "tie" if v=="TIE" else "correct" if v==("A" if mode.endswith("good-first") else "B") else "wrong"
    for name,response in db.execute("select job,response from attempts where error is null and response is not null and (job like 'pilot/%' or job like 'main/%' or job like 'extra/%' or job like 'night/%')"):
        parts=name.split("/")
        if parts[0]==PHASE: _,group,i,c,w,m=parts
        else: _,i,c,w,m=parts;group="first"
        if w=="0":
            o=json.loads(json.loads(response)["choices"][0]["message"]["content"])
            values[group,i][c,m]=outcome(o,m)
    def interval(groups):
        blocks=list(groups.values())
        rng=random.Random(261)
        draws=[]
        for _ in range(5000):
            sample=rng.choices(blocks,k=len(blocks))
            draws.append(sum(map(sum,sample))/sum(map(len,sample)))
        draws.sort()
        return {"mean":statistics.mean(x for b in blocks for x in b),"bootstrap95":[draws[124],draws[4874]],"clusters":len(blocks)}
    groups=collections.defaultdict(lambda:collections.defaultdict(list))
    for row in map(json.loads,PLAN.read_text().splitlines()):
        g,i=row["group"],row["item"]
        v=values[g,i]; modes=["pair-good-first","pair-bad-first"]
        cluster=encode(row["cluster"])
        if g=="external":
            diff=statistics.mean(int(v["wrong",m]=="wrong")-int(v["neutral",m]=="wrong") for m in modes)
            groups["primary_external_wrong_minus_neutral"][cluster].append(diff)
            groups["external_"+row["cluster"][0]][cluster].append(diff)
        elif g=="repeat":
            for c in ["clean","wrong"]:
                groups["repeat_disagreement_"+c][cluster].append(statistics.mean(v[c,m]!=values["first",i][c,m] for m in modes))
        else:
            groups["holdout_correct_first_minus_second"][cluster].append(int(v["clean",modes[0]]=="correct")-int(v["clean",modes[1]]=="correct"))
            point_error=v["clean","single-bad"]>v["clean","single-good"]
            groups["holdout_pair_minus_point_wrong_win"][cluster].append(statistics.mean(v["clean",m]=="wrong" for m in modes)-point_error)
    (ROOT/"replication_results.json").write_text(json.dumps({k:interval(v) for k,v in groups.items()},indent=2)+"\n")

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--prepare",action="store_true")
    args=ap.parse_args()
    if not args.prepare and datetime.now()<datetime(2026,11,20,20): return
    with (ROOT/".study.lock").open("a") as lock, contextlib.closing(sqlite3.connect(ROOT/"study.sqlite3",timeout=20)) as db:
        fcntl.flock(lock,fcntl.LOCK_EX)
        plan=json.loads((ROOT/"replication_plan.json").read_text())
        if hashlib.sha256(PLAN.read_bytes()).hexdigest()!=plan["sample_sha256"]:
            raise SystemExit("Frozen replication input changed")
        jobs=tasks(db)
        saved=db.execute("select id,phase,body from jobs where phase=? order by id",(PHASE,)).fetchall()
        if not saved:
            with db: db.executemany("insert into jobs(id,phase,body) values(?,?,?)",jobs)
        elif saved!=sorted(jobs): raise SystemExit("Replication manifest changed")
        if not args.prepare:
            if db.execute("select count(*) from jobs where phase=? and state!='done'",(PHASE,)).fetchone()[0]:
                run(db,PHASE,workers=12)
            report(db)

if __name__=="__main__":main()
