#!/usr/bin/env node
/**
 * Check the imports of every TypeScript snippet in the skill against installed packages.
 *
 *   node scripts/check_snippets.mjs --project <dir with node_modules>
 *
 * Reports syntax errors, unknown Dynatrace modules, names a module does not export,
 * deprecated names and packages, and imports from package roots that the app template's lint rules forbid.
 * Mark a block that intentionally shows old code with `// legacy` or `// before` in its first lines.
 */
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const projectArg = process.argv[process.argv.indexOf('--project') + 1];
if (!process.argv.includes('--project') || !projectArg) {
  console.error('usage: check_snippets.mjs --project <dir with node_modules>');
  process.exit(2);
}
const project = path.resolve(projectArg);
const ts = createRequire(path.join(project, 'package.json'))('typescript');
const skill = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');

const files = [path.join(skill, 'SKILL.md'), ...fs.readdirSync(path.join(skill, 'references'))
  .filter((f) => f.endsWith('.md')).map((f) => path.join(skill, 'references', f))];
const problems = [];
const imports = [];
let blocks = 0;
for (const file of files) {
  const text = fs.readFileSync(file, 'utf8');
  for (const match of text.matchAll(/^( *)```(tsx?|jsx?|js|mts)\b[^\n]*\n([\s\S]*?)^\1```/gm)) {
    blocks += 1;
    const line = text.slice(0, match.index).split('\n').length;
    const where = `${path.relative(skill, file)}:${line}`;
    const code = match[3];
    const source = ts.createSourceFile(`snippet.${match[2] === 'ts' || match[2] === 'mts' ? 'ts' : 'tsx'}`, code, ts.ScriptTarget.ESNext, true);
    const legacy = /\/\/.*\b(legacy|before|deprecated|wrong|old)\b/i.test(code.split('\n').slice(0, 3).join('\n'));
    if (source.parseDiagnostics.length && !/\(fragment/i.test(text.slice(Math.max(0, match.index - 400), match.index))) {
      const [first] = source.parseDiagnostics;
      problems.push(`${where}: syntax: ${ts.flattenDiagnosticMessageText(first.messageText, ' ')} (line ${source.getLineAndCharacterOfPosition(first.start).line + 1})`);
    }
    for (const statement of source.statements) {
      if (!ts.isImportDeclaration(statement)) continue;
      const module = statement.moduleSpecifier.text;
      if (!/^@dynatrace(-sdk)?\//.test(module)) continue;
      if (/^@dynatrace\/strato-(components|design-tokens)$/.test(module) && !legacy) problems.push(`${where}: import from package root ${module}`);
      if (/strato-components-preview/.test(module) && !legacy) problems.push(`${where}: import from deprecated package ${module}`);
      const bindings = statement.importClause?.namedBindings;
      const names = bindings && ts.isNamedImports(bindings) ? bindings.elements.map((e) => (e.propertyName ?? e.name).text) : [];
      if (statement.importClause?.name) names.push('default');
      imports.push({ where, module, names, legacy });
    }
  }
}

const modules = [...new Set(imports.map((i) => i.module))];
const entry = path.join(project, '__snippets__.ts');
const host = ts.createCompilerHost({});
const original = { read: host.readFile, exists: host.fileExists, source: host.getSourceFile };
const content = modules.map((m, i) => `import * as m${i} from '${m}'; export { m${i} };`).join('\n');
host.fileExists = (f) => f === entry || original.exists(f);
host.readFile = (f) => (f === entry ? content : original.read(f));
host.getSourceFile = (f, ...rest) => (f === entry ? ts.createSourceFile(f, content, ts.ScriptTarget.ESNext, true) : original.source(f, ...rest));
const program = ts.createProgram([entry], { module: ts.ModuleKind.ESNext, moduleResolution: ts.ModuleResolutionKind.Bundler,
  target: ts.ScriptTarget.ESNext, jsx: ts.JsxEmit.React, skipLibCheck: true, noEmit: true, types: [], esModuleInterop: true }, host);
const checker = program.getTypeChecker();
const exportsOf = new Map();
for (const statement of program.getSourceFile(entry).statements) {
  if (!ts.isImportDeclaration(statement)) continue;
  const symbol = checker.getSymbolAtLocation(statement.moduleSpecifier);
  exportsOf.set(statement.moduleSpecifier.text, symbol && new Map(checker.getExportsOfModule(symbol).map((s) => [s.name, s])));
}
const missing = new Set();
for (const { where, module, names, legacy } of imports) {
  const available = exportsOf.get(module);
  if (!available) { if (!legacy) missing.add(`${module} (first used in ${where})`); continue; }
  for (const name of names) {
    const symbol = available.get(name);
    if (!symbol) { if (!legacy) problems.push(`${where}: ${module} does not export ${name}`); continue; }
    const target = symbol.flags & ts.SymbolFlags.Alias ? checker.getAliasedSymbol(symbol) : symbol;
    const signatures = target.flags & ts.SymbolFlags.Value ? checker.getSignaturesOfType(checker.getTypeOfSymbol(target), ts.SignatureKind.Call) : [];
    const deprecated = signatures.length ? signatures.every((s) => s.getJsDocTags().some((t) => t.name === 'deprecated'))
      : target.getJsDocTags(checker).some((t) => t.name === 'deprecated');
    if (deprecated && !legacy) problems.push(`${where}: ${name} from ${module} is deprecated`);
  }
}
for (const module of missing) console.log(`not installed, not checked: ${module}`);
for (const problem of problems) console.log(`ERROR ${problem}`);
console.log(`${blocks} code blocks, ${imports.length} Dynatrace imports from ${modules.length} modules, ${problems.length} problems`);
process.exit(problems.length ? 1 : 0);
