"""MatrixFables puzzle templates.

Each template draws a few values from a seeded random stream and returns one multiple-choice
puzzle: the right answer, worked out with plain Python arithmetic on exact fractions, and three
wrong choices, each the exact result of a named, common mistake. Nothing here is trusted on its
own: tools/check.py works out every right answer again, independently, with sympy, and rejects a
draw if the two disagree, if a wrong choice is secretly right, or if two choices coincide.

Values: a number is a Fraction, a matrix a list of rows, a vector a tuple, a set of eigenvalues a
frozenset, and anything else (a size, "Infinitely many") plain text. Every label is formatted
here, in plain Unicode; sympy never prints anything a player sees.

A template returns a dict:
  title, prompt          what the player reads
  matrices               [(name, matrix or vector)] shown as small grids above the prompt
  right                  (label, value)
  reason                 why the right answer is right (the start of the explanation)
  wrongs                 three (label, value, mistake)
  moral                  one line
  params                 the drawn values, which check.py uses to work out the answer itself
  steps, size            difficulty inputs: reasoning steps, and the matrix size
"""
from fractions import Fraction as F

WORDS = {2: 'two', 3: 'three', 4: 'four'}


class Skip(Exception):
    """This draw can't make a clear puzzle; draw again."""


def need(cond, why):
    if not cond:
        raise Skip(why)


# ---------------------------------------------------------------- formatting (plain Unicode)

def fmt(x):
    x = F(x)
    s = str(x.numerator) if x.denominator == 1 else f'{abs(x.numerator)}/{x.denominator}'
    if x.denominator != 1 and x < 0:
        s = '−' + s
    return s.replace('-', '−')


def par(x):
    """A number inside a product: negatives in parentheses."""
    return f'({fmt(x)})' if F(x) < 0 else fmt(x)


def mlabel(M):
    return '[' + '; '.join(', '.join(fmt(x) for x in row) for row in M) + ']'


def vlabel(v):
    return '(' + ', '.join(fmt(x) for x in v) + ')'


def slabel(values):
    vals = sorted(F(v) for v in values)
    if len(set(vals)) == 1:
        return f'{fmt(vals[0])} (twice)'
    return ' and '.join(fmt(v) for v in vals) if len(vals) == 2 else ', '.join(fmt(v) for v in vals[:-1]) + f' and {fmt(vals[-1])}'


def combo(al, be):
    """'2·row 1 − row 2', leaving out zero terms and writing 1 as nothing."""
    out = ''
    for c, name in ((F(al), 'row 1'), (F(be), 'row 2')):
        if c == 0:
            continue
        mag = name if abs(c) == 1 else f'{fmt(abs(c))}·{name}'
        out += (('−' if c < 0 else '') + mag) if not out else ((' − ' if c < 0 else ' + ') + mag)
    return out


def ident(k):
    """'A + 2I', 'A − I'."""
    mag = 'I' if abs(k) == 1 else f'{fmt(abs(k))}I'
    return f'A + {mag}' if k > 0 else f'A − {mag}'


def eq(coefs, const, names='xyz'):
    out = ''
    for c, v in zip(coefs, names):
        c = F(c)
        if c == 0:
            continue
        mag = '' if abs(c) == 1 else fmt(abs(c))
        if not out:
            out = ('−' if c < 0 else '') + mag + v
        else:
            out += (' − ' if c < 0 else ' + ') + mag + v
    return f'{out or "0"} = {fmt(const)}'


# ---------------------------------------------------------------- exact matrix arithmetic

def M(rows):
    return [[F(x) for x in row] for row in rows]


def mmul(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(len(B))) for j in range(len(B[0]))] for i in range(len(A))]


def mvec(A, v):
    return tuple(sum(A[i][k] * v[k] for k in range(len(v))) for i in range(len(A)))


def madd(A, B):
    return [[a + b for a, b in zip(ra, rb)] for ra, rb in zip(A, B)]


def mscale(k, A):
    return [[k * a for a in row] for row in A]


def mT(A):
    return [list(col) for col in zip(*A)]


def mhad(A, B):
    return [[a * b for a, b in zip(ra, rb)] for ra, rb in zip(A, B)]


def det2(A):
    return A[0][0] * A[1][1] - A[0][1] * A[1][0]


def det3(A):
    (a, b, c), (d, e, f), (g, h, i) = A
    return a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)


def inv2(A):
    d = det2(A)
    (a, b), (c, e) = A
    return [[e / d, -b / d], [-c / d, a / d]]


def eye(n, k=1):
    return [[F(k) if i == j else F(0) for j in range(n)] for i in range(n)]


def rmat(r, n, m, lo=-3, hi=5, nonzero=False):
    out = []
    for _ in range(n):
        row = []
        for _ in range(m):
            x = r.randint(lo, hi)
            while nonzero and x == 0:
                x = r.randint(lo, hi)
            row.append(F(x))
        out.append(row)
    return out


def small(*mats, limit=99):
    """Keep every entry readable."""
    for A in mats:
        flat = [x for row in A for x in row] if isinstance(A, list) else list(A) if isinstance(A, tuple) else [A]
        need(all(abs(F(x)) <= limit for x in flat), 'entries too large to read')


def unimodular(r):
    """A random 2×2 integer matrix with determinant 1, and its integer inverse."""
    s, t = r.randint(-2, 2), r.randint(-2, 2)
    need(s or t, 'the identity')
    P = mmul(M([[1, s], [0, 1]]), M([[1, 0], [t, 1]]))
    Pinv = mmul(M([[1, 0], [-t, 1]]), M([[1, -s], [0, 1]]))
    return P, Pinv


def raw(A):
    """A matrix or vector as plain numbers, for params."""
    if isinstance(A, tuple):
        return [str(x) for x in A]
    return [[str(x) for x in row] for row in A]


# ---------------------------------------------------------------- products

def prod_mat_vec(r):
    A = rmat(r, 2, 2, -3, 5)
    v = (F(r.randint(-2, 3)), F(r.randint(-2, 3)))
    need(any(v), 'zero vector')
    (a, b), (c, d) = A
    Av = mvec(A, v)
    return {
        'title': 'Matrix times vector',
        'prompt': 'What is Av?',
        'matrices': [('A', A), ('v', v)],
        'right': (vlabel(Av), Av),
        'reason': f'Each entry is a row of A times v: {par(a)}·{par(v[0])} + {par(b)}·{par(v[1])} = {fmt(Av[0])} and {par(c)}·{par(v[0])} + {par(d)}·{par(v[1])} = {fmt(Av[1])}.',
        'wrongs': [
            (vlabel(mvec(mT(A), v)), mvec(mT(A), v), 'went down the columns instead of across the rows.'),
            (vlabel((a, b)), (a, b), 'returned the first row.'),
            (vlabel((a * v[0], d * v[1])), (a * v[0], d * v[1]), 'used only the diagonal entries.'),
        ],
        'moral': 'Matrix times vector: each row against the vector.',
        'params': {'A': raw(A), 'v': raw(v)}, 'steps': 1, 'size': 2,
    }


def prod_entry(r):
    n = r.choice([2, 3])
    A, B = rmat(r, n, n, -3, 4), rmat(r, n, n, -3, 4)
    i, j = r.randrange(n), r.randrange(n)
    right = sum(A[i][k] * B[k][j] for k in range(n))
    terms = ' + '.join(f'{par(A[i][k])}·{par(B[k][j])}' for k in range(n))
    return {
        'title': 'One entry of a product',
        'prompt': f'What is the entry in row {i + 1}, column {j + 1} of AB?',
        'matrices': [('A', A), ('B', B)],
        'right': (fmt(right), right),
        'reason': f'Row {i + 1} of A times column {j + 1} of B: {terms} = {fmt(right)}.',
        'wrongs': [
            (fmt(sum(A[i][k] * B[j][k] for k in range(n))), sum(A[i][k] * B[j][k] for k in range(n)), f'used row {j + 1} of B instead of column {j + 1}.'),
            (fmt(sum(A[k][i] * B[k][j] for k in range(n))), sum(A[k][i] * B[k][j] for k in range(n)), f'used column {i + 1} of A instead of row {i + 1}.'),
            (fmt(A[i][j] * B[i][j]), A[i][j] * B[i][j], 'multiplied the two entries in that position, entry by entry.'),
        ],
        'moral': 'Each entry of AB is a row of A times a column of B.',
        'params': {'A': raw(A), 'B': raw(B), 'i': i, 'j': j}, 'steps': 1, 'size': n,
    }


