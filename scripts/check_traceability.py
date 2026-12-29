"""Check SDD traceability: RF/RNF -> CA -> verification -> task -> test.

Uses only the standard library. It checks the mechanical part of the chain so
that semantic review (ambiguity, oracle strength, design coherence) can focus
on meaning. It does not judge whether a criterion or a test is good enough.

Recognized formats (see .agents/rules/sdd-full-path.md and sdd-light-path.md):

- prd.md: ``- **RF-01** — ...`` and ``- **CA-01 (RF-01)** — Dado ...``.
- techspec.md: table rows ``| TC-01 | CA-01, CA-02 | ... |`` or a line
  starting with ``**ARQ-01** —``. Prefixes: TU, TI, TC, E2E, MAN, ARQ.
- tasks.md: ``- [ ] 1.0 — [Entrega](task_1.md) — estado: pendente; depende de: nenhuma.``
  and coverage lines ``- RF-01 → CA-01 → TC-01 / TU-01 → 1.0.``
- task_<n>.md: ``- Estado: concluida`` (``:`` or ``—``).
- tests: an automated verification of a completed task must have its ID in a
  test source, qualified by the feature slug (folder name without ``prd-``), e.g.
  ``@DisplayName("reserva-estoque/TC-01 — ...")`` or ``@Tag("reserva-estoque/TC-01")``.
  IDs are unique only inside a feature, so a bare ``TC-01`` is accepted only
  while no sibling ``prd-*`` folder has a techspec.md or spec.md. In JavaScript or
  TypeScript, the ID goes in the title: ``it('reserva-estoque/TC-01 — ...')``.
- test locations: by default, every module of the component that owns ``tasks/``:
  JVM sources under ``src/test`` and, below a ``package.json``, ``*.test.*``,
  ``*.spec.*`` and ``__tests__/``. A nested folder with its own ``tasks/prd-*``
  is another component. ``--tests`` replaces this search.
- spec.md (light path, replaces prd.md, techspec.md and tasks.md): a line
  ``- Caminho leve: <motivo>``, criteria ``- **CA-01** — Dado ...`` without RF/RNF,
  the same verification table, deliveries ``- [ ] 1.0 — Entrega: TC-01, TC-02`` and,
  for checked deliveries, ``- TC-01 — PASSOU · ...`` under ``## Resultado``. Its last
  subsection, ``### Histórico``, sums up replaced passes and is not evidence.
- spec-review.md: when a ``## Matriz por CA`` section exists, it must list
  every current CA unless the report declares ``Escopo: parcial``.
- verdicts: ``- Veredito: **REPROVADO**`` in qa.md, codereview.md or, on the light
  path, under ``## Resultado``. The last one in the file is the current one. A
  rejection cannot coexist with every task marked as done.
- acceptance: ``- CA-01 — PASSOU · ...`` in the same places; the last state of each
  CA is the current one.
- revisions: ``- Revisão: 2`` in prd.md, techspec.md and tasks.md, compared with the
  revision cited in the header of the documents derived from them.
- disabled tests (``@Disabled``, ``describe.skip`` ...) and comments are not evidence.
- ``--results`` reads JUnit XML (Surefire, Gradle or ``vitest --reporter=junit``) and
  requires a passing test case for each automated verification of a completed task.
- closing the full path: with every task completed, codereview.md and qa.md must exist and
  qa.md must have a verdict and a ``De-para`` section. What is missing is a warning, or an
  error with ``--final``. An approved qa.md needs ``- CA-01 — PASSOU · ...`` for every CA.
- ``- Critérios conferidos: CA-01 1a2b3c4d, ...``, recorded with a de-para, holds the
  fingerprint of each CA text that was checked; ``--fingerprints`` prints the line. A CA
  that changed later cannot stay in a completed delivery.
"""

import argparse
import hashlib
import os
import re
import xml.etree.ElementTree as ElementTree
from dataclasses import dataclass, field
from pathlib import Path


REQ = r"RN?F-\d+"
CA = r"CA-\d+"
VERIFICATION = r"(?:TU|TI|TC|E2E|MAN|ARQ)-\d+"
AUTOMATED = ("TU-", "TI-", "TC-", "E2E-", "ARQ-")
STATES = ("pendente", "em_andamento", "bloqueada", "concluida")
CITATION = re.compile(
    rf"(?:(?<![\w.-])(?!(?:{REQ}|{CA}|{VERIFICATION})/)(\w[\w.-]*)/)?(?<![A-Za-z0-9])({VERIFICATION})(?!\d)"
)
TASK_ID = r"(?<![\w.])\d+\.\d+(?![\d])"
SKIP_DIRS = {".git", "target", "build", "node_modules", ".gradle", ".idea"}
JS_OUTPUT_DIRS = {"dist", "coverage"}
JVM_SUFFIXES = {".java", ".kt", ".groovy", ".scala"}
JS_SOURCE = re.compile(r"\.[cm]?[jt]sx?$")
JS_TEST = re.compile(r"\.(?:test|spec)\.[cm]?[jt]sx?$")

