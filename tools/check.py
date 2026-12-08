#!/usr/bin/env python3
"""The MatrixFables checker: python3 -I tools/check.py < jobs.json > puzzles.json

Nothing in a puzzle is trusted until it is checked here. For every draw from tools/templates.py:

1. The right answer is worked out again, independently, with sympy: products, determinants,
   ranks, inverses, solutions and eigenvalues by sympy's own routines, and transformations from
   their geometric description (a rotation by its angle, a reflection by its line). The
   template's own answer, from plain arithmetic, must match it.
2. Each wrong choice must be wrong: its value differs from the right one.
3. No two choices may be equal, in words or in value.

A draw that fails any check is thrown away and drawn again with the next seed. The counts of
rejected draws, by reason, come back with the puzzles.

Input:  {"seed": "...", "slots": [{"template": "det-2x2", "label": "w0-1"}, ...]}
Output: {"puzzles": [...], "rejected": {"det-2x2": {"reason": count}}}
Slots are made in order, and no two puzzles anywhere in one run may be alike.
"""
import itertools
import json
import os
import random
import sys
from fractions import Fraction as F

import sympy as sp

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import templates as T  # noqa: E402

ATTEMPTS = 200
x, y, z, k, lam = sp.symbols('x y z k lam')


# ---------------------------------------------------------------- independent answers, with sympy

def mat(rows):
    if rows and not isinstance(rows[0], list):
        return sp.Matrix([sp.Rational(v) for v in rows])
    return sp.Matrix([[sp.Rational(v) for v in row] for row in rows])


def rot(t):
    return sp.Matrix([[sp.cos(t), -sp.sin(t)], [sp.sin(t), sp.cos(t)]])


def refl(t):
    """Reflection across the line through the origin at angle t."""
    return sp.Matrix([[sp.cos(2 * t), sp.sin(2 * t)], [sp.sin(2 * t), -sp.cos(2 * t)]])


GEOMETRY = {
    'ccw': rot(sp.pi / 2), 'cw': rot(-sp.pi / 2), 'half': rot(sp.pi),
    'rx': refl(0), 'ry': refl(sp.pi / 2), 'rd': refl(sp.pi / 4), 'ra': refl(-sp.pi / 4),
}


def from_images(e1, e2):
    """The matrix that sends (1, 0) to e1 and (0, 1) to e2."""
    return sp.Matrix([[e1[0], e2[0]], [e1[1], e2[1]]])


MOVES = {
    'ccw': lambda v: GEOMETRY['ccw'] * v, 'cw': lambda v: GEOMETRY['cw'] * v,
    'rx': lambda v: GEOMETRY['rx'] * v, 'ry': lambda v: GEOMETRY['ry'] * v, 'rd': lambda v: GEOMETRY['rd'] * v,
    'sx2': lambda v: sp.Matrix([2 * v[0], v[1]]), 'sy3': lambda v: sp.Matrix([v[0], 3 * v[1]]),
    'sh': lambda v: sp.Matrix([v[0] + v[1], v[1]]),
}


def count(solutions):
    if solutions == sp.EmptySet:
        return 'None'
    (sol,) = list(solutions)
    return 'Exactly one' if not any(e.free_symbols for e in sol) else 'Infinitely many'


def triangular(diag, n):
    """An upper-triangular n × n matrix with the given diagonal and ones above it."""
    A = sp.zeros(n)
    for i in range(n):
        A[i, i] = diag[i]
        for j in range(i + 1, n):
            A[i, j] = 1
    return A


