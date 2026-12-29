#!/usr/bin/env node
/**
 * Generate the compact API references from the type declarations of installed packages.
 *
 *   node scripts/generate_api.mjs --project <dir with node_modules> [--check]
 *
 * Writes references/strato-api/<Component>.md and references/sdk-api/<package>.md.
 * `--check` writes nothing and exits 1 when the committed files differ from the
 * installed types. Uses the project's own `typescript`; no other dependencies.
 */
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const args = process.argv.slice(2);
const projectArg = args[args.indexOf('--project') + 1];
if (!args.includes('--project') || !projectArg) {
  console.error('usage: generate_api.mjs --project <dir with node_modules> [--check]');
  process.exit(2);
}
const check = args.includes('--check');
const project = path.resolve(projectArg);
const modules = path.join(project, 'node_modules');
const ts = createRequire(path.join(project, 'package.json'))('typescript');
const references = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'references');

const CATEGORIES = ['buttons', 'charts', 'content', 'core', 'editors', 'filters', 'forms', 'layouts',
  'navigation', 'notifications', 'overlays', 'styles', 'tables', 'typography'];
/** SDKs whose data types are too large to list; methods are still listed. */
const METHODS_ONLY = new Set(['client-classic-environment-v1', 'client-classic-environment-v2']);
/** Declaration files whose props are shared by most components and are summarized in one line. */
const SHARED = /core\/types\/(a11y-props|behavior-tracking-props|data-props|masking-props|styling-props)\.d\.ts$/;
const SPACING = /(spacing|layout-props|flex-item|box-model|sizing)[^/]*\.d\.ts$/i;

const outputs = new Map();
const version = (name) => JSON.parse(fs.readFileSync(path.join(modules, name, 'package.json'), 'utf8')).version;
const oneLine = (text) => text.replace(/\s+/g, ' ').trim();
const clip = (text, max) => (text.length > max ? `${text.slice(0, max - 1).trimEnd()}…` : text);
const cell = (text) => oneLine(text).replace(/\|/g, '\\|');
const stripComments = (text) => text.replace(/\/\*[\s\S]*?\*\//g, '').replace(/(^|\s)\/\/.*$/gm, '$1');

function program(files) {
  return ts.createProgram(files, {
    module: ts.ModuleKind.ESNext, moduleResolution: ts.ModuleResolutionKind.Bundler, target: ts.ScriptTarget.ESNext,
    jsx: ts.JsxEmit.React, strict: true, skipLibCheck: true, noEmit: true, types: [], baseUrl: undefined,
  });
}
const resolve = (checker, symbol) => (symbol.flags & ts.SymbolFlags.Alias ? checker.getAliasedSymbol(symbol) : symbol);
const doc = (checker, symbol) => oneLine(ts.displayPartsToString(symbol.getDocumentationComment(checker)).replace(/<br\s*\/?>/g, ' '))
  .replace(/^- /, '').replace(/\{@link\s+([^}|]+?)(?:\s*\|\s*([^}]+))?\}/g, (_, target, label) => label ?? target);
const tag = (symbol, name) => {
  const found = symbol.getJsDocTags().find((t) => t.name === name);
  return found ? oneLine(ts.displayPartsToString(found.text)) || true : undefined;
};
/** First sentence, without breaking at abbreviations such as "e.g.". */
const summary = (text, max = 180) => {
  const match = text.match(/^[\s\S]*?(?<!e\.g|i\.e|etc|vs)[.!?](?=\s|$)/);
  return clip(match ? match[0] : text, max);
};

