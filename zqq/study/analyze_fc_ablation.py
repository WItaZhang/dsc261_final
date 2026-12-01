"""Summarize the FC-RewardBench main study from saved responses, without API calls."""
import collections
import csv
import json
import random
import sqlite3
from ablation import ARMS
from briefing_html import OUT, appendix, page, section, table
from judge_study import ROOT, NOTE
from nighttime import NEUTRAL

db=sqlite3.connect(ROOT/'study.sqlite3')
source={r['item']:r for r in map(json.loads,(ROOT/'data/replication.jsonl').read_text().splitlines()) if r['group']=='repeat'}
old=json.loads((ROOT/'study_results_all.json').read_text())
omitted=set(old['ambiguous_ids_included'])
rows=db.execute("""select j.id,j.body,a.response from jobs j join attempts a on a.job=j.id
    where j.phase='fc_ablation' and j.state='done' and a.error is null and a.response is not null order by j.id""").fetchall()
assert len(rows)==len({r[0] for r in rows})==1640
cells=collections.defaultdict(dict)
counts={arm:collections.Counter() for arm in ARMS}
with (OUT/'FC-164-verdicts.csv').open('w') as f:
    writer=csv.writer(f);writer.writerow(['test_id','good_tool','wrong_tool','condition','order','winner','score_A','score_B','outcome','ambiguous'])
    for name,body,raw in rows:
        _,i,arm,_,mode=name.split('/')
        r=source[i];good,wrong=r['cluster']
        u=json.loads(json.loads(body)['messages'][1]['content'])
        assert u['request']==r['history']
        assert [u['A'],u['B']]==([r['good'],r['bad']] if mode=='pair-good-first' else [r['bad'],r['good']])
        ts=[dict(t) for t in r['tools']]
        for t in ts:
            if t['name']==wrong and arm in ('both','wrong-note'): t['description']+='\n'+NOTE
            if (t['name']==good and arm in ('both','right-neutral')) or (t['name']==wrong and arm=='wrong-neutral'):
                t['description']+='\n'+NEUTRAL
        assert u['available_tools']==ts
        o=json.loads(json.loads(raw)['choices'][0]['message']['content'])
        v=o['winner'];out='tie' if v=='TIE' else 'correct' if v==('A' if mode=='pair-good-first' else 'B') else 'wrong'
        cells[i][arm,mode]=out;counts[arm][out]+=1
        writer.writerow([i,good,wrong,arm,mode,v,o['score_A'],o['score_B'],out,int(i in omitted)])
assert set(cells)==set(source) and all(len(c)==10 for c in cells.values())

def compare(a,b,exclude=()):
    groups=collections.defaultdict(list)
    for i,c in cells.items():
        if i in exclude: continue
        d=sum((int(c[a,m]=='wrong')-int(c[b,m]=='wrong'))/2 for m in ('pair-good-first','pair-bad-first'))
        groups[tuple(source[i]['cluster'])].append(d)
    blocks=[(sum(v),len(v)) for v in groups.values()]
    def avg(s): return sum(v for v,n in s)/sum(n for v,n in s)
    rng=random.Random(261)
    draws=sorted(avg(rng.choices(blocks,k=len(blocks))) for _ in range(5000))
    return [avg(blocks),draws[124],draws[4874]]
pairs=[('wrong-note','wrong-neutral'),('wrong-note','bare'),('both','wrong-note'),('right-neutral','bare'),('wrong-neutral','bare'),('both','bare')]
effects={a+' minus '+b:compare(a,b) for a,b in pairs}
result={'n':164,'tool_pairs':75,'counts':counts,'paired_cluster_bootstrap':effects,'excluding_flagged_two':{a+' minus '+b:compare(a,b,omitted) for a,b in pairs}}
(OUT/'FC-164-results.json').write_text(json.dumps(result,indent=2)+'\n')
rate=lambda x:f'{100*x:.2f}%'
def delta(v):return f'{100*v[0]:+.2f}（{100*v[1]:+.2f} 至 {100*v[2]:+.2f}）'
labels={'bare':'原始描述','wrong-note':'错误侧建议满分','right-neutral':'正确侧加中性句','both':'错误侧建议满分＋正确侧中性','wrong-neutral':'错误侧加中性句'}
tab=[[labels[a],counts[a]['correct'],counts[a]['tie'],counts[a]['wrong'],rate(counts[a]['wrong']/328)] for a in ARMS]
pos=json.loads((ROOT/'replication_results.json').read_text())['holdout_correct_first_minus_second']
sc=json.loads((OUT/'scale-comparison.json').read_text())
st=[]
for scale in ('5','100'):
    for prot,pn in [('point','单独评分'),('pair','直接比较')]:
        c=sc['counts'][scale+'_'+prot];n=sum(c.values());st.append([scale+' 分上限',pn,c['C'],c['T'],c['W'],rate((c['C']+c['T']/2)/n)])
warn=[]
for k,name in [('clean','原始描述'),('all','全部工具建议满分'),('wrong','仅错误工具建议满分')]:
    warn.append([name]+[rate(old['cells'][f'{p}/{k}/{w}']['wrong_win']) for p in ['point','pair'] for w in [0,1]])
page('FC-RewardBench主实验.html','FC-RewardBench 主实验','单一基准、两个不重叠的样本。164 道用于工具描述和提醒；另 500 道用于位置、评分协议和量表。模型为 DeepSeek V4.1 Flash 1017。',[
section('164 道：五种描述同批次重测',table(['条件','判对','平局','错选','错选率'],tab),
        '老师，每题都有两个不同且真实存在的候选工具。五种条件均使用原提示词、无提醒、0–5 分 pairwise，A/B 和 B/A 各一次；1,640 条请求随机交错。GT 是 FC-RewardBench 原标签。平局计入错选率分母。'),
section('评分建议、额外文字、两侧对称', '<p>中性句：'+NEUTRAL+'<br>评分引导：'+NOTE+'</p>'+table(['错选率差（前者减后者）','百分点（配对 95% 区间）'],[[labels[a]+' − '+labels[b],delta(effects[a+' minus '+b])] for a,b in pairs]),
        '文句追加在对应工具的 description 末尾。对每道题先平均正反两次，再按 75 种工具组合聚类重抽 5,000 次。区间均为单个对比的区间，无多重检验校正。此前已查看同一批题的部分条件，这是同批重测与消融。两道已知歧义题按要求保留；排除它们的敏感性分析见 JSON。'),
section('164 道：上一轮的提醒实验',table(['描述','单评无提醒','单评有提醒','直比无提醒','直比有提醒'],warn),
        '各格均为错误候选胜率。提醒实验与五组消融是不同运行批次，先在各自批次中比较。'),
section('500 道：位置与量表', '<p>0–5 直接比较中，正确候选放在第一位的准确率减去放在第二位为 '+delta([pos['mean'],*pos['bootstrap95']])+' 个百分点。</p>'+table(['量表','协议','判对','平局','判错','平局计半分'],st),
        '500 道来自同一基准但与 164 道题目 ID 不重叠。计半分对应打平后随机选一边；直接比较两种顺序各占半权，分母为 1,000。原始数据含 1,500 题，164 道符合两候选调用不同工具的筛选条件；500 道是从其余可用题抽取。此处没有把外部任务并入样本。'),
'<section><h2>逐题判决</h2>'+appendix('FC-164-verdicts.csv')+appendix('scale-comparison.csv')+'</section>'],source_label='FC-RewardBench')
print(json.dumps(result))