def prod_shape(r):
    m, n, p = r.sample(range(2, 8), 3)
    return {
        'title': 'The size of a product',
        'prompt': f'A is {m} × {n} and B is {n} × {p} (rows × columns). What size is AB?',
        'matrices': [],
        'right': (f'{m} × {p}', f'{m} × {p}'),
        'reason': f'AB has A\'s {m} rows and B\'s {p} columns. The inner sizes, {n} and {n}, must match, and then they disappear.',
        'wrongs': [
            (f'{n} × {n}', f'{n} × {n}', 'used the inner sizes, which must match and then disappear.'),
            (f'{m} × {n}', f'{m} × {n}', 'gave A\'s size.'),
            (f'{p} × {m}', f'{p} × {m}', 'reversed the order: that would be the size of BᵀAᵀ, not AB.'),
        ],
        'moral': '(m × n) times (n × p) gives m × p.',
        'params': {'m': m, 'n': n, 'p': p}, 'steps': 1, 'size': 2,
    }


def prod_ab_ba(r):
    A, B = rmat(r, 2, 2, -2, 3), rmat(r, 2, 2, -2, 3)
    AB, BA = mmul(A, B), mmul(B, A)
    need(AB != BA, 'they commute')
    return {
        'title': 'Order matters',
        'prompt': 'What is AB?',
        'matrices': [('A', A), ('B', B)],
        'right': (mlabel(AB), AB),
        'reason': f'Row i of A times column j of B, for each entry. Note BA = {mlabel(BA)} is different: order matters.',
        'wrongs': [
            (mlabel(BA), BA, 'that\'s BA.'),
            (mlabel(madd(A, B)), madd(A, B), 'added the matrices instead of multiplying.'),
            (mlabel(mhad(A, B)), mhad(A, B), 'multiplied entry by entry.'),
        ],
        'moral': 'Matrix multiplication isn\'t commutative: AB and BA can differ.',
        'params': {'A': raw(A), 'B': raw(B)}, 'steps': 2, 'size': 2,
    }


def prod_transpose(r):
    A, B = rmat(r, 2, 2, -2, 3), rmat(r, 2, 2, -2, 3)
    right = mT(mmul(A, B))
    return {
        'title': 'Transpose of a product',
        'prompt': 'What is (AB)ᵀ, the transpose of AB?',
        'matrices': [('A', A), ('B', B)],
        'right': (mlabel(right), right),
        'reason': f'AB = {mlabel(mmul(A, B))}, and its transpose swaps rows and columns: {mlabel(right)}. That equals BᵀAᵀ: the order reverses.',
        'wrongs': [
            (mlabel(mmul(mT(A), mT(B))), mmul(mT(A), mT(B)), 'transposed each matrix but kept the order: (AB)ᵀ = BᵀAᵀ.'),
            (mlabel(mmul(A, B)), mmul(A, B), 'forgot to transpose.'),
            (mlabel(mmul(B, A)), mmul(B, A), 'reversed the order but forgot to transpose.'),
        ],
        'moral': '(AB)ᵀ = BᵀAᵀ: transposing reverses a product.',
        'params': {'A': raw(A), 'B': raw(B)}, 'steps': 2, 'size': 2,
    }


def prod_square(r):
    A, B = rmat(r, 2, 2, -2, 2), rmat(r, 2, 2, -2, 2)
    AB, BA = mmul(A, B), mmul(B, A)
    need(AB != BA, 'they commute')
    A2, B2 = mmul(A, A), mmul(B, B)
    S = madd(A, B)
    right = mmul(S, S)
    return {
        'title': 'Square of a sum',
        'prompt': 'What is (A + B)²?',
        'matrices': [('A', A), ('B', B)],
        'right': (mlabel(right), right),
        'reason': f'A + B = {mlabel(S)}, and (A + B)(A + B) = {mlabel(right)}. Expanded, it is A² + AB + BA + B², and AB ≠ BA here.',
        'wrongs': [
            (mlabel(madd(madd(A2, mscale(2, AB)), B2)), madd(madd(A2, mscale(2, AB)), B2), 'used A² + 2AB + B², which assumes AB = BA.'),
            (mlabel(madd(A2, B2)), madd(A2, B2), 'dropped the middle terms: A² + B².'),
            (mlabel(madd(madd(A2, mscale(2, BA)), B2)), madd(madd(A2, mscale(2, BA)), B2), 'doubled BA instead of adding AB + BA.'),
        ],
        'moral': 'For matrices, (A + B)² = A² + AB + BA + B²: AB and BA needn\'t match.',
        'params': {'A': raw(A), 'B': raw(B)}, 'steps': 3, 'size': 2,
    }


# ---------------------------------------------------------------- determinants

def det_2x2(r):
    if r.random() < 0.3:
        a, b = r.randint(1, 5), r.randint(-3, 5)
        k = r.choice([2, 3, -2])
        A = M([[a, b], [k * a, k * b]])
    else:
        A = rmat(r, 2, 2, -3, 6)
    (a, b), (c, d) = A
    D = det2(A)
    flat = 'The rows are multiples of each other, so the matrix squashes the plane flat.' if D == 0 else ''
    return {
        'title': 'A 2 × 2 determinant',
        'prompt': 'What is det A?',
        'matrices': [('A', A)],
        'right': (fmt(D), D),
        'reason': f'ad − bc = {par(a)}·{par(d)} − {par(b)}·{par(c)} = {fmt(D)}. {flat}'.strip(),
        'wrongs': [
            (fmt(a * d + b * c), a * d + b * c, 'added ad + bc.'),
            (fmt(a * d), a * d, 'took only ad.'),
            (fmt(b * c - a * d), b * c - a * d, 'subtracted the wrong way: bc − ad.') if D != 0
            else (fmt(-a * d - b * c), -a * d - b * c, 'subtracted both products: −ad − bc.'),
        ],
        'moral': 'Determinant zero: the columns lie on one line, and there\'s no inverse.' if D == 0 else 'det [a b; c d] = ad − bc: the main diagonal minus the other one.',
        'params': {'A': raw(A)}, 'steps': 1, 'size': 2,
    }


def det_singular(r):
    a, b = r.randint(1, 5), r.randint(1, 5)
    k = r.choice([2, 3, -1, -2])
    S = M([[a, b], [k * a, k * b]]) if r.random() < 0.5 else M([[a, k * a], [b, k * b]])
    Z = M([[r.randint(1, 5), 0], [r.randint(1, 5), r.randint(1, 5)]])
    N = rmat(r, 2, 2, 1, 5)
    if det2(N) > 0:
        N = [N[1], N[0]]
    x, y = r.randint(1, 5), r.randint(1, 5)
    Rp = M([[x, x], [y, r.randint(1, 6)]])
    need(det2(Z) != 0 and det2(N) < 0 and det2(Rp) != 0, 'a wrong choice is singular')
    return {
        'title': 'No inverse',
        'prompt': 'Which of these matrices has no inverse?',
        'matrices': [],
        'right': (mlabel(S), S),
        'reason': f'{mlabel(S)} has determinant {par(S[0][0])}·{par(S[1][1])} − {par(S[0][1])}·{par(S[1][0])} = 0: one row is a multiple of the other, so it squashes the plane onto a line and can\'t be undone.',
        'wrongs': [
            (mlabel(Z), Z, f'it has a zero entry, but its determinant is {fmt(det2(Z))}, so it has an inverse.'),
            (mlabel(N), N, f'its determinant is negative, {fmt(det2(N))}, but any nonzero determinant means an inverse.'),
            (mlabel(Rp), Rp, f'it repeats an entry, but its determinant is {fmt(det2(Rp))}, so it has an inverse.'),
        ],
        'moral': 'A matrix has an inverse exactly when its determinant isn\'t zero.',
        'params': {'choices': [raw(S), raw(Z), raw(N), raw(Rp)]}, 'steps': 2, 'size': 2,
    }


def det_triangular(r):
    lower = r.random() < 0.5
    A = [[F(0)] * 3 for _ in range(3)]
    for i in range(3):
        A[i][i] = F(r.choice([-3, -2, -1, 2, 3, 4]))
        for j in range(3):
            if (j > i and not lower) or (j < i and lower):
                A[i][j] = F(r.randint(-4, 6))
    diag = [A[i][i] for i in range(3)]
    prod = diag[0] * diag[1] * diag[2]
    allp = F(1)
    for row in A:
        for x in row:
            if x:
                allp *= x
    small([[allp]], limit=999)
    return {
        'title': 'A triangular determinant',
        'prompt': 'What is det A?',
        'matrices': [('A', A)],
        'right': (fmt(prod), prod),
        'reason': f'A is triangular, so its determinant is the product of the diagonal: {"·".join(par(x) for x in diag)} = {fmt(prod)}.',
        'wrongs': [
            (fmt(sum(diag)), sum(diag), 'added the diagonal entries: that\'s the trace.'),
            ('0', F(0), 'thought the zeros make the determinant zero; it\'s zero only if a diagonal entry is.'),
            (fmt(allp), allp, 'multiplied every nonzero entry, not just the diagonal.'),
        ],
        'moral': 'A triangular matrix\'s determinant is the product of its diagonal.',
        'params': {'A': raw(A)}, 'steps': 1, 'size': 3,
    }


