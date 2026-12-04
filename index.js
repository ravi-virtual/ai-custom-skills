#!/usr/bin/env node

const fs = require('fs');
const os = require('os');
const path = require('path');

const manifestPath = path.join(__dirname, 'skills.json');
const skillsSourceDir = path.join(__dirname, 'skills');
const rulesSourceDir = path.join(__dirname, 'rules');
const VERSION = require('./package.json').version;

// ─── Color Helpers ────────────────────────────────────────────────────────────
const useColor = process.stdout.isTTY && !process.env.NO_COLOR;
const c = {
  reset:   '\x1b[0m',
  bold:    '\x1b[1m',
  dim:     '\x1b[2m',
  cyan:    '\x1b[36m',
  green:   '\x1b[32m',
  yellow:  '\x1b[33m',
  red:     '\x1b[31m',
  magenta: '\x1b[35m',
  blue:    '\x1b[34m',
};
const col  = (color, text) => (useColor ? `${c[color]}${text}${c.reset}` : String(text));
const bold = (text) => col('bold', text);
const dim  = (text) => col('dim', text);
const ok   = (text) => col('green', text);
const warn = (text) => col('yellow', text);
const err  = (text) => col('red', text);

function fail(message, hint) {
  console.error(err(`✖  ${message}`));
  if (hint) console.log(dim(`   ${hint}`));
  process.exit(1);
}

// ─── Manifest Loader ──────────────────────────────────────────────────────────
function loadManifest() {
  if (!fs.existsSync(manifestPath)) fail('skills.json manifest not found.');
  return JSON.parse(fs.readFileSync(manifestPath, 'utf8'));
}

// ─── Argument Parsing ─────────────────────────────────────────────────────────
// Flags that take a value; everything else starting with -- is a boolean flag.
const VALUE_FLAGS = new Set(['--dir', '--bundle', '--profile', '--tool']);

function parseArgs(args) {
  const positional = [];
  const flags = {};
  for (let i = 0; i < args.length; i++) {
    const arg = args[i];
    if (!arg.startsWith('--')) { positional.push(arg); continue; }
    const [key, inline] = arg.split(/=(.*)/s);
    if (VALUE_FLAGS.has(key)) {
      const value = inline !== undefined ? inline : args[++i];
      if (value === undefined || value.startsWith('--')) fail(`${key} needs a value.`);
      flags[key.slice(2)] = value;
    } else {
      flags[key.slice(2)] = true;
    }
  }
  return { positional, flags };
}

// ─── Recursive Copy ───────────────────────────────────────────────────────────
function copyDirSync(src, dest) {
  fs.mkdirSync(dest, { recursive: true });
  for (const entry of fs.readdirSync(src, { withFileTypes: true })) {
    if (entry.name === '__pycache__' || entry.name === '.DS_Store') continue;
    const srcPath  = path.join(src, entry.name);
    const destPath = path.join(dest, entry.name);
    if (entry.isDirectory()) {
      copyDirSync(srcPath, destPath);
    } else {
      fs.copyFileSync(srcPath, destPath);
      fs.chmodSync(destPath, fs.statSync(srcPath).mode);   // keep scripts executable
    }
  }
}

// Where skills go: .claude/skills in the project (picked up by Claude Code),
// ~/.claude/skills with --global, or any folder with --dir.
function skillsDestination(flags) {
  if (flags.dir && flags.global) fail('Use either --dir or --global, not both.');
  if (flags.global) return path.join(os.homedir(), '.claude', 'skills');
  if (flags.dir) return path.resolve(process.cwd(), flags.dir);
  return path.join(process.cwd(), '.claude', 'skills');
}

