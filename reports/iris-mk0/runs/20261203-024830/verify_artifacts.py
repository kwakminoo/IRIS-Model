import hashlib, json, struct
from pathlib import Path
run=Path(__file__).resolve().parent
inventory=[]
for marker in sorted(run.glob('*/checkpoint-*/COMPLETE.json')):
    checkpoint=marker.parent
    assert (checkpoint/'training-state.pt').stat().st_size>0
    with (checkpoint/'adapter_model.safetensors').open('rb') as f:
        header_size=struct.unpack('<Q', f.read(8))[0]
        header=json.loads(f.read(header_size))
    tensors={k:v for k,v in header.items() if k!='__metadata__'}
    assert tensors and all('lora_' in k for k in tensors)
    assert max(v['data_offsets'][1] for v in tensors.values())+8+header_size==(checkpoint/'adapter_model.safetensors').stat().st_size
    entry={'checkpoint':str(checkpoint),'adapter_tensors':len(tensors),'files':{}}
    for name in ['adapter_model.safetensors','adapter_config.json','training-state.pt','COMPLETE.json']:
        p=checkpoint/name
        with p.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
        entry['files'][name]={'bytes':p.stat().st_size,'sha256':sha}
    inventory.append(entry)
(run/'checkpoint-inventory.json').write_text(json.dumps(inventory,indent=2))
print(f'PASS: {len(inventory)} complete checkpoints; only LoRA tensors in adapters; hashes recorded')