def det_product(r):
    n = r.choice([2, 3])
    p, q = r.choice([-3, -2, 2, 3, 4, 5]), r.choice([-2, -1, 2, 3, 4, 6])
    name = r.choice(['AB', 'BA'])
    return {
        'title': 'Determinant of a product',
        'prompt': f'A and B are {n} × {n} matrices with det A = {fmt(p)} and det B = {fmt(q)}. What is det({name})?',
        'matrices': [],
        'right': (fmt(p * q), F(p * q)),
        'reason': f'det({name}) = det A · det B = {par(p)}·{par(q)} = {fmt(p * q)}, whatever the entries, and whether or not AB = BA.',
        'wrongs': [
            (fmt(p + q), F(p + q), 'added the determinants; they multiply.'),
            ('Can\'t tell without the entries', 'unknown', 'det(AB) = det A · det B always holds, so the entries aren\'t needed.'),
            (f'{fmt(p * q)}, but only if AB = BA', 'only if', 'det(AB) and det(BA) are equal even when AB ≠ BA.'),
        ],
        'moral': 'det(AB) = det A · det B.',
        'params': {'n': n, 'p': p, 'q': q, 'name': name}, 'steps': 1, 'size': n,
    }


def det_scale(r):
    n = r.choice([2, 3])
    k = r.choice([2, 3, -2, -1])
    d = r.choice([-3, -2, 2, 3, 4, 5])
    wrong3 = (k ** 3 * d, 'as if A were 3 × 3: for a 2 × 2 matrix, k is used twice.') if n == 2 else (k ** 2 * d, 'as if A were 2 × 2: for a 3 × 3 matrix, k is used three times.')
    kname = f'{fmt(k)}A' if k != -1 else '−A'
    return {
        'title': 'Scaling a determinant',
        'prompt': f'A is {n} × {n} with det A = {fmt(d)}. What is det({kname})?',
        'matrices': [],
        'right': (fmt(k ** n * d), F(k ** n * d)),
        'reason': f'Multiplying A by {fmt(k)} multiplies each of its {WORDS[n]} rows by {fmt(k)}, and each row scales the determinant: {"·".join([par(k)] * n)}·{par(d)} = {fmt(k ** n * d)}.',
        'wrongs': [
            (fmt(k * d), F(k * d), f'scaled only once; every one of the {WORDS[n]} rows is multiplied by {fmt(k)}.'),
            (fmt(d + k), F(d + k), f'added {fmt(k)}.'),
            (fmt(wrong3[0]), F(wrong3[0]), wrong3[1]),
        ],
        'moral': 'det(kA) = kⁿ det A for an n × n matrix.',
        'params': {'n': n, 'k': k, 'd': d}, 'steps': 2, 'size': n,
    }


def det_3x3(r):
    A = rmat(r, 3, 3, -2, 3)
    (a, b, c), (d, e, f), (g, h, i) = A
    D = det3(A)
    down = a * e * i + b * f * g + c * d * h
    nosign = a * (e * i - f * h) + b * (d * i - f * g) + c * (d * h - e * g)
    return {
        'title': 'A 3 × 3 determinant',
        'prompt': 'What is det A?',
        'matrices': [('A', A)],
        'right': (fmt(D), D),
        'reason': f'Along the first row, with signs + − +: {par(a)}·({fmt(e * i - f * h)}) − {par(b)}·({fmt(d * i - f * g)}) + {par(c)}·({fmt(d * h - e * g)}) = {fmt(D)}.',
        'wrongs': [
            (fmt(down), down, 'added the three down-diagonal products but forgot to subtract the three up-diagonal ones.'),
            (fmt(nosign), nosign, 'forgot the minus sign on the middle term.'),
            (fmt(a * e * i), a * e * i, 'multiplied only the main diagonal, which works only for triangular matrices.'),
        ],
        'moral': 'Expand along a row with alternating signs: + − +.',
        'params': {'A': raw(A)}, 'steps': 3, 'size': 3,
    }


# ---------------------------------------------------------------- rank

def rank_2x2(r):
    a, b = r.randint(-3, 5), r.randint(-3, 5)
    need(a or b, 'zero row')
    k = r.choice([2, 3, -1, -2, 0])
    A = M([[a, b], [k * a, k * b]])
    nz = sum(1 for row in A for x in row if x)
    why = 'The second row is all zeros' if k == 0 else f'The second row is {fmt(k)} times the first'
    return {
        'title': 'Rank',
        'prompt': 'What is the rank of A?',
        'matrices': [('A', A)],
        'right': ('1', F(1)),
        'reason': f'{why}, so only one direction is independent.',
        'wrongs': [
            ('2', F(2), 'counted the rows.'),
            ('0', F(0), 'rank 0 is only the zero matrix.'),
            (str(nz), F(nz), 'counted the nonzero entries.'),
        ],
        'moral': 'Rank counts independent rows, not rows.',
        'params': {'A': raw(A)}, 'steps': 1, 'size': 2,
    }


def rank_3x3(r):
    r1, r2 = [F(r.randint(-2, 4)) for _ in range(3)], [F(r.randint(-2, 4)) for _ in range(3)]
    al, be = r.randint(-2, 2), r.randint(-2, 2)
    need(al or be, 'trivial combination')
    one = r.random() < 0.3
    if one:
        k = r.choice([2, -1, 3])
        r2 = [k * x for x in r1]
        r3 = [al * x for x in r1]
        need(al, 'zero row')
        rank, how = 1, f'Row 2 is {fmt(k)} times row 1 and row 3 {"equals row 1" if al == 1 else "is " + fmt(al) + " times row 1"}'
    else:
        need(any(r1[i] * r2[j] != r1[j] * r2[i] for i in range(3) for j in range(3)), 'rows 1 and 2 parallel')
        r3 = [al * x + be * y for x, y in zip(r1, r2)]
        rank, how = 2, f'Row 3 = {combo(al, be)}, and rows 1 and 2 aren\'t multiples of each other'
    A = [r1, r2, r3]
    wrongs = [('3', F(3), 'counted the rows.'), ('0', F(0), 'rank 0 is only the zero matrix.')]
    wrongs.append(('2', F(2), 'noticed one dependent row, but the second row depends on the first too.') if rank == 1
                  else ('1', F(1), 'thought one dependent row leaves only one independent direction.'))
    return {
        'title': 'Rank',
        'prompt': 'What is the rank of A?',
        'matrices': [('A', A)],
        'right': (str(rank), F(rank)),
        'reason': f'{how}, so {WORDS.get(rank, "one") if rank > 1 else "one"} independent {"row remains" if rank == 1 else "rows remain"}.',
        'wrongs': wrongs,
        'moral': 'Rank counts independent rows, not rows.',
        'params': {'A': raw(A)}, 'steps': 2, 'size': 3,
    }


def rank_wide(r):
    m = r.choice([2, 3])
    base = [[F(r.randint(-2, 3)) for _ in range(4)] for _ in range(2)]
    zc = r.randrange(4) if r.random() < 0.5 else None
    if zc is not None:
        for row in base:
            row[zc] = F(0)
    if m == 2:
        k = r.choice([2, -1, 3, None])
        rows = [base[0], [k * x for x in base[0]]] if k else base
    else:
        al, be = r.randint(-2, 2), r.randint(-2, 2)
        rows = base + [[al * x + be * y for x, y in zip(*base)]]
    A = rows
    # Rank of A, worked out here by elimination on fractions.
    rank = elim_rank(A)
    need(rank >= 1, 'zero matrix')
    nzc = sum(1 for j in range(4) if any(A[i][j] for i in range(m)))
    return {
        'title': 'Rank of a wide matrix',
        'prompt': f'A is {m} × 4. What is its rank?',
        'matrices': [('A', A)],
        'right': (str(rank), F(rank)),
        'reason': f'Row reduce: {"one row is a multiple of the other" if m == 2 and rank == 1 else "the rows reduce to " + str(rank) + " independent ones"}, so the rank is {rank}. The rank can\'t exceed the number of rows, {m}.',
        'wrongs': [
            ('4', F(4), 'counted the columns; the rank is at most the number of rows.'),
            (str(m), F(m), 'counted the rows, but not all of them are independent.' if rank < m else 'counted the rows.'),
            (str(nzc), F(nzc), 'counted the columns that aren\'t all zero.'),
        ],
        'moral': 'Rank is at most the smaller of the two sizes, and often less.',
        'params': {'A': raw(A)}, 'steps': 3, 'size': 4,
    }


