#!/usr/bin/env python3
"""Self-tests for the security gate (issue #47)."""
import unittest

import security_gate as sg

GOOD_BODY = """## Goal
Closes #47

## Security
- [x] I read `docs/security/security-checklist.md` for the areas this PR touches
- [x] Security review file filled: `docs/security/reviews/0001-initial-security-baseline.md`
- [x] No open Critical/High finding in that review file
- [x] This PR adds no storage, downloads, agent tools, a server, or an external service
"""


class SecurityGateTest(unittest.TestCase):
    def test_good_body_passes(self):
        self.assertEqual(sg.check_body(GOOD_BODY), [])

    def test_missing_section_fails(self):
        errs = sg.check_body("## Goal\nCloses #47\n")
        self.assertTrue(any("no '## Security' section" in e for e in errs))

    def test_unchecked_box_fails(self):
        body = GOOD_BODY.replace("- [x] Security review file", "- [ ] Security review file")
        errs = sg.check_body(body)
        self.assertTrue(any("reviews/NNNN" in e for e in errs))

    def test_no_review_filename_fails(self):
        body = GOOD_BODY.replace(
            "`docs/security/reviews/0001-initial-security-baseline.md`", "`docs/security/reviews/`")
        errs = sg.check_body(body)
        self.assertTrue(any("NNNN" in e for e in errs))

    def test_storage_box_alternative_passes(self):
        body = GOOD_BODY.replace(
            "- [x] This PR adds no storage, downloads, agent tools, a server, or an external service",
            "- [x] This PR adds storage and `docs/security/threat-model.md` updated in this PR")
        self.assertEqual(sg.check_body(body), [])

    def test_no_trailing_newline_passes(self):
        # Real PR bodies end without a newline (regression: \Z gated behind ^).
        self.assertEqual(sg.check_body(GOOD_BODY.rstrip("\n")), [])

    def test_baseline_present_in_repo(self):
        self.assertEqual(sg.check_baseline(), [])

    def test_empty_body_fails(self):
        errs = sg.check_body("")
        self.assertTrue(any("no '## Security' section" in e for e in errs))

    def test_missing_review_file_fails(self):
        body = GOOD_BODY.replace("0001-initial-security-baseline.md", "9999-does-not-exist.md")
        errs = sg.check_body(body)
        self.assertTrue(any("does not exist" in e for e in errs))

    def test_open_high_finding_fails(self):
        review = (
            "## Findings\n\n| ID | Severity | Finding | Status | Owner / date |\n"
            "| --- | --- | --- | --- | --- |\n"
            "| F-001 | High | example | Open | maintainer / before release |\n\n"
            "## Verdict\n"
        )
        self.assertEqual(sg.open_blocking_findings(review), ["F-001"])

    def test_resolved_high_finding_passes(self):
        review = (
            "## Findings\n\n| F-001 | High | example | Resolved 2026-12-31 | maintainer |\n\n"
            "## Verdict\n"
        )
        self.assertEqual(sg.open_blocking_findings(review), [])

    def test_open_medium_finding_allowed(self):
        review = (
            "## Findings\n\n| F-002 | Medium | example | Open | maintainer / dated |\n\n"
            "## Verdict\n"
        )
        self.assertEqual(sg.open_blocking_findings(review), [])

    def test_all_workflow_actions_are_sha_pinned(self):
        self.assertEqual(sg.check_pinned_actions(), [])

    def test_unpinned_uses_detected(self):
        sha = "a" * 40
        text = (
            "steps:\n"
            "  - uses: actions/checkout@v7 # floating\n"
            f"  - uses: actions/setup-python@{sha} # pinned\n"
            "  - uses: ./local-action\n"
            "  - uses: docker://alpine:3\n"
        )
        self.assertEqual(sg.unpinned_uses(text), ["actions/checkout@v7"])

    def test_dependabot_scope_accepts_only_ci_files(self):
        ok = [".github/dependabot.yml", ".github/workflows/ci.yml"]
        self.assertEqual(sg.check_dependabot_files(ok), [])
        bad = [".github/workflows/ci.yml", "packages/app/lib.blood"]
        errs = sg.check_dependabot_files(bad)
        self.assertTrue(any("packages/app/lib.blood" in e for e in errs))
        self.assertTrue(any("empty" in e for e in sg.check_dependabot_files([])))

    def test_exact_bot_login_only(self):
        self.assertTrue(sg.is_dependabot("dependabot[bot]"))
        self.assertFalse(sg.is_dependabot("dependabot"))
        self.assertFalse(sg.is_dependabot("evil-dependabot[bot]"))


if __name__ == "__main__":
    unittest.main()