// ─── Help ─────────────────────────────────────────────────────────────────────
function showHelp() {
  const cmd = (name, args, text) => `  ${col('green', name)} ${col('yellow', args.padEnd(30 - name.length))} ${text}`;
  console.log(`
${bold(col('cyan', '🤖  ai-custom-skills'))} ${dim('v' + VERSION)}  — Install AI agent skills, bundles and project rules

${bold('USAGE')}
  npx ai-custom-skills <command> [options]

${bold('COMMANDS')}
${cmd('list', '', 'List all skills, grouped by category')}
${cmd('info', '<skill>', 'Show details for a skill')}
${cmd('bundles', '', 'List skill bundles (hackathon, mern, devops, ...)')}
${cmd('install', '[skill ...]', 'Install skills (no name = all skills)')}
${cmd('install', '--bundle <name>', 'Install every skill in a bundle')}
${cmd('remove', '<skill ...>', 'Remove installed skills')}
${cmd('rules', '[--profile p] [--tool t]', 'Write agent rules files into this project')}
${cmd('help', '', 'Show this help')}

${bold('INSTALL OPTIONS')}
  --dir <path>     Install into this folder ${dim('(default: ./.claude/skills)')}
  --global         Install into ~/.claude/skills for every project
  --force          Overwrite skills that are already installed

${bold('RULES OPTIONS')}
  --profile <p>    hackathon | standard ${dim('(default: standard)')}
  --tool <list>    claude, agents, cursor, copilot, gemini or all ${dim('(default: claude,agents)')}
                   claude → CLAUDE.md, agents → AGENTS.md, cursor → .cursor/rules/<profile>.mdc,
                   copilot → .github/copilot-instructions.md, gemini → GEMINI.md
  --force          Replace a .cursor rules file that was not written by this tool
  ${dim('Existing files keep their content: the rules go in a marked block that later runs replace.')}

${bold('EXAMPLES')}
  ${dim('npx ai-custom-skills install --bundle hackathon')}
  ${dim('npx ai-custom-skills rules --profile hackathon --tool all')}
  ${dim('npx ai-custom-skills install security-audit deploy-web-app')}
  ${dim('npx ai-custom-skills install --all --global')}
  ${dim('npx ai-custom-skills install mern-stack-project --dir skills')}
  ${dim('npx ai-custom-skills info hackathon-mvp-scaffold')}
`);
}

// ─── List ─────────────────────────────────────────────────────────────────────
function listSkills() {
  const manifest = loadManifest();
  const skills   = manifest.skills;

  const grouped = {};
  for (const skill of skills) {
    const cat = skill.category || 'Uncategorized';
    (grouped[cat] = grouped[cat] || []).push(skill);
  }

  console.log(`\n${bold('Available Skills')} ${dim(`(${skills.length} total)`)}\n`);

  for (const [category, catSkills] of Object.entries(grouped)) {
    console.log(`  ${col('magenta', bold(category))}`);
    for (const skill of catSkills) {
      const srcExists = fs.existsSync(path.join(skillsSourceDir, skill.name, 'SKILL.md'));
      const tag = srcExists ? ok('●') : warn('○');
      const blurb = skill.summary || (skill.description.length > 70 ? skill.description.slice(0, 70) + '…' : skill.description);
      console.log(`    ${tag}  ${bold(skill.name.padEnd(32))} ${dim(blurb)}`);
    }
    console.log('');
  }

  console.log(dim('  npx ai-custom-skills info <name>             full details for a skill'));
  console.log(dim('  npx ai-custom-skills bundles                 ready-made sets of skills'));
  console.log(dim('  npx ai-custom-skills install <name ...>      copy skills into ./.claude/skills\n'));
}

// ─── Bundles ──────────────────────────────────────────────────────────────────
function listBundles() {
  const bundles = loadManifest().bundles || {};
  console.log(`\n${bold('Skill Bundles')} ${dim(`(${Object.keys(bundles).length})`)}\n`);
  for (const [name, def] of Object.entries(bundles)) {
    console.log(`  ${col('cyan', bold(name.padEnd(12)))} ${def.summary} ${dim(`(${def.skills.length} skills)`)}`);
    console.log(`  ${' '.repeat(12)} ${dim(def.skills.join(', '))}\n`);
  }
  console.log(dim('  Install one with: npx ai-custom-skills install --bundle <name>\n'));
}

