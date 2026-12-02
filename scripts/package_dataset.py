"""Bind independent review to exact payloads and build offline review artifacts."""
import ast
import collections
import hashlib
import json
import random
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'datasets/iris-mk0-v0.1'
REPORT=ROOT/'reports/iris-mk0/preparation'
VIEWER=ROOT/'tools/dataset-viewer'
VERSION='iris-mk0-v0.1'
def read(path):return json.loads(path.read_text(encoding='utf-8'))
def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def digest(value):return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def jsonl(path,rows):path.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8')

def main():
    rows=[json.loads(line) for line in (DATA/'scenarios.jsonl').read_text(encoding='utf-8').splitlines()]
    report=read(DATA/'validation_report.json');review=read(REPORT/'independent-review.json')
    judged={r['sample_id']:r for r in review['samples']}
    assert len(rows)==300 and len(judged)==300 and report['structural_status']=='PASS'
    for s in rows:
        record=judged[s['sample_id']]
        assert digest({k:v for k,v in s.items() if k not in review['digest_excluded_fields']})==record['sample_digest'],f"Review is stale: {s['sample_id']}"
        assert record['status']=='PASS',f"Review not passed: {s['sample_id']}"
        s['verification_level']['semantic_review']=record['status']
    for row in report['per_sample']:row['semantic_review']=judged[row['sample_id']]['status']
    report['semantic_review']='PASS';report['independent_review_sha256']=sha(REPORT/'independent-review.json')
    report['cross_split_similarity_review']=review['cross_split_similarity_review']
    report['cross_split_similarity_status']='REVIEWED: different branches; shared atomic tools remain'
    write(DATA/'validation_report.json',report)
    for split in ('train','validation','test'):jsonl(DATA/f'{split}.jsonl',[r for r in rows if r['split']==split])
    jsonl(DATA/'scenarios.jsonl',rows)
    smoke_ids={json.loads(x)['sample_id'] for x in (DATA/'smoke_train.jsonl').read_text(encoding='utf-8').splitlines()}
    jsonl(DATA/'smoke_train.jsonl',[r for r in rows if r['sample_id'] in smoke_ids])
    assert len(smoke_ids)==16 and len({r['category'] for r in rows if r['sample_id'] in smoke_ids})==7
    for split in ('train','validation','test'):
        token_rows=[json.loads(x) for x in (DATA/f'{split}.tokens.jsonl').read_text(encoding='utf-8').splitlines()]
        jsonl(DATA/f'{split}.max1024.tokens.jsonl',[r for r in token_rows if len(r['input_ids'])<=1024])
        if split=='train':jsonl(DATA/'smoke_train.tokens.jsonl',[r for r in token_rows if r['sample_id'] in smoke_ids])
    categories=list(report['categories']);representative=[];showcase=[];rng=random.Random(20261202)
    for category,quota in zip(categories,[5,5,5,5,3,4,3]):
        families={s['scenario_family_id']:s for s in reversed(rows) if s['split']=='train' and s['category']==category and s['language']=='ko'}
        selected=list(families.values());rng.shuffle(selected);representative.extend(selected[:quota]);showcase.extend(selected[:3])
    assert len(representative)==30 and len(showcase)==21
    warning_families={f for c in report['cross_split_similarity_candidates'] for f in c['families']}
    groups={'representative':[s['sample_id'] for s in representative],'showcase':[s['sample_id'] for s in showcase],'warning':[s['sample_id'] for s in rows if s['split']!='test' and s['scenario_family_id'] in warning_families]}
    write(DATA/'review_selection.json',{'method':'seed 20261202; Korean Train rows from distinct families per category','groups':groups,'human_review':'PENDING'})
    lines=['# 카테고리별 실제 생성 데이터 21개','', 'Train에서 카테고리별 서로 다른 family 3개씩 선택했습니다. 모든 도구 결과·승인 이벤트는 합성 fixture입니다. 원본 전체 필드는 Viewer에서 같은 ID로 검색할 수 있습니다.','']
    for s in showcase:
        lines.extend([f"## {s['category']} · {s['sample_id']}",'', '**사용자 요청**',s['messages'][0]['content'],'','**도구 호출 및 합성 결과**',''])
        for m in s['messages'][1:-1]:
            lines.extend(['```json',json.dumps(m.get('tool_calls',json.loads(m['content']) if m['role']=='tool' else m['content']),ensure_ascii=False,indent=2),'```',''])
        if not s['expected_tool_calls']:lines.append('도구 호출 없음.\n')
        lines.extend(['**최종 응답**','```text',s['expected_final_response'],'```','',f"제작 근거: {s['provenance']['kind']} · {s['source_refs'][0]['file']} · {s['token_count']} tokens",''])
    (REPORT/'sample-showcase.md').write_text('\n'.join(lines),encoding='utf-8')
    write(REPORT/'sample-showcase-index.json',[{'id':s['sample_id'],'category':s['category'],'request':s['messages'][0]['content'],'tools':[c['name'] for c in s['expected_tool_calls']],'answer':s['expected_final_response']} for s in showcase])
    tokens=read(DATA/'token_distribution.json')
    for label in ('<=1024','1025-2048','2049-4096','>4096'):tokens['bins'].setdefault(label,0)
    write(DATA/'token_distribution.json',tokens)
    contract_hashes={p.name:sha(p) for p in sorted((ROOT/'contracts').iterdir()) if p.is_file()}
    fingerprint=digest({'version':VERSION,'payload':sha(DATA/'scenarios.jsonl'),'contracts':contract_hashes})
    manifest={'version':VERSION,'source_commit':rows[0]['source_commit'],'contract_sha256':contract_hashes,'dataset_fingerprint':fingerprint,'samples':300,'families':60,'splits':report['split_counts'],'categories':report['categories'],'languages':report['languages'],'provenance':report['provenance'],'tokens':tokens,'verification':{'structure':'PASS','independent_semantic_review':'PASS','isolated_contract_tests':'see reports/iris-mk0/preparation/checks.xml','per_sample_product_execution':'NOT_RUN','training_backend_collation':'NOT_RUN','benchmark_contamination':'bounded source/marker review only'},'user_approval':'PENDING','training_status':'NOT_RUN','state':'WAITING_FOR_DATASET_APPROVAL','files_sha256':{p.name:sha(p) for p in sorted(DATA.iterdir()) if p.is_file() and p.name not in {'manifest.json','manifest.sha256'}}}
    write(DATA/'manifest.json',manifest);(DATA/'manifest.sha256').write_text(sha(DATA/'manifest.json')+'  manifest.json\n',encoding='utf-8')
    meta={**{k:manifest[k] for k in ('version','samples','splits','categories','languages','provenance','verification')},'tokens':tokens['bins'],'fingerprint':fingerprint,'groups':groups,'test_sha256':sha(DATA/'test.jsonl')}
    for name,obj,variable in [('meta.js',meta,'IRIS_META'),('data.js',[s for s in rows if s['split']!='test'],'IRIS_ROWS')]:
        serialized=json.dumps(obj,ensure_ascii=False).replace('<','\\u003c').replace('\u2028','\\u2028').replace('\u2029','\\u2029')
        (VIEWER/name).write_text(f'window.{variable} = '+serialized+';\n',encoding='utf-8')
    print(json.dumps({'status':manifest['state'],'samples':300,'representative':len(representative),'showcase':len(showcase),'fingerprint':fingerprint},ensure_ascii=False))

if __name__=='__main__':main()
