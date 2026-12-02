"use strict";
const meta=window.IRIS_META, readonly=document.body.dataset.readonly==="true";
let rows=window.IRIS_ROWS||[], filtered=[], index=0, reviews=Object.create(null), dirty=false;
const $=id=>document.getElementById(id), statusNames={unreviewed:"미검토",approved:"승인",changes_requested:"수정 요청",excluded:"제외"};
const make=(tag,text,parent)=>{const node=document.createElement(tag);node.textContent=text;parent.append(node);return node;};
const pretty=value=>typeof value==="string"?value:JSON.stringify(value,null,2);
function block(label,value,expanded=false){const box=document.createElement("details");box.open=expanded;make("summary",label,box);make("pre",pretty(value),box);$("detail").append(box);}
function notice(text){$("notice").textContent=text;}
function stats(){
  if(readonly)return;
  $("stats").replaceChildren();
  const counts=Object.values(reviews).reduce((out,r)=>(out[r.decision]=(out[r.decision]||0)+1,out),{});
  for(const [label,value] of Object.entries({"데이터셋":`${meta.version} · ${meta.samples}개 / 60 families`,"Split":meta.splits,"카테고리":meta.categories,"언어":meta.languages,"제작 근거":meta.provenance,"토큰 길이":meta.tokens,"검증":meta.verification,"현재 검토":{...counts,unreviewed:rows.length-Object.values(reviews).filter(r=>r.decision!=="unreviewed").length}})){
    const cell=make("div","",$("stats"));cell.className="stat";make("strong",label,cell);make("div",pretty(value),cell).style.whiteSpace="pre-wrap";
  }
}
function filter(){
  const previous=filtered[index]?.sample_id;
  filtered=rows.filter(s=>{
    if(readonly)return true;
    const query=$("search").value.toLocaleLowerCase(), decision=reviews[s.sample_id]?.decision||"unreviewed", group=$("group").value;
    return (!query||`${s.sample_id} ${s.category} ${s.messages[0].content}`.toLocaleLowerCase().includes(query))&&(!$("category").value||s.category===$("category").value)&&(!$("language").value||s.language===$("language").value)&&(!$("validation").value||Object.values(s.verification_level).includes($("validation").value))&&(!$("review-filter").value||decision===$("review-filter").value)&&(!group||meta.groups[group].includes(s.sample_id));
  });
  index=Math.max(0,filtered.findIndex(s=>s.sample_id===previous));$("sample").replaceChildren();
  for(const s of filtered){const option=make("option",`${s.sample_id} · ${s.category} · ${s.language}`,$("sample"));option.value=s.sample_id;}
  render();
}
function render(){
  $("detail").replaceChildren();const s=filtered[index];
  $("previous").disabled=index<=0;$("next").disabled=index>=filtered.length-1;$("position").textContent=filtered.length?`${index+1} / ${filtered.length}`:"0 / 0";
  if(!readonly)$("review-editor").hidden=!s;
  if(!s){make("p","조건에 맞는 데이터가 없습니다.",$("detail"));return;}
  $("sample").value=s.sample_id;make("h2",s.sample_id,$("detail"));
  make("p",`${s.category} · ${s.split} · ${s.language} · ${s.token_count} tokens · family ${s.scenario_family_id}`,$("detail"));
  block("사용자 요청",s.messages[0].content,true);
  const trajectory=document.createElement("details");trajectory.open=true;make("summary","도구 호출 → 합성 결과 → 최종 응답",trajectory);
  s.messages.slice(1).forEach(m=>{const box=make("div","",trajectory);box.className="message";make("strong",`${m.role}${m.name?" · "+m.name:""}${m.loss===false?" · 학습 대상 제외":""}`,box);make("pre",m.tool_calls?pretty(m.tool_calls):m.content,box);});$("detail").append(trajectory);
  block("시스템 및 개발자 지시",{system:s.system_instructions,developer:s.developer_instructions,provenance:s.prompt_provenance});
  block("사용 가능 / 지연 도구 스키마",{available:s.available_tools,deferred:s.deferred_tools});
  block("성공 판정·예상 효과·금지 행동",{assertions:s.evaluation_assertions,effects:s.expected_host_effects,forbidden:s.forbidden_behaviors,host_events:s.synthetic_host_events});
  block("소스 및 제작 근거",{commit:s.source_commit,refs:s.source_refs,provenance:s.provenance});
  block("검증 및 Loss Mask",{verification:s.verification_level,tokens:s.token_count,loss_mask:s.loss_mask},true);
  if(!readonly){$("decision").value=reviews[s.sample_id]?.decision||"unreviewed";$("notes").value=reviews[s.sample_id]?.notes||"";}
}
function edit(){const s=filtered[index];if(!s||readonly)return;const decision=$("decision").value,notes=$("notes").value;reviews[s.sample_id]={decision,notes};dirty=true;stats();notice("미저장 · 검토 결과 내보내기를 눌러 파일로 보관하세요.");}
$("previous").onclick=()=>{if(index>0){index--;render();}};$("next").onclick=()=>{if(index<filtered.length-1){index++;render();}};
$("sample").onchange=()=>{index=filtered.findIndex(s=>s.sample_id===$("sample").value);render();};
if(readonly){
  $("test-file").onchange=async event=>{
    try{const file=event.target.files[0];if(!file)return;const bytes=await file.arrayBuffer();const hash=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),v=>v.toString(16).padStart(2,"0")).join("");if(hash!==meta.test_sha256)throw Error("고정된 test.jsonl의 해시와 다릅니다.");const loaded=new TextDecoder().decode(bytes).trim().split(/\r?\n/).map(JSON.parse);if(loaded.length!==30||loaded.some(s=>s.split!=="test"))throw Error("Test 데이터 구성이 다릅니다.");rows=loaded;filter();notice("해시 검증 통과 · Test 30개 읽기 전용");}catch(error){rows=[];filter();notice(error.message);}
  };
}else{
  for(const category of Object.keys(meta.categories))make("option",category,$("category"));
  for(const id of ["search","category","language","validation","review-filter","group"])$(id).addEventListener(id==="search"?"input":"change",filter);
  $("decision").onchange=edit;$("notes").oninput=edit;
  $("export").onclick=()=>{const payload={dataset_version:meta.version,dataset_fingerprint:meta.fingerprint,scope:"train_validation",exported_at:new Date().toISOString(),training_authorized:false,decisions:reviews};const url=URL.createObjectURL(new Blob([JSON.stringify(payload,null,2)],{type:"application/json"}));const link=make("a","",document.body);link.href=url;link.download="review_results.json";link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);dirty=false;notice("내보내기를 요청했습니다. 다운로드된 review_results.json 파일을 확인하세요.");};
  $("import").onchange=async event=>{try{const file=event.target.files[0];if(!file)return;const incoming=JSON.parse(await file.text());if(incoming.dataset_version!==meta.version||incoming.dataset_fingerprint!==meta.fingerprint||incoming.scope!=="train_validation"||incoming.training_authorized!==false)throw Error("데이터셋 버전·해시·범위가 일치하지 않습니다.");const ids=new Set(rows.map(s=>s.sample_id)), valid=Object.keys(statusNames),decisions=incoming.decisions;if(!decisions||Array.isArray(decisions)||typeof decisions!=="object")throw Error("잘못된 검토 형식입니다.");for(const [id,value] of Object.entries(decisions)){if(!ids.has(id)||!value||!valid.includes(value.decision)||typeof value.notes!=="string")throw Error("알 수 없는 샘플 또는 잘못된 판정입니다.");if(reviews[id]&&JSON.stringify(reviews[id])!==JSON.stringify(value))throw Error("현재 기록과 충돌합니다. 먼저 내보낸 뒤 새로 연 화면에서 가져오세요.");}reviews=Object.assign(Object.create(null),reviews,decisions);dirty=true;stats();filter();notice("기록을 불러왔습니다. 합친 결과는 다시 내보내기로 보관하세요.");}catch(error){notice(error.message);}};
  window.addEventListener("beforeunload",event=>{if(dirty){event.preventDefault();event.returnValue="";}});
}
stats();filter();