function typeText(checker, symbol, max = 220) {
  const declared = (symbol.declarations ?? []).filter((d) => d.type).map((d) => oneLine(stripComments(d.type.getText())));
  let text = declared.find((t) => t !== 'never') ?? declared[0];
  // A bare type parameter such as `TValue` says nothing; print what it was instantiated with.
  if (!text || /(^|\W)T[A-Z]\w*($|\W)/.test(text)) text = checker.typeToString(checker.getTypeOfSymbol(symbol), undefined, ts.TypeFormatFlags.NoTruncation).replace(/import\("[^"]*"\)\./g, '').replace(/ \| undefined$/, '');
  return clip(oneLine(text), max);
}
const isOptional = (symbol) => Boolean(symbol.flags & ts.SymbolFlags.Optional);
const fileOf = (symbol) => symbol.declarations?.[0]?.getSourceFile().fileName ?? '';

/** All properties of a props type, including those present in only some members of a union. */
function propertiesOf(checker, type) {
  const members = type.isUnion() ? type.types : [type];
  const merged = new Map();
  for (const member of members) {
    for (const property of checker.getPropertiesOfType(checker.getApparentType(member))) {
      const known = merged.get(property.name);
      if (!known) merged.set(property.name, { property, count: 1, optional: isOptional(property) });
      else {
        known.count += 1;
        known.optional ||= isOptional(property);
        if (typeText(checker, known.property) === 'never') known.property = property;
      }
    }
  }
  return [...merged.values()].map((entry) => ({ symbol: entry.property, optional: entry.optional || entry.count < members.length }));
}

function signaturesOf(checker, type) {
  return checker.getSignaturesOfType(type, ts.SignatureKind.Call);
}
function isComponent(checker, name, type) {
  if (!/^[A-Z]/.test(name)) return false;
  return signaturesOf(checker, type).some((s) => {
    const result = checker.typeToString(checker.getReturnTypeOfSignature(s));
    // Slot components such as chart legends and map layers are declared as returning null.
    return /Element|ReactNode|JSX|^null$/.test(result);
  });
}

function propsTable(checker, signatures, packageRoot) {
  const parameter = signatures.at(-1)?.getParameters()[0];
  if (!parameter) return { lines: ['No props.'] };
  const type = checker.getNonNullableType(checker.getTypeOfSymbolAtLocation(parameter, parameter.valueDeclaration ?? parameter.declarations[0]));
  const own = [];
  const shared = new Set();
  let spacing = false;
  for (const { symbol, optional } of propertiesOf(checker, type)) {
    const file = fileOf(symbol);
    if (symbol.name === 'key' || !file.startsWith(packageRoot)) continue; // React and DOM attributes
    if (SHARED.test(file)) { shared.add(symbol.name); continue; }
    if (SPACING.test(file)) { spacing = true; continue; }
    if (symbol.name === 'children' && !doc(checker, symbol)) continue;
    own.push({ symbol, optional });
  }
  own.sort((a, b) => Number(a.optional) - Number(b.optional));
  const lines = [];
  if (own.length) {
    lines.push('| Prop | Type | Default | Description |', '| --- | --- | --- | --- |');
    for (const { symbol, optional } of own) {
      const deprecated = tag(symbol, 'deprecated');
      const description = [deprecated && `**Deprecated**${deprecated === true ? '.' : `: ${clip(deprecated, 160)}`}`,
        summary(doc(checker, symbol))].filter(Boolean).join(' ');
      const fallback = tag(symbol, 'defaultValue') ?? tag(symbol, 'default') ?? '';
      lines.push(`| \`${symbol.name}\`${optional ? '' : ' *' } | \`${cell(typeText(checker, symbol))}\` | ${
        fallback && fallback !== true ? `\`${cell(clip(fallback.replace(/`/g, ''), 60))}\`` : ''} | ${cell(description)} |`);
    }
  } else lines.push('No component-specific props.');
  const extras = [];
  if (spacing) extras.push('spacing/size props (`padding*`, `margin*`, `width`, `height`, …)');
  const names = [...shared].filter((n) => !n.startsWith('data-dt')); // omit Session Replay and tracking attributes
  if (names.length) extras.push(names.map((n) => `\`${n}\``).join(', '));
  if (extras.length) lines.push('', `Also accepts: ${extras.join('; ')}.`);
  return { lines };
}

function renderComponent(checker, name, type, packageRoot, depth, seen) {
  const lines = propsTable(checker, signaturesOf(checker, type), packageRoot).lines;
  const parts = [];
  if (depth < 3) {
    for (const child of checker.getPropertiesOfType(type)) {
      if (!/^[A-Z]/.test(child.name)) continue;
      const childType = checker.getTypeOfSymbol(child);
      if (!isComponent(checker, child.name, childType) || seen.has(childType)) continue;
      parts.push({ name: `${name}.${child.name}`, description: doc(checker, child), type: childType });
    }
  }
  const output = [...lines, ''];
  for (const part of parts) {
    output.push(`## ${part.name}`, '');
    if (part.description) output.push(summary(part.description, 300), '');
    output.push(...renderComponent(checker, part.name, part.type, packageRoot, depth + 1, new Set([...seen, type])));
  }
  return output;
}