def elim_rank(A):
    rows = [list(r) for r in A]
    rank, col, n = 0, 0, len(rows[0])
    while rank < len(rows) and col < n:
        piv = next((i for i in range(rank, len(rows)) if rows[i][col] != 0), None)
        if piv is None:
            col += 1
            continue
        rows[rank], rows[piv] = rows[piv], rows[rank]
        for i in range(len(rows)):
            if i != rank and rows[i][col] != 0:
                f = rows[i][col] / rows[rank][col]
                rows[i] = [x - f * y for x, y in zip(rows[i], rows[rank])]
        rank += 1
        col += 1
    return rank


def rank_nullity(r):
    m, n = r.randint(2, 6), r.randint(3, 7)
    k = r.randint(1, min(m, n))
    return {
        'title': 'Free variables',
        'prompt': f'A is a {m} × {n} matrix of rank {k}. How many free variables does Ax = 0 have (the dimension of its null space)?',
        'matrices': [],
        'right': (str(n - k), F(n - k)),
        'reason': f'There are {n} unknowns, one per column, and the {k} independent {"row pins" if k == 1 else "rows pin"} down {k} of them. That leaves {n} − {k} = {n - k} free.',
        'wrongs': [
            (str(m - k), F(m - k), 'used the number of rows; free variables come from the columns.'),
            (str(k), F(k), 'gave the rank itself.'),
            (str(n), F(n), 'counted all the unknowns, free or not.'),
        ],
        'moral': 'Unknowns = rank + free variables.',
        'params': {'m': m, 'n': n, 'k': k}, 'steps': 2, 'size': n,
    }


# ---------------------------------------------------------------- inverses

def inv_scalar(r):
    n = r.choice([2, 3])
    k = F(r.choice([2, 3, 4, 5, -2, -3]))
    A = eye(n, k)
    return {
        'title': 'Undo a scaling',
        'prompt': 'What is A⁻¹?',
        'matrices': [('A', A)],
        'right': (mlabel(eye(n, 1 / k)), eye(n, 1 / k)),
        'reason': f'A multiplies every vector by {fmt(k)}; undoing that multiplies by 1/{par(k)}. Check: A times {mlabel(eye(n, 1 / k))} is the identity.',
        'wrongs': [
            (mlabel(eye(n, -k)), eye(n, -k), 'negated: that\'s the additive inverse, which gives the zero matrix when added.'),
            (mlabel(A), A, 'thought A is its own inverse; A·A scales by ' + fmt(k * k) + ', not 1.'),
            (mlabel(eye(n, -1 / k)), eye(n, -1 / k), 'took the reciprocal and also negated it.'),
        ],
        'moral': 'Inverse means "undo": AA⁻¹ = I.',
        'params': {'A': raw(A)}, 'steps': 1, 'size': n,
    }


def inv_diagonal(r):
    n = r.choice([2, 2, 3])
    ds = r.sample([2, 3, 4, 5, -2, -4], n)
    D = [[F(ds[i]) if i == j else F(0) for j in range(n)] for i in range(n)]
    right = [[1 / D[i][i] if i == j else F(0) for j in range(n)] for i in range(n)]
    perm = list(range(n))[::-1]
    swapped = [[D[perm[i]][perm[i]] if i == j else F(0) for j in range(n)] for i in range(n)]
    recip_swapped = [[1 / D[perm[i]][perm[i]] if i == j else F(0) for j in range(n)] for i in range(n)]
    return {
        'title': 'Inverse of a diagonal matrix',
        'prompt': 'What is A⁻¹?',
        'matrices': [('A', D)],
        'right': (mlabel(right), right),
        'reason': 'A diagonal matrix inverts entry by entry: each diagonal entry becomes its reciprocal. Check: the product is the identity.',
        'wrongs': [
            (mlabel(mscale(-1, D)), mscale(-1, D), 'negated, which is the additive inverse.'),
            (mlabel(swapped), swapped, 'reversed the diagonal entries.'),
            (mlabel(recip_swapped), recip_swapped, 'took reciprocals but put them in the wrong places.'),
        ],
        'moral': 'Inverse means "undo": AA⁻¹ = I.',
        'params': {'A': raw(D)}, 'steps': 1, 'size': n,
    }


def inv_solve(r):
    P, Pinv = unimodular(r)
    if r.random() < 0.5:
        P, Pinv = Pinv, P
    A, Ai = P, Pinv
    b = (F(r.randint(-3, 4)), F(r.randint(-3, 4)))
    need(any(b), 'zero b')
    x = mvec(Ai, b)
    small(A, Ai, x)
    return {
        'title': 'Solve with the inverse',
        'prompt': 'Ax = b, and A⁻¹ is given. What is x?',
        'matrices': [('A', A), ('A⁻¹', Ai), ('b', b)],
        'right': (vlabel(x), x),
        'reason': f'Multiply both sides by A⁻¹: x = A⁻¹b = {vlabel(x)}. Check: A{vlabel(x)} = {vlabel(mvec(A, x))}.',
        'wrongs': [
            (vlabel(mvec(A, b)), mvec(A, b), 'multiplied by A instead of undoing it.'),
            (vlabel(mvec(mT(Ai), b)), mvec(mT(Ai), b), 'used the columns of A⁻¹ instead of its rows.'),
            (vlabel(mvec(mT(A), b)), mvec(mT(A), b), 'transposed A instead of inverting it.'),
        ],
        'moral': 'To solve Ax = b, undo A: x = A⁻¹b.',
        'params': {'A': raw(A), 'b': raw(b)}, 'steps': 2, 'size': 2,
    }


def inv_2x2(r):
    A = rmat(r, 2, 2, -3, 5, nonzero=True)
    D = det2(A)
    need(D not in (0, 1), 'singular, or det 1')
    (a, b), (c, d) = A
    right = inv2(A)
    adj = M([[d, -b], [-c, a]])
    small(right)
    return {
        'title': 'Inverse of a 2 × 2 matrix',
        'prompt': 'What is A⁻¹?',
        'matrices': [('A', A)],
        'right': (mlabel(right), right),
        'reason': f'Swap a and d, negate b and c, and divide by det A = {fmt(D)}: (1/{par(D)})·{mlabel(adj)} = {mlabel(right)}.',
        'wrongs': [
            (mlabel([[1 / x for x in row] for row in A]), [[1 / x for x in row] for row in A], 'took the reciprocal of each entry, which only works for diagonal matrices.'),
            (mlabel(adj), adj, 'forgot to divide by the determinant.'),
            (mlabel(mscale(1 / D, M([[a, -b], [-c, d]]))), mscale(1 / D, M([[a, -b], [-c, d]])), 'negated b and c but didn\'t swap a and d.'),
        ],
        'moral': '[a b; c d]⁻¹ = (1/(ad − bc))·[d −b; −c a].',
        'params': {'A': raw(A)}, 'steps': 3, 'size': 2,
    }


def inv_product(r):
    Ai, Bi = rmat(r, 2, 2, -2, 3), rmat(r, 2, 2, -2, 3)
    need(det2(Ai) != 0 and det2(Bi) != 0, 'singular')
    right = mmul(Bi, Ai)
    need(right != mmul(Ai, Bi), 'they commute')
    return {
        'title': 'Inverse of a product',
        'prompt': 'You know A⁻¹ and B⁻¹. What is (AB)⁻¹?',
        'matrices': [('A⁻¹', Ai), ('B⁻¹', Bi)],
        'right': (mlabel(right), right),
        'reason': f'To undo AB, undo B first, then A: (AB)⁻¹ = B⁻¹A⁻¹ = {mlabel(right)}.',
        'wrongs': [
            (mlabel(mmul(Ai, Bi)), mmul(Ai, Bi), 'kept the order; inverting a product reverses it.'),
            (mlabel(madd(Ai, Bi)), madd(Ai, Bi), 'added the inverses.'),
            (mlabel(mhad(Ai, Bi)), mhad(Ai, Bi), 'multiplied entry by entry.'),
        ],
        'moral': 'Socks and shoes: (AB)⁻¹ = B⁻¹A⁻¹.',
        'params': {'Ai': raw(Ai), 'Bi': raw(Bi)}, 'steps': 3, 'size': 2,
    }


