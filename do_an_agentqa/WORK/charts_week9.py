from pathlib import Path
import json,shutil
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
W=Path(__file__).resolve().parent;OUT=W/'diagrams/week9';E=W/'research_evidence_week9';E.mkdir(exist_ok=True)
ROOT=Path('D:/WORK/AgentQA/artifacts/research')
bundles={'rq1':'rq1-observation-commandcode-3-1792647085','rq2':'rq2-healing-commandcode-3-1792645698','rq3':'rq3-stability-commandcode-2-1792404305'}
data={}
for rq,name in bundles.items():
    dst=E/name;dst.mkdir(exist_ok=True)
    for fname in ['metrics.json','slot-summary.json','analysis-settings.json','manifest.yaml']:
        src=ROOT/name/fname
        if src.exists():shutil.copy2(src,dst/fname)
    data[rq]=json.loads((dst/'metrics.json').read_text(encoding='utf-8'))
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.unicode_minus':False})
fig,ax=plt.subplots(figsize=(8,4.4));x=np.arange(2)
keys=['agent_llm_hybrid','agent_llm_vision_first'];arms=data['rq1']['arms']
for dx,vals,label,col in [(-.18,[arms[k]['product_pass_rate'] for k in keys],'Sản phẩm đạt','#3d789b'),(.18,[arms[k]['oracle']['success_lower_bound'] for k in keys],'Oracle thành công','#74bdac')]:
    bars=ax.bar(x+dx,vals,width=.36,label=label,color=col)
    ax.bar_label(bars,fmt='%.2f',padding=3)
ax.set_xticks(x,['Hybrid','Vision-first']);ax.set_ylim(0,1);ax.set_ylabel('Tỉ lệ trên 25 slot mỗi nhánh');ax.legend(loc='upper left');ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
fig.text(.5,.025,'Thống kê 5 cặp oracle được lưu riêng; chưa suy ra tương đương trên đủ 50 slot.',ha='center',fontsize=9)
fig.tight_layout(rect=(0,.055,1,1));fig.savefig(OUT/'h3_11_rq1.png',dpi=200);plt.close(fig)

arms=data['rq2']['arms'];keys=['healing_go_llm','heuristic_ranker','jev_cascade','strict_replay'];x=np.arange(4)
fig,ax=plt.subplots(figsize=(8,4.4))
for dx,metric,label,col in [(-.25,'correct_heals','Phục hồi đúng','#2c916b'),(0,'refusals','Từ chối','#dd9944'),(.25,'false_heals','Phục hồi sai','#b55353')]:
    vals=[arms[k]['healing'][metric] for k in keys];bars=ax.bar(x+dx,vals,width=.25,label=label,color=col);ax.bar_label(bars,padding=2)
ax.set_xticks(x,['LLM','Heuristic','Cascade','Strict replay']);ax.set_ylim(0,7.5);ax.set_ylabel('Số lần thử phục hồi');ax.legend(ncol=3,fontsize=9);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
fig.text(.5,.025,'15 slot/nhánh; strict replay không thử phục hồi. Twins: 5/5 mỗi nhánh, tổng 20/20.',ha='center',fontsize=9)
fig.tight_layout(rect=(0,.055,1,1));fig.savefig(OUT/'h3_12_rq2.png',dpi=200);plt.close(fig)

arms=data['rq3']['arms'];keys=['cascade_agent','healing_replay','llm_agent','static_baseline','strict_replay'];x=np.arange(5)
fig,ax=plt.subplots(figsize=(8,4.4))
for dx,vals,label,col in [(-.18,[arms[k]['oracle']['known_true'] for k in keys],'Oracle thành công','#74bdac'),(.18,[round(10*arms[k]['product_pass_rate']) for k in keys],'Sản phẩm đạt','#3d789b')]:
    bars=ax.bar(x+dx,vals,width=.36,label=label,color=col);ax.bar_label(bars,padding=3)
ax.set_xticks(x,['Cascade','Healing replay','LLM','Static','Strict replay']);ax.set_ylim(0,12);ax.set_ylabel('Số slot trên 10 slot mỗi nhánh');ax.legend(ncol=2,fontsize=9);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
fig.text(.5,.025,'Static: 5 false pass / 10 slot. Cascade: oracle 10/10, sản phẩm 0/10 do verdict/gate.',ha='center',fontsize=9)
fig.tight_layout(rect=(0,.055,1,1));fig.savefig(OUT/'h3_13_rq3.png',dpi=200);plt.close(fig)
for fname in ['03_CHUONG_3.md']:
 p=W/fname;s=p.read_text(encoding='utf-8')
 for name in ['h3_11_rq1','h3_12_rq2','h3_13_rq3']:s=s.replace('diagrams/png/'+name+'.png','diagrams/week9/'+name+'.png')
 p.write_text(s,encoding='utf-8')
print('Charts generated from saved metrics; evidence copied.')