// ─── Info ─────────────────────────────────────────────────────────────────────
function showSkillInfo(name) {
  if (!name) fail('Usage: npx ai-custom-skills info <skill-name>');

  const manifest = loadManifest();
  const skill    = manifest.skills.find(s => s.name === name);
  if (!skill) fail(`Skill "${name}" not found.`, 'Run: npx ai-custom-skills list  to see all available skills.');

  const skillDir = path.join(skillsSourceDir, skill.name);
  const hasFile  = fs.existsSync(path.join(skillDir, 'SKILL.md'));
  const listDir  = (sub) => (fs.existsSync(path.join(skillDir, sub)) ? fs.readdirSync(path.join(skillDir, sub)) : []);
  const inBundles = Object.entries(manifest.bundles || {}).filter(([, def]) => def.skills.includes(skill.name)).map(([b]) => b);

  console.log(`\n${bold('Skill:')} ${col('cyan', skill.name)}\n`);
  console.log(`  ${bold('Category:')}    ${skill.category || 'N/A'}`);
  if (skill.summary) console.log(`  ${bold('Summary:')}     ${skill.summary}`);
  console.log(`  ${bold('SKILL.md:')}    ${hasFile ? ok('✔ present') : warn('✖ missing')}`);
  for (const [label, sub] of [['Scripts', 'scripts'], ['Examples', 'examples'], ['Resources', 'resources'], ['References', 'references'], ['Assets', 'assets']]) {
    const files = listDir(sub).filter((f) => f !== '__pycache__');
    if (files.length) console.log(`  ${bold((label + ':').padEnd(13))}${files.join(', ')}`);
  }
  if (skill.requires && skill.requires.length) console.log(`  ${bold('Requires:')}    ${skill.requires.join(', ')} ${dim('(installed automatically)')}`);
  if (inBundles.length) console.log(`  ${bold('Bundles:')}     ${inBundles.join(', ')}`);
  console.log(`\n  ${bold('Description:')}`);
  console.log(`  ${dim(skill.description)}\n`);
  console.log(dim(`  To install: npx ai-custom-skills install ${skill.name}\n`));
}

// ─── Install ─────────────────────────────────────────────────────────────────
function resolveSkills(manifest, names) {
  const byName = new Map(manifest.skills.map((s) => [s.name, s]));
  const picked = new Map();
  const add = (name, parent) => {
    const skill = byName.get(name);
    if (!skill) fail(`Skill "${name}" not found${parent ? ` (required by ${parent})` : ''}.`, 'Run: npx ai-custom-skills list  to see all available skills.');
    if (picked.has(name)) return;
    picked.set(name, skill);
    for (const dep of skill.requires || []) add(dep, name);
  };
  names.forEach((n) => add(n));
  return [...picked.values()];
}

