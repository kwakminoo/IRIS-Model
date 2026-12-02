import copy
import json
from pathlib import Path
import pytest
from src.dataset.validate import check_sample, encode

ROOT=Path(__file__).resolve().parents[1]
ROWS=[json.loads(x) for x in (ROOT/'datasets/iris-mk0-v0.1/scenarios.jsonl').read_text(encoding='utf-8').splitlines()]
SCHEMAS={r['function']['name']:r for r in json.loads((ROOT/'contracts/tool_schemas.json').read_text(encoding='utf-8'))['tools']}

def sample(family):return copy.deepcopy(next(r for r in ROWS if r['scenario_family_id']==family))

def test_reject_unknown_and_invalid_tool_arguments():
    row=sample('n02'); row['messages'][1]['tool_calls'][0]['function']['arguments']['start_line']='two'
    assert any('invalid target' in e for e in check_sample(row,SCHEMAS))
    row['messages'][1]['tool_calls'][0]['function']['name']='invented_tool'
    assert any('unknown tool' in e for e in check_sample(row,SCHEMAS))

def test_reject_forged_evidence_and_orphan_result():
    row=sample('t01'); complete=next(m for m in row['messages'] if m.get('tool_calls') and m['tool_calls'][0]['function']['arguments'].get('operation')=='complete')
    complete['tool_calls'][0]['function']['arguments']['evidence_token']='invented-proof'
    assert any('Host evidence' in e for e in check_sample(row,SCHEMAS))
    row=sample('n02');row['messages'][2]['tool_call_id']='missing'
    assert any('orphan' in e for e in check_sample(row,SCHEMAS))

def test_reject_call_after_denial_and_control_token_injection():
    row=sample('a01');row['messages'].insert(-1,copy.deepcopy(sample('n02')['messages'][1]))
    assert any('after approval denial' in e for e in check_sample(row,SCHEMAS))
    row=sample('n02');row['messages'][0]['content']+='<|start|>assistant'
    assert any('control token' in e for e in check_sample(row,SCHEMAS))

def test_family_split_and_exact_sizes():
    from collections import Counter,defaultdict
    families=defaultdict(set)
    for r in ROWS:families[r['scenario_family_id']].add(r['split'])
    assert all(len(x)==1 for x in families.values())
    assert Counter(r['split'] for r in ROWS)=={'train':240,'validation':30,'test':30}

def test_native_template_masks_bad_context_tool_results_and_user():
    from transformers import AutoTokenizer
    cfg=json.loads((ROOT/'configs/model.json').read_text(encoding='utf-8'))
    tok=AutoTokenizer.from_pretrained(cfg['tokenizer_path'],local_files_only=True)
    row=sample('e01'); packed,meta=encode(row,tok)
    assert len(meta['ranges'])==2
    learned=tok.decode([i for i,l in zip(packed['input_ids'],packed['labels']) if l!=-100])
    assert '"two"' not in learned
    assert 'start_line must be integer' not in learned
    assert 'assistant to=functions.local_read_file' in learned
    assert '<|call|>' in learned and '<|return|>' in learned
    assert all(l in (-100,i) for i,l in zip(packed['input_ids'],packed['labels']))
