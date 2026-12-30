# MatrixFables

Why AB isn't BA. A daily linear algebra puzzle built around the mistakes everyone makes with matrices: multiplying entry by entry, forgetting to divide by the determinant, counting rows instead of independent rows, inverting a product in the wrong order. Each puzzle has four choices; one is right, and each of the other three is exactly what a named mistake produces. It is part of the Math Fables shelf, and is built on [FablesCore](https://github.com/Collegeville/FablesCore).

> **Spoiler notice:** the puzzles and their answers are open content, and you're welcome to browse them. Reading ahead will spoil your own fun, so play first: [play MatrixFables](https://collegeville.github.io/MatrixFables/).

## Concepts

| Concept | Common mistakes |
| --- | --- |
| Products (`products`) | Multiplying entry by entry; BA for AB; columns for rows; A² + 2AB + B² for (A + B)²; transposing without reversing |
| Determinants (`determinants`) | ad + bc; det(kA) = k det A; thinking a zero or negative entry means no inverse; the main diagonal alone |
| Rank (`rank`) | Counting rows instead of independent rows; counting columns; using rows for free variables |
| Inverses (`inverses`) | Negating; taking reciprocals of the entries of a matrix that isn't diagonal; forgetting to divide by the determinant; (AB)⁻¹ = A⁻¹B⁻¹ |
| Systems of equations (`systems`) | "Two equations, two unknowns, so one solution"; confusing parallel lines with the same line |
| Eigenvalues (`eigen`) | Reading the diagonal of a matrix that isn't triangular; a sign slip in λ² − (trace)λ + det; confusing the trace and determinant with the eigenvalues |
| Transformations (`transformations`) | Reading rows for columns; composing in the wrong order; clockwise for counterclockwise; negative areas |
| Mixed (Sunday capstones) | Several of these at once |

Eigenvalues are always real. Every puzzle ends with a one-line moral. Players get two tries.

## Preview

In GitHub Desktop, choose **Repository > Show in Finder** and double-click `index.html`. Add `?date=2026-12-10` to the end of the address to play another day; the bank covers 2026-12-10 through 2027-03-07. To read every puzzle with its answer and explanation, double-click `review.html` instead.

## How the puzzles are made and checked

Nothing is typed as an answer: everything is computed, and computed twice.

- **Templates.** Puzzles come from the templates in `tools/templates.py`: 34 across the seven concepts at levels 1 to 3, and 5 Sunday capstones. Each draws a few values from a seeded random stream (the matrices and vectors), works out the right answer with plain exact arithmetic, and works out each wrong choice by applying its named mistake. Every label is formatted there in plain Unicode.
- **The checker.** `tools/check.py` works out every right answer again, independently, with sympy: products, determinants, ranks, inverses, solutions and eigenvalues by sympy's own routines, and transformations from their geometric description (a rotation by its angle, a reflection by its line). It rejects a draw, and draws new values, if the template's answer disagrees with sympy, if a wrong choice is secretly right, or if two choices are equal in words or in value. The build prints how many draws each check rejected.
- **The builder.** `node tools/build-bank.js` (or ask Claude to) plans the weeks, sends every slot to the checker in one batch over stdin, and writes `puzzles/bank.js`. Python 3 and sympy 1.14.0 are needed.
- **Showing matrices.** A puzzle's `matrices` are drawn as small grids between brackets above the question, and a choice that is a matrix is drawn as a grid too (`grids`); its text label, with rows separated by semicolons, is what screen readers and the explanation use.
- **Weeks.** Each week takes two templates from each of levels 1, 2 and 3, spread over the concepts, and climbs from Monday to Saturday by difficulty; Sunday is a capstone that mixes several ideas. In the daily track a template returns only after four weeks, with new values, and no two puzzles anywhere in the bank are alike.
- **Difficulty** is scored from the template's level, its reasoning steps and the matrix size.
- **The bank** has thirteen weeks of daily puzzles, less the three days before launch (88, from Thursday 2026-12-10 through 2027-03-07) and 107 Unlimited puzzles: three from each template and one from each capstone, across every concept and three levels. `test/fixtures/bank-v1.json` pins the first edition: later editions append weeks and Unlimited puzzles and never change a published puzzle, its ID or its number. The three puzzles laid out for the days before launch are held for 2027-03-10, 2027-03-22 and 2027-04-06, which makes 91 daily puzzles in the file. **Every day is filled only through 2027-03-07**; after that, FablesCore replays the collection on days without a new puzzle, until more weeks are added.

To add puzzles: add templates, append a new block of weeks and Unlimited slots after the last ones (as CodeFables' editions do), rebuild, and pin the old bank in a new fixture.

## Publishing

`.github/workflows/publish.yml` runs just after midnight US Central every day, on every push to `main`, and on demand. It installs sympy 1.14.0, runs the tests, builds `dist/` with `tools/build-site.js`, and deploys to GitHub Pages. Only daily puzzles through today are published, so tomorrow's answers cannot be read from the site.

## One-time settings

On the GitHub website, in this repo:

1. **Settings > Pages > Source:** choose **GitHub Actions**.
2. **Settings > Actions > General > Workflow permissions:** tick **Allow GitHub Actions to create and approve pull requests**, so the FablesCore update workflow can open pull requests.

## FablesCore

The `fables-core` folder is a copy of FablesCore (see `fables-core/VERSION`). The **Update FablesCore** workflow checks weekly for a newer release and opens a pull request with it.

## Decisions

- sympy is the independent check, pinned to 1.14.0 so the bank is rebuilt identically; it never formats anything a player sees.
- Matrices are drawn as grids in the game and written as `[1, 2; 3, 4]` (rows separated by semicolons) in text.
- Eigenvalues are real; complex eigenvalues may come later, on purpose.
- Two tries per puzzle.
- The color is dark slate with a yellow accent.

## Tests

`npm test` (Node 20 or later, python3 and sympy). It rebuilds the bank, so every answer is checked again, and checks it matches the committed file; checks the bank against the core's rules; checks that every explanation names the mistake behind each wrong choice, that templates don't repeat within four weeks, and that the first edition is unchanged; plants errors to show the checker catches them; and checks the published-site build.

## License

Code is under the [MIT License](LICENSE). Documents, written content, images, audio, and video are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); see [LICENSE-CONTENT](LICENSE-CONTENT). © 2026 Michael A. Heroux.

## Image policy

No photos or likenesses of any real person, living or dead, appear in this repo or on anything built from it. All images are created together with Claude, so Michael A. Heroux owns them and they are licensed CC BY 4.0. The only exception is Michael himself: his standard professional portrait and an occasional informal photo. Any other exception needs Michael's explicit approval for that specific case. Future contributors, including AI coding sessions, must follow this policy.
