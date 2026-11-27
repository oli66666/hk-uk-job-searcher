import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';

const skill = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const html = fs.readFileSync(path.join(skill, 'assets/intake-form.html'), 'utf8');
const script = html.match(/<script>\s*([\s\S]*?)<\/script>/)[1];
new vm.Script(script);

class Element {
  constructor(dataset = {}, value = '') {
    this.dataset = dataset; this.value = value; this.textContent = ''; this.listeners = {}; this.attributes = {};
    this.disabled = false; this.hidden = false; this.checked = false;
  }
  addEventListener(event, listener) { this.listeners[event] = listener; }
  setAttribute(name, value) { this.attributes[name] = value; }
  async fire(event) { return this.listeners[event](); }
}

const seed = { frequency: 'manual', region: 'both', cv_source: 'existing', role_mode: 'choose' };
function setup(options = {}) {
  const config = { mode: 'debug', session_key: 'test-campaign', cv_name: 'sample.pdf', defaults: {}, ...options.config };
  const singles = [...html.matchAll(/<button[^>]+data-single="([^"]+)" data-value="([^"]+)"/g)].map(m => new Element({ single: m[1], value: m[2] }));
  const multis = [...html.matchAll(/<input[^>]+data-multi="([^"]+)" value="([^"]+)"[^>]*><span[^>]*>([^<]+)<\/span>/g)].map(m => {
    const input = new Element({ multi: m[1] }, m[2]); input.parentElement = { textContent: m[3] }; return input;
  });
  const custom = [...html.matchAll(/<(?:input|textarea)[^>]+data-custom="([^"]+)"/g)].map(m => new Element({ custom: m[1] }));
  assert.equal(custom.length, 7);
  const nodes = Object.fromEntries(['[data-next]', '[data-back]', '[data-status]', '[data-mode]', '[data-cv-label]', '[data-summary]', '[data-config]', '[data-page="basics"]', '[data-page="interests"]'].map(key => [key, new Element()]));
  nodes['[data-config]'].textContent = JSON.stringify(config);
  const root = {
    querySelector(selector) { assert(nodes[selector], 'Unknown queried element: ' + selector); return nodes[selector]; },
    querySelectorAll(selector) { return { '[data-single]': singles, '[data-multi]': multis, '[data-custom]': custom }[selector]; }
  };
  const messages = [], saves = [], events = {};
  const bridge = {
    widgetState: options.saved,
    setWidgetState: async data => { saves.push(JSON.parse(JSON.stringify(data))); },
    sendFollowUpMessage: async data => { messages.push(data); }
  };
  if (options.missingBridge) delete bridge.sendFollowUpMessage;
  vm.runInNewContext(script, { document: { getElementById: () => root }, window: { openai: bridge, addEventListener: (name, listener) => { events[name] = listener; } } });
  return {
    nodes, singles, multis, custom, messages, saves,
    async pick(key, value) { const button = singles.find(el => el.dataset.single === key && el.dataset.value === value); assert(button); await button.fire('click'); },
    async type(key, value) { const input = custom.find(el => el.dataset.custom === key); assert(input); input.value = value; await input.fire('input'); },
    async check(key, value, checked = true) { const input = multis.find(el => el.dataset.multi === key && el.value === value); assert(input); input.checked = checked; await input.fire('change'); },
    async next() { await nodes['[data-next]'].fire('click'); },
    async back() { await nodes['[data-back]'].fire('click'); }
  };
}

// Empty defaults do not silently authorize the first options.
let form = setup({ config: { cv_name: '' } });
assert(form.nodes['[data-next]'].disabled);
assert(form.singles.find(el => el.dataset.single === 'cv_source' && el.dataset.value === 'existing').hidden);
assert.equal(form.saves.length, 0);

// A fully manual answer works and survives exact data transfer.
const manual = { frequency: '每两周周一 09:00，香港时间', region: '香港优先，英国只看伦敦', cv_source: '/tmp/example cv.pdf', role_mode: '先看研究岗位；不考虑纯会计' };
for (const [key, value] of Object.entries(manual)) await form.type(key, value);
assert(!form.nodes['[data-next]'].disabled);
await form.next();
assert.equal(form.messages.length, 1);
for (const value of Object.values(manual)) assert(form.messages[0].prompt.includes(value));
assert(form.messages[0].prompt.includes('仅为调试输入'));
assert(form.messages[0].prompt.includes('只读检索真实岗位和联系人'));
assert(form.messages[0].prompt.includes('Excel 全英文'));
const reviewHtml = fs.readFileSync(path.join(skill, 'assets/next-step.html'), 'utf8');
assert(reviewHtml.includes('用真实岗位测试英文 Excel'));
assert(reviewHtml.includes('Test mode — real vacancies, no external actions'));
assert(!reviewHtml.includes('不启动真实搜岗'));