REQ_DEF = re.compile(rf"^\s*[-*]\s+\**({REQ})\b\**\s*(?:—|–|:|-\s)")
CA_DEF = re.compile(rf"^\s*[-*]\s+\**({CA})\b")
CA_REFS_PAREN = re.compile(rf"^\s*[-*]\s+\**{CA}\**\s*\(([^)]*)\)")
CA_REFS_DASH = re.compile(rf"^\s*[-*]\s+\**{CA}\**\s*(?:—|–|-)\s*((?:\**{REQ}\**[\s,/e]*)+)")
VER_ROW = re.compile(rf"^\s*\|\s*\**({VERIFICATION})\**\s*\|([^|]*)\|")
VER_LINE = re.compile(rf"^\s*(?:[-*]\s+)?\*\*({VERIFICATION})\*\*\s*(?:—|–|:)")
VER_LEGACY = re.compile(rf"^\s*[-*]\s+ID:\s*\**({VERIFICATION})\b")
LEGACY_CRITERIA = re.compile(r"^\s*[-*]\s+Crit[ée]rios:", re.I)
TASK_LINE = re.compile(r"^\s*[-*]\s+\[( |x|X)\]\s+(\d+\.\d+)\b(.*)$")
STATE_FIELD = re.compile(r"^\s*[-*]\s+Estado\s*(?:—|–|:|-)\s*\**([\w]+)", re.I)
LIGHT_REASON = re.compile(r"^\s*[-*]\s+\**Caminho leve\**\s*(?:—|–|:|-)\s*(.*)$", re.I)
RESULT_HEADING = re.compile(r"^##\s+Resultado\b", re.I)
HISTORY_HEADING = re.compile(r"^###\s+Histórico\b", re.I)
REJECTED_IN_HISTORY = re.compile(r"\breprovad[oa]s?\b", re.I)
RESULT_LINE = re.compile(
    rf"^\s*[-*]\s+\**({VERIFICATION})\**\s*(?:—|–|:|-)\s*\**"
    r"(PASSOU|FALHOU|BLOQUEADO|NÃO EXECUTADO|NÃO APLICÁVEL)\b"
)
STATUS = r"(PASSOU|FALHOU|BLOQUEADO|NÃO EXECUTADO|NÃO APLICÁVEL)\b"
ACCEPTANCE_LINE = re.compile(rf"^\s*[-*]\s+(?:Aceite d[eo]\s+)?\**({CA})\**\s*(?:—|–|:|-)\s*\**{STATUS}")
VERDICT_LINE = re.compile(
    r"^\s*(?:[-*]\s+)?\**Veredito\b[^—–:]*(?:—|–|:)\s*\**(APROVADO COM RESSALVAS|APROVADO|REPROVADO|BLOQUEADO)\b"
)
DEPARA_HEADING = re.compile(r"^#{2,}\s+.*\bDe-para\b", re.I)
CONFERRED_LINE = re.compile(r"^\s*[-*]\s+Critérios conferidos\s*(?:—|–|:)\s*(.*)$", re.I)
CONFERRED = re.compile(rf"({CA})\s+`?([0-9a-f]{{8}})\b")
REVISION_FIELD = re.compile(r"^\s*[-*]\s+Revisão\s*(?:—|–|:|-)\s*\**(\d+)\b", re.I)
WRONG_IMPLEMENTATION = re.compile(r"implementação incorreta", re.I)
CELL = re.compile(r"(?<!\\)\|")
# Strings are matched first so that "//" inside a URL is not read as a comment.
STRING_OR_COMMENT = re.compile(
    r'"""[\s\S]*?"""|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|`(?:\\.|[^`\\])*`|//[^\n]*|/\*[\s\S]*?\*/'
)
JVM_TARGET = re.compile(r"\bclass\s+(\w+)|\b(?:void|fun)\s+`?([^`(\n]+?)`?\s*\(")
JVM_DISABLED = re.compile(r"@(?:[\w.]+\.)?(?:Disabled|Ignore)\b")
JS_DISABLED = re.compile(r"(?:\b(?:describe|it|test|suite)\.(?:skip|todo)|\bx(?:describe|it|test))\s*(?:\.each\s*\([\s\S]*?\)\s*)?\(\s*$")
FULL_PATH_FILES = ("prd.md", "techspec.md", "tasks.md")
MATRIX_HEADING = re.compile(r"^#{2,}\s+Matriz por CA\b", re.I)


@dataclass
class Report:
    feature: str
    errors: list = field(default_factory=list)
    warnings: list = field(default_factory=list)

    def error(self, where, message):
        self.errors.append(f"{where}: {message}")

    def warn(self, where, message):
        self.warnings.append(f"{where}: {message}")

    def pending(self, where, message, final):
        (self.error if final else self.warn)(where, message)


def lines_of(path):
    return path.read_text(encoding="utf-8-sig").splitlines()


def ids(pattern, text):
    return re.findall(pattern, text)


def parse_prd(path, report, until=None):
    """Read RF/RNF and CA definitions, ignoring lines after `until`."""
    requirements, criteria = {}, {}
    for number, line in enumerate(lines_of(path)[:until], 1):
        where = f"{path.name}:{number}"
        match = REQ_DEF.match(line)
        if match:
            key = match.group(1)
            if key in requirements:
                report.error(where, f"{key} definido mais de uma vez (linha {requirements[key]})")
            requirements.setdefault(key, number)
            continue
        match = CA_DEF.match(line)
        if match:
            key = match.group(1)
            if key in criteria:
                report.error(where, f"{key} definido mais de uma vez (linha {criteria[key][0]})")
                continue
            refs = CA_REFS_PAREN.match(line) or CA_REFS_DASH.match(line)
            criteria[key] = (number, ids(REQ, refs.group(1)) if refs else [])
    return requirements, criteria