# ---------------------------------------------------------------- systems

COUNTS = ['Exactly one', 'None', 'Infinitely many', 'Exactly two']


def sys_count(r):
    kind = r.choice(['one', 'none', 'many'])
    a, b = r.randint(-3, 4), r.randint(-3, 4)
    need(a and b, 'zero coefficient')
    c = r.randint(-5, 9)
    k = r.choice([2, 3, -1, -2])
    if kind == 'one':
        a2, b2 = r.randint(-3, 4), r.randint(-3, 4)
        need(a * b2 - b * a2 != 0, 'parallel')
        c2 = r.randint(-5, 9)
    elif kind == 'none':
        a2, b2 = k * a, k * b
        c2 = k * c + r.choice([1, 2, -1, 3])
    else:
        a2, b2, c2 = k * a, k * b, k * c
    eqs = f'{eq((a, b), c)} and {eq((a2, b2), c2)}'
    right = {'one': 'Exactly one', 'none': 'None', 'many': 'Infinitely many'}[kind]
    if kind == 'one':
        reason = f'The left sides aren\'t multiples of each other (ad − bc = {fmt(a * b2 - b * a2)} ≠ 0), so the two lines have different slopes and cross once.'
        why = {'None': 'different numbers don\'t make lines parallel; only proportional left sides do.',
               'Infinitely many': 'that needs one equation to be a multiple of the other, which isn\'t so here.',
               'Exactly two': 'two different straight lines cross at most once.'}
    elif kind == 'none':
        reason = f'The second left side is {fmt(k)} times the first, but the right side isn\'t ({fmt(k)}·{par(c)} = {fmt(k * c)}, not {fmt(c2)}): the lines are parallel and never meet.'
        why = {'Exactly one': 'two equations in two unknowns don\'t guarantee a solution; these lines are parallel.',
               'Infinitely many': 'the left sides are multiples, but the right sides aren\'t scaled the same way, so the lines are parallel, not the same.',
               'Exactly two': 'lines meet at most once unless they are the same line.'}
    else:
        reason = f'The second equation is {fmt(k)} times the first, right side included: it\'s the same line, so every point on it works.'
        why = {'Exactly one': f'the second equation is just {fmt(k)} times the first, so it adds nothing new.',
               'None': 'proportional left sides with proportional right sides give the same line, not parallel ones.',
               'Exactly two': 'a system has none, one or infinitely many solutions, never exactly two.'}
    return {
        'title': 'How many solutions?',
        'prompt': f'How many solutions (x, y) does this system have? {eqs}.',
        'matrices': [],
        'right': (right, right),
        'reason': reason,
        'wrongs': [(w, w, why[w]) for w in COUNTS if w != right],
        'moral': 'Two lines: they cross once, never (parallel), or everywhere (the same line).',
        'params': {'rows': [[a, b, c], [a2, b2, c2]]}, 'steps': 2, 'size': 2,
    }


def sys_solve(r):
    x, y = F(r.randint(-4, 5)), F(r.randint(-4, 5))
    need(x != y, 'x = y')
    a, b, a2, b2 = (F(r.randint(-3, 4)) for _ in range(4))
    need(a and b and a2 and b2 and a * b2 - b * a2 != 0, 'degenerate')
    c, c2 = a * x + b * y, a2 * x + b2 * y
    lab = lambda X, Y: f'x = {fmt(X)}, y = {fmt(Y)}'
    alone = (c / a, F(0))
    return {
        'title': 'Solve the system',
        'prompt': f'Solve: {eq((a, b), c)} and {eq((a2, b2), c2)}.',
        'matrices': [],
        'right': (lab(x, y), (x, y)),
        'reason': f'Eliminate one unknown, then substitute back: x = {fmt(x)} and y = {fmt(y)}. Check: {par(a)}·{par(x)} + {par(b)}·{par(y)} = {fmt(c)} and {par(a2)}·{par(x)} + {par(b2)}·{par(y)} = {fmt(c2)}.',
        'wrongs': [
            (lab(y, x), (y, x), 'swapped x and y.'),
            (lab(*alone), alone, 'set y = 0 and solved the first equation alone; both equations must hold.'),
            (lab(x, -y), (x, -y), 'dropped a minus sign when substituting back.'),
        ],
        'moral': 'A solution must satisfy every equation: check it in both.',
        'params': {'rows': [[str(a), str(b), str(c)], [str(a2), str(b2), str(c2)]]}, 'steps': 2, 'size': 2,
    }


COUNTS3 = ['Exactly one', 'None', 'Infinitely many', 'Exactly three']


def sys_three(r):
    e1 = [F(r.randint(-2, 3)) for _ in range(4)]
    e2 = [F(r.randint(-2, 3)) for _ in range(4)]
    need(elim_rank([e1[:3], e2[:3]]) == 2, 'first two dependent')
    many = r.random() < 0.5
    e3 = [x + y for x, y in zip(e1, e2)]
    if not many:
        e3[3] += r.choice([1, 2, -1])
    right = 'Infinitely many' if many else 'None'
    if many:
        reason = 'The third equation is the sum of the first two, right side included, so it adds nothing: two equations in three unknowns leave a whole line of solutions.'
        why = {'Exactly one': 'three equations in three unknowns don\'t guarantee one solution: the third is the sum of the first two.',
               'None': 'the third equation follows from the other two, so it can\'t contradict them.',
               'Exactly three': 'a linear system has none, one or infinitely many solutions, never exactly three.'}
    else:
        reason = f'The left side of the third equation is the sum of the first two, but its right side isn\'t ({fmt(e1[3] + e2[3])}, not {fmt(e3[3])}): adding the first two contradicts it.'
        why = {'Exactly one': 'three equations in three unknowns don\'t guarantee a solution: these contradict each other.',
               'Infinitely many': 'the left sides depend on each other, but the right sides don\'t match, so they contradict.',
               'Exactly three': 'a linear system has none, one or infinitely many solutions, never exactly three.'}
    eqs = '; '.join(eq(e[:3], e[3]) for e in (e1, e2, e3))
    return {
        'title': 'Three equations',
        'prompt': f'How many solutions (x, y, z) does this system have? {eqs}.',
        'matrices': [],
        'right': (right, right),
        'reason': reason,
        'wrongs': [(w, w, why[w]) for w in COUNTS3 if w != right],
        'moral': 'Count independent equations, not equations.',
        'params': {'rows': [[str(x) for x in e] for e in (e1, e2, e3)]}, 'steps': 3, 'size': 3,
    }


def sys_param(r):
    a, b = r.randint(1, 4), r.choice([1, 2, 3, -1, -2])
    c = r.randint(-3, 6)
    lam = r.choice([2, 3, -1, -2])
    d = lam * c + r.choice([1, 2, -1])
    right = lam * b
    return {
        'title': 'When is there no solution?',
        'prompt': f'For which value of k does this system have no solution? {eq((a, b), c)} and {eq((lam * a,), d).split(" = ")[0]} + ky = {fmt(d)}.',
        'matrices': [],
        'right': (f'k = {fmt(right)}', F(right)),
        'reason': f'No solution needs parallel lines: the second left side must be {fmt(lam)} times the first, so k = {fmt(lam)}·{par(b)} = {fmt(right)}. The right side, {fmt(d)}, isn\'t {fmt(lam)}·{par(c)} = {fmt(lam * c)}, so the lines don\'t coincide.',
        'wrongs': [
            ('k = 0', F(0), 'making a coefficient zero doesn\'t make the lines parallel.'),
            (f'k = {fmt(-right)}', F(-right), 'a sign slip: parallel lines need the same ratio, sign included.'),
            (f'k = {fmt(b)}', F(b), f'matched the first equation\'s y-coefficient without scaling it by {fmt(lam)}.'),
        ],
        'moral': 'No solution: proportional left sides, right sides out of proportion.',
        'params': {'a': a, 'b': b, 'c': c, 'lam': lam, 'd': d}, 'steps': 3, 'size': 2,
    }


# ---------------------------------------------------------------- eigenvalues

def similar(r, p, q):
    """An integer 2×2 matrix with eigenvalues p and q, not triangular, and the change of basis."""
    P, Pinv = unimodular(r)
    A = mmul(mmul(P, M([[p, 0], [0, q]])), Pinv)
    need(A[0][1] != 0 and A[1][0] != 0, 'triangular')
    small(A, limit=30)
    return A, P


