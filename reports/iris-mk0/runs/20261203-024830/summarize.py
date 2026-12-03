import csv, datetime, hashlib, json, statistics
from pathlib import Path

run=Path(__file__).resolve().parent
gib=1024**3
rows=[]
for p in run.glob('host-resources*.csv'):
    for r in csv.DictReader(p.open(encoding='utf-8-sig')):
        r['time']=datetime.datetime.fromisoformat(r['utc'].replace('Z','+00:00')).timestamp()
        rows.append(r)
rows.sort(key=lambda r:r['time'])

def resources(samples):
    swap=[int(r['wsl_SwapTotal_bytes'])-int(r['wsl_SwapFree_bytes']) for r in samples if r.get('wsl_SwapFree_bytes')]
    return {'samples':len(samples),'max_gpu_used_mib':max(int(r['gpu_used_mib']) for r in samples),
            'min_gpu_free_mib':min(int(r['gpu_free_mib']) for r in samples),
            'max_windows_commit_bytes':max(int(r['committed_bytes']) for r in samples),
            'windows_commit_limit_bytes':max(int(r['commit_limit_bytes']) for r in samples),
            'min_windows_available_bytes':min(int(r['available_bytes']) for r in samples),
            'max_wsl_swap_bytes':max(swap) if swap else None,
            'min_wsl_available_bytes':min(int(r['wsl_MemAvailable_bytes']) for r in samples if r.get('wsl_MemAvailable_bytes')) if swap else None,
            'max_gpu_temp_c':max(int(r['gpu_temp_c']) for r in samples),
            'max_gpu_util_percent':max(int(r['gpu_util_percent']) for r in samples),
            'max_cpu_percent':max(int(r['cpu_percent']) for r in samples),
            'max_disk_bytes_sec':max(int(r['disk_bytes_sec']) for r in samples),
            'max_disk_queue':max(int(r['disk_queue']) for r in samples),
            'max_pagefile_used_mib':max(float(r['pagefile_used_mib']) for r in samples),
            'max_pages_input_sec':max(int(r['pages_input_sec']) for r in samples),
            'max_pages_output_sec':max(int(r['pages_output_sec']) for r in samples),
            'max_oom_counter':max(int(r.get('wsl_oom_kill') or 0) for r in samples)}

summary={'overall':resources(rows),'phases':[],'coverage':{
    'host_start_utc':rows[0]['utc'],'host_end_utc':rows[-1]['utc'],'target_interval_seconds':3,
    'max_observed_interval_seconds':max(b['time']-a['time'] for a,b in zip(rows,rows[1:])),
    'limitations':'WSL continuous sampling began after download. Pre-cleanup is a single snapshot. Short GPU peaks between 3s samples may be missed; PyTorch allocator peaks are separately measured.'}}
for result_path in sorted(run.glob('*/result.json')):
    phase=json.loads(result_path.read_text())
    events=[json.loads(line) for line in (result_path.parent/'events.jsonl').read_text().splitlines()]
    samples=[r for r in rows if events[0]['utc']<=r['time']<=events[-1]['utc']]
    phase['directory']=str(result_path.parent)
    if samples: phase['resources']=resources(samples)
    steps=[e for e in events if e['event']=='optimizer_step']
    micros=[e for e in events if e['event']=='microstep']
    phase['optimizer_events']=len(steps)
    phase['processed_samples_this_process']=len(micros)
    phase['actual_input_tokens']=sum(e['tokens'] for e in micros)
    phase['supervised_tokens']=sum(e['supervised_tokens'] for e in micros)
    phase['padded_tokens']=sum(e['padded_tokens'] for e in steps)
    if steps:
        phase['step_seconds_sum']=sum(e['seconds'] for e in steps)
        phase['step_seconds_median']=statistics.median(e['seconds'] for e in steps)
        phase['input_tokens_per_step_second']=phase['actual_input_tokens']/phase['step_seconds_sum']
        phase['first_step_loss']=steps[0]['loss']; phase['last_step_loss']=steps[-1]['loss']
        phase['max_grad_norm']=max(e['gradient_norm'] for e in steps)
        phase['min_adapter_delta']=min(e['adapter_max_delta'] for e in steps)
        phase['all_updates_finite']=all(e['adapter_max_delta']>0 for e in steps)
    if phase.get('training_seconds'):
        phase['input_tokens_per_training_wall_second']=phase['actual_input_tokens']/phase['training_seconds']
    phase['max_actual_tokens']=max((e['tokens'] for e in micros),default=0)
    stage_stats={}
    for r in samples:
        stage_stats.setdefault(r['stage'],[]).append(r)
    phase['stage_resources']={stage:resources(values) for stage,values in stage_stats.items()}
    summary['phases'].append(phase)
(run/'metrics-summary.json').write_text(json.dumps(summary,indent=2))
print(json.dumps({k:v for k,v in summary.items() if k!='phases'},indent=2))
for phase in summary['phases']:
    print(json.dumps({k:v for k,v in phase.items() if k not in ['resources','stage_resources']},indent=2))
