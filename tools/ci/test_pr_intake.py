"""Self-tests for the PR intake gate (run: python3 tools/ci/test_pr_intake.py)."""
from __future__ import annotations

import unittest

import pr_intake

REPO = "engrtarun/LitBrowser"
OPEN = {"number": 43, "state": "open"}


def lookup(issue=OPEN):
    def _lookup(_number):
        return issue

    return _lookup


class ClosingRefTests(unittest.TestCase):
    def test_keywords_and_forms(self):
        body = (
            "Closes #12\n"
            "Fixes: engrtarun/LitBrowser#43\n"
            "Resolved https://github.com/engrtarun/LitBrowser/issues/9\n"
            "Refs #99 and just #100"
        )
        self.assertEqual(
            pr_intake.closing_refs(body),
            [(None, 12), ("engrtarun/LitBrowser", 43), ("engrtarun/LitBrowser", 9)],
        )


class EvaluateTests(unittest.TestCase):
    def test_passes_and_reports_draft_without_failing(self):
        problems = pr_intake.evaluate(
            "Closes #43",
            ["type:ci", "area:ci"],
            "M1",
            repo=REPO,
            draft=True,
            lookup=lookup(),
        )
        self.assertEqual(problems, [])

    def test_missing_closing_ref(self):
        problems = pr_intake.evaluate(
            "Refs #43 only", ["area:ci"], "M1", repo=REPO, lookup=lookup()
        )
        self.assertTrue(any("closing reference" in p for p in problems))

    def test_exactly_one_area_label(self):
        problems = pr_intake.evaluate(
            "Closes #43",
            ["area:ci", "area:engine"],
            "M1",
            repo=REPO,
            lookup=lookup(),
        )
        self.assertTrue(any("exactly one `area:*`" in p for p in problems))

    def test_milestone_required(self):
        problems = pr_intake.evaluate(
            "Closes #43", ["area:ci"], "", repo=REPO, lookup=lookup()
        )
        self.assertTrue(any("milestone" in p for p in problems))

    def test_issue_must_exist_open_and_be_an_issue(self):
        cases = [
            (None, "not found"),
            ({"state": "closed"}, "is closed"),
            ({"state": "open", "pull_request": {}}, "is a pull request"),
        ]
        for issue, needle in cases:
            with self.subTest(needle=needle):
                problems = pr_intake.evaluate(
                    "Closes #43",
                    ["area:ci"],
                    "M1",
                    repo=REPO,
                    lookup=lookup(issue),
                )
                self.assertTrue(any(needle in p for p in problems), problems)

    def test_cross_repo_ref_rejected(self):
        problems = pr_intake.evaluate(
            "Closes other/repo#5",
            ["area:ci"],
            "M1",
            repo=REPO,
            lookup=lookup(),
        )
        self.assertTrue(any("another repo" in p for p in problems))

    def test_api_error_fails_closed(self):
        def boom(_number):
            raise RuntimeError("GitHub API HTTP 403")

        problems = pr_intake.evaluate(
            "Closes #43", ["area:ci"], "M1", repo=REPO, lookup=boom
        )
        self.assertTrue(any("could not verify" in p for p in problems))


class DependabotTests(unittest.TestCase):
    BOT = "dependabot[bot]"

    def test_dependabot_passes_without_closing_link(self):
        problems = pr_intake.evaluate(
            "",
            ["type:ci", "area:ci"],
            "M1",
            repo=REPO,
            lookup=lookup(),
            author=self.BOT,
        )
        self.assertEqual(problems, [])

    def test_dependabot_still_needs_type_milestone_and_one_area(self):
        problems = pr_intake.evaluate(
            "", [], "", repo=REPO, lookup=lookup(), author=self.BOT
        )
        self.assertTrue(any("type:ci" in p for p in problems))
        self.assertTrue(any("milestone" in p for p in problems))
        self.assertTrue(any("exactly one" in p for p in problems))

    def test_dependabot_must_use_area_ci(self):
        problems = pr_intake.evaluate(
            "",
            ["type:ci", "area:app"],
            "M1",
            repo=REPO,
            lookup=lookup(),
            author=self.BOT,
        )
        self.assertTrue(any("must use `area:ci`" in p for p in problems))

    def test_lookalike_author_is_treated_as_human(self):
        problems = pr_intake.evaluate(
            "no link", ["type:ci", "area:ci"], "M1", repo=REPO, lookup=lookup(), author="dependabot"
        )
        self.assertTrue(any("closing reference" in p for p in problems))


if __name__ == "__main__":
    unittest.main()
