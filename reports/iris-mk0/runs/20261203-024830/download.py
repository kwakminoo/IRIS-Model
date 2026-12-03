import hashlib, json, os, time
from pathlib import Path
os.environ['HF_HOME']='/home/kwakmw12/.iris-light/training/huggingface'
from huggingface_hub import HfApi, snapshot_download
run=Path(__file__).resolve().parent
config=json.loads(Path('configs/model.json').read_text())
start=time.time()
info=HfApi().model_info(config['model_id'], revision=config['revision'], files_metadata=True)
assert info.sha == config['revision']
files=[{'name':f.rfilename,'bytes':f.size,'lfs':f.lfs.__dict__ if f.lfs else None} for f in info.siblings]
(run/'model-manifest.json').write_text(json.dumps({'revision':info.sha,'files':files},indent=2))
print(json.dumps({'download_start':start,'total_bytes':sum(f['bytes'] or 0 for f in files)}),flush=True)
folder=snapshot_download(config['model_id'],revision=config['revision'],max_workers=2)
for f in files:
    p=Path(folder)/f['name']
    if f['lfs']:
        h=hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
        assert h == f['lfs']['sha256'], (p,h)
        print(json.dumps({'verified':f['name'],'bytes':p.stat().st_size,'sha256':h}),flush=True)
(run/'download-result.json').write_text(json.dumps({'status':'PASS','path':folder,'seconds':time.time()-start,'revision':info.sha},indent=2))
print('DOWNLOAD PASS',flush=True)
