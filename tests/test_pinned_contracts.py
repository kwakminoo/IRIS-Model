"""Execute pinned pure contracts in temporary fixtures; never start IRIS services."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace
import pytest
from scripts.extract_contracts import load_definitions

ROOT=Path(__file__).resolve().parents[1]
manifest=json.loads((ROOT/'contracts/source_manifest.json').read_text(encoding='utf-8'))
snapshot=manifest['snapshot_path']
if sys.platform!='win32':snapshot='/mnt/c/'+snapshot[3:].replace('\\','/')
SNAP=Path(snapshot)
policy=load_definitions(SNAP/'iris/system/execution_policy.py','test_pinned_policy')
todo=load_definitions(SNAP/'iris/runtime/turn_todo.py','test_pinned_todo')
ledger=load_definitions(SNAP/'iris/runtime/todo_evidence_ledger.py','test_pinned_ledger',{'COMPLETION_KINDS':todo.COMPLETION_KINDS,'TodoEvidence':todo.TodoEvidence})
files=load_definitions(SNAP/'iris/system/file_patch.py','test_pinned_files',{'check_path_allowed':policy.check_path_allowed})

def test_workspace_traversal_and_symlink(tmp_path):
    workspace=tmp_path/'workspace';workspace.mkdir()
    assert policy.check_path_allowed(workspace,'inside.txt').allowed
    assert not policy.check_path_allowed(workspace,'../outside.txt').allowed
    outside=tmp_path/'outside';outside.mkdir()
    (workspace/'link').symlink_to(outside,target_is_directory=True)
    assert not policy.check_path_allowed(workspace,'link/secret.txt').allowed

def test_approval_cannot_be_forged_or_reused_for_changed_arguments():
    spec=SimpleNamespace(confirm_required=True)
    args={'confirm':True,'content':'original'}
    assert not policy.check_action_approval(spec,args,None).allowed
    assert 'confirm' not in args
    assert not policy.check_action_approval(spec,args,lambda *_:False).allowed
    assert policy.check_action_approval(spec,args,lambda *_:True).allowed
    def mutate(_spec,args):args['content']='changed';return True
    assert not policy.check_action_approval(spec,args,mutate).allowed

def test_evidence_scope_action_and_single_use():
    book=ledger.HostEvidenceLedger()
    proof=book.mint('tool_result','get_state ok call=fixture',session_id='s',item_id='t',action='get_state')
    with pytest.raises(ValueError):book.resolve_token('forged',session_id='s',item_id='t')
    with pytest.raises(ValueError):book.resolve_token(proof.token,session_id='other',item_id='t')
    with pytest.raises(ValueError):book.resolve_token(proof.token,session_id='s',item_id='other')
    with pytest.raises(ValueError):book.verify(proof,session_id='s',item_id='t',expected_action='write_file')
    book.consume(proof,session_id='s',item_id='t',expected_action='get_state')
    with pytest.raises(ValueError):book.resolve_token(proof.token,session_id='s',item_id='t')

def test_file_fixture_partial_read_and_safe_shell(tmp_path):
    import subprocess
    path=tmp_path/'fixture.txt';path.write_text('first\nsecond\n',encoding='utf-8')
    result=files.read_text_range(path,start_line=2,end_line=2)
    assert result['content']=='second\n' and result['total_lines']==2 and not result['truncated']
    cut=files.read_text_range(path,start_line=1,max_bytes=3)
    assert cut['truncated'] and cut['content']=='fir'
    # ponytail: fixed harmless subprocess tests the temporary workspace, not the full IRIS shell adapter.
    proc=subprocess.run([sys.executable,'-c','print("IRIS_FIXTURE")'],cwd=tmp_path,capture_output=True,text=True,check=True)
    assert proc.stdout=='IRIS_FIXTURE\n'

def test_source_snapshot_hashes():
    import hashlib
    assert all(hashlib.sha256((SNAP/entry['path']).read_bytes()).hexdigest()==entry['sha256'] for entry in manifest['files'])
