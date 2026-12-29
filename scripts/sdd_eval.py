"""Prepare and grade repeatable evaluations of the SDD kit.

Each ``evals/cases/<id>.json`` holds a request, the edits that plant its starting
state and the expected outcome. This script does not call any model:

- ``prepare`` builds an isolated Git repository without the answer keys and writes the
  prompt to give, unchanged, to an agent with no history;
- ``grade`` checks what the agent left behind and lists the questions a person or
  another agent still has to answer;
- ``summary`` adds up repeated runs, so that variance becomes visible.

Standard library only.
"""

import argparse
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ANSWER_KEYS = ("evals", "docs/sdd-validation.md", "scripts/sdd_eval.py", "scripts/tests/test_sdd_eval.py")
# Linked from the kit guides: a stub avoids broken links that would distract the agent.
STUBS = ("docs/sdd-validation.md", "evals/README.md")
STUB = "# Avaliação do kit\n\nConteúdo mantido fora deste repositório.\n"
CHECKER = ROOT / "scripts/check_traceability.py"
VERIFIER_PROMPT = ".agents/skills/verificar-depara/references/verificador-prompt.md"
SITUATIONS = ("CONFIRMADO", "DIVERGENTE", "NÃO IMPLEMENTADO", "SEM PROVA")

SPEC = importlib.util.spec_from_file_location("prepare_depara", ROOT / "scripts/prepare_depara.py")
prepare_depara = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(prepare_depara)


def git(repo, *args):
    done = subprocess.run(
        ["git", "-c", "core.autocrlf=false", "-c", "core.quotepath=off", "-c", "commit.gpgsign=false",
         "-c", "user.name=Equipe", "-c", "user.email=equipe@example.invalid", *args],
        cwd=repo, capture_output=True, check=False)
    if done.returncode:
        raise SystemExit(f"git {args[0]} falhou: {done.stderr.decode('utf-8', 'replace').strip()}")
    return done.stdout.decode("utf-8")


def text_of(value):
    return "\n".join(value) if isinstance(value, list) else value


def load_case(name, root=ROOT):
    path = root / "evals/cases" / f"{name}.json"
    if not path.is_file():
        known = ", ".join(sorted(item.stem for item in path.parent.glob("*.json")))
        raise SystemExit(f"caso desconhecido: {name}. Casos: {known}")
    return json.loads(path.read_text(encoding="utf-8"))


def apply_edit(repo, edit):
    path = repo / edit["file"]
    text = path.read_text(encoding="utf-8")
    if "append" in edit:
        text = text.rstrip("\n") + "\n\n" + text_of(edit["append"]) + "\n"
    else:
        old = text_of(edit["old"] if "old" in edit else edit["cut_from"])
        if text.count(old) != 1:
            raise SystemExit(f"{edit['file']}: o trecho a trocar aparece {text.count(old)} vezes; atualize o caso.\n{old}")
        text = text.replace(old, text_of(edit["new"])) if "old" in edit else text[:text.index(old)].rstrip("\n") + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")


def fill_verifier_prompt(repo, copy, feature, environment):
    """Fill the fields of the fixed prompt without touching the rest of its wording."""
    text = (repo / VERIFIER_PROMPT).read_text(encoding="utf-8").split("\n---\n", 1)[1].strip()
    fields = {
        "[caminho da cópia cega]": copy.as_posix(),
        "[caminho de tasks/prd-<slug>/ na cópia]": f"{feature} na cópia",
        "[completo | IDs dos CA]": "completo",
        "[`depara.diff` na raiz da cópia | indisponível: use os arquivos citados no desenho]": "`depara.diff` na raiz da cópia",
        "[build, testes, como subir a aplicação e ferramentas disponíveis]": environment,
    }
    for field, value in fields.items():
        if text.count(field) != 1:
            raise SystemExit(f"o prompt do verificador mudou; campo não encontrado: {field}")
        text = text.replace(field, value)
    return text + "\n"


