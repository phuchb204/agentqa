from pathlib import Path
from collections import defaultdict,Counter
import json,shutil,hashlib
W=Path(__file__).resolve().parent
root=Path('D:/WORK/AgentQA/artifacts/research');dest=W/'research_evidence_week9'
allout={}
for name in ['rq1-observation-commandcode-3-1792647085','rq2-healing-commandcode-3-1792645698','rq3-stability-commandcode-2-1792404305']:
    src=root/name;dst=dest/name
    for fname in ['slots.jsonl','manifest.json','integrity.json','metric-definitions.json']:shutil.copy2(src/fname,dst/fname)
    slots=[json.loads(x) for x in (dst/'slots.jsonl').read_text(encoding='utf-8').splitlines()]
    metrics=json.loads((dst/'metrics.json').read_text(encoding='utf-8'))
    groups=defaultdict(list)
    for slot in slots:groups[slot['arm_id']].append(slot)
    arms={}
    for arm,items in groups.items():
        counters=Counter()
        for slot in items:counters.update((slot.get('oracle') or {}).get('counters') or {})
        passed=sum(s['product']['verdict']=='passed' and s['product'].get('gate') in [None,'passed'] for s in items)
        known=sum(s['oracle'].get('task_outcome')=='true' for s in items)
        calls=sum(s['usage']['calls'] for s in items)
        twins=[s for s in items if 'twins' in s['case_key']]
        unique={(s['case_key'],s.get('variant_token') or '-',str(s.get('data_row') or '-')) for s in items}
        arms[arm]={'slots':len(items),'product_passed':passed,'oracle_true':known,'calls':calls,'healing':{k:counters[k] for k in ['attempts_total','correct_heals','refusals','false_heals']},'twins_slots':len(twins),'twins_gate':dict(Counter(s['product'].get('gate') for s in twins)),'unique_analysis_keys':len(unique)}
        m=metrics['arms'][arm]
        assert passed==round(m['product_pass_rate']*len(items))
        assert known==m['oracle']['known_true']
        assert calls==m['usage']['calls']
        for key in ['correct_heals','refusals','false_heals']:assert counters[key]==m['healing'][key]
    allout[name]={'arms':arms,'slots_sha256':hashlib.sha256((dst/'slots.jsonl').read_bytes()).hexdigest(),'status_counts':dict(Counter(s['status'] for s in slots))}
(W/'audit_week9/bundle_recount.json').write_text(json.dumps(allout,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(allout,ensure_ascii=True,indent=2))