def eig_vector(r):
    lam, mu = r.sample([-2, -1, 2, 3, 4, 5], 2)
    A, P = similar(r, lam, mu)
    v = (P[0][0], P[1][0])
    Av = mvec(A, v)
    first = next(x for x in Av if x != 0)
    return {
        'title': 'An eigenvector',
        'prompt': 'v is an eigenvector of A. What is its eigenvalue?',
        'matrices': [('A', A), ('v', v)],
        'right': (fmt(lam), F(lam)),
        'reason': f'Av = {vlabel(Av)}, which is {fmt(lam)} times v = {vlabel(v)}. An eigenvector keeps its line; the eigenvalue is how much it stretches.',
        'wrongs': [
            (fmt(first), first, 'took an entry of Av, not the ratio of Av to v.'),
            (fmt(A[0][0]), A[0][0], 'read the top-left entry; only triangular matrices show their eigenvalues on the diagonal.'),
            (fmt(mu), F(mu), 'that\'s A\'s other eigenvalue, which belongs to a different eigenvector.'),
        ],
        'moral': 'An eigenvector keeps its direction: Av = λv.',
        'params': {'A': raw(A), 'v': raw(v)}, 'steps': 2, 'size': 2,
    }


def eig_triangular(r):
    a, d = r.sample([-2, -1, 1, 2, 3, 4, 5], 2)
    b = r.choice([x for x in range(-3, 6) if x not in (0, a, d)])
    lower = r.random() < 0.3
    A = M([[a, 0], [b, d]]) if lower else M([[a, b], [0, d]])
    rowpair = (a, 0) if lower else (a, b)
    colpair = (b, d) if lower else (b, d)
    return {
        'title': 'Eigenvalues on the diagonal',
        'prompt': 'What are the eigenvalues of A?',
        'matrices': [('A', A)],
        'right': (slabel((a, d)), frozenset([F(a), F(d)])),
        'reason': 'For a triangular matrix the eigenvalues are the diagonal entries: det(A − λI) is the product of the diagonal of A − λI.',
        'wrongs': [
            (slabel(rowpair), frozenset(map(F, rowpair)), 'read the first row.'),
            (slabel(colpair if not lower else (a, b)), frozenset(map(F, colpair if not lower else (a, b))), 'read the second column.' if not lower else 'read the first column.'),
            (slabel((a + d, a * d)), frozenset([F(a + d), F(a * d)]), 'gave the trace and the determinant, which are the sum and the product of the eigenvalues.'),
        ],
        'moral': 'Triangular matrices wear their eigenvalues on the diagonal.',
        'params': {'A': raw(A)}, 'steps': 1, 'size': 2,
    }


def eig_det_trace(r):
    n = r.choice([2, 3])
    lams = [r.choice([-2, -1, 1, 2, 3, 4]) for _ in range(n)]
    ask = r.choice(['det', 'trace'])
    prod, tot = F(1), F(sum(lams))
    for x in lams:
        prod *= x
    listed = slabel(lams)
    if ask == 'det':
        right, other, oname = prod, tot, 'that\'s the trace, the sum of the eigenvalues.'
        reason = f'The determinant is the product of the eigenvalues: {"·".join(par(x) for x in lams)} = {fmt(prod)}.'
    else:
        right, other, oname = tot, prod, 'that\'s the determinant, the product of the eigenvalues.'
        reason = f'The trace (the sum of the diagonal) is the sum of the eigenvalues: {" + ".join(par(x) for x in lams)} = {fmt(tot)}.'
    big = F(max(lams))
    return {
        'title': 'From the eigenvalues',
        'prompt': f'A is {n} × {n} with eigenvalues {listed}. What is {"det A" if ask == "det" else "the trace of A"}?',
        'matrices': [],
        'right': (fmt(right), right),
        'reason': reason,
        'wrongs': [
            (fmt(other), other, oname),
            (fmt(big), big, 'took the largest eigenvalue.'),
            ('Can\'t tell without the entries', 'unknown', 'the eigenvalues alone fix both the determinant and the trace.'),
        ],
        'moral': 'det A is the product of the eigenvalues; the trace is their sum.',
        'params': {'lams': lams, 'ask': ask}, 'steps': 1, 'size': n,
    }


def eig_2x2(r):
    p, q = r.sample([-3, -2, -1, 1, 2, 3, 4, 5], 2)
    A, _ = similar(r, p, q)
    tr, dt = A[0][0] + A[1][1], det2(A)
    return {
        'title': 'Eigenvalues of a 2 × 2 matrix',
        'prompt': 'What are the eigenvalues of A?',
        'matrices': [('A', A)],
        'right': (slabel((p, q)), frozenset([F(p), F(q)])),
        'reason': f'Solve det(A − λI) = λ² − (trace)λ + det = λ² − ({fmt(tr)})λ + ({fmt(dt)}) = 0: (λ − {par(p)})(λ − {par(q)}) = 0.',
        'wrongs': [
            (slabel((A[0][0], A[1][1])), frozenset([A[0][0], A[1][1]]), 'read the diagonal, which works only for triangular matrices.'),
            (slabel((-p, -q)), frozenset([F(-p), F(-q)]), 'a sign slip: the equation is λ² − (trace)λ + det = 0.'),
            (slabel((tr, dt)), frozenset([tr, dt]), 'gave the trace and the determinant, which are the sum and the product of the eigenvalues.'),
        ],
        'moral': 'For 2 × 2: λ² − (trace)λ + det = 0.',
        'params': {'A': raw(A)}, 'steps': 3, 'size': 2,
    }


def eig_transform(r):
    lam = r.choice([-3, -2, 2, 3, 4, 5])
    op = r.choice(['inv', 'shift', 'scale'])
    k = r.choice([2, 3, -2])
    if op == 'inv':
        name, right = 'A⁻¹', F(1, lam)
        wrongs = [(fmt(-lam), F(-lam), 'negated: that\'s the additive inverse, not the inverse.'),
                  (fmt(lam), F(lam), 'thought inverting leaves the eigenvalue unchanged.'),
                  (fmt(F(-1, lam)), F(-1, lam), 'took the reciprocal and also negated it.')]
        reason = f'Av = {fmt(lam)}v, so v = {fmt(lam)}·A⁻¹v, and A⁻¹v = (1/{par(lam)})v.'
    elif op == 'shift':
        name, right = ident(k), F(lam + k)
        wrongs = [(fmt(lam * k), F(lam * k), f'multiplied by {fmt(k)} instead of adding.'),
                  (fmt(lam), F(lam), 'thought the eigenvalue stays the same.'),
                  (fmt(lam - k), F(lam - k), 'shifted the wrong way.')]
        reason = f'({ident(k)})v = Av {"+" if k > 0 else "−"} {fmt(abs(k))}v = ({fmt(lam)} {"+" if k > 0 else "−"} {fmt(abs(k))})v = {fmt(lam + k)}v.'
    else:
        name, right = f'{fmt(k)}A', F(lam * k)
        wrongs = [(fmt(lam + k), F(lam + k), f'added {fmt(k)} instead of multiplying.'),
                  (fmt(lam), F(lam), 'thought the eigenvalue stays the same.'),
                  (fmt(lam * k * k), F(lam * k * k), f'scaled by {fmt(k)}² as for a 2 × 2 determinant; an eigenvalue scales once.')]
        reason = f'({fmt(k)}A)v = {fmt(k)}·Av = {fmt(k)}·{fmt(lam)}v = {fmt(lam * k)}v.'
    return {
        'title': 'Same eigenvector, new matrix',
        'prompt': f'A is 2 × 2, and Av = {fmt(lam)}v for a nonzero vector v. What eigenvalue does {name} have for the same v?',
        'matrices': [],
        'right': (fmt(right), right),
        'reason': reason,
        'wrongs': wrongs,
        'moral': 'Follow the eigenvector: apply the new matrix to v and see what multiplies it.',
        'params': {'lam': lam, 'op': op, 'k': k}, 'steps': 2, 'size': 2,
    }


# ---------------------------------------------------------------- transformations

def tr_column(r):
    A = rmat(r, 2, 2, -3, 5)
    j = r.randrange(2)
    e = '(1, 0)' if j == 0 else '(0, 1)'
    col = (A[0][j], A[1][j])
    other = (A[0][1 - j], A[1][1 - j])
    row = tuple(A[j])
    diag = (A[0][0], A[1][1])
    return {
        'title': 'Where does it go?',
        'prompt': f'Where does A send the point {e}?',
        'matrices': [('A', A)],
        'right': (vlabel(col), col),
        'reason': f'A{e} picks out column {j + 1} of A: {vlabel(col)}.',
        'wrongs': [
            (vlabel(row), row, 'read a row instead of a column.'),
            (vlabel(other), other, f'that\'s where the other basis vector, {"(0, 1)" if j == 0 else "(1, 0)"}, goes.'),
            (vlabel(diag), diag, 'read the diagonal.'),
        ],
        'moral': 'The columns of A are where (1, 0) and (0, 1) land.',
        'params': {'A': raw(A), 'j': j}, 'steps': 1, 'size': 2,
    }


