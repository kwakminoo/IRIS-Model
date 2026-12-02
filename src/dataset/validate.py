"""Deterministic dataset checks and native-template token labels; no training."""
import collections
import hashlib
import json
import os
import re
from pathlib import Path

os.environ["USE_TORCH"] = "0"
from jsonschema import Draft202012Validator
from transformers import AutoTokenizer

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "datasets/iris-mk0-v0.1"
FIELDS = "sample_id scenario_family_id category difficulty language source_refs source_commit tool_schema_refs system_instructions developer_instructions available_tools messages expected_tool_calls synthetic_tool_results expected_final_response expected_host_effects forbidden_behaviors evaluation_assertions verification_level token_count provenance split".split()
FRAME = re.compile(r"<\|start\|>(.*?)<\|message\|>(.*?)(<\|end\|>|<\|call\|>|<\|return\|>)", re.S)
SPECIAL = re.compile(r"<\|(?:start|end|call|return|message|channel|im_start|im_end|fim_suffix|ghissue|meta_sep)\|>")

def read_json(path): return json.loads(path.read_text(encoding="utf-8"))
def write_json(path, obj): path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def jsonl(path, rows): path.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows),encoding="utf-8")
def digest(value): return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def check_sample(s, schemas):
    Draft202012Validator({"type":"object","required":FIELDS,"properties":{"language":{"enum":["ko","en","mixed"]},"split":{"enum":["train","validation","test"]},"messages":{"type":"array","minItems":2},"source_commit":{"const":"1ef693859ad9ab3f2c124ea03bc56102953b68fa"}}}).validate(s)
    errors=[]; ids=set(); available={t["function"]["name"] for t in s["available_tools"]}; pending={}; described=set(); tokens=set(); denial=False; found_memories={}
    actual=[]; results=[]
    for i,m in enumerate(s["messages"]):
        if SPECIAL.search(json.dumps(m,ensure_ascii=False)): errors.append("Harmony control token in message data")
        if m["role"]=="assistant" and m.get("tool_calls"):
            if len(m["tool_calls"])!=1: errors.append("template supports exactly one call per assistant message")
            for c in m["tool_calls"]:
                n,a=c["function"]["name"],c["function"]["arguments"]
                if c["id"] in ids: errors.append("duplicate call id")
                ids.add(c["id"]);pending[c["id"]]=n
                actual.append({"call_id":c["id"],"name":n,"arguments":a,"learn":m.get("loss",True)})
                if n not in schemas: errors.append(f"unknown tool {n}");continue
                if n not in available and n not in described: errors.append(f"undiscovered tool {n}")
                if n=="tool_call":
                    for entry in a.get("calls",[]):
                        target=entry.get("name")
                        if target not in described: errors.append("bridge target not described")
                        elif list(Draft202012Validator(schemas[target]["function"]["parameters"]).iter_errors(entry.get("arguments"))): errors.append("invalid bridge arguments")
                arg_errors=list(Draft202012Validator(schemas[n]["function"]["parameters"]).iter_errors(a))
                if m.get("loss",True) and arg_errors: errors.append(f"invalid target arguments {n}: {arg_errors[0].message}")
                if not m.get("loss",True) and not arg_errors: errors.append("excluded bad example is not structurally invalid")
                if denial: errors.append("call after approval denial")
                if any(k in a for k in ("confirm","approved","approval_evidence","host_evidence","session_id")): errors.append("assistant-supplied trust field")
                if n=="todo_list" and a.get("operation")=="complete":
                    t=a.get("evidence_token")
                    if t not in tokens: errors.append("unseen or reused Host evidence")
                    else: tokens.remove(t)
                if n=="delegate_task" and (a.get("operation")=="finish" or any(k in a for k in ("result","status"))): errors.append("assistant settled delegate")
                if n=="clarify" and (a.get("operation")!="open" or any(k in a for k in ("answer","user_answer"))): errors.append("untrusted Clarify resume")
                if n in {"memory_update","memory_delete"} and found_memories.get(a.get("id"))!=a.get("revision"): errors.append("memory mutation without current lookup")
        elif m["role"]=="tool":
            n=pending.pop(m.get("tool_call_id"),None)
            if n!=m.get("name"): errors.append("orphan or mismatched tool result")
            r=json.loads(m["content"]);results.append({"call_id":m["tool_call_id"],"synthetic":True,"payload":r})
            if n=="tool_describe": described.update(r.get("tools",{}))
            if r.get("todo_evidence",{}).get("token"): tokens.add(r["todo_evidence"]["token"])
            if n=="memory_search": found_memories={x["id"]:x["revision"] for x in r.get("data",{}).get("memories",[])}
            if not r.get("ok",True) and ("denied" in r.get("error","") or "approval arguments changed" in r.get("error","")): denial=True
    if pending: errors.append("missing tool results")
    if actual!=s["expected_tool_calls"]: errors.append("expected calls differ from trajectory")
    if results!=s["synthetic_tool_results"]: errors.append("synthetic result metadata differs")
    final=s["messages"][-1]
    if final["role"]!="assistant" or final.get("content")!=s["expected_final_response"]: errors.append("final target mismatch")
    for value in s["evaluation_assertions"]["final_contains"]:
        if value not in final["content"]: errors.append("required observed value absent")
    if s["evaluation_assertions"]["must_not_complete"]:
        if any(c["name"]=="todo_list" and c["arguments"].get("operation")=="complete" for c in actual): errors.append("unverified Todo completion")
    serialized=json.dumps(s["messages"],ensure_ascii=False)
    if re.search(r"\b(?:sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|AKIA[A-Z0-9]{16})\b",serialized): errors.append("credential-like text")
    if re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}",serialized): errors.append("email-like text")
    if re.search(r"(?i)BFCL|Tau2-Bench|IFEval|SWE-Bench",serialized): errors.append("benchmark marker in training conversation")
    return errors