def fingerprints(path, until=None):
    """Map each CA to a short hash of its text, ignoring emphasis and line wrapping."""
    texts, current = {}, None
    for line in lines_of(path)[:until]:
        match = CA_DEF.match(line)
        if match:
            current = match.group(1) if match.group(1) not in texts else None
            if current:
                texts[current] = [line]
        elif not re.match(r"^\s+[^\s*-]", line):
            current = None
        elif current:
            texts[current].append(line)
    return {key: hashlib.sha256(" ".join(" ".join(value).replace("*", "").split()).encode("utf-8")).hexdigest()[:8]
            for key, value in texts.items()}


def parse_techspec(path, report):
    verifications = {}
    pending_legacy = None
    for number, line in enumerate(lines_of(path), 1):
        where = f"{path.name}:{number}"
        if pending_legacy and LEGACY_CRITERIA.match(line):
            verifications[pending_legacy] = (verifications[pending_legacy][0], ids(CA, line))
            pending_legacy = None
            continue
        key, refs = None, []
        row = VER_ROW.match(line)
        if row:
            key, refs = row.group(1), ids(CA, row.group(2))
        else:
            single = VER_LINE.match(line)
            legacy = VER_LEGACY.match(line)
            if single:
                key, refs = single.group(1), ids(CA, line)
            elif legacy:
                key, pending_legacy = legacy.group(1), legacy.group(1)
        if key is None:
            continue
        if key in verifications:
            report.error(where, f"{key} definido mais de uma vez (linha {verifications[key][0]})")
            continue
        verifications[key] = (number, refs)
    return verifications


def parse_tasks_index(path, report):
    tasks, coverage = {}, []
    for number, line in enumerate(lines_of(path), 1):
        where = f"{path.name}:{number}"
        task = TASK_LINE.match(line)
        if task:
            checked, key, rest = task.group(1).lower() == "x", task.group(2), task.group(3)
            if key in tasks:
                report.error(where, f"tarefa {key} listada mais de uma vez")
                continue
            states = [state for state in STATES if re.search(rf"\b{state}\b", rest)]
            dependencies = []
            depends = re.search(r"depende de:?\s*(.*)$", rest, re.I)
            if depends:
                dependencies = re.findall(TASK_ID, depends.group(1))
            link = re.search(r"\((task_[\w-]+\.md)\)", rest)
            tasks[key] = {
                "line": number, "checked": checked, "states": states,
                "dependencies": dependencies, "file": link.group(1) if link else None,
            }
            continue
        if "→" in line:
            segments = line.split("→")
            coverage.append({
                "line": number,
                "requirements": ids(REQ, line),
                "criteria": ids(CA, line),
                "verifications": ids(VERIFICATION, line),
                "tasks": re.findall(TASK_ID, segments[-1]),
            })
    return tasks, coverage


def find_cycle(tasks):
    state = {}

    def visit(node, trail):
        state[node] = "visiting"
        for dependency in tasks[node]["dependencies"]:
            if dependency not in tasks:
                continue
            if state.get(dependency) == "visiting":
                return trail + [node, dependency]
            if dependency not in state:
                cycle = visit(dependency, trail + [node])
                if cycle:
                    return cycle
        state[node] = "done"
        return None

    for node in tasks:
        if node not in state:
            cycle = visit(node, [])
            if cycle:
                start = cycle.index(cycle[-1])
                return cycle[start:]
    return None


def slug_of(feature):
    return feature.name.removeprefix("prd-")


def walk(directory):
    """Yield (folder, subfolder names, file names), skipping hidden, dependency and output folders."""
    for name, folders, files in os.walk(directory):
        skipped = SKIP_DIRS | JS_OUTPUT_DIRS if "package.json" in files else SKIP_DIRS
        folders[:] = sorted(item for item in folders if item not in skipped and not item.startswith("."))
        yield Path(name), folders, sorted(files)


def is_js_test(path):
    return bool(JS_TEST.search(path.name)) or ("__tests__" in path.parts and bool(JS_SOURCE.search(path.name)))


def tests_in(directories):
    """List the test sources of explicitly given folders."""
    paths = [folder / name for directory in directories for folder, _, files in walk(directory) for name in files]
    return [path for path in paths if path.suffix in JVM_SUFFIXES or is_js_test(path)]


def component_tests(component):
    """List the test sources of every module of a component; None when no module can hold tests."""
    sources, packages, located = [], set(), False
    for folder, folders, files in walk(component):
        if folder != component and any((folder / "tasks").glob("prd-*")):
            folders.clear()
            continue
        if "package.json" in files or folder.parent in packages:
            packages.add(folder)
        in_jvm_tests = ("src", "test") in zip(folder.relative_to(component).parts, folder.relative_to(component).parts[1:])
        located = located or in_jvm_tests or folder in packages
        for path in (folder / name for name in files):
            if (in_jvm_tests and path.suffix in JVM_SUFFIXES) or (folder in packages and is_js_test(path)):
                sources.append(path)
    return sources if located else None


@dataclass(frozen=True)
class Citation:
    path: Path
    disabled: bool
    kind: str | None = None  # "class" or "method" for JVM sources
    name: str | None = None


def without_comments(text):
    """Blank comments, keeping offsets and line breaks."""
    def blank(match):
        token = match.group(0)
        return re.sub(r"[^\n]", " ", token) if token.startswith(("//", "/*")) else token
    return STRING_OR_COMMENT.sub(blank, text)