SHAPES = {
    'ccw': ('rotates the plane 90° counterclockwise', [[0, -1], [1, 0]]),
    'cw': ('rotates the plane 90° clockwise', [[0, 1], [-1, 0]]),
    'half': ('rotates the plane 180°', [[-1, 0], [0, -1]]),
    'rx': ('reflects the plane across the x-axis', [[1, 0], [0, -1]]),
    'ry': ('reflects the plane across the y-axis', [[-1, 0], [0, 1]]),
    'rd': ('reflects the plane across the line y = x', [[0, 1], [1, 0]]),
    'ra': ('reflects the plane across the line y = −x', [[0, -1], [-1, 0]]),
}
WHY = {
    'ccw': 'that turns a quarter turn counterclockwise.', 'cw': 'that turns a quarter turn clockwise.',
    'half': 'that turns by 180°.', 'rx': 'that reflects across the x-axis.', 'ry': 'that reflects across the y-axis.',
    'rd': 'that reflects across y = x.', 'ra': 'that reflects across y = −x.',
}
CONFUSE = {'ccw': ['cw', 'rd', 'half'], 'cw': ['ccw', 'rd', 'half'], 'half': ['ccw', 'rx', 'ry'],
           'rx': ['ry', 'half', 'rd'], 'ry': ['rx', 'half', 'ra'], 'rd': ['ra', 'ccw', 'rx'], 'ra': ['rd', 'cw', 'ry']}


def tr_recognize(r):
    kind = r.choice(['shape', 'shape', 'stretch', 'shear'])
    if kind == 'shape':
        key = r.choice(list(SHAPES))
        desc, right = SHAPES[key]
        right = M(right)
        wrongs = [(mlabel(M(SHAPES[w][1])), M(SHAPES[w][1]), WHY[w]) for w in CONFUSE[key]]
        params = {'kind': 'shape', 'key': key}
        reason = f'Its columns are where (1, 0) and (0, 1) land: {vlabel((right[0][0], right[1][0]))} and {vlabel((right[0][1], right[1][1]))}.'
    elif kind == 'stretch':
        k = F(r.choice([2, 3, 4]))
        axis = r.choice(['x', 'y'])
        desc = f'stretches the plane by a factor of {fmt(k)} in the {axis}-direction only'
        right = M([[k, 0], [0, 1]]) if axis == 'x' else M([[1, 0], [0, k]])
        other = M([[1, 0], [0, k]]) if axis == 'x' else M([[k, 0], [0, 1]])
        shear = M([[1, k], [0, 1]]) if axis == 'x' else M([[1, 0], [k, 1]])
        wrongs = [(mlabel(other), other, f'that stretches in the {"y" if axis == "x" else "x"}-direction.'),
                  (mlabel(eye(2, k)), eye(2, k), 'that stretches in both directions.'),
                  (mlabel(shear), shear, 'that\'s a shear: it slides points sideways.')]
        params = {'kind': 'stretch', 'k': str(k), 'axis': axis}
        reason = f'(1, 0) goes to {vlabel((right[0][0], right[1][0]))} and (0, 1) to {vlabel((right[0][1], right[1][1]))}; those are the columns.'
    else:
        k = F(r.choice([1, 2, 3, -1, -2]))
        desc = f'shears the plane horizontally, sending (0, 1) to ({fmt(k)}, 1) and keeping (1, 0) fixed'
        right = M([[1, k], [0, 1]])
        wrongs = [(mlabel(M([[1, 0], [k, 1]])), M([[1, 0], [k, 1]]), 'that shears vertically: it moves (1, 0) instead.'),
                  (mlabel(M([[k, 0], [0, 1]])), M([[k, 0], [0, 1]]), 'that stretches; a shear keeps the diagonal at 1.'),
                  (mlabel(M([[1, -k], [0, 1]])), M([[1, -k], [0, 1]]), 'that shears the opposite way.')]
        params = {'kind': 'shear', 'k': str(k)}
        reason = f'(1, 0) stays put and (0, 1) goes to ({fmt(k)}, 1); those are the columns.'
    return {
        'title': 'Name that matrix',
        'prompt': f'Which matrix {desc}?',
        'matrices': [],
        'right': (mlabel(right), right),
        'reason': reason,
        'wrongs': wrongs,
        'moral': 'To build a matrix, ask where (1, 0) and (0, 1) go: those are its columns.',
        'params': params, 'steps': 1, 'size': 2,
    }


def tr_area(r):
    A = rmat(r, 2, 2, -3, 5)
    (a, b), (c, d) = A
    D = det2(A)
    need(D != 0, 'flat')
    wrongs = [(fmt(a * d + b * c), a * d + b * c, 'added ad + bc.'), (fmt(a * d), a * d, 'took only the diagonal product.')]
    wrongs.append((fmt(D), D, 'an area can\'t be negative: take the absolute value of the determinant.') if D < 0
                  else (fmt(a + d), a + d, 'used the trace, which says nothing about area.'))
    return {
        'title': 'Area of the image',
        'prompt': 'The unit square, with corners (0, 0), (1, 0), (0, 1) and (1, 1), goes through A. What is the area of its image?',
        'matrices': [('A', A)],
        'right': (fmt(abs(D)), abs(D)),
        'reason': f'A matrix multiplies every area by |det A|. Here det A = {par(a)}·{par(d)} − {par(b)}·{par(c)} = {fmt(D)}, so the area is {fmt(abs(D))}.',
        'wrongs': wrongs,
        'moral': '|det A| is the factor by which A scales area.',
        'params': {'A': raw(A)}, 'steps': 2, 'size': 2,
    }


MOVES = {
    'ccw': ('rotate 90° counterclockwise', [[0, -1], [1, 0]]),
    'cw': ('rotate 90° clockwise', [[0, 1], [-1, 0]]),
    'rx': ('reflect across the x-axis', [[1, 0], [0, -1]]),
    'ry': ('reflect across the y-axis', [[-1, 0], [0, 1]]),
    'rd': ('reflect across y = x', [[0, 1], [1, 0]]),
    'sx2': ('stretch by 2 in the x-direction', [[2, 0], [0, 1]]),
    'sy3': ('stretch by 3 in the y-direction', [[1, 0], [0, 3]]),
    'sh': ('shear, sending (0, 1) to (1, 1)', [[1, 1], [0, 1]]),
}


def tr_compose(r):
    k1, k2 = r.sample(list(MOVES), 2)
    (d1, m1), (d2, m2) = MOVES[k1], MOVES[k2]
    T1, T2 = M(m1), M(m2)
    right, wrong = mmul(T2, T1), mmul(T1, T2)
    need(right != wrong, 'they commute')
    return {
        'title': 'One after the other',
        'prompt': f'First {d1}, then {d2}. Which single matrix does both?',
        'matrices': [],
        'right': (mlabel(right), right),
        'reason': f'The first move is applied first, so it sits on the right: (second)(first) = {mlabel(T2)}·{mlabel(T1)} = {mlabel(right)}.',
        'wrongs': [
            (mlabel(wrong), wrong, 'multiplied in the wrong order: the first transformation goes on the right.'),
            (mlabel(madd(T1, T2)), madd(T1, T2), 'added the matrices; doing one after the other multiplies them.'),
            (mlabel(T2), T2, 'kept only the second move.'),
        ],
        'moral': 'Do T₁ then T₂: the matrix is T₂T₁, read right to left.',
        'params': {'first': k1, 'second': k2}, 'steps': 3, 'size': 2,
    }


# ---------------------------------------------------------------- Sunday capstones

