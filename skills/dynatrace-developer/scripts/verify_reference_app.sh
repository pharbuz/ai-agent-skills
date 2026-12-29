#!/usr/bin/env bash
# Scaffold a fresh app, overlay assets/reference-app, and run every check that
# needs no Dynatrace environment. Usage: scripts/verify_reference_app.sh <empty work dir>
set -euo pipefail

skill="$(cd "$(dirname "$0")/.." && pwd)"
work="${1:?usage: verify_reference_app.sh <empty work dir>}"
mkdir -p "$work"
work="$(cd "$work" && pwd)"
case "$work/" in "$skill"/*) echo "work dir must be outside the skill" >&2; exit 2 ;; esac
[ -z "$(ls -A "$work")" ] || { echo "$work is not empty" >&2; exit 2; }

cd "$work"
npx -y dt-app@latest create error-explorer --non-interactive --no-git --skip-install \
  --environment-url https://abc12345.apps.dynatrace.com > create.log 2>&1 || { cat create.log; exit 1; }
cd error-explorer
cp -R "$skill/assets/reference-app/." .
rm ui/app/pages/Home.tsx ui/app/pages/Data.tsx ui/app/components/Card.tsx
perl -0pi -e 's/("\*\*\/jest\.\*config\.js",)/$1\n    "**\/vitest.*config.*ts",\n    "**\/vitest.setup.ts",/' eslint.config.mjs
npm install --no-audit --no-fund --loglevel=error
npm install --no-audit --no-fund --loglevel=error @dynatrace-sdk/client-app-settings-v2 @dynatrace-sdk/units
npm install --no-audit --no-fund --loglevel=error --save-dev vitest jsdom @vitejs/plugin-react@5 \
  @dynatrace/strato-components-testing @testing-library/dom @testing-library/jest-dom \
  @testing-library/react @testing-library/user-event jest@29 ts-jest@29 @types/jest@29

# The checks are independent, so run them side by side and report each result.
names=(types lint ui-tests function-tests build)
commands=(
  "npx tsc --noEmit -p ui && npx tsc --noEmit -p api"
  "npx eslint ."
  "npx vitest run"
  "npx jest --config=api/jest.config.js"
  "npx dt-app build --optimize --enable-code-splitting --non-interactive"
)
pids=()
for i in "${!names[@]}"; do
  bash -c "${commands[$i]}" > "$work/${names[$i]}.log" 2>&1 &
  pids+=("$!")
done
failed=0
for i in "${!names[@]}"; do
  if wait "${pids[$i]}"; then echo "ok      ${names[$i]}"; else
    echo "FAILED  ${names[$i]} (see $work/${names[$i]}.log)"; failed=1; fi
done
exit "$failed"