function installSkills(args) {
  const { positional, flags } = parseArgs(args);
  const manifest = loadManifest();
  const destBase = skillsDestination(flags);

  let label;
  let requested;
  if (flags.bundle) {
    const bundle = (manifest.bundles || {})[flags.bundle];
    if (!bundle) fail(`Bundle "${flags.bundle}" not found.`, `Available: ${Object.keys(manifest.bundles || {}).join(', ')}`);
    requested = [...bundle.skills, ...positional];
    label = `bundle "${flags.bundle}"`;
  } else if (flags.all || positional.length === 0) {
    requested = manifest.skills.map((s) => s.name);
    label = 'all skills';
  } else {
    requested = positional;
    label = positional.map((n) => `"${n}"`).join(', ');
  }

  const toInstall = resolveSkills(manifest, requested);
  const extra = toInstall.map((s) => s.name).filter((n) => !requested.includes(n));
  console.log(`\n${bold('Installing')} ${col('cyan', label)} → ${col('yellow', destBase)}`);
  if (extra.length) console.log(dim(`  Also installing required skills: ${extra.join(', ')}`));
  console.log('');

  let installed = 0;
  let updated = 0;
  let skipped = 0;
  for (const skill of toInstall) {
    const src  = path.join(skillsSourceDir, skill.name);
    const dest = path.join(destBase, skill.name);

    if (!fs.existsSync(src)) {
      console.log(`  ${warn('⚠')}  Skipped ${bold(skill.name)} ${dim('(source folder missing)')}`);
      continue;
    }
    if (fs.existsSync(dest) && !flags.force) {
      console.log(`  ${dim('•')}  ${bold(skill.name)} ${dim('already installed (use --force to overwrite)')}`);
      skipped++;
      continue;
    }

    const existed = fs.existsSync(dest);
    if (existed) fs.rmSync(dest, { recursive: true, force: true });   // drop files removed upstream
    copyDirSync(src, dest);
    console.log(`  ${existed ? warn('↻  Updated  ') : ok('✔  Installed')}  ${bold(skill.name)}`);
    existed ? updated++ : installed++;
  }

  const parts = [`${installed} installed`];
  if (updated) parts.push(`${updated} updated`);
  if (skipped) parts.push(`${skipped} already present`);
  console.log(`\n${ok('✔  Done!')} ${parts.join(', ')} in ${col('cyan', destBase + path.sep)}`);
  if (!flags.dir && !flags.global) {
    console.log(dim('   Claude Code loads skills from .claude/skills automatically. For other agents, point them at this folder'));
    console.log(dim('   or add project rules with: npx ai-custom-skills rules --tool all'));
  }
  console.log('');
}

// ─── Remove ──────────────────────────────────────────────────────────────────
function removeSkills(args) {
  const { positional, flags } = parseArgs(args);
  if (!positional.length) fail('Usage: npx ai-custom-skills remove <skill ...> [--dir <path> | --global]');
  const destBase = skillsDestination(flags);
  const known = new Set(loadManifest().skills.map((s) => s.name));

  console.log('');
  for (const name of positional) {
    // Only remove folders named like one of our skills, inside the destination.
    if (!known.has(name)) { console.log(`  ${warn('⚠')}  ${bold(name)} ${dim('is not a skill from this package; left alone')}`); continue; }
    const dest = path.join(destBase, name);
    if (!fs.existsSync(path.join(dest, 'SKILL.md'))) { console.log(`  ${dim('•')}  ${bold(name)} ${dim(`is not installed in ${destBase}`)}`); continue; }
    fs.rmSync(dest, { recursive: true, force: true });
    console.log(`  ${ok('✔')}  Removed ${bold(name)}`);
  }
  console.log('');
}

// ─── Rules ───────────────────────────────────────────────────────────────────
const RULES_START = '<!-- ai-custom-skills:rules:start -->';
const RULES_END = '<!-- ai-custom-skills:rules:end -->';
const RULE_TOOLS = {
  claude:  { file: () => 'CLAUDE.md', label: 'Claude Code' },
  agents:  { file: () => 'AGENTS.md', label: 'Codex, Jules, Aider and other AGENTS.md readers' },
  cursor:  { file: (p) => path.join('.cursor', 'rules', `${p}.mdc`), label: 'Cursor', ownFile: true },
  copilot: { file: () => path.join('.github', 'copilot-instructions.md'), label: 'GitHub Copilot' },
  gemini:  { file: () => 'GEMINI.md', label: 'Gemini CLI' },
};

function rulesBlock(profile, body) {
  return `${RULES_START}\n<!-- Written by ai-custom-skills (profile: ${profile}). Edit outside this block, or re-run "npx ai-custom-skills rules" to update it. -->\n\n${body.trim()}\n\n${RULES_END}\n`;
}

function upsertBlock(existing, block) {
  const start = existing.indexOf(RULES_START);
  const end = existing.indexOf(RULES_END);
  if (start !== -1 && end > start) {
    return { text: existing.slice(0, start) + block.trimEnd() + existing.slice(end + RULES_END.length), action: 'replaced' };
  }
  return { text: `${existing.trimEnd()}\n\n${block}`, action: 'appended' };
}

