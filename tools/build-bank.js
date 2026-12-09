#!/usr/bin/env node
// Builds the MatrixFables puzzle bank: node tools/build-bank.js
//
// 1. Plans the weeks: each Monday-to-Saturday run takes two templates from each of levels 1, 2
//    and 3, spread over the concepts, and a Sunday capstone that mixes several ideas. In the
//    daily track a template comes back only after four weeks, with new values.
// 2. Sends every slot, in one batch, to tools/check.py, which draws the values, works out every
//    right answer again with sympy, rejects any draw whose wrong choices aren't wrong or whose
//    choices coincide, and draws again until each slot passes. No two puzzles are alike.
// 3. Scores difficulty, lays out each week with Fables.planWeek, numbers everything, and checks
//    the bank against the core's rules.
//
// The bank is reproducible: the same seed gives the same file. Writes puzzles/bank.js.

'use strict';
const { execFileSync } = require('node:child_process');
const { readFileSync, writeFileSync } = require('node:fs');
const { join } = require('node:path');
const Fables = require('../fables-core/fables.js');

const SEED = 'matrixfables-v1';
const FIRST_MONDAY = '2026-12-07'; // the Monday of the launch week; the weekly ramp is laid out from here
const LAUNCH_DAY = '2026-12-10'; // the first daily puzzle (Mike moved it up from 2026-12-21); never change it once played
const WEEKS = 13;
// The puzzles laid out before launch day are held, not dropped: each keeps its weekday and is played
// in the first week after the launch bank (LAUNCH_WEEKS weeks) where its template is more than
// REPEAT_AFTER_WEEKS weeks from its last daily use. Weeks added later go after the last held week.
const LAUNCH_WEEKS = 13;
const REPEAT_AFTER_WEEKS = 4;
const WEEK_LEVELS = [1, 1, 2, 2, 3, 3];
const UNLIMITED_PER_TEMPLATE = 3; // and one of each capstone
const ROOT = join(__dirname, '..');

// The templates, from tools/templates.py: key, concept and level.
const TEMPLATES = JSON.parse(execFileSync('python3', ['-I', '-c', [
  'import json, sys',
  `sys.path.insert(0, ${JSON.stringify(__dirname)})`,
  'import templates as T',
  'print(json.dumps([[k, c, l] for k, (c, l, _) in T.TEMPLATES.items()]))',
].join('\n')]).toString()).map(([key, concept, level]) => ({ key, concept, level }));
const REGULAR = TEMPLATES.filter((t) => t.level <= 3);
const CAPSTONES = TEMPLATES.filter((t) => t.level === 4);
const CONCEPT_ORDER = ['products', 'determinants', 'rank', 'inverses', 'systems', 'eigen', 'transformations', 'mixed'];

function check(slots) {
  // -E, not -I: sympy may be installed in the user's own site-packages, which -I would hide.
  const out = execFileSync('python3', ['-E', join(__dirname, 'check.py')], { input: JSON.stringify({ seed: SEED, slots }), maxBuffer: 1 << 28 });
  return JSON.parse(out);
}

// ---------- the plan
// For each slot, the fresh templates of that level (not used in the last four weeks, not already
// this week); among them, a concept not yet used this week, then the one used longest ago.
function planWeeks() {
  const lastUsed = new Map();
  const weeks = [];
  for (let w = 0; w < WEEKS; w++) {
    const picked = [];
    for (const level of WEEK_LEVELS) {
      const fresh = REGULAR.filter((t) => t.level === level && !picked.includes(t)
        && !(lastUsed.has(t.key) && w - lastUsed.get(t.key) <= REPEAT_AFTER_WEEKS));
      if (!fresh.length) throw new Error(`Week ${w + 1} has no fresh level ${level} template`);
      const usedConcepts = new Set(picked.map((t) => t.concept));
      const rank = (t) => [usedConcepts.has(t.concept) ? 1 : 0, lastUsed.get(t.key) ?? -1, REGULAR.indexOf(t)];
      fresh.sort((a, b) => { const ra = rank(a); const rb = rank(b); return ra[0] - rb[0] || ra[1] - rb[1] || ra[2] - rb[2]; });
      picked.push(fresh[0]);
      lastUsed.set(fresh[0].key, w);
    }
    weeks.push({ regular: picked, capstone: CAPSTONES[w % CAPSTONES.length] });
  }
  return weeks;
}

// ---------- difficulty: the level dominates, then the reasoning steps and the matrix size
const WEIGHTS = { level: 2, steps: 0.5, size: 0.2 };
function score(p) {
  const inputs = { level: p.level, steps: p.steps, size: p.size };
  return { difficultyInputs: inputs, difficulty: Fables.difficultyScore(inputs, WEIGHTS) };
}
function clean(p) {
  const { steps, size, seed, ...rest } = p;
  return { ...rest, ...score(p), seed };
}

