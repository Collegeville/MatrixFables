// MatrixFables: a daily linear algebra puzzle built around the mistakes people really make.
// Built on FablesCore: this file supplies the settings, the puzzle renderer and the checker.

(function () {
  const LETTERS = ['A', 'B', 'C', 'D'];

  function el(tag, attrs, ...children) {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v == null || v === false) continue;
      if (k === 'class') node.className = v;
      else if (k === 'onclick') node.addEventListener('click', v);
      else if (k === 'disabled') node.disabled = true;
      else node.setAttribute(k, v);
    }
    for (const c of children.flat()) if (c != null && c !== false) node.append(c);
    return node;
  }

  // A matrix (or a vector, as one column) drawn as a small grid between brackets.
  function grid(rows, label) {
    return el('span', {
      class: 'mx-grid', role: 'img', 'aria-label': label ?? `rows ${rows.map((r) => r.join(', ')).join('; ')}`,
      style: `grid-template-columns: repeat(${rows[0].length}, auto)`,
    }, rows.flat().map((x) => el('span', { 'aria-hidden': 'true' }, x)));
  }

  function render(puzzle, area, play) {
    if (puzzle.matrices?.length) {
      area.append(el('div', { class: 'mx-given' }, puzzle.matrices.map((m) =>
        el('span', { class: 'mx-named' }, el('span', { class: 'mx-name' }, m.name), ' = ', grid(m.rows, `${m.name}: rows ${m.rows.map((r) => r.join(', ')).join('; ')}`)))));
    }
    area.append(
      el('p', { class: 'mx-prompt' }, puzzle.prompt),
      el('ul', { class: 'mx-options', 'aria-label': 'Four choices' }, puzzle.choices.map((text, i) => {
        const tried = play.answers.includes(i);
        const reveal = play.done && i === puzzle.answer;
        const shape = puzzle.grids?.[i];
        return el('li', {}, el('button', {
          type: 'button',
          class: ['mx-option', reveal && 'is-answer', tried && !reveal && 'tried'].filter(Boolean).join(' '),
          disabled: play.done || tried,
          'aria-label': `Choice ${LETTERS[i]}: ${text}${reveal ? ', the answer' : tried ? ', already tried' : ''}`,
          onclick: () => play.submit(i),
        }, el('span', { class: 'mx-letter', 'aria-hidden': 'true' }, LETTERS[i]), shape ? grid(shape, text) : el('span', { class: 'mx-text' }, text)));
      })));
  }

  Fables.start({
    game: {
      id: 'matrixfables',
      name: 'MatrixFables',
      tagline: 'Why AB isn\'t BA',
      icon: 'icons/icon.svg',
      color: '#334155',
      colorDark: '#cbd5e1',
      year: 2026,
      maxAttempts: 2,
      url: 'https://collegeville.github.io/MatrixFables/',
      feedbackUrl: 'https://github.com/Collegeville/MatrixFables/issues/new?title=Puzzle%20{id}%20({serial})', // problem reports, from every puzzle
      version: window.MATRIXFABLES_BANK.version, // stamped by the publish; none when opened from disk
      conceptLabels: {
        products: 'Products',
        determinants: 'Determinants',
        rank: 'Rank',
        inverses: 'Inverses',
        systems: 'Systems of equations',
        eigen: 'Eigenvalues',
        transformations: 'Transformations',
        mixed: 'Mixed',
      },
      help: `
        <h2>How to play</h2>
        <p>Each day brings one linear algebra question, with four choices. One is right. Each of the other three is exactly what a common mistake gives: multiplying in the wrong order, forgetting to divide by the determinant, counting rows instead of independent rows.</p>
        <p>You get two tries. Afterwards you see why the right answer is right, which mistake led to each wrong choice, and a one-line moral. Every answer was worked out twice, once by hand-coded arithmetic and once by a computer algebra system.</p>
        <p>Matrices are shown as grids, and in the choices as rows separated by semicolons. Puzzles use real numbers unless they say otherwise, and √ always means the principal (non-negative) root.</p>
        <p>MatrixFables is part of the Fables family of games, which keep people sharp at the skills AI now does quickly, so they can still judge its work.</p>`,
      about: `
        <h2>Why these puzzles</h2>
        <p>MatrixFables is a daily puzzle about matrices. Each one is built around a mistake that comes naturally, and the wrong choices are exactly what those mistakes produce.</p>
        <h2>Why now</h2>
        <p>Linear algebra runs underneath graphics, machine learning, simulation and data analysis, and AI tools now produce matrix code and answers in seconds. Knowing whether a product, an inverse or an eigenvalue is right is still a judgment you have to make yourself.</p>
        <h2>What you'll learn</h2>
        <ol>
          <li><strong>Products:</strong> rows times columns, and AB isn't BA.</li>
          <li><strong>Determinants:</strong> ad − bc, how they scale, and why zero means no inverse.</li>
          <li><strong>Rank and systems:</strong> count independent rows, and know when a system has none, one or infinitely many solutions.</li>
          <li><strong>Inverses:</strong> undo in reverse order, and never by taking reciprocals of the entries.</li>
          <li><strong>Eigenvalues:</strong> directions that keep their line, and how they follow a matrix through changes.</li>
          <li><strong>Transformations:</strong> the columns are where (1, 0) and (0, 1) land.</li>
        </ol>`,
    },

    bank: window.MATRIXFABLES_BANK,
    render,
    check(puzzle, answer) {
      return answer === puzzle.answer ? { correct: true, mark: 'hit' } : { correct: false, mark: 'miss' };
    },
  });
})();