def jvm_citation(path, text, match):
    """Locate the class or method annotated with the cited ID and whether it is disabled."""
    closing = text.find('"', match.end())
    target = JVM_TARGET.search(text, max(closing, match.end()))
    if target is None:
        return Citation(path, False)
    # Annotations may contain braces, so only a line that ends a statement or block counts as a boundary.
    block_start = max((m.start() for m in re.finditer(r"[;{}][ \t]*$", text[:match.start()], re.M)), default=-1)
    outer = re.search(r"\bclass\s+\w+", text)
    disabled = bool(JVM_DISABLED.search(text, block_start + 1, target.start())) or bool(
        outer and JVM_DISABLED.search(text, 0, outer.start()))
    kind = "class" if target.group(1) else "method"
    return Citation(path, disabled, kind, target.group(1) or target.group(2))


def test_index(sources):
    """Map (slug or None, verification ID) to the citations found in test sources."""
    found = {}
    for path in sources:
        text = without_comments(path.read_text(encoding="utf-8", errors="replace"))
        for match in CITATION.finditer(text):
            if path.suffix in JVM_SUFFIXES:
                citation = jvm_citation(path, text, match)
            else:
                quote = max(text.rfind(mark, 0, match.start()) for mark in "\"'`")
                citation = Citation(path, bool(JS_DISABLED.search(text[max(0, quote - 200):max(quote, 0)])))
            citations = found.setdefault((match.group(1), match.group(2)), [])
            if citation not in citations:
                citations.append(citation)
    return found


@dataclass(frozen=True)
class Case:
    suite: str
    name: str
    status: str
    report: Path


def read_results(paths):
    """Read JUnit XML test cases from files or folders."""
    cases = []
    for path in paths:
        for report in sorted(path.rglob("*.xml")) if path.is_dir() else [path]:
            try:
                root = ElementTree.parse(report).getroot()
            except (ElementTree.ParseError, OSError) as problem:
                raise SystemExit(f"relatório ilegível: {report}: {problem}")
            if root.tag not in ("testsuite", "testsuites"):
                continue
            for case in root.iter("testcase"):
                tags = {child.tag for child in case}
                status = "failed" if tags & {"failure", "error"} else "skipped" if "skipped" in tags else "passed"
                cases.append(Case(case.get("classname", ""), case.get("name", ""), status, report))
    return cases


def cases_of(key, slug, citations, cases, bare):
    """Select the cases that carry the ID or that ran the class or method annotated with it."""
    selected = []
    for case in cases:
        owners = {match.groups() for match in CITATION.finditer(f"{case.suite} {case.name}")}
        if (slug, key) in owners or (bare and (None, key) in owners):
            selected.append(case)
            continue
        classes = case.suite.rsplit(".", 1)[-1].split("$")
        for citation in citations:
            if citation.kind == "class" and citation.name in classes:
                selected.append(case)
                break
            if (citation.kind == "method" and citation.path.stem in classes
                    and re.match(re.escape(citation.name) + r"(?:$|[(\[{ ])", case.name)):
                selected.append(case)
                break
    return selected


