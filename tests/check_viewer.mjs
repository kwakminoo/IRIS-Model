// Pure DOM-adapter checks; does not launch a browser or claim visual verification.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
import {webcrypto} from 'node:crypto';
const base=new URL('../tools/dataset-viewer/',import.meta.url);
class Element{
  constructor(){this.value='';this.textContent='';this.children=[];this.style={};this.dataset={};this.listeners={};}
  append(child){this.children.push(child);}
  replaceChildren(){this.children=[];}
  addEventListener(name,handler){this.listeners[name]=handler;}
  click(){this.onclick?.();}
  remove(){}
}
function app(readonly=false){
  const elements=new Map(),body=new Element();body.dataset.readonly=String(readonly);let download;
  const sandbox={document:{body,getElementById:id=>{if(!elements.has(id))elements.set(id,new Element());return elements.get(id);},createElement:()=>new Element()},window:{addEventListener(){}},Blob,TextDecoder,crypto:webcrypto,URL:{createObjectURL:blob=>{download=blob;return 'blob:test';},revokeObjectURL(){}},setTimeout:fn=>fn()};
  const context=vm.createContext(sandbox);
  for(const file of ['meta.js',...(readonly?[]:['data.js']),'viewer.js'])vm.runInContext(readFileSync(new URL(file,base),'utf8'),context);
  return {get:id=>elements.get(id),run:code=>vm.runInContext(code,context),download:()=>download};
}
const screen=app();
assert.equal(screen.get('sample').children.length,270);
assert.equal(screen.run('rows.some(s=>s.split==="test")'),false);
screen.get('group').value='representative';screen.get('group').listeners.change();assert.equal(screen.get('sample').children.length,30);
screen.get('group').value='showcase';screen.get('group').listeners.change();assert.equal(screen.get('sample').children.length,21);
screen.get('next').click();assert.equal(screen.get('position').textContent,'2 / 21');
screen.get('group').value='';screen.get('search').value='iris-mk0-g02-01';screen.get('search').listeners.input();assert.equal(screen.get('sample').children.length,1);
screen.get('decision').value='changes_requested';screen.get('decision').onchange();screen.get('notes').value='<script>do not execute</script>';screen.get('notes').oninput();
screen.get('export').click();const exported=JSON.parse(await screen.download().text());assert.equal(exported.training_authorized,false);assert.equal(exported.decisions['iris-mk0-g02-01'].notes,'<script>do not execute</script>');
const clean=app();const importData=async value=>clean.get('import').onchange({target:{files:[{text:async()=>JSON.stringify(value)}]}});
await importData({...exported,dataset_fingerprint:'wrong'});assert.match(clean.get('notice').textContent,/일치하지/);assert.equal(clean.run('Object.keys(reviews).length'),0);
await importData(exported);assert.equal(clean.run('reviews["iris-mk0-g02-01"].decision'),'changes_requested');
await importData({...exported,decisions:{'iris-mk0-g02-01':{decision:'approved',notes:'conflict'}}});assert.match(clean.get('notice').textContent,/충돌/);assert.equal(clean.run('reviews["iris-mk0-g02-01"].decision'),'changes_requested');
await importData({...exported,decisions:{'unknown-id':{decision:'approved',notes:''}}});assert.match(clean.get('notice').textContent,/알 수 없는/);
screen.run('rows[0].messages[0].content="<script>inert fixture</script>";document.getElementById("search").value="iris-mk0-n01-01";filter()');
assert.equal(screen.get('detail').children[2].children[1].textContent,'<script>inert fixture</script>');
const test=app(true);assert.equal(test.run('rows.length'),0);assert.equal(test.get('decision'),undefined);
const bytes=readFileSync(new URL('../datasets/iris-mk0-v0.1/test.jsonl',import.meta.url));
const upload=async buffer=>test.get('test-file').onchange({target:{files:[{arrayBuffer:async()=>buffer.buffer.slice(buffer.byteOffset,buffer.byteOffset+buffer.byteLength)}]}});
await upload(Buffer.from('{}'));assert.equal(test.run('rows.length'),0);assert.match(test.get('notice').textContent,/해시/);
await upload(bytes);assert.equal(test.get('sample').children.length,30);assert.match(test.get('notice').textContent,/읽기 전용/);
console.log('PASS: default Test exclusion, filters, navigation, literal text, export/import, fingerprint/conflict rejection, Test hash gate. Browser visual/interaction checks NOT_RUN.');