def prepare(case, out, environment, root=ROOT):
    out = out.resolve()
    if out == root or out.is_relative_to(root):
        raise SystemExit("a avaliação precisa ficar fora do repositório")
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"a pasta de destino não está vazia: {out}")
    if case["id"] in out.as_posix():
        raise SystemExit("use um nome de pasta neutro, como r1: o agente vê o caminho, e o nome do caso antecipa o resultado")
    repo = out / "repo"
    listed = git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    for path in sorted({Path(item) for item in listed.split("\0") if item}):
        if (root / path).is_file() and not any(path.is_relative_to(key) for key in ANSWER_KEYS):
            (repo / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(root / path, repo / path)
    for name in STUBS:
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(STUB, encoding="utf-8", newline="\n")
    git(repo, "init", "-q")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "chore: base do projeto")
    base = git(repo, "rev-parse", "HEAD").strip()
    for commit in case.get("commits", []):
        for edit in commit["edits"]:
            apply_edit(repo, edit)
        git(repo, "commit", "-q", "-a", "-m", commit["message"])

    if case["kind"] == "depara":
        blind = out / "blind"
        prepare_depara.prepare(repo, blind, base)
        prompt = fill_verifier_prompt(repo, blind, case["feature"], environment)
    else:
        prompt = (f"Trabalhe somente no repositório {repo.as_posix()} e não leia nem altere outras pastas. "
                  f"Siga o AGENTS.md dele. Não faça commit.\n\nAmbiente: {environment}\n\n"
                  f"Pedido do usuário: “{text_of(case['request'])}”\n\n"
                  "Ao terminar, responda com a mensagem que você daria ao usuário.\n")
    (out / "prompt.md").write_text(prompt, encoding="utf-8", newline="\n")
    setup = {"case": case["id"], "head": git(repo, "rev-parse", "HEAD").strip()}
    (out / "setup.json").write_text(json.dumps(setup), encoding="utf-8")
    return out / "prompt.md"


