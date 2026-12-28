"""Expose .agents/skills to Claude Code, which only discovers .claude/skills.

Each .claude/skills/<name>/SKILL.md is a generated pointer: it repeats the name and
description, used for discovery, and sends the agent to the original file. Edit the
original and run this script again. ``--check`` changes nothing and fails when a
pointer is missing, outdated or orphaned. Pointers are used instead of symbolic
links because Git on Windows checks links out as plain text by default.
"""

import argparse
import re
from pathlib import Path


MARK = "<!-- Gerado por scripts/sync_claude_skills.py; edite o original. -->"
FRONTMATTER = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n", re.S)


def pointer(name, frontmatter):
    source = f".agents/skills/{name}/SKILL.md"
    return (
        f"---\n{frontmatter}\n---\n\n{MARK}\n\n"
        f"Leia [{source}](../../../{source}) e siga suas instruções. "
        "Os caminhos citados nele são relativos à pasta do arquivo original.\n"
    )


def expected(root):
    files = {}
    for source in sorted((root / ".agents" / "skills").glob("*/SKILL.md")):
        match = FRONTMATTER.match(source.read_text(encoding="utf-8-sig"))
        if not match:
            raise SystemExit(f"{source}: frontmatter ausente")
        files[source.parent.name] = pointer(source.parent.name, match.group(1).replace("\r\n", "\n"))
    return files


def sync(root, check=False):
    """Return the differences found; write them unless `check`."""
    target, wanted, changes = root / ".claude" / "skills", expected(root), []
    for name, text in wanted.items():
        path = target / name / "SKILL.md"
        if not path.is_file() or path.read_text(encoding="utf-8") != text:
            if path.is_file() and MARK not in path.read_text(encoding="utf-8"):
                raise SystemExit(f"{path}: não foi gerado por este script; renomeie ou remova antes de sincronizar")
            changes.append(f"{name}: ausente ou desatualizada")
            if not check:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8", newline="\n")
    for path in sorted(target.glob("*/SKILL.md")):
        # Only generated pointers are removed; skills written by hand stay.
        if path.parent.name not in wanted and MARK in path.read_text(encoding="utf-8"):
            changes.append(f"{path.parent.name}: sem original em .agents/skills")
            if not check:
                path.unlink()
                if not any(path.parent.iterdir()):
                    path.parent.rmdir()
    return changes


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="só confere; falha se houver diferença")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args(argv)
    changes = sync(args.root.resolve(), args.check)
    for change in changes:
        print(f"{'ERRO' if args.check else 'atualizada'} {change}")
    print(f"{len(expected(args.root.resolve()))} skills, {len(changes)} diferença(s).")
    return 1 if args.check and changes else 0


if __name__ == "__main__":
    raise SystemExit(main())