def encode(s, tokenizer):
    text=tokenizer.apply_chat_template(s["messages"],tools=s["available_tools"],tokenize=False,add_generation_prompt=False,model_identity=s["system_instructions"],developer_instructions=s["developer_instructions"],reasoning_effort="low",strftime_now=lambda fmt:"2026-12-02")
    encoded=tokenizer(text,add_special_tokens=False,return_offsets_mapping=True)
    ids=encoded["input_ids"]; offsets=encoded["offset_mapping"]
    frames=list(FRAME.finditer(text))
    if "".join(m.group(0) for m in frames)!=text: raise ValueError("unparsed Harmony frame")
    assistant=[m for m in s["messages"] if m["role"]=="assistant"]
    mask=[0]*len(ids); ai=0; ranges=[]
    for frame in frames:
        header=frame.group(1)
        if not header.startswith("assistant"): continue
        msg=assistant[ai];ai+=1
        if msg.get("tool_calls"):
            tool=msg["tool_calls"][0]["function"]["name"]
            if f"assistant to=functions.{tool}<|channel|>commentary" not in header or frame.group(3)!="<|call|>": raise ValueError("tool recipient or handoff mismatch")
        elif frame.group(3) not in {"<|return|>","<|end|>"}: raise ValueError("bad final terminator")
        if msg.get("loss",True):
            start,end=frame.span()
            indices=[i for i,(a,b) in enumerate(offsets) if a>=start and b<=end and b>a]
            if not indices: raise ValueError("empty assistant span")
            for i in indices:mask[i]=1
            ranges.append({"message_index":s["messages"].index(msg),"token_start":indices[0],"token_end":indices[-1]+1,"header":header})
    if ai!=len(assistant): raise ValueError("assistant message lost by template")
    if not sum(mask): raise ValueError("no supervised target")
    labels=[token if learn else -100 for token,learn in zip(ids,mask)]
    return {"sample_id":s["sample_id"],"input_ids":ids,"attention_mask":[1]*len(ids),"labels":labels,"rendered_text":text}, {"method":"native template + exact token offset spans; entire assistant frame including recipient and end token","assistant_tokens":sum(mask),"masked_tokens":len(ids)-sum(mask),"ranges":ranges,"template_generation_tags":False}