def truth(key, p):
    if key == 'prod-mat-vec':
        return mat(p['A']) * mat(p['v'])
    if key == 'prod-entry':
        return (mat(p['A']) * mat(p['B']))[p['i'], p['j']]
    if key == 'prod-shape':
        r, c = (sp.zeros(p['m'], p['n']) * sp.zeros(p['n'], p['p'])).shape
        return f'{r} × {c}'
    if key == 'prod-ab-ba':
        return mat(p['A']) * mat(p['B'])
    if key == 'prod-transpose':
        return (mat(p['A']) * mat(p['B'])).T
    if key == 'prod-square':
        return (mat(p['A']) + mat(p['B'])) ** 2
    if key in ('det-2x2', 'det-triangular', 'det-3x3'):
        return mat(p['A']).det()
    if key == 'det-singular':
        singular = [mat(c) for c in p['choices'] if mat(c).det() == 0]
        return singular[0] if len(singular) == 1 else None
    if key == 'det-product':
        n = p['n']
        A = triangular([p['p']] + [1] * (n - 1), n)
        B = triangular([p['q']] + [1] * (n - 1), n).T
        return (A * B if p['name'] == 'AB' else B * A).det()
    if key == 'det-scale':
        A = triangular([p['d']] + [1] * (p['n'] - 1), p['n'])
        return (p['k'] * A).det()
    if key in ('rank-2x2', 'rank-3x3', 'rank-wide'):
        return sp.Integer(mat(p['A']).rank())
    if key == 'rank-nullity':
        A = sp.zeros(p['m'], p['n'])
        for i in range(p['k']):
            A[i, i] = 1
            A[i, p['n'] - 1] = i + 2  # not just the identity block: a dense last column
        assert A.rank() == p['k']
        return sp.Integer(len(A.nullspace()))
    if key in ('inv-scalar', 'inv-diagonal', 'inv-2x2'):
        return mat(p['A']).inv()
    if key == 'inv-solve':
        return mat(p['A']).LUsolve(mat(p['b']))
    if key == 'inv-product':
        A, B = mat(p['Ai']).inv(), mat(p['Bi']).inv()
        return (A * B).inv()
    if key == 'sys-count':
        (a, b, c), (a2, b2, c2) = p['rows']
        return count(sp.linsolve([a * x + b * y - c, a2 * x + b2 * y - c2], [x, y]))
    if key == 'sys-solve':
        rows = [[sp.Rational(v) for v in row] for row in p['rows']]
        (sol,) = list(sp.linsolve([a * x + b * y - c for a, b, c in rows], [x, y]))
        return sp.Matrix(sol)
    if key == 'sys-three':
        rows = [[sp.Rational(v) for v in row] for row in p['rows']]
        c = count(sp.linsolve([a * x + b * y + cz * z - d for a, b, cz, d in rows], [x, y, z]))
        return c
    if key == 'sys-param':
        a, b, c, l, d = p['a'], p['b'], p['c'], p['lam'], p['d']
        coef = sp.Matrix([[a, b], [l * a, k]])
        (kv,) = sp.solve(coef.det(), k)
        aug = sp.Matrix([[a, b, c], [l * a, kv, d]])
        return kv if aug.rank() > coef.subs(k, kv).rank() else None
    if key == 'eig-vector':
        A, v = mat(p['A']), mat(p['v'])
        i = next(i for i in range(2) if v[i] != 0)
        val = (A * v)[i] / v[i]
        return val if A * v == val * v else None
    if key in ('eig-triangular', 'eig-2x2'):
        return set(mat(p['A']).eigenvals())
    if key == 'eig-det-trace':
        n = len(p['lams'])
        A = triangular(p['lams'], n)
        return A.det() if p['ask'] == 'det' else A.trace()
    if key == 'eig-transform':
        l, kk = p['lam'], p['k']
        A = sp.Matrix([[l, 1], [0, l + 11]])
        v = sp.Matrix([1, 0])
        assert A * v == l * v
        B = {'inv': A.inv(), 'shift': A + kk * sp.eye(2), 'scale': kk * A}[p['op']]
        return (B * v)[0] / v[0]
    if key == 'tr-column':
        e = sp.Matrix([1, 0]) if p['j'] == 0 else sp.Matrix([0, 1])
        return mat(p['A']) * e
    if key == 'tr-recognize':
        if p['kind'] == 'shape':
            return GEOMETRY[p['key']]
        kk = sp.Rational(p['k'])
        if p['kind'] == 'stretch':
            return from_images((kk, 0), (0, 1)) if p['axis'] == 'x' else from_images((1, 0), (0, kk))
        return from_images((1, 0), (kk, 1))
    if key == 'tr-area':
        return abs(mat(p['A']).det())
    if key == 'tr-compose':
        first, second = MOVES[p['first']], MOVES[p['second']]
        images = [second(first(e)) for e in (sp.Matrix([1, 0]), sp.Matrix([0, 1]))]
        return from_images(images[0], images[1])
    if key == 'cap-det-combo':
        n = p['n']
        A = triangular([p['p']] + [1] * (n - 1), n)
        B = triangular([p['q']] + [1] * (n - 1), n).T
        return (A.inv() * B * B).det()
    if key == 'cap-shift-inverse':
        l, kk = p['lam'], p['k']
        A = sp.Matrix([[l, 1], [0, l + 13]])
        v = sp.Matrix([1, 0])
        return ((A - kk * sp.eye(2)).inv() * v)[0]
    if key == 'cap-area-compose':
        return abs((mat(p['B']) * mat(p['A'])).det())
    if key == 'cap-free-vars':
        A = mat(p['A'])
        return sp.Integer(A.cols - A.rank())
    if key == 'cap-trace-det':
        return set(sp.roots(lam ** 2 - p['t'] * lam + p['d'], lam))
    raise KeyError(f'no independent check for {key}')


# ---------------------------------------------------------------- comparisons