function build() {
  const weeks = planWeeks();
  const slots = [];
  weeks.forEach((wk, w) => {
    wk.regular.forEach((t, i) => slots.push({ template: t.key, label: `w${w}-${i}` }));
    slots.push({ template: wk.capstone.key, label: `w${w}-cap` });
  });
  const dailyCount = slots.length;
  for (const t of REGULAR) for (let k = 0; k < UNLIMITED_PER_TEMPLATE; k++) slots.push({ template: t.key, label: `u-${t.key}-${k}` });
  for (const t of CAPSTONES) slots.push({ template: t.key, label: `u-${t.key}-0` });
  const { puzzles, rejected } = check(slots);

  const daily = [];
  const held = [];
  let shift = 0; // weeks after the launch bank start after the last held week
  const weekOf = (date) => Math.floor((Fables.dayNumber(date) - Fables.dayNumber(FIRST_MONDAY)) / 7);
  weeks.forEach((wk, w) => {
    const made = puzzles.slice(w * 7, w * 7 + 7).map(clean);
    const week = made.map((p, i) => (i === 6 ? { ...p, capstone: true, level: 'capstone' } : { ...p, capstone: false }));
    const laid = Fables.planWeek(week, Fables.addDays(FIRST_MONDAY, 7 * (w + shift)));
    const launched = (p) => Fables.dayNumber(p.date) >= Fables.dayNumber(LAUNCH_DAY);
    daily.push(...laid.filter(launched));
    held.push(...laid.filter((p) => !launched(p)));
    if (w === LAUNCH_WEEKS - 1) {
      let last = LAUNCH_WEEKS;
      for (const p of held) {
        const used = daily.filter((q) => !q.capstone && q.template === p.template).map((q) => weekOf(q.date));
        const k = Math.max(LAUNCH_WEEKS, ...used.map((u) => u + REPEAT_AFTER_WEEKS + 1));
        daily.push({ ...p, date: Fables.addDays(p.date, 7 * k) });
        last = Math.max(last, k);
      }
      shift = last - LAUNCH_WEEKS + 1;
    }
  });
  daily.sort((a, b) => Fables.dayNumber(a.date) - Fables.dayNumber(b.date));
  // Unlimited: by concept, then easiest first, so "next" climbs gently. Capstones are "mixed", level 3.
  const unlimited = puzzles.slice(dailyCount).map(clean).map((p) => (p.level === 4 ? { ...p, level: 3 } : p));
  unlimited.sort((a, b) => CONCEPT_ORDER.indexOf(a.concept) - CONCEPT_ORDER.indexOf(b.concept) || a.level - b.level || a.difficulty - b.difficulty);

  const number = (list, prefix) => Fables.assignSerials(list).map((p) => ({ id: `${prefix}-${String(p.serial).padStart(4, '0')}`, ...p }));
  const bank = {
    game: 'MatrixFables', seed: SEED, generator: 'build-bank.js v1', firstDay: LAUNCH_DAY,
    daily: number(daily, 'mx-d'), unlimited: number(unlimited, 'mx-u'),
  };
  // Puzzle versions: compared with the bank being replaced, a puzzle whose content changed goes up one.
  const versioned = Fables.versionPuzzles(bank, committedBank());
  Fables.assertBank(versioned);
  return { bank: versioned, rejected };
}

// The bank in puzzles/bank.js now, or null before the first build.
function committedBank() {
  try {
    const sandbox = {};
    new Function('window', readFileSync(join(ROOT, 'puzzles', 'bank.js'), 'utf8'))(sandbox);
    return sandbox.MATRIXFABLES_BANK ?? null;
  } catch {
    return null;
  }
}

module.exports = { build, check, TEMPLATES, FIRST_MONDAY, LAUNCH_DAY, WEEKS };

if (require.main === module) {
  const { bank, rejected } = build();
  writeFileSync(join(ROOT, 'puzzles', 'bank.js'), `// Generated by tools/build-bank.js. Do not edit by hand.\nwindow.MATRIXFABLES_BANK = ${JSON.stringify(bank, null, 1)};\n`);
  const count = (list, f) => list.reduce((m, p) => ({ ...m, [f(p)]: (m[f(p)] ?? 0) + 1 }), {});
  console.log(`Wrote ${bank.daily.length} daily puzzles (${bank.daily[0].date} to ${bank.daily.at(-1).date}) and ${bank.unlimited.length} Unlimited.`);
  console.log('Daily by concept:', JSON.stringify(count(bank.daily, (p) => p.concept)));
  console.log('Unlimited by concept:', JSON.stringify(count(bank.unlimited, (p) => p.concept)));
  console.log('Unlimited by level:', JSON.stringify(count(bank.unlimited, (p) => p.level)));
  const total = Object.values(rejected).reduce((s, r) => s + Object.values(r).reduce((a, b) => a + b, 0), 0);
  console.log(`Draws rejected by the checks and drawn again: ${total}`);
  for (const [k, r] of Object.entries(rejected)) console.log(`  ${k}: ${Object.entries(r).map(([why, n]) => `${n} × ${why}`).join('; ')}`);
}
