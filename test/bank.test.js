'use strict';
// Every answer is checked with sympy. These tests rebuild the bank (needs python3 and sympy), so
// every puzzle is checked again, and confirm the committed file matches; then they check the
// bank's shape, the first-edition pin and the published-site build.
const test = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync, mkdtempSync, rmSync } = require('node:fs');
const { join } = require('node:path');
const { tmpdir } = require('node:os');
const Fables = require('../fables-core/fables.js');
const { build, check, TEMPLATES } = require('../tools/build-bank.js');
const { buildSite, loadBank } = require('../tools/build-site.js');

// A version is metadata, not content: pins of published puzzles leave it out.
const unversioned = (list) => list.map(({ puzzleVersion, ...p }) => p);
const committed = loadBank();
const all = [...committed.daily, ...committed.unlimited];

test('the committed bank is exactly what the builder makes, every answer checked again', () => {
  assert.deepEqual(committed, JSON.parse(JSON.stringify(build().bank)));
});

test('the bank passes the core checks, with 13 weeks, the three days before launch held for later weeks, and at least 100 Unlimited', () => {
  assert.deepEqual(Fables.validateBank(committed), { ok: true, errors: [] });
  assert.equal(committed.daily.length, 91, '13 weeks, the three pre-launch puzzles held');
  assert.equal(committed.daily[0].date, '2026-12-10', 'daily puzzles start on launch day, a Thursday');
  assert.equal(Fables.weekday(committed.daily[4].date), 1, 'the first full week starts on a Monday');
  assert.ok(committed.unlimited.length >= 100);
});

// The first edition is published: players have records, streaks and links against it. Extending
// the bank must leave every one of those puzzles exactly as it was, IDs and serials included.
test('extending the bank never changes a puzzle that already exists', () => {
  const v1 = JSON.parse(readFileSync(join(__dirname, 'fixtures', 'bank-v1.json'), 'utf8'));
  assert.deepEqual(unversioned(committed.daily.slice(0, v1.daily.length)), v1.daily);
  assert.deepEqual(unversioned(committed.unlimited.slice(0, v1.unlimited.length)), v1.unlimited);
});

test('every puzzle has four different choices, an answer, a moral, and an explanation that names each wrong choice', () => {
  for (const p of all) {
    if (p.grids) assert.equal(p.grids.length, 4, `${p.id} grids`);
    for (const m of p.matrices ?? []) assert.ok(m.name && m.rows.length && m.rows.every((r) => r.length === m.rows[0].length), `${p.id} matrix ${m.name}`);
    assert.ok(p.title && p.prompt && p.moral && p.explanation, `${p.id} is missing text`);
    assert.equal(p.choices.length, 4, p.id);
    assert.equal(new Set(p.choices).size, 4, `${p.id} has two choices alike`);
    assert.ok(Number.isInteger(p.answer) && p.answer >= 0 && p.answer < 4, `${p.id} answer out of range`);
    p.choices.forEach((c, i) => {
      if (i === p.answer) return;
      const named = c.includes(':') ? `“${c}”: ` : `${c}: `;
      assert.ok(p.explanation.includes(named), `${p.id} doesn't say which mistake gives ${c}`);
    });
  }
});

test('a template comes back in the daily track only after four weeks, no two puzzles are alike, and every concept appears', () => {
  const lastWeek = new Map();
  committed.daily.forEach((p, i) => {
    const week = Math.floor((Fables.dayNumber(p.date) - Fables.dayNumber('2026-12-07')) / 7);
    if (!p.capstone && lastWeek.has(p.template)) assert.ok(week - lastWeek.get(p.template) > 4, `${p.id}: ${p.template} repeats too soon`);
    lastWeek.set(p.template, week);
  });
  const fingerprints = all.map((p) => JSON.stringify([p.prompt, p.matrices ?? [], [...p.choices].sort()]));
  assert.equal(new Set(fingerprints).size, fingerprints.length, 'two puzzles are alike');
  const concepts = ['products', 'determinants', 'rank', 'inverses', 'systems', 'eigen', 'transformations'];
  for (const c of concepts) {
    assert.ok(committed.daily.some((p) => p.concept === c), `no daily ${c} puzzle`);
    for (const level of [1, 2, 3]) {
      if (TEMPLATES.some((t) => t.concept === c && t.level === level)) assert.ok(committed.unlimited.some((p) => p.concept === c && p.level === level), `no Unlimited ${c} at level ${level}`);
    }
  }
  assert.ok(committed.daily.filter((p) => p.capstone).every((p) => p.concept === 'mixed'), 'Sunday capstones mix ideas');
});

