#!/usr/bin/env python3
"""Validate every skill under skills/. Exit non-zero on any failure."""

import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print("ERROR: pyyaml is required. Run: pip install pyyaml", file=sys.stderr)
    sys.exit(1)

REPO_ROOT = Path(__file__).parent.parent
SKILLS_DIR = REPO_ROOT / "skills"

FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n(.*)", re.DOTALL)
MD_LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")
MIN_DESCRIPTION_WORDS = 10


def parse_skill(skill_dir: Path) -> list[str]:
    """Return a list of error strings for this skill directory. Empty = valid."""
    errors: list[str] = []
    skill_md = skill_dir / "SKILL.md"

    if not skill_md.exists():
        errors.append("SKILL.md not found")
        return errors

    raw = skill_md.read_text(encoding="utf-8")
    match = FRONTMATTER_RE.match(raw)
    if not match:
        errors.append("SKILL.md: could not parse YAML frontmatter (must start with ---)")
        return errors

    frontmatter_text, body = match.group(1), match.group(2)

    try:
        fm = yaml.safe_load(frontmatter_text)
    except yaml.YAMLError as exc:
        errors.append(f"SKILL.md: invalid YAML frontmatter — {exc}")
        return errors

    if not isinstance(fm, dict):
        errors.append("SKILL.md: frontmatter must be a YAML mapping")
        return errors

    # name present
    if "name" not in fm or not fm["name"]:
        errors.append("SKILL.md: 'name' field is missing or empty")
    else:
        # name matches folder name
        if fm["name"] != skill_dir.name:
            errors.append(
                f"SKILL.md: 'name' field '{fm['name']}' does not match folder name '{skill_dir.name}'"
            )

    # description present and non-trivial
    if "description" not in fm or not fm["description"]:
        errors.append("SKILL.md: 'description' field is missing or empty")
    else:
        desc = str(fm["description"]).strip()
        word_count = len(desc.split())
        if word_count <= MIN_DESCRIPTION_WORDS:
            errors.append(
                f"SKILL.md: 'description' is too short ({word_count} words, need >{MIN_DESCRIPTION_WORDS})"
            )
        when_keywords = ("use", "when", "for", "trigger", "context", "review", "scaffold", "run", "analyse", "analyze")
        if not any(kw in desc.lower() for kw in when_keywords):
            errors.append(
                "SKILL.md: 'description' should state when to use the skill, not just what it does"
            )

    # body exists below frontmatter
    if not body.strip():
        errors.append("SKILL.md: no content below frontmatter")

    # check relative links resolve to existing bundled files
    # only check links that are relative paths (no scheme, no absolute)
    for _text, href in MD_LINK_RE.findall(raw):
        if href.startswith(("http://", "https://", "mailto:", "#")):
            continue
        target = skill_dir / href
        if not target.exists():
            errors.append(f"SKILL.md: broken relative link '{href}' — file not found")

    return errors


def main() -> int:
    if not SKILLS_DIR.exists():
        print(f"ERROR: skills directory not found at {SKILLS_DIR}", file=sys.stderr)
        return 1

    skill_dirs = [
        p
        for p in SKILLS_DIR.rglob("SKILL.md")
        if p.parent != SKILLS_DIR
    ]

    if not skill_dirs:
        print("WARNING: no skills found under skills/", file=sys.stderr)
        return 0

    all_passed = True
    results: list[tuple[str, list[str]]] = []

    for skill_md in sorted(skill_dirs):
        skill_dir = skill_md.parent
        relative = skill_dir.relative_to(REPO_ROOT)
        errors = parse_skill(skill_dir)
        results.append((str(relative), errors))
        if errors:
            all_passed = False

    # report
    for path, errors in results:
        if errors:
            print(f"FAIL  {path}", file=sys.stderr)
            for err in errors:
                print(f"      - {err}", file=sys.stderr)
        else:
            print(f"PASS  {path}")

    if all_passed:
        print(f"\n{len(results)} skill(s) validated successfully.")
        return 0
    else:
        failed = sum(1 for _, errs in results if errs)
        print(f"\n{failed} of {len(results)} skill(s) failed validation.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
