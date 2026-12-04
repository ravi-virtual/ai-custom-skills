#!/usr/bin/env python3
"""security_scan.py - quick security scan for JS/TS web projects: leaked secrets and risky code.

Usage:
  python security_scan.py [PROJECT_DIR] [--npm-audit] [--json] [--min high|medium|low]

Secrets (all text files; .env* files only when tracked by git): cloud and API keys (AWS, GitHub,
Anthropic, OpenAI, Stripe live, Google, Slack), private keys, database URIs with passwords, hardcoded
JWT secrets, and generic secret/password/token assignments.
Code (JS/TS): NoSQL injection (req.body/query passed straight into Mongo queries), $where, eval and
new Function, shell commands built from requests, dangerouslySetInnerHTML, jwt.sign without expiry,
jwt.decode used as verification, low bcrypt cost, Math.random for tokens, cookies without httpOnly,
stack traces sent to clients, sensitive values in logs, wildcard CORS; and per Express package:
missing helmet and missing rate limiting.
--npm-audit runs `npm audit --omit=dev` in each package with a lockfile and reports high/critical.
Exit 1 when any high finding exists. Findings show file:line and a fix; secrets are masked.
Standard library only.
"""
import argparse
import json
import os
import re
import subprocess
import sys

SKIP_DIRS = {"node_modules", ".git", "dist", "build", "coverage", ".next", "out", "playwright-report", "test-results", ".venv", "venv", "__pycache__"}
SKIP_FILES = re.compile(r"(package-lock\.json|pnpm-lock\.yaml|yarn\.lock|\.min\.js|\.map)$")
TEXT_EXT = re.compile(r"\.(js|jsx|ts|tsx|mjs|cjs|json|ya?ml|toml|env|ini|cfg|conf|py|sh|md|txt|html|properties)$|(^|/)\.env[\w.-]*$|Dockerfile$")
CODE_EXT = (".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs")
PLACEHOLDER = re.compile(r"(your|example|changeme|change-me|placeholder|dummy|sample|xxx+|<[^>]+>|\$\{|process\.env|USER(NAME)?:PASSWORD|user:pass|test[-_]?secret|\*{3,})", re.I)

