"""Prepare an isolated copy of the repository for the independent de-para check.

The verifier must judge the delivery from the specification and the code, not from
what the author or earlier reviewers concluded. This script copies the current
files (tracked and new, honoring .gitignore), without Git history, and removes the
recorded results:

- qa.md, codereview.md, spec-review.md and evidences/ of every ``tasks/prd-*``;
- the ``## Resultado`` section of spec.md and the ``## Execução`` / ``## Registro de
  execução`` sections of task_<n>.md.

With ``--base``, it also writes ``depara.diff`` with the changes since that commit,
without the ``tasks/prd-*`` folders, so that every change can be traced to a CA.
Because the result is a disposable copy, the verifier may apply incorrect
implementations there without touching the working tree. Standard library only.
"""

import argparse
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path


REPORTS = {"qa.md", "codereview.md", "spec-review.md"}
SECTION = re.compile(r"^##\s+(?:Resultado|Execução|Registro de execução)\b", re.I)
REMOVED = "[Removido para a verificação independente.]"


def git(root, *args, index=None):
    env = {**os.environ, "GIT_INDEX_FILE": str(index)} if index else None
    done = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=root, env=env, capture_output=True, check=False)
    if done.returncode:
        raise SystemExit(f"git {args[0]} falhou: {done.stderr.decode('utf-8', 'replace').strip()}")
    return done.stdout


def in_feature(path):
    """Return the path inside tasks/prd-<slug>/, or None."""
    for index, part in enumerate(path.parts[:-2]):
        if part == "tasks" and path.parts[index + 1].startswith("prd-"):
            return Path(*path.parts[index + 2:])
    return None


def is_conclusion(path):
    inner = in_feature(path)
    return inner is not None and (inner.name in REPORTS or inner.parts[0] == "evidences")


def without_results(text):
    """Replace the body of the result sections, keeping their headings."""
    lines, removing = [], False
    for line in text.splitlines():
        if re.match(r"^#{1,2}\s", line):
            removing = bool(SECTION.match(line))
            lines.append(line)
            if removing:
                lines += ["", REMOVED, ""]
        elif not removing:
            lines.append(line)
    return "\n".join(lines) + "\n"


def diff_with_new_files(root, base, pathspec):
    """Diff the working tree, including untracked files, using a copy of the index."""
    current = root / git(root, "rev-parse", "--git-path", "index").decode("utf-8").strip()
    with tempfile.TemporaryDirectory() as folder:
        index = Path(folder) / "index"
        if current.is_file():
            shutil.copy2(current, index)
        git(root, "add", "--intent-to-add", "--", ".", index=index)
        return git(root, "diff", "--no-color", "--no-ext-diff", base, *pathspec, index=index)


def prepare(root, out, base=None, exclude=(), paths=()):
    root, out = root.resolve(), out.resolve()
    if out == root or out.is_relative_to(root):
        raise SystemExit("a cópia precisa ficar fora do repositório")
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"a pasta de destino não está vazia: {out}")
    excluded = [Path(item) for item in exclude]
    listed = git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard").decode("utf-8")
    copied, removed = 0, []
    for path in sorted({Path(item) for item in listed.split("\0") if item}):
        source = root / path
        if not source.is_file():
            continue
        if is_conclusion(path) or any(path.is_relative_to(item) for item in excluded):
            removed.append(path.as_posix())
            continue
        target = out / path
        target.parent.mkdir(parents=True, exist_ok=True)
        inner = in_feature(path)
        if inner is not None and (inner.name == "spec.md" or re.fullmatch(r"task_[\w-]+\.md", inner.name)):
            target.write_text(without_results(source.read_text(encoding="utf-8-sig")), encoding="utf-8", newline="\n")
        else:
            shutil.copy2(source, target)
        copied += 1
    if base:
        pathspec = ["--", *(paths or ["."]), ":(exclude,glob)**/tasks/prd-*/**", *(f":(exclude){item.as_posix()}" for item in excluded)]
        (out / "depara.diff").write_bytes(diff_with_new_files(root, base, pathspec))
    return copied, removed


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out", type=Path, help="pasta nova ou vazia, fora do repositório")
    parser.add_argument("--base", help="commit anterior à entrega; gera depara.diff")
    parser.add_argument("--path", action="append", default=[],
                        help="limita o diff a um caminho da entrega (repetível); a cópia continua completa")
    parser.add_argument("--exclude", action="append", default=[],
                        help="caminho com conclusões anteriores a deixar fora (repetível)")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args(argv)
    copied, removed = prepare(args.root, args.out, args.base, args.exclude, args.path)
    print(f"{copied} arquivos copiados para {args.out.resolve()}")
    for path in removed:
        print(f"fora da cópia: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
