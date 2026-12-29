# Maintaining the dynatrace-developer skill

For maintainers only. An agent that builds an app does not need this folder.

| File | Purpose |
| --- | --- |
| `coverage.csv` | One row per page of the documentation sitemap: destination, status, note, content hash, verification date |
| `../scripts/sync_docs.py` | Discovers and downloads the documentation, reports new, changed, and removed pages |
| `../scripts/generate_api.mjs` | Regenerates `references/strato-api/` and `references/sdk-api/` from installed packages |
| `../scripts/check_snippets.mjs` | Checks syntax, imports, and deprecations of all code blocks |
| `../scripts/validate_skill.py` | Checks metadata, links, anchors, orphans, duplicates, Markdown, and the inventory |
| `../scripts/verify_reference_app.sh` | Scaffolds a new app, adds the reference app, runs types, lint, tests, and build |

## Coverage status

| Status | Meaning |
| --- | --- |
| `full` | The actionable content is in the destination file |
| `partial` | Some content is missing; the note says what |
| `excluded` | Left out on purpose; the note says why |
| `unverified` | The page could not be read or checked |
| `missing` | Not handled yet |

`full` is an author's judgment about actionable content. It does not mean that every sentence was copied.

## Update procedure

Run every command from the skill folder. Keep the cache outside the repository, because the raw documentation must not be redistributed here.

1. Compare the documentation with the inventory:

   ```bash
   python3 scripts/sync_docs.py fetch --cache ~/.cache/dynatrace-docs
   python3 scripts/sync_docs.py diff --cache ~/.cache/dynatrace-docs
   ```

2. Read each changed page and update its destination file. For a new page, add a row to `coverage.csv`. For a removed page, delete its row and check whether the feature was removed; if so, record the replacement in `references/migration.md`.

3. Create a project with current packages, then regenerate the API files:

   ```bash
   npx dt-app@latest create api-source --non-interactive --environment-url https://abc12345.apps.dynatrace.com
   cd api-source && npm install @dynatrace/strato-geo@latest <every package in references/sdk-api/README.md>
   cd <skill> && node scripts/generate_api.mjs --project <api-source>
   ```

   The Git diff of the generated folders shows API changes. Search the hand-written references for every removed or newly deprecated name.

4. Validate:

   ```bash
   node scripts/check_snippets.mjs --project <api-source>
   bash scripts/verify_reference_app.sh <empty folder>
   python3 scripts/validate_skill.py
   ```

5. Record the reviewed pages. Without URLs, `accept` marks all pages, so list URLs when you reviewed only some:

   ```bash
   python3 scripts/sync_docs.py accept --cache ~/.cache/dynatrace-docs [URL...]
   ```

6. Update the versions and the date in `SKILL.md` and in the `Sources` section of each file you changed.

## Rules

- Type declarations of the installed packages win over the documentation, and the documentation wins over memory.
- `@dynatrace/*` and `@dynatrace-sdk/*` packages are Apache-2.0, so the generated tables may quote their comments. Summarize documentation pages in your own words.
- Do not edit generated files. Change `generate_api.mjs` instead.
- State in the file what was not verified, for example anything that needs a live environment.
- Keep `SKILL.md` under 500 lines, and link every hand-written reference from it.