SECRET_RULES = [
    ("high", "AWS access key id", re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("high", "GitHub token", re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{22,})\b")),
    ("high", "Anthropic API key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}")),
    ("high", "OpenAI API key", re.compile(r"\bsk-(?!ant-)(proj-)?[A-Za-z0-9_-]{32,}")),
    ("high", "Stripe live key", re.compile(r"\b(sk|rk)_live_[A-Za-z0-9]{16,}")),
    ("high", "Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("high", "Slack token", re.compile(r"\bxox[abposr]-[A-Za-z0-9-]{10,}")),
    ("high", "Private key", re.compile(r"-----BEGIN (RSA |EC |DSA |OPENSSH |ENCRYPTED )?PRIVATE KEY-----")),
    ("high", "Database URI with password", re.compile(r"\b(mongodb(\+srv)?|postgres(ql)?|mysql|redis)://[^:\s/'\"`]+:[^@\s/'\"`]+@[^\s'\"`]+")),
    ("high", "Hardcoded JWT secret", re.compile(r"jwt\.(sign|verify)\([^,]+,\s*['\"`][^'\"`]{4,}['\"`]")),
    ("medium", "Hardcoded secret-like value", re.compile(
        r"(?i)\b[\w-]*(secret|password|passwd|api[_-]?key|access[_-]?token|auth[_-]?token|private[_-]?key)[\w-]*['\"]?\s*[:=]\s*['\"`]([^'\"`\s]{8,})['\"`]")),
]

CODE_RULES = [
    ("high", "NoSQL injection: request data passed straight into a query",
     re.compile(r"\.(find|findOne|findOneAndUpdate|findOneAndDelete|updateOne|updateMany|deleteOne|deleteMany|countDocuments|exists)\(\s*req\.(body|query|params)\s*[,)]"),
     "build the filter from validated fields: { email: String(req.body.email) }; reject objects where strings are expected"),
    ("medium", "$where executes JavaScript on the database", re.compile(r"['\"]?\$where['\"]?\s*:"), "use normal query operators"),
    ("high", "eval / new Function", re.compile(r"\beval\(|\bnew Function\("), "remove; parse data with JSON.parse or a real parser"),
    ("high", "Shell command built from request data", re.compile(r"\b(exec|execSync|spawn)\([^)]*req\.(body|query|params)"),
     "use execFile/spawn with an argument array and an allow-list"),
    ("medium", "dangerouslySetInnerHTML", re.compile(r"dangerouslySetInnerHTML"), "render text, or sanitize with DOMPurify first"),
    ("medium", "jwt.decode does not verify the signature", re.compile(r"\bjwt\.decode\("), "use jwt.verify with the secret and allowed algorithms"),
    ("medium", "Stack trace sent to the client", re.compile(r"(res\.(json|send|status\([^)]*\)\.json)\([^)]*\.stack)"), "log the stack server-side; send a generic message"),
    ("medium", "Sensitive value logged", re.compile(r"console\.(log|info|debug)\([^)]*\b(password|passwd|token|secret|authorization)\b", re.I),
     "remove or redact before logging"),
    ("medium", "Wildcard CORS header", re.compile(r"Access-Control-Allow-Origin['\"]\s*,\s*['\"]\*"), "allow only your frontend origin(s)"),
    ("low", "Auth token in localStorage (readable by any XSS)", re.compile(r"localStorage\.setItem\([^)]*token", re.I),
     "acceptable for a prototype; for production prefer httpOnly cookies and strong XSS defenses"),
]


def walk(root):
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
        for f in files:
            path = os.path.join(d, f)
            rel = os.path.relpath(path, root).replace("\\", "/")
            if TEXT_EXT.search(rel) and not SKIP_FILES.search(rel):
                yield path, rel


def read(path):
    try:
        if os.path.getsize(path) > 2_000_000:
            return ""
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def mask(s):
    s = s.strip()
    return s[:6] + "..." + s[-2:] if len(s) > 12 else s[:3] + "..."


def line_of(text, pos):
    return text.count("\n", 0, pos) + 1


def call_args(text, open_paren):
    """Text of a call's arguments, from the '(' at open_paren to its matching ')' (strings respected)."""
    depth, i, quote = 0, open_paren, None
    while i < len(text) and i < open_paren + 2000:
        c = text[i]
        if quote:
            if c == "\\":
                i += 1
            elif c == quote:
                quote = None
        elif c in "'\"`":
            quote = c
        elif c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
            if depth == 0:
                return text[open_paren:i + 1]
        i += 1
    return text[open_paren:i]


def top_level_args(args):
    """Split '(a, {b, c}, d)' into ['a', '{b, c}', 'd'] (strings and nesting respected)."""
    inner, out, cur, depth, quote, i = args[1:-1], [], "", 0, None, 0
    while i < len(inner):
        c = inner[i]
        if quote:
            if c == "\\" and i + 1 < len(inner):
                cur += c + inner[i + 1]
                i += 2
                continue
            if c == quote:
                quote = None
        elif c in "'\"`":
            quote = c
        elif c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        elif c == "," and depth == 0:
            out.append(cur)
            cur = ""
            i += 1
            continue
        cur += c
        i += 1
    if cur.strip():
        out.append(cur)
    return out


def git_tracked(root):
    try:
        out = subprocess.run(["git", "ls-files"], cwd=root, capture_output=True, text=True, check=True).stdout
        return set(out.split("\n"))
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def scan(root, do_audit):
    findings = []
    add = lambda sev, rel, line, title, detail, fix: findings.append(  # noqa: E731
        {"severity": sev, "file": rel, "line": line, "title": title, "detail": detail, "fix": fix})
    tracked = git_tracked(root)
    packages = []

    for path, rel in walk(root):
        is_env = re.search(r"(^|/)\.env[\w.-]*$", rel) and not re.search(r"\.(example|sample|template)$", rel)
        if is_env:
            if tracked is not None and rel in tracked:
                add("high", rel, 0, "Environment file committed to git", "", "git rm --cached it, add .env to .gitignore, rotate its secrets")
            continue  # local .env files are expected to hold secrets
        text = read(path)
        if not text:
            continue
        if rel.endswith("package.json") and "/node_modules/" not in rel:
            try:
                packages.append((os.path.dirname(path), json.loads(text)))
            except json.JSONDecodeError:
                pass
        is_test = bool(re.search(r"(\.(test|spec)\.|/tests?/|/__tests__/|fixtures?/)", rel))
        is_doc = rel.endswith((".md", ".txt", ".html"))
        for sev, title, rx in SECRET_RULES:
            for m in rx.finditer(text):
                value = m.group(m.lastindex) if title == "Hardcoded secret-like value" else m.group(0)
                if PLACEHOLDER.search(m.group(0)) or PLACEHOLDER.search(value):
                    continue
                s = sev
                provider_key = title not in ("Hardcoded secret-like value", "Database URI with password", "Hardcoded JWT secret")
                if not provider_key and (is_doc or is_test):
                    s = "low"  # sample credentials in docs and tests; real provider keys stay high everywhere
                if title == "Database URI with password" and re.search(r"@(localhost|127\.0\.0\.1|mongo|postgres|db)[:/]", m.group(0)):
                    s = "low"  # local or compose-service database with throwaway credentials
                add(s, rel, line_of(text, m.start()), f"Possible secret: {title}", mask(value),
                    "remove it, load it from an environment variable, and rotate it if it was ever committed or shared")
        if rel.endswith(CODE_EXT) and not is_test:
            for sev, title, rx, fix in CODE_RULES:
                for m in rx.finditer(text):
                    add(sev, rel, line_of(text, m.start()), title, m.group(0)[:80], fix)
            for m in re.finditer(r"\bjwt\.sign\(", text):
                args = call_args(text, m.end() - 1)
                if "expiresIn" not in args and "exp:" not in args and "exp " not in args:
                    add("medium", rel, line_of(text, m.start()), "JWT without expiry", "", "pass { expiresIn: '1h' } (or similar) to jwt.sign")
            for m in re.finditer(r"bcrypt(js)?\.hash(Sync)?\([^,]+,\s*(\d+)", text):
                if int(m.group(3)) < 10:
                    add("medium", rel, line_of(text, m.start()), f"Low bcrypt cost ({m.group(3)})", "", "use 10 to 12 salt rounds")
            if re.search(r"Math\.random\(\)", text) and re.search(r"(token|otp|reset|password|secret)", text, re.I):
                m = re.search(r"Math\.random\(\)", text)
                add("medium", rel, line_of(text, m.start()), "Math.random near token/password code is not cryptographically secure",
                    "", "use crypto.randomBytes / crypto.randomUUID / crypto.getRandomValues")
            for m in re.finditer(r"res\.cookie\(", text):
                args = call_args(text, m.end() - 1)
                parts = top_level_args(args)
                options_var = len(parts) >= 3 and re.fullmatch(r"[\w.]+", parts[2].strip())
                if "httpOnly" not in args and not options_var:
                    add("medium", rel, line_of(text, m.start()), "Cookie without httpOnly", "", "set { httpOnly: true, secure: true, sameSite: 'lax' }")

    for d, pkg in packages:
        deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
        rel = os.path.relpath(os.path.join(d, "package.json"), root)
        if "express" in pkg.get("dependencies", {}):
            if "helmet" not in deps:
                add("medium", rel, 0, "Express app without helmet (security headers)", "", "npm i helmet; app.use(helmet())")
            if not any(k in deps for k in ("express-rate-limit", "rate-limiter-flexible", "express-slow-down")):
                add("low", rel, 0, "No rate limiting package", "", "rate-limit login, signup, password reset and AI endpoints (express-rate-limit)")
        if do_audit and os.path.exists(os.path.join(d, "package-lock.json")):
            try:
                res = subprocess.run(["npm", "audit", "--omit=dev", "--json"], cwd=d, capture_output=True, text=True, timeout=120)
                meta = json.loads(res.stdout or "{}").get("metadata", {}).get("vulnerabilities", {})
                hi, crit = meta.get("high", 0), meta.get("critical", 0)
                if hi or crit:
                    add("high", rel, 0, f"npm audit: {crit} critical, {hi} high vulnerabilities in production dependencies",
                        "", "npm audit fix; upgrade or replace the affected packages")
            except (subprocess.TimeoutExpired, json.JSONDecodeError, FileNotFoundError) as e:
                add("low", rel, 0, "npm audit could not run", str(e)[:80], "run npm audit --omit=dev manually")
    return findings


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("project", nargs="?", default=".")
    p.add_argument("--npm-audit", action="store_true")
    p.add_argument("--json", action="store_true")
    p.add_argument("--min", choices=["high", "medium", "low"], default="low")
    a = p.parse_args(argv)
    root = os.path.abspath(a.project)
    if not os.path.isdir(root):
        print(f"error: {root} is not a directory", file=sys.stderr)
        sys.exit(2)
    rank = {"high": 0, "medium": 1, "low": 2}
    findings = [f for f in scan(root, a.npm_audit) if rank[f["severity"]] <= rank[a.min]]
    findings.sort(key=lambda f: (rank[f["severity"]], f["file"], f["line"]))
    if a.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            loc = f"{f['file']}:{f['line']}" if f["line"] else f["file"]
            print(f"[{f['severity'].upper()}] {loc}  {f['title']}" + (f"  ({f['detail']})" if f["detail"] else ""))
            print(f"         fix: {f['fix']}")
        counts = {s: sum(1 for f in findings if f["severity"] == s) for s in rank}
        print(f"\n{counts['high']} high, {counts['medium']} medium, {counts['low']} low. "
              "Automated checks miss logic flaws: also walk through references/checklist.md.")
    sys.exit(1 if any(f["severity"] == "high" for f in findings) else 0)


if __name__ == "__main__":
    main()