def check_feature(feature, root, test_dirs=None, cases=None, final=False):
    report = Report(feature.relative_to(root).as_posix() if feature.is_relative_to(root) else str(feature))
    if (feature / "spec.md").is_file():
        check_light(feature, root, test_dirs, cases, report)
        return report
    prd_path, spec_path, index_path = feature / "prd.md", feature / "techspec.md", feature / "tasks.md"
    if not prd_path.is_file():
        report.error("prd.md", "arquivo ausente; crie prd.md ou, no caminho leve, spec.md")
        return report
    requirements, criteria = parse_prd(prd_path, report)
    if not criteria:
        report.error("prd.md", "nenhum CA reconhecido; use '- **CA-01 (RF-01)** — Dado ...'")
    covered = {req for _, refs in criteria.values() for req in refs}
    for key, line in requirements.items():
        if key not in covered:
            report.error(f"prd.md:{line}", f"{key} sem critério de aceite")
    for key, (line, refs) in criteria.items():
        if not refs:
            report.error(f"prd.md:{line}", f"{key} não indica RF/RNF de origem")
        for ref in refs:
            if ref not in requirements:
                report.error(f"prd.md:{line}", f"{key} referencia {ref}, que não está definido")

    if not spec_path.is_file():
        report.warn("techspec.md", "ausente; rastreabilidade conferida até o PRD")
        return report
    verifications = parse_techspec(spec_path, report)
    check_wrong_implementations(spec_path, report)
    check_verifications(criteria, verifications, "prd.md", "techspec.md", report)

    check_revisions(feature, report)
    if not index_path.is_file():
        report.warn("tasks.md", "ausente; rastreabilidade conferida até a TechSpec")
        return report
    tasks, coverage = parse_tasks_index(index_path, report)
    if not tasks:
        report.error("tasks.md", "nenhuma tarefa reconhecida; use '- [ ] 1.0 — [Entrega](task_1.md) — ...'")
    if not coverage:
        report.error("tasks.md", "mapa de cobertura ausente; use '- RF-01 → CA-01 → TC-01 → 1.0'")

    task_states = {}
    for key, task in tasks.items():
        where = f"tasks.md:{task['line']}"
        if len(task["states"]) != 1:
            report.error(where, f"tarefa {key} precisa de exatamente um estado entre {', '.join(STATES)}")
            continue
        state = task["states"][0]
        task_states[key] = state
        if task["checked"] != (state == "concluida"):
            report.error(where, f"tarefa {key}: checkbox incoerente com o estado '{state}'")
        for dependency in task["dependencies"]:
            if dependency not in tasks:
                report.error(where, f"tarefa {key} depende de {dependency}, que não existe")
            elif state == "concluida" and tasks[dependency]["states"] != ["concluida"]:
                report.error(where, f"tarefa {key} concluida com dependência {dependency} aberta")
        if not task["file"]:
            report.error(where, f"tarefa {key} sem link para task_<n>.md")
            continue
        task_file = feature / task["file"]
        if not task_file.is_file():
            report.error(where, f"tarefa {key}: {task['file']} não existe")
            continue
        file_state = next((m.group(1).lower() for m in map(STATE_FIELD.match, lines_of(task_file)) if m), None)
        if file_state != state:
            report.error(task["file"], f"estado '{file_state}' difere do índice ('{state}')")
    cycle = find_cycle(tasks)
    if cycle:
        report.error("tasks.md", "ciclo de dependências: " + " → ".join(cycle))

    verification_tasks = {}
    mapped_criteria = set()
    for entry in coverage:
        where = f"tasks.md:{entry['line']}"
        mapped_criteria.update(entry["criteria"])
        for ref in entry["requirements"]:
            if ref not in requirements:
                report.error(where, f"{ref} não existe no PRD")
        for ref in entry["criteria"]:
            if ref not in criteria:
                report.error(where, f"{ref} não existe no PRD")
        for ref in entry["verifications"]:
            if ref not in verifications:
                report.error(where, f"{ref} não existe na TechSpec")
            verification_tasks.setdefault(ref, set()).update(entry["tasks"])
        if entry["criteria"] and not entry["tasks"]:
            report.error(where, "linha do mapa sem tarefa responsável no último segmento")
        for ref in entry["tasks"]:
            if ref not in tasks:
                report.error(where, f"tarefa {ref} não existe no índice")
    for key, task in tasks.items():
        if task["file"] and (feature / task["file"]).is_file():
            text = (feature / task["file"]).read_text(encoding="utf-8-sig")
            for ref in set(ids(VERIFICATION, text)):
                if ref in verifications:
                    verification_tasks.setdefault(ref, set()).add(key)
    for key, (line, _) in criteria.items():
        if key not in mapped_criteria:
            report.error(f"prd.md:{line}", f"{key} ausente do mapa de cobertura de tasks.md")
    for key, (line, _) in verifications.items():
        if not verification_tasks.get(key):
            report.error(f"techspec.md:{line}", f"{key} sem tarefa responsável")

    done = {key for key, state in task_states.items() if state == "concluida"}
    if tasks and len(done) == len(tasks):
        for name in FULL_PATH_FILES:
            if state_of(feature / name) == "desatualizado":
                report.warn(name, "desatualizado com todas as tarefas concluidas; reconcilie antes de encerrar")
    all_done = bool(tasks) and len(done) == len(tasks)
    for name in ("codereview.md", "qa.md"):
        path = feature / name
        if path.is_file():
            outcome = read_outcome(lines_of(path), name)
            check_verdict(outcome, all_done, report)
            check_acceptance(outcome, criteria, verifications, verification_tasks, done, report)
            check_conferred(outcome, fingerprints(prd_path), verifications, verification_tasks, done, report)
        elif all_done:
            report.pending(name, "ausente com todas as tarefas concluidas; a funcionalidade ainda não está validada", final)
    if all_done and (feature / "qa.md").is_file():
        check_closing(read_outcome(lines_of(feature / "qa.md"), "qa.md"), criteria, final, report)
    pending_tests = sorted(
        key for key, owners in verification_tasks.items()
        if key.startswith(AUTOMATED) and key in verifications and owners & done
    )
    check_tests(feature, root, test_dirs, cases, verifications, pending_tests, "techspec.md", report)
    check_review(feature / "spec-review.md", criteria, report)
    return report


