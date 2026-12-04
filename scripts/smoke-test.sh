#!/usr/bin/env bash
# Smoke-test the CLI and every new skill script in a temporary folder.
#   bash scripts/smoke-test.sh            scripts and CLI only (about 10 seconds)
#   bash scripts/smoke-test.sh --full     also npm install, test and build the scaffolded app
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
S="$ROOT/skills"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
cd "$WORK"
step() { printf '\n== %s\n' "$*"; }

step "CLI"
node "$ROOT/index.js" list >/dev/null
node "$ROOT/index.js" bundles >/dev/null
node "$ROOT/index.js" info hackathon-mvp-scaffold >/dev/null
node "$ROOT/index.js" install --bundle hackathon >/dev/null
test -f .claude/skills/hackathon-workflow/SKILL.md
test -f .claude/skills/prompt-writing/SKILL.md
node "$ROOT/index.js" install security-audit | grep -q 'already present'
node "$ROOT/index.js" remove security-audit >/dev/null
test ! -d .claude/skills/security-audit
printf '# Mine\n' > CLAUDE.md
node "$ROOT/index.js" rules --profile hackathon --tool all >/dev/null
node "$ROOT/index.js" rules --profile standard --tool all >/dev/null
grep -q '^# Mine' CLAUDE.md
test "$(grep -c 'ai-custom-skills:rules:start' CLAUDE.md)" = 1
grep -q 'standard development' AGENTS.md
test -f .cursor/rules/standard.mdc && test -f .github/copilot-instructions.md && test -f GEMINI.md
if node "$ROOT/index.js" install no-such-skill >/dev/null 2>&1; then echo "unknown skill should fail"; exit 1; fi

step "hackathon scripts"
python3 "$S/hackathon-workflow/scripts/hackathon_plan.py" --hours 36 --start "2026-12-05 18:00" --team 4 --out plan.md >/dev/null
grep -q 'Feature freeze' plan.md
python3 "$S/hackathon-idea-to-mvp/scripts/score_ideas.py" --template > ideas.json
python3 "$S/hackathon-idea-to-mvp/scripts/score_ideas.py" ideas.json >/dev/null
python3 "$S/hackathon-demo-pitch/scripts/build_submission.py" --template > project.json
python3 "$S/hackathon-demo-pitch/scripts/build_submission.py" project.json --out-dir pitch >/dev/null
test -f pitch/PITCH.md && test -f pitch/SUBMISSION.md && test -f pitch/QA.md

step "scaffold + checkers"
python3 "$S/hackathon-mvp-scaffold/scripts/scaffold_mern_mvp.py" --name demo --resource Task --with-ai >/dev/null
python3 "$S/deploy-web-app/scripts/predeploy_check.py" demo >/dev/null
python3 "$S/security-audit/scripts/security_scan.py" demo >/dev/null
python3 "$S/js-unit-integration-testing/scripts/test_gap_report.py" demo >/dev/null
python3 "$S/github-actions-ci/scripts/generate_ci.py" demo --stdout | grep -q 'actions/checkout'
python3 "$S/docker-containerization/scripts/scaffold_docker.py" demo >/dev/null
test -f demo/server/Dockerfile && test -f demo/client/nginx.conf

step "git scripts"
git init -q repo && (
  cd repo
  git -c user.name=ci -c user.email=ci@example.com commit -q --allow-empty -m "feat: first feature"
  python3 "$S/git-team-workflow/scripts/setup_git_conventions.py" >/dev/null
  test -x .githooks/commit-msg
  echo "bad message" > msg && if sh .githooks/commit-msg msg >/dev/null 2>&1; then echo "hook should reject"; exit 1; fi
  echo "fix(api): handle empty body" > msg && sh .githooks/commit-msg msg >/dev/null
  python3 "$S/git-team-workflow/scripts/changelog.py" --from-start | grep -q 'first feature'
)

if [ "${1:-}" = "--full" ]; then
  step "scaffolded app: install, test, build"
  (cd demo && npm install --no-audit --no-fund >/dev/null && npm test && npm run build >/dev/null)
fi

printf '\nAll smoke tests passed.\n'
