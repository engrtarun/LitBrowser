"""Self-tests for the PR hygiene gate (run: python3 tools/ci/test_pr_hygiene.py)."""
from __future__ import annotations

import unittest

import pr_hygiene

BOT = "dependabot[bot]"


class HygieneTests(unittest.TestCase):
    def test_human_pr_passes(self):
        self.assertEqual(pr_hygiene.evaluate("fix(app): keep swapchain alive", "Closes #12"), [])

    def test_human_pr_needs_issue_link(self):
        problems = pr_hygiene.evaluate("fix(app): keep swapchain alive", "no link")
        self.assertTrue(any("issue" in p for p in problems))

    def test_human_title_rejects_non_conventional(self):
        problems = pr_hygiene.evaluate("Bump actions/checkout", "Closes #12")
        self.assertTrue(any("Conventional Commits" in p for p in problems))

    def test_title_length_limit(self):
        problems = pr_hygiene.evaluate("fix(app): " + "x" * 70, "Closes #12")
        self.assertTrue(any("longer than 72" in p for p in problems))

    def test_dependabot_passes_without_issue_link(self):
        self.assertEqual(
            pr_hygiene.evaluate("ci(deps): Bump actions/checkout from 6 to 7", "", BOT), []
        )

    def test_dependabot_title_must_be_ci_deps(self):
        problems = pr_hygiene.evaluate("Bump actions/checkout", "", BOT)
        self.assertTrue(any("ci(deps)" in p for p in problems))

    def test_dependabot_title_length_limit(self):
        problems = pr_hygiene.evaluate("ci(deps): " + "x" * 70, "", BOT)
        self.assertTrue(any("longer than 72" in p for p in problems))

    def test_lookalike_author_is_not_dependabot(self):
        problems = pr_hygiene.evaluate("ci(deps): Bump x", "", "dependabot")
        self.assertTrue(any("Conventional Commits" in p or "issue" in p for p in problems))


if __name__ == "__main__":
    unittest.main()
