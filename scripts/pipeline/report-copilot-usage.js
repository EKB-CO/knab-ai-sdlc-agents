#!/usr/bin/env node
// Reports Copilot usage (model, tokens, credits) of a headless leg. Best-effort, never fails the job.
//
// The pack's copilot provider writes outputs/copilot_usage.json (from the Copilot session store, or
// from the CLI footer, in which case "approximate" is set). This script finds every *_usage.json in
// the working tree, prints a table, appends it to $GITHUB_STEP_SUMMARY when set, copies the JSON
// files plus usage.md into OUT_DIR (default .dmtools-logs/usage) for archiving, and logs one
// `copilot-usage: {...}` line per file for later ledger tooling.
//
//   node .dmtools/scripts/report-copilot-usage.js [OUT_DIR]
// Context env (optional): AI_BACKEND, COPILOT_MODEL, USAGE_LABEL (e.g. config file + ticket).
'use strict';
const fs = require('fs');
const path = require('path');

const outDir = process.argv[2] || '.dmtools-logs/usage';
const skip = new Set(['.git', 'node_modules', 'agents', '.knab-agents', 'build', '.gradle']);

function find(dir, depth, acc) {
  if (depth > 3) return acc;
  let entries = [];
  try { entries = fs.readdirSync(dir, { withFileTypes: true }); } catch (e) { return acc; }
  for (const e of entries) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) { if (!skip.has(e.name)) find(p, depth + 1, acc); }
    else if (/_usage\.json$/.test(e.name)) acc.push(p);
  }
  return acc;
}

const n = (v) => (typeof v === 'number' ? v.toLocaleString('en-US') : '0');
const rows = [];
const files = find('.', 0, []);
fs.mkdirSync(outDir, { recursive: true });
for (const f of files) {
  let u;
  try { u = JSON.parse(fs.readFileSync(f, 'utf8')); } catch (e) { console.log(`::warning::unreadable usage file ${f}`); continue; }
  fs.copyFileSync(f, path.join(outDir, path.basename(f)));
  console.log('copilot-usage: ' + JSON.stringify(Object.assign({ file: f.replace(/\\/g, '/'), backend: process.env.AI_BACKEND || 'copilot', label: process.env.USAGE_LABEL || '' }, u)));
  rows.push([f, u]);
}

const lines = ['### Copilot usage', ''];
lines.push(`Backend: \`${process.env.AI_BACKEND || 'copilot'}\` · configured model: \`${process.env.COPILOT_MODEL || 'default'}\`` + (process.env.USAGE_LABEL ? ` · ${process.env.USAGE_LABEL}` : ''), '');
if (!rows.length) {
  lines.push('_No `*_usage.json` found: the leg did not run Copilot, or the provider could not extract usage (see the leg log for the usage summary or a warning)._');
  console.log('::warning::no Copilot usage file found');
} else {
  lines.push('| Model(s) | Requests | Input | Cache read | Cache write | Output | Reasoning | Total tokens | AI credits | USD | Source |', '|---|---|---|---|---|---|---|---|---|---|---|');
  for (const [, u] of rows) {
    const models = (u.models && u.models.length ? u.models : [process.env.COPILOT_MODEL || 'unknown']).join(', ');
    lines.push(`| ${models} | ${n(u.usage_records)} | ${n(u.input_other)} | ${n(u.input_cache_read)} | ${n(u.input_cache_creation)} | ${n(u.output)} | ${n(u.reasoning)} | ${n(u.total_tokens)} | ${u.ai_credits ?? ''} | ${u.cost_usd ?? 'n/a'} | ${u.source || ''}${u.approximate ? ' (approx.)' : ''}${u.scoped === false ? ' (unscoped)' : ''} |`);
  }
  lines.push('', '_USD appears only when the repo variable `COPILOT_USD_PER_CREDIT` is set. Under the DIAL (BYOK) backend Copilot credits may be 0/absent; token counts still apply._');
}
const md = lines.join('\n') + '\n';
console.log(md);
fs.writeFileSync(path.join(outDir, 'usage.md'), md);
if (process.env.GITHUB_STEP_SUMMARY) fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY, md);
