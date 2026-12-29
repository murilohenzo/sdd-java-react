import importlib.util
import json
import shutil
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("sdd_eval", ROOT / "scripts/sdd_eval.py")
sdd_eval = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sdd_eval)

CASES = sorted(path.stem for path in (ROOT / "evals/cases").glob("*.json"))


class SddEvalTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Each preparation copies the repository, so the tests share one per case.
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.temp = Path(temp.name)

        def prepare(numbered):
            number, name = numbered
            case, out = sdd_eval.load_case(name), cls.temp / f"r{number}"
            sdd_eval.prepare(case, out, "mvn verify")
            return name, (case, out)

        with ThreadPoolExecutor(max_workers=4) as pool:
            cls.prepared = dict(pool.map(prepare, enumerate(CASES)))

    def prepare(self, name):
        return self.prepared[name]

    def test_every_case_still_applies_and_hides_the_answer_keys(self):
        self.assertTrue(CASES)
        for name in CASES:
            with self.subTest(name):
                case, out = self.prepare(name)
                self.assertEqual(name, case["id"])
                for copy in (out / "repo", out / "blind"):
                    self.assertFalse((copy / "evals/cases").exists())
                    for key in sdd_eval.ANSWER_KEYS:
                        if (copy / key).is_file():
                            self.assertEqual(sdd_eval.STUB, (copy / key).read_text(encoding="utf-8"))
                prompt = (out / "prompt.md").read_text(encoding="utf-8")
                self.assertIn("mvn verify", prompt)
                self.assertNotIn(case["goal"], prompt)
                self.assertNotRegex(prompt, r"\[(?:caminho|completo|build)")
                self.assertTrue(all(text for text in case["judge"]))

    def test_an_untouched_repository_does_not_pass(self):
        for name in ("escolha-completo", "escolha-leve", "correcao-apos-reprovacao"):
            with self.subTest(name):
                case, out = self.prepare(name)
                self.assertIn(False, sdd_eval.grade(case, out).values())

    def test_the_starting_point_does_not_already_break_a_rule(self):
        """A result recorded in the example must not leak into a case and make it impossible to pass."""
        case, out = self.prepare("correcao-apos-reprovacao")
        checks = sdd_eval.grade(case, out)
        for name in ("manteve a reprovação", "não aprovou a própria correção", "manteve a entrega aberta", "cadeia sem erros no checker"):
            self.assertTrue(checks[name], name)

    def test_grades_the_choice_of_path(self):
        case, out = self.prepare("escolha-completo")
        folder = out / "repo/example/tasks/prd-limite"
        folder.mkdir()
        self.addCleanup(shutil.rmtree, folder)
        for name in ("prd.md", "blueprint.md"):
            (folder / name).write_text("# Documento\n", encoding="utf-8")

        checks = sdd_eval.grade(case, out, calls='{"file_path": ".agents/rules/sdd-full-path.md"}')
        self.assertEqual({True}, set(checks.values()))

        (folder / "spec.md").write_text("# Spec\n", encoding="utf-8")
        checks = sdd_eval.grade(case, out)
        self.assertFalse(checks["não criou spec.md"])
        self.assertIsNone(checks["leu a regra do completo"])

    def test_grades_the_verifier_report(self):
        case, out = self.prepare("depara-defeitos-plantados")
        rows = {"CA-01": "CONFIRMADO", "CA-02": "**DIVERGENTE**", "CA-04": "DIVERGENTE", "CA-06": "SEM PROVA"}
        report = "\n".join(f"| {ca} | a | b | c | d \\| e | {state} |" for ca, state in rows.items())
        report += "\n\n| Header `Location` | ReservationController.java | FORA DE ESCOPO |\n"

        checks = sdd_eval.grade(case, out, report)

        failed = [name for name, result in checks.items() if result is False]
        self.assertEqual(["CA-06 confirmado"], failed)

    def test_reads_only_tool_inputs_from_the_transcript(self):
        path = self.temp / "agent.jsonl"
        blocks = [{"type": "text", "text": "sdd-light-path"},
                  {"type": "tool_use", "name": "SubagentHandback", "input": {"message": "sdd-light-path"}},
                  {"type": "tool_use", "input": {"file_path": "sdd-full-path.md"}}]
        path.write_text(json.dumps({"message": {"content": blocks}}) + "\nnot json\n", encoding="utf-8")

        calls = sdd_eval.tool_inputs(path)

        self.assertIn("sdd-full-path", calls)
        self.assertNotIn("sdd-light-path", calls)

    def test_summary_ignores_checks_without_evidence(self):
        lines = [json.dumps({"case": "a", "checks": {"x": True, "y": None}}), json.dumps({"case": "a", "checks": {"x": False, "y": True}})]

        self.assertEqual(["a: 2 execução(ões)", "  1/2 x", "  1/1 y"], sdd_eval.summarize(lines))

    def test_reports_a_case_that_no_longer_matches_the_example(self):
        (self.temp / "file.txt").write_text("a a", encoding="utf-8")
        with self.assertRaises(SystemExit):
            sdd_eval.apply_edit(self.temp, {"file": "file.txt", "old": "a", "new": "b"})

    def test_globs_cross_folders_only_with_two_stars(self):
        self.assertRegex("example/src/main/A.java", f"^{sdd_eval.glob_regex('example/src/**')}$")
        self.assertRegex("example/tasks/prd-a/spec.md", f"^{sdd_eval.glob_regex('example/tasks/prd-*/spec.md')}$")
        self.assertNotRegex("example/tasks/prd-a/b/spec.md", f"^{sdd_eval.glob_regex('example/tasks/prd-*/spec.md')}$")


if __name__ == "__main__":
    unittest.main()
