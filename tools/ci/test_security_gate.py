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


if __name__ == "__main__":
    unittest.main()