def to_sp(v):
    if isinstance(v, str) or v is None:
        return v
    if isinstance(v, sp.MatrixBase):
        return v
    if isinstance(v, list):
        return mat([[str(e) for e in row] for row in v])
    if isinstance(v, tuple):
        return sp.Matrix([sp.Rational(str(e)) for e in v])
    if isinstance(v, (set, frozenset)):
        return {sp.nsimplify(sp.Rational(str(e)) if isinstance(e, F) else e) for e in v}
    if isinstance(v, F):
        return sp.Rational(v.numerator, v.denominator)
    return sp.sympify(v)


def same(a, b):
    """Two answers are equal: matrices, vectors, sets, numbers or plain text."""
    a, b = to_sp(a), to_sp(b)
    if a is None or b is None:
        return False
    if isinstance(a, str) or isinstance(b, str):
        return a == b
    if isinstance(a, sp.MatrixBase) or isinstance(b, sp.MatrixBase):
        return isinstance(a, sp.MatrixBase) and isinstance(b, sp.MatrixBase) and a.shape == b.shape and (a - b).is_zero_matrix
    if isinstance(a, set) or isinstance(b, set):
        return isinstance(a, set) and isinstance(b, set) and a == b
    return sp.simplify(a - b) == 0


def problems(key, d):
    """Every reason this draw can't be used, or none."""
    out = []
    t = truth(key, d['params'])
    label, value = d['right']
    if t is None or not same(value, t):
        out.append('right answer disagrees with sympy')
    if len(d['wrongs']) != 3:
        out.append('needs three wrong choices')
    for wl, wv, why in d['wrongs']:
        if t is not None and same(wv, t):
            out.append('a wrong choice is actually right')
        if not why:
            out.append('a wrong choice names no mistake')
    labels = [label] + [w[0] for w in d['wrongs']]
    if len(set(labels)) != 4:
        out.append('two choices read the same')
    values = [value] + [w[1] for w in d['wrongs']]
    for i, j in itertools.combinations(range(4), 2):
        if same(values[i], values[j]):
            out.append('two choices are equal')
    return sorted(set(out))


# ---------------------------------------------------------------- making puzzles

def grid(v):
    """A matrix as rows of text, or a vector as one column, for the game to draw."""
    if isinstance(v, list):
        return [[T.fmt(e) for e in row] for row in v]
    if isinstance(v, tuple):
        return [[T.fmt(e)] for e in v]
    return None


def make(seed, slot, seen, rejected):
    key = slot['template']
    concept, level, maker = T.TEMPLATES[key]
    for attempt in range(ATTEMPTS):
        r = random.Random(f'{seed}:{slot["label"]}:{attempt}')
        try:
            d = maker(r)
        except T.Skip as e:
            reason = f'no clear puzzle ({e})'
        else:
            bad = problems(key, d)
            if not bad:
                order = r.sample(range(4), 4)
                options = [d['right']] + [(wl, wv) for wl, wv, _ in d['wrongs']]
                picked = [options[i] for i in order]
                choices = [o[0] for o in picked]
                fingerprint = json.dumps([d['prompt'], [mm[0] + str(grid(mm[1])) for mm in d['matrices']], sorted(choices)])
                if fingerprint not in seen:
                    seen.add(fingerprint)
                    why = {wl: m for wl, _, m in d['wrongs']}
                    notes = ' '.join(f'{"“" + c + "”" if ":" in c else c}: {why[c]}' for c in choices if c != d['right'][0])
                    out = {
                        'template': key, 'concept': concept, 'level': level,
                        'title': d['title'], 'prompt': d['prompt'],
                        'choices': choices, 'answer': choices.index(d['right'][0]),
                        'explanation': f'{d["reason"]} {notes}', 'moral': d['moral'],
                        'steps': d['steps'], 'size': d['size'], 'seed': f'{seed}:{slot["label"]}:{attempt}',
                    }
                    if d['matrices']:
                        out['matrices'] = [{'name': n, 'rows': grid(m)} for n, m in d['matrices']]
                    grids = [grid(v) if isinstance(v, list) else None for _, v in picked]
                    if any(grids):
                        out['grids'] = grids
                    return out
                reason = 'the same as an earlier puzzle'
            else:
                reason = '; '.join(bad)
        rejected.setdefault(key, {})
        rejected[key][reason] = rejected[key].get(reason, 0) + 1
    raise SystemExit(f'{key} ({slot["label"]}): no puzzle passed the checks in {ATTEMPTS} draws: {rejected.get(key)}')


def main():
    req = json.load(sys.stdin)
    seen, rejected = set(), {}
    puzzles = [make(req['seed'], s, seen, rejected) for s in req['slots']]
    json.dump({'puzzles': puzzles, 'rejected': rejected}, sys.stdout, ensure_ascii=False)


if __name__ == '__main__':
    main()