function callable(checker, name, symbol, type) {
  const lines = [];
  const signatures = signaturesOf(checker, type);
  const current = signatures.filter((s) => !tag(s, 'deprecated'));
  for (const signature of (current.length ? current : signatures).slice(0, 4)) {
    lines.push(clip(oneLine(stripComments(`${name}${checker.signatureToString(signature, undefined, ts.TypeFormatFlags.NoTruncation)}`)), 500));
  }
  const deprecated = current.length ? undefined : tag(symbol, 'deprecated');
  return ['```ts', ...lines, '```', '',
    ...(deprecated ? [`**Deprecated**${deprecated === true ? '' : `: ${deprecated}`}`, ''] : []),
    ...(doc(checker, symbol) ? [summary(doc(checker, symbol), 300), ''] : [])];
}

/** One-line declaration of an exported data type, or undefined when it is not worth listing. */
function typeEntry(checker, name, symbol, max) {
  const declaration = symbol.declarations?.[0];
  if (!declaration) return undefined;
  const deprecated = tag(symbol, 'deprecated') ? ' **Deprecated.**' : '';
  if (ts.isTypeAliasDeclaration(declaration)) {
    return `- \`${name}${declaration.typeParameters ? `<${declaration.typeParameters.map((p) => p.name.text).join(', ')}>` : ''} = ${
      clip(oneLine(stripComments(declaration.type.getText())), max)}\`${deprecated}`;
  }
  if (ts.isEnumDeclaration(declaration)) {
    return `- \`enum ${name}\`: ${clip(declaration.members.map((m) => `\`${m.getText().replace(/\/\*[\s\S]*?\*\//g, '').trim()}\``).join(', '), max)}${deprecated}`;
  }
  if (ts.isInterfaceDeclaration(declaration)) {
    const fields = checker.getPropertiesOfType(checker.getDeclaredTypeOfSymbol(symbol))
      .map((p) => `${p.name}${isOptional(p) ? '?' : ''}: ${typeText(checker, p, 90)}`);
    return `- \`${name} { ${clip(fields.join('; '), max)} }\`${deprecated}`;
  }
  return undefined;
}

/** The folder below the category that groups a component with its types. */
function groupOf(root, category, symbol) {
  const relative = path.relative(path.join(root, category), fileOf(symbol)).split(path.sep);
  return relative.length > 1 && relative[0] !== '..' ? relative[0] : '';
}