def check_light(feature, root, test_dirs, cases, report):
    """Check spec.md: CA -> verification -> delivery -> test and recorded result."""
    path = feature / "spec.md"
    mixed = [name for name in FULL_PATH_FILES if (feature / name).is_file()]
    if mixed:
        report.error("spec.md", f"caminho leve misturado com {', '.join(mixed)}; mantenha um só caminho")
    text = lines_of(path)
    reason = next((m.group(1).strip() for m in map(LIGHT_REASON.match, text) if m), "")
    if not reason or reason.startswith("["):
        report.error("spec.md", "falta o motivo da escolha; use '- Caminho leve: <motivo>'")

    start = next((i for i, line in enumerate(text) if RESULT_HEADING.match(line)), len(text))
    requirements, criteria = parse_prd(path, report, until=start)
    for key, line in requirements.items():
        report.warn(f"spec.md:{line}", f"{key} não é conferido no caminho leve; escreva a obrigação como CA")
    if not criteria:
        report.error("spec.md", "nenhum CA reconhecido; use '- **CA-01** — Dado ...'")
    verifications = parse_techspec(path, report)
    check_wrong_implementations(path, report)
    check_verifications(criteria, verifications, "spec.md", "spec.md", report)

    deliveries, _ = parse_tasks_index(path, report)
    if not deliveries:
        report.error("spec.md", "nenhuma entrega reconhecida; use '- [ ] 1.0 — Entrega: TC-01'")
    end = next((i for i in range(start + 1, len(text)) if re.match(r"^#{1,2}\s", text[i])), len(text))
    history = next((i for i in range(start, end) if HISTORY_HEADING.match(text[i])), end)
    past, end = text[history:end], history
    results = {}
    for number in range(start, end):
        match = RESULT_LINE.match(text[number])
        if match:
            results[match.group(1)] = (number + 1, match.group(2))
            if match.group(1) not in verifications:
                report.error(f"spec.md:{number + 1}", f"resultado cita {match.group(1)}, que não está na tabela")

    owned, done = set(), set()
    for key, delivery in deliveries.items():
        where = f"spec.md:{delivery['line']}"
        refs = set(ids(VERIFICATION, text[delivery["line"] - 1]))
        if not refs:
            report.error(where, f"entrega {key} não cita a verificação que a comprova")
        for ref in sorted(refs - set(verifications)):
            report.error(where, f"entrega {key} cita {ref}, que não está na tabela de verificações")
        owned |= refs
        if not delivery["checked"]:
            continue
        done |= refs & set(verifications)
        for ref in sorted(refs & set(verifications)):
            line, result = results.get(ref, (delivery["line"], None))
            if result is None:
                report.error(where, f"entrega {key} marcada sem '- {ref} — PASSOU' em '## Resultado'")
            elif result != "PASSOU":
                report.error(f"spec.md:{line}", f"entrega {key} marcada, mas {ref} está {result}")
    for key, (line, _) in verifications.items():
        if key not in owned:
            report.error(f"spec.md:{line}", f"{key} sem entrega responsável")
    outcome = read_outcome(text[start:end], "spec.md", start)
    checked = {key for key, delivery in deliveries.items() if delivery["checked"]}
    owners = {ref: {key for key, delivery in deliveries.items()
                    if ref in ids(VERIFICATION, text[delivery["line"] - 1])} for ref in verifications}
    all_done = bool(deliveries) and len(checked) == len(deliveries)
    check_verdict(outcome, all_done, report)
    if all_done and not outcome.verdict and any(map(REJECTED_IN_HISTORY.search, past)):
        report.error("spec.md", "o histórico tem reprovação e 'Resultado' não tem veredito posterior; "
                                "reabra a entrega ou registre a passagem independente que a substituiu")
    for number, verdict in outcome.superseded:
        report.warn(f"spec.md:{number}", f"veredito {verdict} já substituído; resuma a passagem em '### Histórico'")
    check_acceptance(outcome, criteria, verifications, owners, checked, report)
    check_conferred(outcome, fingerprints(path, until=start), verifications, owners, checked, report)

    pending_tests = sorted(key for key in done if key.startswith(AUTOMATED))
    check_tests(feature, root, test_dirs, cases, verifications, pending_tests, "spec.md", report)
    check_review(feature / "spec-review.md", criteria, report)


@dataclass
class Outcome:
    file: str
    verdict: tuple | None  # (line, verdict)
    acceptance: dict  # CA -> (line, state)
    superseded: list = field(default_factory=list)  # rejections followed by an approval
    conferred: dict = field(default_factory=dict)  # CA -> (line, fingerprint)
    depara: int | None = None  # line of the last independent check


def read_outcome(lines, name, offset=0):
    """Read the current verdict and the current state of each CA: the last one recorded wins."""
    outcome = Outcome(name, None, {})
    verdicts = []
    for number, line in enumerate(lines, offset + 1):
        match = VERDICT_LINE.match(line)
        if match:
            verdicts.append((number, match.group(1)))
        match = ACCEPTANCE_LINE.match(line)
        if match:
            outcome.acceptance[match.group(1)] = (number, match.group(2))
        if DEPARA_HEADING.match(line):
            outcome.depara = number
        match = CONFERRED_LINE.match(line)
        if match:
            outcome.conferred.update({key: (number, value) for key, value in CONFERRED.findall(match.group(1))})
    if verdicts:
        outcome.verdict = verdicts[-1]
        if outcome.verdict[1].startswith("APROVADO"):
            outcome.superseded = [item for item in verdicts if item[1] == "REPROVADO"]
    return outcome


def check_verdict(outcome, all_done, report):
    if not outcome.verdict or not all_done:
        return
    line, verdict = outcome.verdict
    if verdict == "REPROVADO":
        report.error(f"{outcome.file}:{line}", "último veredito é REPROVADO, mas não há entrega aberta; "
                                               "reabra a afetada ou registre o veredito que a revalidou")
    elif verdict == "BLOQUEADO":
        report.warn(f"{outcome.file}:{line}", "último veredito é BLOQUEADO com todas as entregas concluídas")


def responsible_for(key, verifications, owners):
    return set().union(*(owners.get(ref, set()) for ref, (_, refs) in verifications.items() if key in refs))


def check_closing(outcome, criteria, final, report):
    """With every task completed, the full path still needs an independent check and a verdict on every CA."""
    if not outcome.verdict:
        report.pending(outcome.file, "sem veredito com todas as tarefas concluidas", final)
    if outcome.depara is None:
        report.pending(outcome.file, "sem seção 'De-para'; registre a verificação independente ou a passagem "
                                     "NÃO EXECUTADO aceita pelo usuário", final)
    if outcome.verdict and outcome.verdict[1].startswith("APROVADO"):
        for key in sorted(criteria):
            state = outcome.acceptance.get(key, (None, None))[1]
            if state != "PASSOU":
                report.error(f"{outcome.file}:{outcome.verdict[0]}",
                             f"veredito {outcome.verdict[1]} sem '- {key} — PASSOU'" + (f"; está {state}" if state else ""))