// A preset replaces its manual answer; manual input replaces the preset.
form = setup({ config: { defaults: seed } });
await form.type('frequency', '每月一次');
assert.equal(form.saves.at(-1).modelContent.frequency, null);
assert(form.singles.filter(el => el.dataset.single === 'frequency').every(el => el.attributes['aria-pressed'] === 'false'));
await form.pick('frequency', 'weekly');
assert.equal(form.custom.find(el => el.dataset.custom === 'frequency').value, '');
assert.equal(form.saves.at(-1).modelContent.frequency, 'weekly');

// Navigation does not send; changing basics reaches the next page and final payload.
await form.next();
assert.equal(form.messages.length, 0);
assert(form.nodes['[data-page="basics"]'].hidden);
assert(!form.nodes['[data-page="interests"]'].hidden);
await form.back();
await form.pick('region', 'hk');
await form.next();
assert.equal(form.nodes['[data-summary]'].textContent, '香港 · 每周更新');
await form.type('roles', 'Research Officer <specialism>');
assert(!form.nodes['[data-next]'].disabled);
await form.next();
assert.equal(form.messages.length, 1);
assert(form.messages[0].prompt.includes('"目标地区": "香港"'));
assert(form.messages[0].prompt.includes('Research Officer <specialism>'));
assert(form.messages[0].prompt.includes('"意向行业": "尚未指定"'));

// Multi-select is additive, while unrestricted and specific values stay exclusive.
await form.check('roles', 'research');
await form.check('roles', 'teaching');
assert.equal(form.multis.filter(el => el.dataset.multi === 'roles' && el.checked).length, 2);
await form.check('roles', 'any');
assert.equal(form.custom.find(el => el.dataset.custom === 'roles').value, '');
assert.equal(form.multis.filter(el => el.dataset.multi === 'roles' && el.checked).length, 1);
await form.type('roles', '只考虑兼职研究');
assert(!form.multis.find(el => el.dataset.multi === 'roles' && el.value === 'any').checked);
const saved = form.saves.at(-1);
const restored = setup({ saved });
assert.equal(restored.custom.find(el => el.dataset.custom === 'roles').value, '只考虑兼职研究');
assert(!restored.nodes['[data-page="interests"]'].hidden);
assert.equal(setup({ config: { session_key: 'other' }, saved }).custom.find(el => el.dataset.custom === 'roles').value, '');

// A resumed draft keeps its role choices and does not infer work type.
form = setup({ config: { defaults: { ...seed, roles: ['research', 'people'] } } });
assert(!form.nodes['[data-page="interests"]'].hidden);
assert.deepEqual(form.multis.filter(el => el.checked).map(el => el.value), ['research', 'people']);
for (const value of ['full_time', 'part_time', 'internship']) await form.check('work_types', value);
await form.type('work_types', '暑期优先全职实习');
const workDraft = setup({ saved: form.saves.at(-1) });
await workDraft.next();
assert(workDraft.messages[0].prompt.includes('"工作类型": "全职；兼职；实习；手动补充：暑期优先全职实习"'));
form = setup({ config: { defaults: seed } });
await form.next();
await form.type('work_types', '学期内兼职');
assert(!form.nodes['[data-next]'].disabled);
await form.next();
assert(form.messages[0].prompt.includes('"工作类型": "手动补充：学期内兼职"'));

// Changed CV and recommendation routes return to the assistant without stale interests.
form = setup({ config: { defaults: { ...seed, cv_source: 'replace' } } });
await form.next();
assert.equal(form.messages.length, 1);
assert(!form.messages[0].prompt.includes('"意向岗位"'));
form = setup({ config: { defaults: { ...seed, role_mode: 'recommend' } }, missingBridge: true });
await form.next();
assert.equal(form.messages.length, 0);
assert(form.nodes['[data-status]'].textContent.includes('不可用'));

// Configuration remains inert HTML data and invalid modes fail.
const scratch = fs.mkdtempSync(path.join(os.tmpdir(), 'hkuk-intake-test-'));
try {
  const configPath = path.join(scratch, 'config.json'), outputPath = path.join(scratch, 'intake.html');
  const dangerousText = '</script><div>user text</div>';
  const config = { mode: 'debug', session_key: 'generator-test', cv_name: dangerousText, defaults: { custom: { region: dangerousText } } };
  fs.writeFileSync(configPath, JSON.stringify(config));
  const command = [path.join(skill, 'scripts/create_intake.py'), '--config', configPath, '--output', outputPath];
  let run = spawnSync('python3', command, { encoding: 'utf8' });
  assert.equal(run.status, 0, run.stderr);
  const output = fs.readFileSync(outputPath, 'utf8');
  assert(!output.includes(dangerousText));
  const embedded = JSON.parse(output.match(/<script type="application\/json" data-config>([\s\S]*?)<\/script>/)[1]);
  assert.equal(embedded.cv_name, dangerousText);
  fs.writeFileSync(configPath, JSON.stringify({ ...config, mode: 'send' }));
  run = spawnSync('python3', command, { encoding: 'utf8' });
  assert.notEqual(run.status, 0);
} finally { fs.rmSync(scratch, { recursive: true, force: true }); }
console.log('PASS: merged intake, manual-only inputs, preset replacement, multi-select, navigation, current-value submission, restore isolation, CV routing, bridge errors, escaped config.');
