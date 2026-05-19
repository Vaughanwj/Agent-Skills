# Agent Skills

A curated, quality-first collection of Agent Skills in the open [SKILL.md format](https://support.claude.com/en/articles/12512198-creating-custom-skills), authored by **Vaughan Wynne-Jones**.

These skills work with Claude Code, Codex CLI, Cursor, Gemini CLI, and any agent runtime that supports the SKILL.md standard.

## Philosophy

Three deliberately chosen skills, each built from genuine domain expertise. Not a bulk dump — every skill ships with structured tests, bundled reference docs, and working scripts.

## Skills

| Skill | Category | Description |
|-------|----------|-------------|
| [healthcare-secure-code-review](skills/security/healthcare-secure-code-review/) | security | Reviews code handling PHI or healthcare data for HIPAA-relevant defects: PHI in logs, encryption gaps, access-control failures, de-identification errors. |
| [rag-mcp-server](skills/rag-infrastructure/rag-mcp-server/) | rag-infrastructure | Scaffolds a production-ready RAG-over-MCP server with boundary-aware chunking, stable citation IDs, and multi-column PDF support. |
| [structural-fragility-diagnostic](skills/systems-governance/structural-fragility-diagnostic/) | systems-governance | Runs the structural fragility diagnostic: surface-vs-structural divergence, coupled-trap preconditions, governance check, fixed-schema output. |

## Installation

### Claude Code

Install a skill directly from this repo:

```bash
# Install a single skill
claude skill install https://github.com/vaughanwj/agent-skills/tree/main/skills/security/healthcare-secure-code-review

# Or clone and install locally
git clone https://github.com/vaughanwj/agent-skills
claude skill install ./agent-skills/skills/security/healthcare-secure-code-review
```

### Manual installation

Copy the skill folder into your Claude skills directory:

```
~/.claude/skills/<skill-name>/
```

Each skill folder contains a `SKILL.md` and optional `scripts/`, `references/`, and `assets/` directories. The agent runtime loads the skill automatically on next start.

## Repository layout

```
skills/
  <category>/
    <skill-name>/
      SKILL.md          # skill instructions + frontmatter
      scripts/          # deterministic, reusable scripts
      references/       # docs loaded into context on demand
      assets/           # files used in output
      tests/            # test prompts and fixtures
templates/
  SKILL.md.template     # starting point for new skills
scripts/
  validate_skill.py     # validates every skill under skills/
.github/workflows/
  ci.yml                # runs validation on every push and PR
```

## Validation

```bash
pip install pyyaml
python scripts/validate_skill.py
```

Exit code 0 = all skills valid. Non-zero = failures printed to stderr.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for the authoring standard.

## License

- Code (scripts): [Apache 2.0](LICENSE)
- Documentation (SKILL.md, references, tests): [CC BY 4.0](LICENSE-docs)
