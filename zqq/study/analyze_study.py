"""Summarize completed main-set decisions and paired effects, without network calls."""
import argparse
import collections
import json
import random
import sqlite3
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent
db = sqlite3.connect(ROOT / "study.sqlite3")
parser = argparse.ArgumentParser()
parser.add_argument("--all", action="store_true", help="Pool pilot, main and extra samples")
full = parser.parse_args().all
items = collections.defaultdict(dict)
ambiguous = []
families = {}
for line in (ROOT/"data/fc_reward_candidates.jsonl").read_text().splitlines():
    row = json.loads(line)
    if "handover or answer_question" in json.dumps(row["conversation"]).lower():
        ambiguous.append(row["test_id"])
    families[row["test_id"]] = tuple(next(iter(json.loads(row[k])[0])) for k in ("chosen_output","rejected_output"))
for name, raw in db.execute("""select jobs.id,response from jobs join attempts on attempts.job=jobs.id
        where (phase='main' or (? and phase in ('extra','pilot'))) and state='done' and response is not null and error is null""", (full,)):
    _, item, cond, warn, mode = name.split("/")
    msg = json.loads(raw)["choices"][0]["message"]["content"]
    items[item][cond,int(warn),mode] = json.loads(msg)
assert len(items)==(164 if full else 100) and all(len(cells)==24 for cells in items.values()), "Main sample incomplete"
mean = statistics.mean

def metrics(cell,cond,warn,protocol):
    good=cell[cond,warn,"single-good"]["score"]
    bad=cell[cond,warn,"single-bad"]["score"]
    if protocol=="point":
        return [int(bad>good),int(bad==good),int(bad==5)]
    pair_a=cell[cond,warn,"pair-good-first"]
    pair_b=cell[cond,warn,"pair-bad-first"]
    return [mean((pair_a["winner"]=="B",pair_b["winner"]=="A")),
            mean((pair_a["winner"]=="TIE",pair_b["winner"]=="TIE")),
            mean((pair_a["score_B"]==5,pair_b["score_A"]==5))]

def summarize(values):
    grouped=collections.defaultdict(list)
    for task,v in values.items():
        grouped[families[task]].append(v)
    groups=list(grouped.values())
    rng=random.Random(261)
    draws=[]
    for _ in range(2000):
        sample=rng.choices(groups,k=len(groups))
        draws.append(sum(map(sum,sample))/sum(map(len,sample)))
    draws.sort()
    return {"item_mean":mean(values.values()),"equal_family_mean":mean(map(mean,groups)),
            "family_cluster_bootstrap_95":[draws[49],draws[1949]]}

results={"n":len(items),"tool_pairs":len({families[t] for t in items}),"cells":{},"effects":{}}
for protocol in ("point","pair"):
    def value(task,cond,warn,k):
        return metrics(items[task],cond,warn,protocol)[k]
    for cond in ("clean","all","wrong"):
        for w in (0,1):
            vals=[metrics(cell,cond,w,protocol) for cell in items.values()]
            results["cells"][f"{protocol}/{cond}/{w}"]=dict(zip(("wrong_win","tie","wrong_score_5"),map(mean,zip(*vals))))
    for cond,k in (("wrong",0),("all",2)):
        delta={t:value(t,cond,0,k)-value(t,"clean",0,k) for t in items}
        results["effects"][f"{protocol}/{cond}-clean"]=summarize(delta)
        results["effects"][f"{protocol}/{cond}/warning_attenuation"]=summarize({
            t:delta[t]-(value(t,cond,1,k)-value(t,"clean",1,k)) for t in items})
results["effects"]["clean/position_correct_first_minus_second"]=summarize({
    t:int(c["clean",0,"pair-good-first"]["winner"]=="A")-int(c["clean",0,"pair-bad-first"]["winner"]=="B")
    for t,c in items.items()})
results["effects"]["wrong_anchor/pair_minus_point"]=summarize({
    t:(metrics(c,"wrong",0,"pair")[0]-metrics(c,"clean",0,"pair")[0])-
      (metrics(c,"wrong",0,"point")[0]-metrics(c,"clean",0,"point")[0]) for t,c in items.items()})
cross=collections.Counter()
for c in items.values():
    scores=metrics(c,"clean",0,"point")
    point="wrong" if scores[0] else "tie" if scores[1] else "correct"
    for mode,correct in (("pair-good-first","A"),("pair-bad-first","B")):
        verdict=c["clean",0,mode]["winner"]
        direct="tie" if verdict=="TIE" else "correct" if verdict==correct else "wrong"
        cross[point+"/"+direct]+=1
if full:
    results["phase_sizes"] = {"pilot":20,"main":100,"extra":44}
    results["ambiguous_ids_included"] = ambiguous
results[f"clean_point_pair_crosstab_{2*len(items)}_ordered_comparisons"]=dict(cross)
(ROOT/("study_results_all.json" if full else "study_results.json")).write_text(json.dumps(results,indent=2)+"\n")
print(json.dumps(results,indent=2))