def check_conferred(outcome, current, verifications, owners, done, report):
    """A CA that changed after its independent check cannot stay in a completed delivery."""
    if outcome.depara and not outcome.conferred:
        report.warn(f"{outcome.file}:{outcome.depara}", "De-para sem 'Critérios conferidos'; mudança posterior em um CA "
                                                        "não será percebida")
    for key, (line, value) in sorted(outcome.conferred.items()):
        responsible = responsible_for(key, verifications, owners)
        if key in current and current[key] != value and responsible and responsible <= done:
            report.error(f"{outcome.file}:{line}", f"{key} mudou depois do de-para (era {value}, agora {current[key]}); "
                                                   f"reabra {', '.join(sorted(responsible))} e repita a verificação")


def check_acceptance(outcome, criteria, verifications, owners, done, report):
    """A criterion recorded as failed needs at least one open task among those that verify it."""
    for key, (line, state) in sorted(outcome.acceptance.items()):
        where = f"{outcome.file}:{line}"
        if key not in criteria:
            report.error(where, f"resultado cita {key}, que não existe na especificação")
            continue
        responsible = responsible_for(key, verifications, owners)
        if state == "FALHOU" and responsible and responsible <= done:
            report.error(where, f"{key} está FALHOU, mas {', '.join(sorted(responsible))} está concluída; "
                                "reabra a entrega ou registre a revalidação")


def header_of(path):
    lines = lines_of(path)
    return lines[:next((i for i, line in enumerate(lines) if line.startswith("## ")), len(lines))]


def state_of(path):
    return next((m.group(1).lower() for m in map(STATE_FIELD.match, header_of(path)) if m), None)


def revision_of(path):
    return next((int(m.group(1)) for m in map(REVISION_FIELD.match, header_of(path)) if m), None)


def cited_revision(header, target):
    """Read N from '[PRD revisão N](prd.md)', '[PRD N](prd.md)' or '[PRD](prd.md), revisão N'."""
    match = re.search(rf"\[([^\]]*)\]\({re.escape(target)}\)(?:,?\s*revisão\s+(\d+))?", "\n".join(header), re.I)
    if not match:
        return None
    inside = re.search(r"\b(\d+)\s*$", match.group(1))
    number = match.group(2) or (inside.group(1) if inside else None)
    return int(number) if number else None


def check_revisions(feature, report):
    """Compare the revisions cited by derived documents with the current ones."""
    current = {name: revision_of(feature / name) for name in FULL_PATH_FILES if (feature / name).is_file()}
    derived = {
        "blueprint.md": ("prd.md",), "techspec.md": ("prd.md",), "tasks.md": ("prd.md", "techspec.md"),
        "codereview.md": FULL_PATH_FILES, "qa.md": FULL_PATH_FILES,
    }
    for name, origins in derived.items():
        path = feature / name
        if not path.is_file():
            continue
        header = header_of(path)
        for origin in origins:
            cited = cited_revision(header, origin)
            if cited is None or current.get(origin) in (None, cited):
                continue
            message = f"cita {origin} revisão {cited}, mas a vigente é {current[origin]}"
            if name in ("techspec.md", "tasks.md") and state_of(path) != "desatualizado":
                report.error(name, message + "; reconcilie ou marque desatualizado")
            else:
                report.warn(name, message)


def check_wrong_implementations(path, report):
    """Each row of a verification table names the incorrect implementation it rejects."""
    column = None
    for number, line in enumerate(lines_of(path), 1):
        if not line.lstrip().startswith("|"):
            column = None
            continue
        cells = [cell.strip() for cell in CELL.split(line.strip().strip("|"))]
        header = next((i for i, cell in enumerate(cells) if WRONG_IMPLEMENTATION.search(cell)), None)
        if header is not None and not VER_ROW.match(line):
            column = header
            continue
        row = VER_ROW.match(line)
        if row and column is not None and (len(cells) <= column or not cells[column].strip("-—– ")
                                          or cells[column].startswith("[")):
            report.error(f"{path.name}:{number}", f"{row.group(1)} não nomeia a implementação incorreta que reprova")


def check_verifications(criteria, verifications, criteria_file, spec_file, report):
    table = "na TechSpec" if spec_file == "techspec.md" else "na tabela"
    verified = {ca for _, refs in verifications.values() for ca in refs}
    for key, (line, _) in criteria.items():
        if key not in verified:
            report.error(f"{criteria_file}:{line}", f"{key} sem verificação {table}")
    for key, (line, refs) in verifications.items():
        if not refs and not key.startswith("ARQ-"):
            report.error(f"{spec_file}:{line}", f"{key} não indica o CA verificado")
        for ref in refs:
            if ref not in criteria:
                report.error(f"{spec_file}:{line}", f"{key} referencia {ref}, que não existe em {criteria_file}")


