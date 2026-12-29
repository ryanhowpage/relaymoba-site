// Run from the site root with node --test tests/site.test.cjs. No network or browser required.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const read = file => require('node:fs').readFileSync(file, 'utf8').replaceAll('\r\n', '\n');
function section(source, start, end) {
  const a = source.indexOf(start), b = source.indexOf(end, a);
  assert.ok(a >= 0 && b > a, start);
  return source.slice(a, b);
}
function dom() {
  const fields = {};
  const getElementById = id => fields[id] ??= {
    value: '', dataset: {}, setAttribute() {}, insertAdjacentHTML() {}, focus() { this.focused = true; },
    addEventListener(event, handler) { this[event] = handler; }
  };
  return {getElementById, querySelector: getElementById, addEventListener() {}};
}

test('patch search marks literal text and escapes both halves', () => {
  const window = {}, el = {};
  vm.runInNewContext(read('assets/patch-notes.js'), {window});
  const day = {date:'2026-12-28', titles:[], new:{voyagers:[], items:[], other:[]},
    voyagers:[], items:[], systems:["It's 3 <b>&"]};
  window.PatchNotes.render(el, [day], {term:'3'});
  assert.ok(el.innerHTML.includes('It&#39;s <mark>3</mark> &lt;b&gt;&amp;'));
  window.PatchNotes.render(el, [day], {term:'<b>'});
  assert.ok(el.innerHTML.includes('<mark>&lt;b&gt;</mark>&amp;'));
});

test('Build Creator renders saved builds after an item disappears', () => {
  const html = read('codex/builds.html'), document = dom();
  const data = document.getElementById('data');
  data.textContent = html.match(/<script id="data"[^>]*>(.*?)<\/script>/s)[1];
  const {items, voy} = JSON.parse(data.textContent);
  const saved = {v:voy[0].id, uid:'a', name:'Saved', items:[{id:'removed'}, {id:items[0].id, role:'Core'}]};
  const storage = {'bc-builds': JSON.stringify([saved])};
  const localStorage = {getItem:k => storage[k], setItem:(k,v) => storage[k] = v};
  vm.runInNewContext(section(html, 'const D=JSON.parse', '</script>').trim().slice(0,-1), {document, localStorage});
  assert.equal(document.getElementById('cnt').textContent, '1 item');
  assert.deepEqual(JSON.parse(storage['bc-builds'])[0].items, saved.items.slice(1));
});

const share = o => 'j' + Buffer.from(JSON.stringify(o)).toString('base64url');
async function openBoard(o) {
  const html = read('board/index.html'), document = dom();
  const ctx = vm.createContext({document, atob, TextDecoder, location:{hash:'#b='+share(o)},
    history:{replaceState() {}}, localStorage:{getItem() {return null;}, setItem() {}},
    fetch:async () => ({json:async () => []})});
  vm.runInContext(section(html,'const MAPS =','// ---------- view') +
    section(html,'const unb64u =',"$('#shareBtn').onclick") +
    section(html,'async function start()', "addEventListener('resize'") + `
    function buildSwatches() {} function renderChips() {} function setTool() {}
    function render() {} function renderPanel() {} function selectMap() {}
    load(); boards.spire.notes = 'mine';
    `, ctx);
  await vm.runInContext('start()', ctx);
  return code => vm.runInContext(code, ctx);
}
test('shared Spire board can be undone and redone from another map', async () => {
  const run = await openBoard({m:'spire',s:2,n:'shared',t:[['b',2,4,0,0]],
    d:[{type:'pen',pts:[[2,4]],color:'#ffc857',w:5}]});
  assert.equal(run('B().notes'), 'shared');
  assert.equal(run('stepHistory(undo, redo); B().notes'), 'mine');
  assert.equal(run('stepHistory(redo, undo); B().size'), 2);
});
test('a shared board keeps circles added past the team size', async () => {
  for (const [m, size] of [['prime', 5], ['delta', 3], ['spire', 1]]) {
    const run = await openBoard({m, s:size, t:Array.from({length:size+2}, (_, i) => ['b',i,4,0,0])});
    assert.equal(run('mapId'), m);
    assert.equal(run('B().tokens.length'), size + 2);
  }
});
test('damaged links leave the active map and saved board intact', async () => {
  for (const bad of [{d:[null]}, {d:[{type:'arrow',w:5,color:'#ffc857',pts:[[1,2]]}]},
    {k:[null]}, {x:[{}]}, {s:999}, {t:[['b','oops',2]]}, {m:'constructor'}]) {
    const run = await openBoard({m:'spire', ...bad});
    assert.equal(run('mapId'), 'prime');
    assert.equal(run('boards.spire.notes'), 'mine');
  }
});

test('server errors follow submitted rows even after a form edit', () => {
  const document = dom(), field = document.getElementById;
  const ctx = vm.createContext({document, location:{hostname:'localhost'}});
  vm.runInContext(read('tournament/signup.js'), ctx);
  for (const i of [0,1,2,3,4,6]) field('ign'+i).value = 'Player'+i;
  const rows = [];
  assert.equal(ctx.collect(rows).players.length, 6);
  field('ign5').value = 'late edit';
  for (const [key, id] of [['ign','ign6'], ['discord','dc6']]) {
    ctx.showServerError({field:'players.5.'+key, message:'taken'}, rows);
    assert.ok(field(id).focused);
  }
});

test('a failed logo upload reports partial success and allows retry', async () => {
  const document = dom(), field = document.getElementById;
  field('logo').files = [{}];
  const ctx = vm.createContext({document, location:{hostname:'localhost'}});
  vm.runInContext(read('tournament/signup.js') + '\n' +
    'let team, taken, id, token; function render() {}\n' +
    section(read('tournament/team.html'), '$("form").addEventListener("submit"', '$("checkin").addEventListener'), ctx);
  ctx.validate = () => true;
  ctx.api = async () => ({name:'Saved'});
  ctx.uploadLogo = async () => {throw Error('<offline>');};
  await field('form').submit({preventDefault() {}});
  assert.match(field('result').innerHTML, /Team details saved.*logo didn't upload.*&lt;offline&gt;/);
  assert.equal(field('save').disabled, false);
});
