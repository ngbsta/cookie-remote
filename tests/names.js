/* Which names every file of a page brings along, and which it uses without bringing them: node --expose-internals names.js <file> …
   All files of a page stand in one scope, so a name that nobody brings is a mistake that would show only when somebody gets there. */
const acorn = require('internal/deps/acorn/acorn/dist/acorn'), fs = require('fs');
const FUNCTION = /^(Function|ArrowFunction)/;

/* Every name that a pattern such as { a, b: [c = 1, ...d] } makes. */
function made(p, to) {
  if (!p) return;
  if (p.type === 'Identifier') to.add(p.name);
  else if (p.type === 'ObjectPattern') for (const q of p.properties) made(q.type === 'RestElement' ? q.argument : q.value, to);
  else if (p.type === 'ArrayPattern') for (const q of p.elements) made(q, to);
  else if (p.type === 'AssignmentPattern') made(p.left, to);
  else if (p.type === 'RestElement') made(p.argument, to);
}
const parts = n => Object.entries(n).filter(([k]) => k !== 'type').flatMap(([, v]) => Array.isArray(v) ? v : [v]).filter(v => v && typeof v.type === 'string');
/* The names a function makes for itself, those of functions inside it left out. */
function own(n, to) {
  if (n.type === 'VariableDeclarator') made(n.id, to);
  if (n.type === 'CatchClause') made(n.param, to);
  if (n.type === 'FunctionDeclaration' || n.type === 'ClassDeclaration') to.add(n.id.name);
  if (FUNCTION.test(n.type)) return to;
  for (const c of parts(n)) own(c, to);
  return to;
}
function walk(n, known, free) {
  if (FUNCTION.test(n.type)) {
    const mine = new Set(['arguments']);
    for (const p of n.params) made(p, mine);
    if (n.id) mine.add(n.id.name);
    known = [...known, own(n.body, mine)];
    for (const p of n.params) walk(p, known, free);
    return walk(n.body, known, free);
  }
  if (n.type === 'Identifier') { if (!known.some(k => k.has(n.name))) free.add(n.name); return; }
  if (n.type === 'LabeledStatement') return walk(n.body, known, free);
  if (n.type === 'BreakStatement' || n.type === 'ContinueStatement') return;
  if (n.type === 'MemberExpression') { walk(n.object, known, free); if (n.computed) walk(n.property, known, free); return; }
  if (/^(Property|MethodDefinition|PropertyDefinition)$/.test(n.type)) { if (n.computed) walk(n.key, known, free); if (n.value) walk(n.value, known, free); return; }
  for (const c of parts(n)) walk(c, known, free);
}
const out = {};
for (const f of process.argv.slice(2)) {
  const tree = acorn.parse(fs.readFileSync(f, 'utf8'), { ecmaVersion: 'latest', sourceType: 'script', allowReturnOutsideFunction: true }), top = new Set(), free = new Set();
  for (const s of tree.body) own(s, top);
  walk(tree, [top], free);
  out[f] = { has: [...top], needs: [...free] };
}
console.log(JSON.stringify(out));