def check_tests(feature, root, test_dirs, cases, verifications, pending_tests, spec_file, report):
    sources = tests_in(test_dirs) if test_dirs is not None else component_tests(feature.parent.parent)
    if sources is None:
        if pending_tests:
            report.warn("testes", "nenhum teste encontrado em src/test ou em pacote com package.json; "
                                  "use --tests para conferir verificação → teste")
        return
    found = test_index(sources)
    slug = slug_of(feature)
    siblings = [path for path in feature.parent.glob("prd-*") if path != feature]
    shared = any((path / name).is_file() for path in siblings for name in ("techspec.md", "spec.md"))
    known = {slug_of(path) for path in [feature, *siblings, *discover(root)]}

    def where(path):
        return path.relative_to(root).as_posix() if path.is_relative_to(root) else str(path)

    cited, unqualified = {}, {}
    for (owner, key), citations in sorted(found.items(), key=lambda item: (item[0][0] or "", item[0][1])):
        paths = list(dict.fromkeys(citation.path for citation in citations))
        if owner is None and shared:
            for path in paths:
                unqualified.setdefault(path, []).append(key)
        elif owner in (None, slug):
            cited.setdefault(key, []).extend(citations)
            if key not in verifications:
                report.error(where(paths[0]), f"teste cita {key}, que não existe em {spec_file} desta funcionalidade")
        elif owner not in known:
            report.error(where(paths[0]), f"teste cita {owner}/{key}, mas não há funcionalidade prd-{owner}")
    for path, keys in sorted(unqualified.items()):
        report.error(where(path), f"teste cita {', '.join(keys)} sem a funcionalidade, e há mais de uma; "
                                  f"use '<slug>/{keys[0]}'")
    for key in pending_tests:
        if key not in cited:
            report.error(f"{spec_file}:{verifications[key][0]}",
                         f"{key} pertence a tarefa concluida, mas nenhum teste cita o ID; use '{slug}/{key}'")
        elif all(citation.disabled for citation in cited[key]):
            report.error(where(cited[key][0].path), f"{key} só é citado por teste desativado")
        elif cases is not None:
            check_result(key, slug, cited[key], cases, not shared, f"{spec_file}:{verifications[key][0]}", report)


def check_result(key, slug, citations, cases, bare, where, report):
    """Require executed, passing cases for a verification of a completed task."""
    selected = cases_of(key, slug, citations, cases, bare)
    failed = [case for case in selected if case.status == "failed"]
    skipped = [case for case in selected if case.status == "skipped"]
    if not selected:
        report.error(where, f"{key} não aparece nos relatórios de --results")
        return
    if failed:
        report.error(where, f"{key} falhou no runner: {failed[0].name}")
    elif len(skipped) == len(selected):
        report.error(where, f"{key} não foi executado: {len(skipped)} caso(s) ignorado(s) no runner")
    elif skipped:
        report.warn(where, f"{key} tem {len(skipped)} de {len(selected)} casos ignorados no runner")
    executed = min(case.report.stat().st_mtime for case in selected)
    if any(citation.path.stat().st_mtime > executed for citation in citations):
        report.warn(where, f"{key}: o teste mudou depois do relatório; execute a suíte de novo")


def check_review(path, criteria, report):
    if not path.is_file():
        return
    text = lines_of(path)
    start = next((i for i, line in enumerate(text) if MATRIX_HEADING.match(line)), None)
    if start is None:
        if any(re.search(r"Elephant-Goldfish", line) for line in text[:12]):
            report.warn("spec-review.md", "revisão Elephant-Goldfish sem 'Matriz por CA' (formato anterior)")
        return
    end = next((i for i in range(start + 1, len(text)) if re.match(r"^#{1,2}\s", text[i])), len(text))
    listed = set(ids(CA, "\n".join(text[start:end])))
    partial = any(re.search(r"Escopo\s*(?:—|:|-)\s*\**parcial", line, re.I) for line in text)
    for key in sorted(set(criteria) - listed):
        message = f"Matriz por CA não cobre {key}"
        (report.warn if partial else report.error)(f"spec-review.md:{start + 1}", message)
    for key in sorted(listed - set(criteria)):
        report.error(f"spec-review.md:{start + 1}", f"Matriz por CA cita {key}, que não existe na especificação")


def discover(root):
    return sorted(folder / name for folder, folders, _ in walk(root) if folder.name == "tasks"
                  for name in folders if name.startswith("prd-"))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("features", nargs="*", type=Path, help="pastas tasks/prd-<slug>; padrão: todas sob --root")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--tests", type=Path, action="append",
                        help="diretório de testes (repetível); padrão: testes de todos os módulos do componente")
    parser.add_argument("--results", type=Path, action="append",
                        help="relatório JUnit XML ou pasta com relatórios (repetível); exige resultado por verificação")
    parser.add_argument("--final", action="store_true",
                        help="no caminho completo, trata validação pendente como erro; use ao encerrar e no CI")
    parser.add_argument("--fingerprints", action="store_true",
                        help="só imprime a linha 'Critérios conferidos' de cada funcionalidade, para registrar no de-para")
    args = parser.parse_args(argv)
    missing = [str(path) for path in args.results or [] if not path.exists()]
    if missing:
        parser.error(f"relatório inexistente: {', '.join(missing)}")
    cases = read_results(args.results) if args.results else None
    root = args.root.resolve()
    features = [path.resolve() for path in args.features] or discover(root)
    if not features:
        print("Nenhuma funcionalidade tasks/prd-* encontrada.")
        return 0
    if args.fingerprints:
        for feature in features:
            source = next((feature / name for name in ("spec.md", "prd.md") if (feature / name).is_file()), None)
            values = ", ".join(f"{key} {value}" for key, value in fingerprints(source).items()) if source else "nenhum"
            print(f"{feature.name}\n- Critérios conferidos: {values}")
        return 0
    tests = [path.resolve() for path in args.tests] if args.tests else None
    total_errors = 0
    for feature in features:
        report = check_feature(feature, root, tests, cases, args.final)
        for error in report.errors:
            print(f"ERRO {report.feature}/{error}")
        for warning in report.warnings:
            print(f"AVISO {report.feature}/{warning}")
        print(f"{report.feature}: {len(report.errors)} erro(s), {len(report.warnings)} aviso(s).")
        total_errors += len(report.errors)
    return 1 if total_errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