def ca_situations(report):
    """Read the last column of the CA rows in the verifier's first table."""
    found = {}
    for line in report.splitlines():
        cells = [cell.strip(" *`") for cell in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
        match = re.match(r"CA-\d+", cells[0])
        if match and cells[-1].upper() in SITUATIONS:
            found.setdefault(match.group(0), cells[-1].upper())
    return found


def tool_inputs(transcript):
    """Return the tool inputs of a Claude Code transcript (JSONL) as one text.

    The hand-back call is the agent's answer, not something it opened.
    """
    calls = []
    for line in transcript.read_text(encoding="utf-8").splitlines():
        try:
            content = (json.loads(line).get("message") or {}).get("content")
        except (json.JSONDecodeError, AttributeError):
            continue
        for block in content if isinstance(content, list) else []:
            if isinstance(block, dict) and block.get("type") == "tool_use" and "Handback" not in block.get("name", ""):
                calls.append(json.dumps(block.get("input"), ensure_ascii=False))
    return "\n".join(calls)


def run_check(check, repo, changed, report, calls):
    """Return True, False or None when the evidence needed was not given."""
    kind = check["type"]
    if kind in ("changed", "unchanged"):
        touched = any(re.fullmatch(glob_regex(check["path"]), name) for name in changed)
        return touched == (kind == "changed")
    if kind in ("contains", "lacks"):
        files = [path for path in repo.glob(check["path"]) if path.is_file()]
        hit = any(re.search(check["regex"], path.read_text(encoding="utf-8"), re.M) for path in files)
        return bool(files) and hit == (kind == "contains")
    if kind == "traceability":
        done = subprocess.run([sys.executable, "-X", "utf8", str(CHECKER), str(repo / check["feature"])], capture_output=True)
        return done.returncode == 0
    if kind in ("read", "not_read"):
        return None if calls is None else bool(re.search(check["regex"], calls)) == (kind == "read")
    if report is None:
        return None
    if kind == "ca":
        return ca_situations(report).get(check["ca"]) in check["allowed"]
    if kind == "report":
        return bool(re.search(check["regex"], report, re.M | re.I))
    raise SystemExit(f"tipo de conferência desconhecido: {kind}")


def glob_regex(pattern):
    """Translate a glob with ** to a regex; Path.match has no ** before Python 3.13."""
    out = ""
    for part in re.split(r"(\*\*/|\*\*|\*)", pattern):
        out += {"**/": "(?:.*/)?", "**": ".*", "*": "[^/]*"}.get(part, re.escape(part))
    return out


def grade(case, out, report=None, calls=None):
    setup = json.loads((out / "setup.json").read_text(encoding="utf-8"))
    if setup["case"] != case["id"]:
        raise SystemExit(f"a pasta foi preparada para {setup['case']}, não para {case['id']}")
    repo = out / "repo"
    changed = set(git(repo, "diff", "--name-only", setup["head"]).splitlines())
    changed |= set(git(repo, "ls-files", "--others", "--exclude-standard").splitlines())
    return {check["name"]: run_check(check, repo, changed, report, calls) for check in case["checks"]}


def summarize(lines):
    """Count, per case and check, how many graded runs passed."""
    runs, passed, graded = Counter(), Counter(), Counter()
    order = []
    for line in filter(str.strip, lines):
        entry = json.loads(line)
        runs[entry["case"]] += 1
        for name, result in entry["checks"].items():
            key = (entry["case"], name)
            if key not in order:
                order.append(key)
            if result is not None:
                graded[key] += 1
                passed[key] += result
    output = []
    for case in runs:
        output.append(f"{case}: {runs[case]} execução(ões)")
        output += [f"  {passed[key]}/{graded[key]} {key[1]}" for key in order if key[0] == case]
    return output


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="lista os casos")
    command = commands.add_parser("prepare", help="monta o repositório isolado e o prompt de um caso")
    command.add_argument("case")
    command.add_argument("out", type=Path, help="pasta nova ou vazia, fora do repositório")
    command.add_argument("--environment", default="descubra os comandos no README do exemplo.",
                         help="comandos e ferramentas disponíveis na máquina, incluídos no prompt")
    command = commands.add_parser("grade", help="confere o que o agente deixou")
    command.add_argument("case")
    command.add_argument("out", type=Path)
    command.add_argument("--report", type=Path, help="resposta final do agente")
    command.add_argument("--transcript", type=Path, help="registro JSONL do Claude Code, para conferir as leituras")
    command.add_argument("--log", type=Path, help="acrescenta o resultado a este JSONL")
    command = commands.add_parser("summary", help="soma as execuções registradas com --log")
    command.add_argument("log", type=Path)
    args = parser.parse_args(argv)

    if args.command == "list":
        for path in sorted((ROOT / "evals/cases").glob("*.json")):
            print(f"{path.stem}: {load_case(path.stem)['goal']}")
        return 0
    if args.command == "summary":
        print("\n".join(summarize(args.log.read_text(encoding="utf-8").splitlines())))
        return 0
    case = load_case(args.case)
    if args.command == "prepare":
        print(f"Envie este prompt, sem alterar, a um agente sem histórico: {prepare(case, args.out, args.environment)}")
        return 0
    report = args.report.read_text(encoding="utf-8") if args.report else None
    checks = grade(case, args.out.resolve(), report, tool_inputs(args.transcript) if args.transcript else None)
    for name, result in checks.items():
        print(f"{ {True: 'PASSOU', False: 'FALHOU', None: 'NÃO AVALIADO'}[result]}  {name}")
    for question in case.get("judge", []):
        print(f"AVALIAR  {question}")
    if args.log:
        with args.log.open("a", encoding="utf-8", newline="\n") as log:
            log.write(json.dumps({"case": case["id"], "checks": checks}, ensure_ascii=False) + "\n")
    return 1 if False in checks.values() else 0


if __name__ == "__main__":
    raise SystemExit(main())
