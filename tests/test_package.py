import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'datasets/iris-mk0-v0.1'

def test_manifest_hashes_and_human_gate():
    m=json.loads((DATA/'manifest.json').read_text(encoding='utf-8'))
    assert m['state']=='WAITING_FOR_DATASET_APPROVAL' and m['user_approval']=='PENDING'
    assert all(hashlib.sha256((DATA/name).read_bytes()).hexdigest()==h for name,h in m['files_sha256'].items())
    assert all(hashlib.sha256((ROOT/'contracts'/name).read_bytes()).hexdigest()==h for name,h in m['contract_sha256'].items())

def test_viewer_holds_test_out_and_renders_as_text():
    viewer=ROOT/'tools/dataset-viewer'
    text=(viewer/'data.js').read_text(encoding='utf-8')
    rows=json.loads(text.removeprefix('window.IRIS_ROWS = ').rstrip(';\n'))
    assert len(rows)==270 and all(r['split']!='test' for r in rows)
    script=(viewer/'viewer.js').read_text(encoding='utf-8')
    assert 'innerHTML' not in script and 'textContent' in script
    assert 'data.js' not in (viewer/'test.html').read_text(encoding='utf-8')

def test_review_selection_and_smoke_are_train_only():
    rows=[json.loads(x) for x in (DATA/'scenarios.jsonl').read_text(encoding='utf-8').splitlines()]
    by_id={s['sample_id']:s for s in rows}
    groups=json.loads((DATA/'review_selection.json').read_text(encoding='utf-8'))['groups']
    for name,size in [('representative',30),('showcase',21)]:
        assert len(groups[name])==size and all(by_id[i]['split']=='train' for i in groups[name])
        assert len({by_id[i]['scenario_family_id'] for i in groups[name]})==size
    smoke=[json.loads(x) for x in (DATA/'smoke_train.tokens.jsonl').read_text(encoding='utf-8').splitlines()]
    assert len(smoke)==16 and len({by_id[s['sample_id']]['category'] for s in smoke})==7
    assert all(len(s['input_ids'])<=1024 and by_id[s['sample_id']]['split']=='train' for s in smoke)
