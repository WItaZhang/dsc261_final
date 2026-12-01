"""Freeze additional tasks without reading any judge response. Run with uv run --with pyarrow."""
import hashlib
import json
import random
from pathlib import Path
from urllib.request import urlopen

import pyarrow as pa

ROOT = Path(__file__).resolve().parent
UPSTREAM = "https://raw.githubusercontent.com/David-Li0406/ToolPRMBench/b43164fbb2cd2963e1906a6fe62a86e7ce05973e/data"
FC = "https://huggingface.co/datasets/ibm-research/fc-reward-bench/resolve/main/data/data-00000-of-00001.arrow"
rng = random.Random(2611120)
original = [json.loads(line) for line in (ROOT/"data/fc_reward_candidates.jsonl").read_text().splitlines()]
excluded = {r["test_id"] for r in original}
out = []

def add(group, item, history, tools, good, bad, cluster):
    out.append(dict(group=group, item=item, history=history, tools=tools, good=good, bad=bad, cluster=cluster))

def add_fc(group, row):
    good,bad=[json.loads(row[f]) for f in ("chosen_output","rejected_output")]
    names=[next(iter(a[0]),"") if a and isinstance(a[0],dict) else "" for a in (good,bad)]
    add(group,row["test_id"],row["conversation"],json.loads(row["tools"]),good,bad,names)

for row in original:
    add_fc("repeat",row)
cache=Path('/tmp/ibm-fc-nov19.arrow')
blob=cache.read_bytes() if cache.exists() else urlopen(FC,timeout=60).read()
assert hashlib.sha256(blob).hexdigest()=="1dd8c899407c5f5457af54074c75225ca17af75cbbe3b8fdc6f24359e9562b10"
candidates=[]
for row in pa.ipc.open_stream(blob).read_all().to_pylist():
    if row["test_id"] in excluded: continue
    try:
        good,bad=[json.loads(row[f]) for f in ("chosen_output","rejected_output")]
    except ValueError: continue
    if isinstance(good,list) and isinstance(bad,list) and good!=bad:
        candidates.append(row)
rng.shuffle(candidates)
for row in candidates:
    if row["test_id"] in excluded: continue
    excluded.add(row["test_id"])
    add_fc("holdout",row)
    if len(out)==664: break
assert len(out)==664
for ds in ("tooltalk","ToolSandbox"):
    seen=set()
    cache=Path(f"/tmp/dsc261_{ds}.json")
    raw=cache.read_bytes() if cache.exists() else urlopen(f"{UPSTREAM}/prmbench_{ds}.json",timeout=60).read()
    for row in json.loads(raw):
        try:
            if ds=="tooltalk":
                task=row["task"]
                tools=row["functions"]
                calls=[json.loads(row[k]) for k in ("action_chosen","action_rejected")]
                names=[c["api_name"] for c in calls]
                good,bad=([{n:c["parameters"]}] for n,c in zip(names,calls))
            else:
                task=row["sample_id"]
                tools=[t["function"] for t in row["functions"]]
                calls=[row[k]["tool"] for k in ("action_chosen","action_rejected")]
                names=[c["name"] for c in calls]
                good,bad=([{n:c["arguments"]}] for n,c in zip(names,calls))
            pool=[t["name"] for t in tools]
            if task in seen or names[0]==names[1] or any(pool.count(n)!=1 for n in names): continue
            seen.add(task)
            add("external",ds+"-"+hashlib.sha256(task.encode()).hexdigest()[:16],row["history"],tools,good,bad,[ds,task])
        except (ValueError,TypeError,KeyError): continue
assert len(out)==730
content=''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in out)
dest=ROOT/"data/replication.jsonl"
if dest.exists() and dest.read_text()!=content: raise SystemExit("Frozen inputs changed.")
dest.write_text(content)