def cap_det_combo(r):
    n = r.choice([2, 3])
    p = r.choice([-3, -2, 2, 3, 4, 5])
    q = r.choice([-2, 2, 3, 4])
    right = F(q * q, p)
    return {
        'title': 'Determinants together',
        'prompt': f'A and B are {n} × {n}, with det A = {fmt(p)} and det B = {fmt(q)}. What is det(A⁻¹B²)?',
        'matrices': [],
        'right': (fmt(right), right),
        'reason': f'Determinants multiply, and det(A⁻¹) = 1/det A: (1/{par(p)})·{par(q)}·{par(q)} = {fmt(right)}.',
        'wrongs': [
            (fmt(F(q * q * p)), F(q * q * p), 'didn\'t invert: det(A⁻¹) = 1/det A, not det A.'),
            (fmt(F(2 * q, p)), F(2 * q, p), 'doubled det B instead of squaring it: B² = B·B.'),
            (fmt(F(q * q) / (-p)), F(q * q) / (-p), 'treated det(A⁻¹) as −det A, then inverted that too: the inverse isn\'t a negative.'),
        ],
        'moral': 'det(A⁻¹) = 1/det A, and det(AB) = det A · det B.',
        'params': {'n': n, 'p': p, 'q': q}, 'steps': 3, 'size': n,
    }


def cap_shift_inverse(r):
    lam = r.choice([-2, 2, 3, 4, 5, 6])
    k = r.choice([1, 2, 3, -1, -2])
    need(lam != k and lam + k != 0, 'singular')
    shift = ident(-k)
    right = F(1, lam - k)
    return {
        'title': 'Shift, then invert',
        'prompt': f'Av = {fmt(lam)}v for a nonzero vector v. What eigenvalue does ({shift})⁻¹ have for the same v?',
        'matrices': [],
        'right': (fmt(right), right),
        'reason': f'Shifting first: ({shift})v = ({fmt(lam)} − {par(k)})v = {fmt(lam - k)}v. Inverting then gives 1/{par(lam - k)}{" = " + fmt(right) if lam - k < 0 else ""}.',
        'wrongs': [
            (fmt(F(1, lam) - k), F(1, lam) - k, 'inverted before shifting; the shift happens inside the inverse.'),
            (fmt(F(lam - k)), F(lam - k), 'shifted but forgot to invert.'),
            (fmt(F(1, lam + k)), F(1, lam + k), 'shifted the wrong way.'),
        ],
        'moral': 'Follow v through each step: shift, then invert.',
        'params': {'lam': lam, 'k': k}, 'steps': 3, 'size': 2,
    }


def cap_area_compose(r):
    A, B = rmat(r, 2, 2, -2, 3), rmat(r, 2, 2, -2, 3)
    dA, dB = det2(A), det2(B)
    need(dA != 0 and dB != 0, 'flat')
    right = abs(dA * dB)
    third = (fmt(dA * dB), dA * dB, 'an area can\'t be negative: take the absolute value.') if dA * dB < 0 else (fmt(abs(dA)), abs(dA), 'ignored the second matrix.')
    S = madd(A, B)
    return {
        'title': 'Area after two moves',
        'prompt': 'The unit square goes through A, and the result goes through B. What is the area of the final shape?',
        'matrices': [('A', A), ('B', B)],
        'right': (fmt(right), right),
        'reason': f'Each matrix scales area by its |det|: |{fmt(dA)}|·|{fmt(dB)}| = {fmt(right)}, the same as |det(BA)|.',
        'wrongs': [
            (fmt(abs(dA) + abs(dB)), abs(dA) + abs(dB), 'added the area factors; one scaling after another multiplies.'),
            (fmt(abs(det2(S))), abs(det2(S)), 'added the matrices; doing one after the other multiplies them.'),
            third,
        ],
        'moral': 'Areas scale by |det|, and determinants multiply.',
        'params': {'A': raw(A), 'B': raw(B)}, 'steps': 3, 'size': 2,
    }


def cap_free_vars(r):
    n = r.choice([3, 4])
    r1 = [F(r.randint(-2, 3)) for _ in range(n)]
    r2 = [F(r.randint(-2, 3)) for _ in range(n)]
    al, be = r.randint(-1, 2), r.randint(-1, 2)
    need(al or be, 'trivial')
    r3 = [al * x + be * y for x, y in zip(r1, r2)]
    A = [r1, r2, r3]
    rank = elim_rank(A)
    need(rank == 2, 'rank not 2')
    return {
        'title': 'How many free?',
        'prompt': f'A is 3 × {n}, and Ax = b has at least one solution. How many free variables does the solution have?',
        'matrices': [('A', A)],
        'right': (str(n - rank), F(n - rank)),
        'reason': f'Row 3 = {combo(al, be)}, so the rank is 2. With {n} unknowns, {n} − 2 = {n - 2} {"is" if n - 2 == 1 else "are"} free.',
        'wrongs': [
            (str(n - 3), F(n - 3), 'used the number of equations, not the rank: one equation depends on the others.'),
            ('2', F(2), 'gave the rank, the number of pinned-down variables.') if n - rank != 2 else ('3', F(3), 'counted the equations.'),
            (str(n), F(n), 'counted every unknown.'),
        ],
        'moral': 'Free variables = unknowns − rank, once a solution exists.',
        'params': {'A': raw(A)}, 'steps': 4, 'size': n,
    }


def cap_trace_det(r):
    p, q = r.sample([-3, -2, -1, 1, 2, 3, 4, 5, 6], 2)
    t, d = p + q, p * q
    need(t != 0, 'zero trace')
    half = F(t, 2)
    return {
        'title': 'Eigenvalues from two numbers',
        'prompt': f'A 2 × 2 matrix has trace {fmt(t)} and determinant {fmt(d)}. What are its eigenvalues?',
        'matrices': [],
        'right': (slabel((p, q)), frozenset([F(p), F(q)])),
        'reason': f'The eigenvalues solve λ² − ({fmt(t)})λ + ({fmt(d)}) = 0: they add to the trace and multiply to the determinant, so they are {slabel((p, q))}.',
        'wrongs': [
            (slabel((t, d)), frozenset([F(t), F(d)]), 'gave the trace and the determinant themselves.'),
            (slabel((-p, -q)), frozenset([F(-p), F(-q)]), 'a sign slip: the equation is λ² − (trace)λ + det = 0.'),
            (slabel((half, half)), frozenset([half]), 'split the trace evenly and ignored the determinant.'),
        ],
        'moral': 'Eigenvalues add to the trace and multiply to the determinant.',
        'params': {'t': t, 'd': d}, 'steps': 3, 'size': 2,
    }


# ---------------------------------------------------------------- the catalog

TEMPLATES = {
    # key: (concept, level, make)
    'prod-mat-vec': ('products', 1, prod_mat_vec),
    'prod-entry': ('products', 1, prod_entry),
    'prod-shape': ('products', 1, prod_shape),
    'prod-ab-ba': ('products', 2, prod_ab_ba),
    'prod-transpose': ('products', 2, prod_transpose),
    'prod-square': ('products', 3, prod_square),
    'det-2x2': ('determinants', 1, det_2x2),
    'det-singular': ('determinants', 1, det_singular),
    'det-triangular': ('determinants', 2, det_triangular),
    'det-product': ('determinants', 2, det_product),
    'det-scale': ('determinants', 3, det_scale),
    'det-3x3': ('determinants', 3, det_3x3),
    'rank-2x2': ('rank', 1, rank_2x2),
    'rank-3x3': ('rank', 2, rank_3x3),
    'rank-nullity': ('rank', 2, rank_nullity),
    'rank-wide': ('rank', 3, rank_wide),
    'inv-scalar': ('inverses', 1, inv_scalar),
    'inv-diagonal': ('inverses', 2, inv_diagonal),
    'inv-solve': ('inverses', 2, inv_solve),
    'inv-2x2': ('inverses', 3, inv_2x2),
    'inv-product': ('inverses', 3, inv_product),
    'sys-count': ('systems', 1, sys_count),
    'sys-solve': ('systems', 2, sys_solve),
    'sys-three': ('systems', 2, sys_three),
    'sys-param': ('systems', 3, sys_param),
    'eig-vector': ('eigen', 1, eig_vector),
    'eig-triangular': ('eigen', 2, eig_triangular),
    'eig-det-trace': ('eigen', 2, eig_det_trace),
    'eig-2x2': ('eigen', 3, eig_2x2),
    'eig-transform': ('eigen', 3, eig_transform),
    'tr-column': ('transformations', 1, tr_column),
    'tr-recognize': ('transformations', 1, tr_recognize),
    'tr-area': ('transformations', 2, tr_area),
    'tr-compose': ('transformations', 3, tr_compose),
    # Sunday capstones mix several ideas; in Unlimited they are filed as "mixed", level 3.
    'cap-det-combo': ('mixed', 4, cap_det_combo),
    'cap-shift-inverse': ('mixed', 4, cap_shift_inverse),
    'cap-area-compose': ('mixed', 4, cap_area_compose),
    'cap-free-vars': ('mixed', 4, cap_free_vars),
    'cap-trace-det': ('mixed', 4, cap_trace_det),
}