function writeRules(args) {
  const { flags } = parseArgs(args);
  const profile = flags.profile || 'standard';
  const source = path.join(rulesSourceDir, `${profile}.md`);
  if (!/^[a-z0-9-]+$/.test(profile) || !fs.existsSync(source)) {
    const available = fs.existsSync(rulesSourceDir) ? fs.readdirSync(rulesSourceDir).filter((f) => f.endsWith('.md')).map((f) => f.slice(0, -3)) : [];
    fail(`Rules profile "${profile}" not found.`, `Available: ${available.join(', ')}`);
  }

  const toolArg = flags.tool || 'claude,agents';
  const tools = toolArg === 'all' ? Object.keys(RULE_TOOLS) : toolArg.split(',').map((t) => t.trim()).filter(Boolean);
  for (const t of tools) if (!RULE_TOOLS[t]) fail(`Unknown tool "${t}".`, `Use: ${Object.keys(RULE_TOOLS).join(', ')} or all`);

  const body = fs.readFileSync(source, 'utf8');
  const block = rulesBlock(profile, body);
  const cwd = process.cwd();
  console.log(`\n${bold('Writing rules')} ${col('cyan', `profile "${profile}"`)} → ${col('yellow', cwd)}\n`);

  for (const t of tools) {
    const tool = RULE_TOOLS[t];
    const rel = tool.file(profile);
    const dest = path.join(cwd, rel);
    fs.mkdirSync(path.dirname(dest), { recursive: true });
    const exists = fs.existsSync(dest);
    const current = exists ? fs.readFileSync(dest, 'utf8') : '';

    let text;
    let action;
    if (tool.ownFile) {
      // Cursor reads one .mdc file per rule set, so the whole file is ours.
      if (exists && !current.includes(RULES_START) && !flags.force) {
        console.log(`  ${warn('⚠')}  ${bold(rel)} ${dim('exists and was not written by this tool; use --force to replace it')}`);
        continue;
      }
      const description = profile === 'hackathon' ? 'Hackathon mode: ship a working, deployed demo fast' : 'Project development rules';
      text = `---\ndescription: ${JSON.stringify(description)}\nalwaysApply: true\n---\n\n${block}`;
      action = exists ? 'replaced' : 'created';
    } else if (!exists) {
      text = block;
      action = 'created';
    } else {
      ({ text, action } = upsertBlock(current, block));
    }

    fs.writeFileSync(dest, text);
    const verb = { created: ok('✔  Created '), replaced: warn('↻  Updated '), appended: ok('＋ Appended') }[action];
    console.log(`  ${verb}  ${bold(rel.padEnd(34))} ${dim(tool.label)}`);
  }

  console.log(`\n${ok('✔  Done!')} ${dim('Commit these files so every teammate and agent uses the same rules.')}`);
  if (profile === 'hackathon') {
    console.log(dim('   Next: install the skills with  npx ai-custom-skills install --bundle hackathon'));
    console.log(dim('   and ask your agent to "set up HACKATHON.md with the hackathon-workflow skill".'));
  }
  console.log('');
}

// ─── Entrypoint ───────────────────────────────────────────────────────────────
const [,, cmd, ...rest] = process.argv;

switch (cmd) {
  case 'list':
  case 'ls':
    listSkills();
    break;
  case 'info':
    showSkillInfo(rest[0]);
    break;
  case 'bundles':
    listBundles();
    break;
  case 'install':
  case 'add':
    installSkills(rest);
    break;
  case 'remove':
  case 'uninstall':
    removeSkills(rest);
    break;
  case 'rules':
    writeRules(rest);
    break;
  case 'version':
  case '--version':
  case '-v':
    console.log(VERSION);
    break;
  case 'help':
  case '--help':
  case '-h':
  case undefined:
    showHelp();
    break;
  default:
    console.error(err(`✖  Unknown command: "${cmd}"`));
    showHelp();
    process.exit(1);
}
