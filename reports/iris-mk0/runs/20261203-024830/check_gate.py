import csv, json
from pathlib import Path
run=Path(__file__).resolve().parent
smoke=json.loads(next(run.glob('smoke-*/result.json')).read_text())
maximum=json.loads(next(run.glob('maximum-*/result.json')).read_text())
assert smoke['status']==maximum['status']=='PASS'
assert smoke['initial_adapter_sha256']==maximum['initial_adapter_sha256']
assert (Path(maximum['checkpoint'])/'COMPLETE.json').is_file()
events=[json.loads(line) for line in next(run.glob('maximum-*/events.jsonl')).read_text().splitlines()]
assert max(e['tokens'] for e in events if e['event']=='microstep')==1109
samples=[]
for path in run.glob('host-resources*.csv'):
    samples += [r for r in csv.DictReader(path.open(encoding='utf-8-sig')) if r['stage'].startswith('maximum:')]
assert samples
metrics={'max_commit_fraction':max(float(r['committed_bytes'])/float(r['commit_limit_bytes']) for r in samples),
         'min_available_ram_bytes':min(int(r['available_bytes']) for r in samples),
         'max_wsl_swap_bytes':max(int(r['wsl_SwapTotal_bytes'])-int(r['wsl_SwapFree_bytes']) for r in samples),
         'min_gpu_free_mib':min(int(r['gpu_free_mib']) for r in samples),
         'pagefile_start_mib':float(samples[0]['pagefile_used_mib']),
         'pagefile_end_mib':float(samples[-1]['pagefile_used_mib'])}
assert metrics['max_commit_fraction']<.88
assert metrics['min_available_ram_bytes']>4*1024**3
assert metrics['max_wsl_swap_bytes']==0
assert metrics['min_gpu_free_mib']>=512
assert metrics['pagefile_end_mib']<=metrics['pagefile_start_mib']+128
assert not (run/'STOP_REQUESTED').exists()
assert json.loads((run/'ollama-reload-check.json').read_text())['models']==[]
gate={'status':'PASS','revision':maximum['revision'],'maximum_tokens':1109,'configured_length':1152,
      'smoke_adapter_reused':False,'metrics':metrics,'evidence':maximum['checkpoint']}
(run/'full-training-gate.json').write_text(json.dumps(gate,indent=2))
print(json.dumps(gate,indent=2))
