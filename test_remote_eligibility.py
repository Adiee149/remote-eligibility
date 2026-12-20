import json
import subprocess
import sys
import unittest
from pathlib import Path

from remote_eligibility import classify


class EligibilityTests(unittest.TestCase):
    def test_rule_cases(self):
        cases = [
            ({"work_mode": "remote"}, "review", "country_eligibility_not_established"),
            ({"work_mode": "remote", "worldwide": True}, "eligible", "explicit_worldwide_remote"),
            ({"work_mode": "remote", "worldwide": True, "allowed_countries": ["US"]}, "ineligible", "country_not_on_allowlist"),
            ({"work_mode": "remote", "allowed_countries": ["BR", "MX"]}, "ineligible", "country_not_on_allowlist"),
            ({"work_mode": "hybrid", "allowed_countries": [" in "]}, "eligible", "country_on_allowlist"),
            ({"work_mode": "remote", "allowed_countries": ["IN"], "excluded_countries": ["IN"]}, "ineligible", "country_explicitly_excluded"),
            ({"work_mode": "remote", "worldwide": True, "needs_review": True}, "review", "additional_location_conditions"),
            ({"work_mode": "onsite", "worldwide": True}, "review", "country_eligibility_not_established"),
            ({"allowed_countries": []}, "review", "country_eligibility_not_established"),
        ]
        for rules, status, reason in cases:
            with self.subTest(rules=rules):
                actual = classify("in", rules)
                self.assertEqual((actual.status, actual.reason), (status, reason))

    def test_malformed_rules(self):
        for rules in ([], {"allowed_countries": None}, {"allowed_countries": "IN"},
                      {"excluded_countries": ["India"]}, {"worldwide": "false"},
                      {"work_mode": "office"}, {"needs_review": 1}):
            with self.subTest(rules=rules), self.assertRaises(ValueError):
                classify("IN", rules)
        with self.assertRaises(ValueError):
            classify("India", {})

    def run_cli(self, *args, input=None):
        return subprocess.run([sys.executable, "-m", "remote_eligibility", *args],
                              input=input, text=True, capture_output=True,
                              cwd=Path(__file__).resolve().parent)

    def test_examples_end_to_end(self):
        result = self.run_cli("--country", "IN", "examples/jobs.jsonl")
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual([row["status"] for row in rows],
                         ["eligible", "ineligible", "review", "eligible"])

    def test_stdin_bad_row_does_not_hide_good_row(self):
        result = self.run_cli("--country", "IN", input='bad json\n{"id": 12}\n')
        self.assertEqual(result.returncode, 1)
        self.assertIn("line 1:", result.stderr)
        self.assertEqual(json.loads(result.stdout)["id"], 12)

    def test_missing_file_fails_cleanly(self):
        result = self.run_cli("--country", "IN", "does-not-exist.jsonl")
        self.assertEqual(result.returncode, 2)
        self.assertIn("input error:", result.stderr)


if __name__ == "__main__":
    unittest.main()