// The checker must catch a template whose answer is wrong: feed it a puzzle with a planted error.
test('the checker rejects a wrong answer, a wrong choice that is right, and equal choices', () => {
  const py = (code) => require('node:child_process').execFileSync('python3', ['-E', '-c', [
    'import sys', `sys.path.insert(0, ${JSON.stringify(join(__dirname, '..', 'tools'))})`, 'from fractions import Fraction as F', 'import check as C', code,
  ].join('\n')]).toString().trim();
  const base = "d = {'params': {'A': [['1', '2'], ['3', '4']]}, 'right': ('−2', F(-2)), 'wrongs': [('10', F(10), 'added.'), ('4', F(4), 'ad only.'), ('2', F(2), 'bc − ad.')]}";
  assert.equal(py(`${base}\nprint(C.problems('det-2x2', d))`), '[]');
  assert.match(py(`${base}\nd['right'] = ('2', F(2)); d['wrongs'][2] = ('−2', F(-2), 'x.')\nprint(C.problems('det-2x2', d))`), /right answer disagrees with sympy/);
  assert.match(py(`${base}\nd['wrongs'][2] = ('−2.0', F(-2), 'x.')\nprint(C.problems('det-2x2', d))`), /a wrong choice is actually right/);
  assert.match(py(`${base}\nd['wrongs'][2] = ('4.0', F(4), 'x.')\nprint(C.problems('det-2x2', d))`), /two choices are equal/);
  const inv = "d = {'params': {'A': [['2', '0'], ['0', '4']]}, 'right': ('r', [[F(1, 2), F(0)], [F(0), F(1, 4)]]), 'wrongs': [('a', [[F(-2), F(0)], [F(0), F(-4)]], 'x.'), ('b', [[F(4), F(0)], [F(0), F(2)]], 'x.'), ('c', [[F(1, 4), F(0)], [F(0), F(1, 2)]], 'x.')]}";
  assert.equal(py(`${inv}\nprint(C.problems('inv-diagonal', d))`), '[]');
  assert.match(py(`${inv}\nd['right'] = ('r', [[F(1, 4), F(0)], [F(0), F(1, 2)]])\nprint(C.problems('inv-diagonal', d))`), /right answer disagrees with sympy/);
  assert.equal(typeof check, 'function');
});

test('the published site holds only daily puzzles through today', () => {
  const out = mkdtempSync(join(tmpdir(), 'matrixfables-'));
  try {
    const tenth = Fables.addDays(committed.firstDay, 9);
    const r = buildSite(tenth, out);
    assert.equal(r.daily, 10);
    const sandbox = {};
    new Function('window', readFileSync(join(out, 'puzzles', 'bank.js'), 'utf8'))(sandbox);
    assert.equal(sandbox.MATRIXFABLES_BANK.daily.at(-1).date, tenth);
    assert.equal(sandbox.MATRIXFABLES_BANK.unlimited.length, committed.unlimited.length);
    assert.ok(readFileSync(join(out, 'index.html'), 'utf8').includes('MatrixFables'));
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
});

test('the vendored core matches its VERSION', () => {
  assert.equal(Fables.VERSION, readFileSync(join(__dirname, '..', 'fables-core', 'VERSION'), 'utf8').trim());
});
