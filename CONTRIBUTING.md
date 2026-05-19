# Contributing

This is a curated collection. Quality beats quantity — a new skill is only accepted if the author has genuine expertise in its domain and has validated it against real inputs.

## Authoring standard

### 1. Skill anatomy

Every skill lives in its own folder:

```
skills/<category>/<skill-name>/
├── SKILL.md          (required)
├── scripts/          reusable, deterministic helper code
├── references/       docs loaded into context on demand
├── assets/           files used in output (templates, icons, etc.)
└── tests/            test prompts and fixtures
```

The `name` field in SKILL.md frontmatter must match the folder name exactly.

### 2. Progressive disclosure

Skills use a three-level loading system. Design for it:

| Level | What loads | Size target |
|-------|-----------|-------------|
| Metadata | `name` + `description` | ~100 words — always in context |
| SKILL.md body | The full instructions | < 500 lines — loads when skill triggers |
| Bundled resources | `scripts/`, `references/`, `assets/` | Unlimited — loaded on demand |

**Keep SKILL.md tight.** Move reference material into `references/` and call it out explicitly (`Read references/chunking-guide.md before proceeding`). Move repeated boilerplate into `scripts/` so every invocation uses the same code rather than reinventing it.

### 3. Trigger-optimized descriptions

The `description` field is the primary trigger mechanism. Write it to answer two questions at once:

1. What does this skill do?
2. In what contexts should it be used?

Lean slightly "pushy" — if a user message plausibly needs this skill, the description should cause the runtime to pick it up. Under-triggering is the common failure mode.

**Good:** `Reviews code handling PHI or healthcare data for HIPAA-relevant defects: PHI in logs, encryption gaps, access-control failures. Use for any healthcare data pipeline or EHR integration review.`

**Weak:** `A tool for reviewing healthcare code.`

### 4. Resource layout

| Directory | What goes here |
|-----------|---------------|
| `scripts/` | Code the skill runs repeatedly. Write it once here so every invocation reuses it rather than regenerating it. Keep scripts self-contained with a clear `--help`. |
| `references/` | Docs, specs, rule references. Include a one-line table of contents at the top of any file over 100 lines. |
| `assets/` | Static files used in output: report templates, icons, fonts. |
| `tests/` | Test prompts (`prompts.md`) and fixture files the skill operates on. |

Reference bundled files from SKILL.md with clear guidance on when to load them:

```markdown
Read [references/phi-patterns.md](references/phi-patterns.md) for the full list of PHI identifiers before beginning the review.
```

### 5. Test requirements

Every skill must ship a `tests/` folder containing:

- **`prompts.md`** — at minimum three sections:
  - `## Trigger prompts` — realistic user messages that should invoke the skill (3+)
  - `## Anti-trigger prompts` — messages that share keywords but should NOT invoke it (3+)
  - `## Adversarial tests` — edge cases, non-obvious sinks, tricky inputs (1+, skill-specific)
- **Fixture files** — real inputs the skill can operate on. Include:
  - At least one fixture with planted violations (for review skills) or a known-bad corpus (for RAG/diagnostic skills)
  - At least one clean fixture that should produce no findings

Fixtures should be small enough to run quickly but realistic enough to be meaningful.

### 6. Frontmatter schema

```yaml
---
name: skill-name          # required; matches folder name; max 64 chars
description: |            # required; states WHAT and WHEN; lean pushy
  ...
dependencies: pkg>=1.0    # optional; space/comma-separated package specs
---
```

### 7. Validation

Before opening a PR, run:

```bash
pip install pyyaml
python scripts/validate_skill.py
```

The validator checks:
- `SKILL.md` exists and YAML frontmatter parses
- `name` and `description` are present
- `name` matches the folder name
- `description` is non-trivial (>10 words, explains when to use)
- A body exists below the frontmatter
- No broken relative links to bundled files in `scripts/`, `references/`, `assets/`

All checks must pass. CI enforces this on every push and PR.

### 8. Style

- Write instructions in the imperative: `Review the following code for...`, `Run the chunking pipeline...`
- Explain the *why* behind instructions, not just the *what*. An agent with good theory of mind will generalize better from intent than from rules.
- Avoid heavy-handed ALL-CAPS MUSTs. If you find yourself writing them, consider whether you can reframe as a reason instead.
- No multi-paragraph docstrings. One short explanatory comment max.

## Opening a PR

1. Fork the repo and create a branch: `feat/<skill-name>`
2. Build and validate your skill locally
3. Add the skill to the README skill index table
4. Open a PR — title format: `feat: add <skill-name>`

Maintainer: Vaughan Wynne-Jones (vaughanwj@gmail.com)