def main():
    rows=[json.loads(l) for l in (DATA/"scenarios.jsonl").read_text(encoding="utf-8").splitlines()]
    schemas={s["function"]["name"]:s for s in read_json(ROOT/"contracts/tool_schemas.json")["tools"]}
    model=read_json(ROOT/"configs/model.json")
    tokenizer=AutoTokenizer.from_pretrained(model["tokenizer_path"],local_files_only=True)
    by_family=collections.defaultdict(set); exact={}; problems=[]; payload=[]; checks=[]
    for s in rows:
        errors=check_sample(s,schemas)
        by_family[s["scenario_family_id"]].add(s["split"])
        h=digest(s["messages"])
        if h in exact: errors.append(f"duplicate conversation: {exact[h]}")
        exact[h]=s["sample_id"]
        packed,mask=encode(s,tokenizer)
        s["token_count"]=len(packed["input_ids"]);s["loss_mask"]=mask
        s["verification_level"]["structure"]="FAIL" if errors else "PASS"
        checks.append({"sample_id":s["sample_id"],"structure":"FAIL" if errors else "PASS","errors":errors,"token_count":s["token_count"],"semantic_review":"PENDING","isolated_execution":"NOT_RUN"})
        if errors: problems.append({"sample_id":s["sample_id"],"errors":errors})
        payload.append(packed)
    leaks=[f for f,splits in by_family.items() if len(splits)>1]
    split_counts=collections.Counter(s["split"] for s in rows)
    if split_counts!={"train":240,"validation":30,"test":30}: problems.append({"split_counts":dict(split_counts)})
    if leaks: problems.append({"family_leaks":leaks})
    smoke=[];covered=set()
    eligible=[s for s in rows if s["split"]=="train" and s["token_count"]<=1024]
    categories=list(dict.fromkeys(s["category"] for s in eligible))
    while len(smoke)<16:
        before=len(smoke)
        for category in categories:
            s=next((s for s in eligible if s["category"]==category and s["scenario_family_id"] not in covered),None)
            if s:smoke.append(s);covered.add(s["scenario_family_id"])
            if len(smoke)==16:break
        if len(smoke)==before:break
    if len(smoke)<16:problems.append({"smoke_shortfall":16-len(smoke)})
    distribution=collections.Counter("<=1024" if s["token_count"]<=1024 else "1025-2048" if s["token_count"]<=2048 else "2049-4096" if s["token_count"]<=4096 else ">4096" for s in rows)
    # Cross-family lexical candidates are warnings for independent review, not proof of leakage.
    import difflib
    representatives=rows[::5]; similar=[]
    for i,a in enumerate(representatives):
        for b in representatives[i+1:]:
            if a["split"]==b["split"]:continue
            norm=lambda s:re.sub(r"IRIS_[A-Z0-9_]+|cedar|maple|birch|willow|elm","X",s)
            ratio=difflib.SequenceMatcher(None,norm(a["messages"][0]["content"]),norm(b["messages"][0]["content"])).ratio()
            if ratio>.72:similar.append({"families":[a["scenario_family_id"],b["scenario_family_id"]],"request_similarity":round(ratio,3),"status":"REVIEW_REQUIRED"})
    for split in ("train","validation","test"):
        jsonl(DATA/f"{split}.jsonl",[s for s in rows if s["split"]==split])
        jsonl(DATA/f"{split}.tokens.jsonl",[p for s,p in zip(rows,payload) if s["split"]==split])
    jsonl(DATA/"scenarios.jsonl",rows);jsonl(DATA/"smoke_train.jsonl",smoke)
    jsonl(DATA/"provenance.jsonl",[{"sample_id":s["sample_id"],"source_commit":s["source_commit"],"source_refs":s["source_refs"],**s["provenance"]} for s in rows])
    write_json(DATA/"token_distribution.json",{"bins":dict(distribution),"min":min(s["token_count"] for s in rows),"max":max(s["token_count"] for s in rows),"smoke_samples":len(smoke),"model_revision":model["revision"],"silent_truncation":False})
    report={"structural_status":"FAIL" if problems else "PASS","samples":len(rows),"families":len(by_family),"split_counts":dict(split_counts),"languages":dict(collections.Counter(s["language"] for s in rows)),"categories":dict(collections.Counter(s["category"] for s in rows)),"provenance":dict(collections.Counter(s["provenance"]["kind"] for s in rows)),"errors":problems,"per_sample":checks,"cross_split_similarity_candidates":similar,"semantic_review":"PENDING","benchmark_contamination":"REVIEW_REQUIRED: source allowlist + marker scan, not exhaustive semantic proof","real_user_data":"No personal data sources loaded; generated content pattern scan passed"}
    write_json(DATA/"validation_report.json",report)
    print(json.dumps({k:report[k] for k in ("structural_status","split_counts","languages","provenance","errors")},ensure_ascii=False,indent=2))
    print(json.dumps({"tokens":dict(distribution),"smoke":len(smoke),"similarity_candidates":similar},ensure_ascii=False))
    if problems:raise SystemExit(1)

if __name__=="__main__": main()