function generateStrato(packageName, entries) {
  const root = path.join(modules, packageName);
  if (!fs.existsSync(root)) throw new Error(`${packageName} is not installed in ${project}`);
  const files = entries.map((e) => path.join(root, e, 'index.d.ts'));
  const prog = program(files);
  const checker = prog.getTypeChecker();
  const index = [];
  entries.forEach((category, i) => {
    const source = prog.getSourceFile(files[i]);
    const exported = checker.getExportsOfModule(checker.getSymbolAtLocation(source)).map((s) => ({ name: s.name, symbol: resolve(checker, s) }));
    const values = exported.filter((e) => e.symbol.flags & ts.SymbolFlags.Value && !e.name.startsWith('_'));
    const components = [];
    const functions = [];
    const others = [];
    for (const entry of values) {
      entry.type = checker.getTypeOfSymbol(entry.symbol);
      if (isComponent(checker, entry.name, entry.type)) components.push(entry);
      else if (signaturesOf(checker, entry.type).length) functions.push(entry);
      else others.push(entry);
    }
    // Factories such as createStepper return the component instead of exporting it.
    const factories = functions.flatMap((entry) => checker.getPropertiesOfType(checker.getReturnTypeOfSignature(signaturesOf(checker, entry.type)[0]))
      .map((symbol) => ({ name: symbol.name, symbol, type: checker.getTypeOfSymbol(symbol), factory: entry.name }))
      .filter((c) => isComponent(checker, c.name, c.type) && !components.some((known) => known.name === c.name)));
    components.push(...factories);
    const importPath = category === '.' ? packageName : `${packageName}/${category}`;
    const types = exported.filter((e) => e.symbol.flags & (ts.SymbolFlags.TypeAlias | ts.SymbolFlags.Interface | ts.SymbolFlags.Enum) && !/(Own)?Props$/.test(e.name));
    // A type belongs to the component of its folder whose name is its longest prefix, else to the first one there.
    const ownerOf = (entry) => {
      const siblings = components.filter((c) => groupOf(root, category, c.symbol) === groupOf(root, category, entry.symbol));
      return siblings.filter((c) => entry.name.startsWith(c.name)).sort((a, b) => b.name.length - a.name.length)[0] ?? siblings[0];
    };
    const typesByOwner = Map.groupBy(types, (t) => ownerOf(t)?.name ?? '');
    for (const { name, symbol, type, factory } of components) {
      const deprecated = tag(symbol, 'deprecated');
      const lines = [`# ${name}`, '', '```tsx', `import { ${factory ?? name} } from '${importPath}';`,
        ...(factory ? [`const { ${name} } = ${factory}(); // module level`] : []), '```', ''];
      if (deprecated) lines.push(`> **Deprecated**${deprecated === true ? '.' : `: ${deprecated}`}`, '');
      if (doc(checker, symbol)) lines.push(clip(doc(checker, symbol), 500), '');
      lines.push('`*` marks required props.', '', ...renderComponent(checker, name, type, root, 0, new Set()));
      const own = (typesByOwner.get(name) ?? []).map((t) => typeEntry(checker, t.name, t.symbol, 420)).filter(Boolean);
      if (own.length) lines.push('## Types', '', ...own, '');
      const file = outputs.has(`strato-api/${name}.md`) ? `geo-${name}` : name; // strato-geo reuses a few chart names
      emit(`strato-api/${file}.md`, lines, `${packageName} ${version(packageName)}`);
      index.push({ category: importPath, name, file, deprecated: Boolean(deprecated) });
    }
    if (functions.length || others.length) {
      const file = category === '.' ? 'geo-functions' : `${category}-functions`;
      const lines = [`# Hooks and functions in ${importPath}`, ''];
      for (const { name, symbol, type } of functions) lines.push(`## ${name}`, '', ...callable(checker, name, symbol, type));
      if (others.length) {
        lines.push('## Other exports', '', ...others.map(({ name, symbol, type }) => {
          const kind = symbol.flags & ts.SymbolFlags.Class ? 'class' : symbol.flags & ts.SymbolFlags.Enum ? 'enum' : 'const';
          return `- \`${kind} ${name}\`${kind === 'const' ? `: \`${cell(clip(oneLine(checker.typeToString(type)), 200))}\`` : ''}${tag(symbol, 'deprecated') ? ' **Deprecated.**' : ''}${doc(checker, symbol) ? `. ${summary(doc(checker, symbol))}` : ''}`;
        }), '');
      }
      const own = (typesByOwner.get('') ?? []).map((t) => typeEntry(checker, t.name, t.symbol, 420)).filter(Boolean);
      if (own.length) lines.push('## Types', '', ...own, '');
      emit(`strato-api/${file}.md`, lines, `${packageName} ${version(packageName)}`);
      index.push({ category: importPath, name: file, functions: [...functions, ...others].map((f) => f.name) });
    }
  });
  return index;
}

/** The overload that documents the most parameters; clients also declare legacy AbortSignal-only overloads. */
function richest(checker, signatures) {
  const size = (s) => s.getParameters().reduce((sum, p) => sum + (p.valueDeclaration?.type?.getText().length ?? 0), 0);
  const deprecated = (s) => Number(Boolean(tag(s, 'deprecated')));
  return [...signatures].sort((a, b) => deprecated(a) - deprecated(b) || size(b) - size(a))[0];
}

/** A method or hook with its scopes, parameters, and result. */
function operation(checker, label, signature) {
  const text = ts.displayPartsToString(signature.getDocumentationComment(checker))
    .replace(/\{@link\s+([^}|]+?)(?:\s*\|\s*([^}]+))?\}/g, (_, target, label) => label ?? target).replace(/<br\s*\/?>/g, '\n').replace(/<a [^>]*>|<\/a>/g, '');
  const scopes = [...text.matchAll(/\*\*(Required scopes?|One of the following scopes is required|Required permissions?):?\*\*:?([^\n]*(?:\n\s*[-*] [^\n]*)*)/gi)]
    .map((m) => `${/one of/i.test(m[1]) ? 'one of ' : ''}${[...m[2].matchAll(/[a-z][\w-]*(?::[\w.-]+)+|environment-api[\w:.-]*/gi)].map((s) => `\`${s[0]}\``).join(', ')}`)
    .filter((s) => s.includes('`'));
  const plain = oneLine(text.replace(/^([^\n]*[^\n.!?])\n\s*\n/, '$1. ').replace(/\*\*(Required scopes?|One of the following scopes is required|Required permissions?):?\*\*:?[^\n]*(?:\n\s*[-*] [^\n]*)*/gi, ''));
  const deprecated = tag(signature, 'deprecated');
  const result = clip(checker.typeToString(checker.getReturnTypeOfSignature(signature), undefined, ts.TypeFormatFlags.NoTruncation), 300);
  const parameters = signature.getParameters();
  const lines = [`### ${label}`, '',
    `\`${label.split('.').at(-1)}(${parameters.map((p) => `${p.name}${p.valueDeclaration?.questionToken || p.valueDeclaration?.initializer ? '?' : ''}`).join(', ')}): ${result}\``, ''];
  if (deprecated) lines.push(`**Deprecated**${deprecated === true ? '.' : `: ${clip(deprecated, 300)}`}`, '');
  if (plain) lines.push(summary(plain, 260), '');
  if (scopes.length) lines.push(`Scope: ${[...new Set(scopes)].join('; ')}`, '');
  const rows = [];
  for (const parameter of parameters) {
    const declaration = parameter.valueDeclaration;
    const inline = declaration?.type && ts.isTypeLiteralNode(declaration.type);
    if (inline) {
      for (const p of checker.getPropertiesOfType(checker.getNonNullableType(checker.getTypeOfSymbolAtLocation(parameter, declaration)))) {
        if (p.name === 'abortSignal' || p.name === 'authenticationPolicy') continue;
        rows.push(`- \`${parameter.name}.${p.name}${isOptional(p) ? '?' : ''}: ${typeText(checker, p, 160)}\`${doc(checker, p) ? ` — ${summary(doc(checker, p), 200)}` : ''}`);
      }
    } else if (!/^(\{ abortSignal\?: AbortSignal\w*;? \} \| )?AbortSignal\w*$/.test(typeText(checker, parameter))) rows.push(`- \`${parameter.name}: ${typeText(checker, parameter, 200)}\`${doc(checker, parameter) ? ` — ${summary(doc(checker, parameter), 200)}` : ''}`);
  }
  if (rows.length) lines.push(...rows, '');
  return lines;
}

function generateSdk(packageName) {
  const short = packageName.split('/')[1];
  const file = path.join(modules, packageName, 'types', 'index.d.ts');
  const prog = program([file]);
  const checker = prog.getTypeChecker();
  const exported = checker.getExportsOfModule(checker.getSymbolAtLocation(prog.getSourceFile(file)))
    .map((s) => ({ name: s.name, symbol: resolve(checker, s) })).filter((e) => !e.name.startsWith('_'));
  const lines = [`# ${packageName}`, '', '```bash', `npm install ${packageName}`, '```', ''];
  const clients = [];
  const functions = [];
  const guards = [];
  const objects = [];
  const classes = [];
  for (const entry of exported) {
    const { name, symbol } = entry;
    if (symbol.flags & ts.SymbolFlags.Class) { classes.push(entry); continue; }
    if (!(symbol.flags & ts.SymbolFlags.Value) || symbol.flags & ts.SymbolFlags.Enum) continue;
    const type = checker.getTypeOfSymbol(symbol);
    const signatures = signaturesOf(checker, type);
    if (signatures.length) (/^is[A-Z]/.test(name) && ['e', 'error', 'err'].includes(signatures[0].getParameters()[0]?.name) ? guards : functions).push({ ...entry, type, signatures });
    else if (/Client$/.test(name)) clients.push({ ...entry, type });
    else objects.push({ ...entry, type });
  }
  for (const { name, symbol, type } of clients) {
    lines.push(`## ${name}`, '', '```ts', `import { ${name} } from '${packageName}';`, '```', '');
    if (tag(symbol, 'deprecated')) lines.push('**Deprecated.**', '');
    for (const method of checker.getPropertiesOfType(type)) {
      const signature = richest(checker, signaturesOf(checker, checker.getTypeOfSymbol(method)));
      if (signature) lines.push(...operation(checker, `${name}.${method.name}`, signature));
    }
  }
  if (functions.length) {
    lines.push('## Functions', '');
    for (const { name, signatures } of functions) lines.push(...operation(checker, name, richest(checker, signatures)));
  }
  if (objects.length) {
    lines.push('## Constants', '');
    for (const { name, type } of objects) lines.push(`- \`${name}: ${clip(checker.typeToString(type), 160)}\``);
    lines.push('');
  }
  if (guards.length) lines.push('## Error type guards', '', guards.map((g) => `\`${g.name}\``).join(', '), '');
  if (classes.length) lines.push('## Classes', '', clip(classes.map((c) => `\`${c.name}\``).join(', '), 4000), '');
  if (METHODS_ONLY.has(short)) {
    lines.push('## Types', '', `Request and response types are not listed here; read \`node_modules/${packageName}/types/index.d.ts\`.`, '');
  } else {
    const types = exported.filter((e) => e.symbol.flags & (ts.SymbolFlags.TypeAlias | ts.SymbolFlags.Interface | ts.SymbolFlags.Enum) && !(e.symbol.flags & ts.SymbolFlags.Class))
      .map((e) => typeEntry(checker, e.name, e.symbol, 600)).filter(Boolean);
    if (types.length) lines.push('## Types', '', ...types, '');
  }
  emit(`sdk-api/${short}.md`, lines, `${packageName} ${version(packageName)}`);
  return { name: short, version: version(packageName), entries: [...clients, ...functions].map((e) => e.name) };
}

function emit(relative, lines, origin) {
  const headings = lines.filter((l) => /^## /.test(l)).map((l) => l.slice(3));
  const body = [...lines];
  if (lines.length > 100 && headings.length > 1) {
    const at = body.findIndex((l) => /^## /.test(l));
    body.splice(at, 0, `Contents: ${headings.join(' · ')}`, '');
  }
  body.splice(1, 0, '', `<!-- Generated by scripts/generate_api.mjs from ${origin} (Apache-2.0). Do not edit. -->`);
  const key = relative.toLowerCase();
  if ([...outputs.keys()].some((k) => k.toLowerCase() === key)) throw new Error(`duplicate output ${relative}`);
  outputs.set(relative, `${body.join('\n').replace(/\n{3,}/g, '\n\n').trimEnd()}\n`);
}

const strato = generateStrato('@dynatrace/strato-components', CATEGORIES);
const geo = generateStrato('@dynatrace/strato-geo', ['.']);
const sdks = fs.readdirSync(path.join(modules, '@dynatrace-sdk')).sort().map((n) => generateSdk(`@dynatrace-sdk/${n}`));

const index = ['# Strato API index', '',
  'One file per exported component, named exactly like the component. Hooks and helpers are in `<category>-functions.md`. Exact names: [icons](icons.md), [design tokens](design-tokens.md).', ''];
for (const [category, items] of Map.groupBy([...strato, ...geo], (e) => e.category)) {
  index.push(`## ${category}`, '');
  const components = items.filter((i) => !i.functions);
  if (components.length) index.push(components.map((i) => `[${i.name}](${i.file}.md)${i.deprecated ? ' (deprecated)' : ''}`).join(', '), '');
  for (const i of items.filter((item) => item.functions)) index.push(`[${i.name}](${i.name}.md): ${i.functions.map((f) => `\`${f}\``).join(', ')}`, '');
}
emit('strato-api/README.md', index, `@dynatrace/strato-components ${version('@dynatrace/strato-components')} and @dynatrace/strato-geo ${version('@dynatrace/strato-geo')}`);
emit('sdk-api/README.md', ['# SDK API index', '', '| Package (`@dynatrace-sdk/…`) | Version | Entry points |', '| --- | --- | --- |',
  ...sdks.map((s) => `| [${s.name}](${s.name}.md) | ${s.version} | ${clip(s.entries.map((e) => `\`${e}\``).join(', ') || 'types only', 420)} |`)], 'the installed packages');

const TOKENS = '@dynatrace/strato-design-tokens';
const icons = fs.readdirSync(path.join(modules, '@dynatrace/strato-icons/__icons')).filter((f) => f.endsWith('.d.ts')).map((f) => f.slice(0, -5)).sort();
emit('strato-api/icons.md', ['# Icon names', '', "Named exports of `@dynatrace/strato-icons`: `import { PlusIcon } from '@dynatrace/strato-icons';`", '',
  ...[...Map.groupBy(icons, (n) => n[0].toUpperCase())].flatMap(([letter, names]) => [`## ${letter}`, '', names.map((n) => `\`${n}\``).join(', '), ''])],
`@dynatrace/strato-icons ${version('@dynatrace/strato-icons')}`);

const tokenLines = ['# Design token names', '',
  'Default export of each subpath, for example `import Colors from \'@dynatrace/strato-design-tokens/colors\';`. Shown values are the light theme defaults. At runtime a token is a CSS variable string such as `var(--dt-…)`, so it follows the theme but cannot be used in calculations or media queries; use the `-js` subpaths (`breakpoints-js`, `animations-js`, `easings-js`, `timings-js`) for raw values.', ''];
for (const [name, folder] of [['Colors', 'colors'], ['Spacings', 'spacings'], ['Borders', 'borders'], ['BoxShadows', 'box-shadows'], ['Elevations', 'elevations'],
  ['Typography', 'typography'], ['Breakpoints', 'breakpoints'], ['Animations', 'animations'], ['Easings', 'easings'], ['Timings', 'timings']]) {
  const source = ts.createSourceFile('t.ts', fs.readFileSync(path.join(modules, TOKENS, folder, 'index.d.ts'), 'utf8'), ts.ScriptTarget.ESNext, true);
  tokenLines.push(`## ${name} (\`${TOKENS}/${folder}\`)`, '');
  const visit = (node, trail) => {
    const groups = new Map();
    for (const member of node.members) {
      const key = member.name.text;
      const access = /^[A-Za-z_]\w*$/.test(key) ? `.${key}` : `['${key}']`;
      if (member.type && ts.isTypeLiteralNode(member.type)) groups.set(access, member.type);
      else {
        const value = /Default value: ([\s\S]*?)\.\s*\*\//.exec(member.getFullText())?.[1];
        tokenLines.push(`- \`${trail}${access}\`${value ? `: ${oneLine(value)}` : ''}`);
      }
    }
    for (const [access, literal] of groups) visit(literal, trail + access);
  };
  ts.forEachChild(source, function find(node) {
    if (ts.isVariableDeclaration(node) && node.type && ts.isTypeLiteralNode(node.type)) visit(node.type, name);
    else ts.forEachChild(node, find);
  });
  tokenLines.push('');
}
emit('strato-api/design-tokens.md', tokenLines, `${TOKENS} ${version(TOKENS)}`);

let stale = 0;
for (const folder of ['strato-api', 'sdk-api']) {
  const directory = path.join(references, folder);
  if (!check) fs.mkdirSync(directory, { recursive: true });
  const existing = fs.existsSync(directory) ? fs.readdirSync(directory) : [];
  for (const file of existing.filter((f) => !outputs.has(`${folder}/${f}`))) {
    stale += 1;
    if (check) console.log(`obsolete ${folder}/${file}`); else fs.rmSync(path.join(directory, file));
  }
}
for (const [relative, content] of outputs) {
  const target = path.join(references, relative);
  const same = fs.existsSync(target) && fs.readFileSync(target, 'utf8') === content;
  if (same) continue;
  stale += 1;
  if (check) console.log(`differs  ${relative}`); else fs.writeFileSync(target, content);
}
console.log(`${outputs.size} files, ${check ? `${stale} out of date` : `${stale} updated`}`);
process.exit(check && stale ? 1 : 0);
