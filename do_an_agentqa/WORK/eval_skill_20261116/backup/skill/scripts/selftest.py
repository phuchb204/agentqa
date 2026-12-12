#!/usr/bin/env python3
"""Render the corpus and enforce geometry/text errors plus per-case crossing budgets."""
import argparse
import json
from pathlib import Path
import sys
import time
from vpdraw import build,lint
from vp.quality import diagnostics


def main():
    root=Path(__file__).resolve().parent.parent
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',type=Path,default=root/'examples'/'rendered')
    args=ap.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    results={};bad=0
    for f in sorted((root/'examples').glob('*.json')):
        start=time.perf_counter()
        try:
            spec=json.loads(f.read_text(encoding='utf-8'));c=build(spec)
            report=diagnostics(c)
            hard=[w for w in lint(c) if not w.startswith(('CROSSING:','SHARED:'))]
            report['errors']=hard
            budget=spec.get('quality',{})
            metrics=report['metrics']
            ok=not hard and metrics['crossing_pairs']<=budget.get('max_crossings',0) and metrics['unintentional_overlap_pairs']<=budget.get('max_overlaps',0)
            if metrics['crossing_pairs'] and getattr(c,'line_jump_count',0)<metrics['crossing_pairs']:ok=False
            report['line_jump_count']=getattr(c,'line_jump_count',0)
            report['budget']=budget
            report['status']='ok' if ok else 'PROBLEM'
            (args.out/(f.stem+'.svg')).write_text(c.to_svg(),encoding='utf-8')
            c.to_png(str(args.out/(f.stem+'.png')))
        except Exception as error:
            ok=False;report={'status':'PROBLEM','error':repr(error)}
        report['seconds']=round(time.perf_counter()-start,3)
        results[f.stem]=report;bad+=not ok
        print(report['status'],f.name,json.dumps(report.get('metrics',report.get('error')),ensure_ascii=True),flush=True)
    (args.out/'quality-report.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
    print('%d/%d examples passed'%(len(results)-bad,len(results)))
    return 1 if bad else 0


if __name__=='__main__':sys.exit(main())
