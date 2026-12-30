#!/usr/bin/env python3
"""Self-tests for tools/ci/blood_lock_audit.py."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import blood_lock_audit as audit

VALID_DEP = """Lock {
  deps: [
    LockedDep {
      name: "color"
      url: "https://github.com/anomalyco/blood.git"
      version: "0.1.0"
      commit: "5e39bf1df33b6f948a10ad29dc8060682bf0233d"
      hash: "blake3:484063e81d436a451d6068e93f7bda269d90cb1a928fab6ea83a7bfb465809d5"
      path: "pkg/color"
    }
  ]
}
"""


def replace(old, new):
    if old not in VALID_DEP:
        raise AssertionError(f"fixture missing: {old}")
    return VALID_DEP.replace(old, new)


class BloodLockAuditTests(unittest.TestCase):
    def test_repo_lockfiles_pass(self):
        locks, deps, errors = audit.audit_repo(audit.ROOT)
        self.assertGreaterEqual(locks, 2)
        self.assertGreater(deps, 0)
        self.assertEqual(errors, [])

    def test_valid_fixture_passes(self):
        deps, errors = audit.audit_lock_text("package.lock", VALID_DEP)
        self.assertEqual(len(deps), 1)
        self.assertEqual(errors, [])

    def test_rejects_unallowlisted_repo(self):
        text = replace("https://github.com/anomalyco/blood.git", "https://github.com/evil/blood.git")
        _, errors = audit.audit_lock_text("package.lock", text)
        self.assertTrue(any("not allowlisted" in e for e in errors))

    def test_rejects_short_commit(self):
        text = replace("5e39bf1df33b6f948a10ad29dc8060682bf0233d", "5e39bf1d")
        _, errors = audit.audit_lock_text("package.lock", text)
        self.assertTrue(any("40-char" in e for e in errors))

    def test_rejects_non_blake3_hash(self):
        text = replace("blake3:484063e8", "sha256:484063e8")
        _, errors = audit.audit_lock_text("package.lock", text)
        self.assertTrue(any("blake3" in e for e in errors))

    def test_rejects_path_traversal(self):
        text = replace('path: "pkg/color"', 'path: "pkg/../../etc"')
        _, errors = audit.audit_lock_text("package.lock", text)
        self.assertTrue(any("outside pkg" in e for e in errors))

    def test_rejects_branch_ref(self):
        text = replace(
            '      commit:',
            '      ref: "refs/heads/main"\n      commit:',
        )
        _, errors = audit.audit_lock_text("package.lock", text)
        self.assertTrue(any("version tag" in e for e in errors))

    def test_rejects_ffi_and_callback_outside_allowlist(self):
        text = replace(
            '      path: "pkg/color"',
            '      path: "pkg/color"\n      allow_ffi: true\n      allow_callbacks: ["evil_cb"]',
        )
        _, errors = audit.audit_lock_text("package.lock", text)
        self.assertTrue(any("allow_ffi" in e for e in errors))
        self.assertTrue(any("callback" in e for e in errors))

    def test_allows_ui_ffi_and_known_callback(self):
        text = replace(
            'name: "color"',
            'name: "ui"',
        ).replace(
            '      path: "pkg/color"',
            '      path: "pkg/color"\n      allow_ffi: true\n      allow_callbacks: ["blood_ui_live_relayout_cb"]',
        )
        _, errors = audit.audit_lock_text("package.lock", text)
        self.assertEqual(errors, [])

    def test_rejects_duplicate_name(self):
        text = VALID_DEP.replace("  ]\n}", "    " + VALID_DEP.split("  deps: [\n")[1].split("  ]\n}")[0] + "  ]\n}")
        _, errors = audit.audit_lock_text("package.lock", text)
        self.assertTrue(any("duplicate" in e for e in errors))

    def test_rejects_conflicting_copies_across_locks(self):
        other = replace(
            "blake3:484063e81d436a451d6068e93f7bda269d90cb1a928fab6ea83a7bfb465809d5",
            "blake3:" + "0" * 64,
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "packages" / "app").mkdir(parents=True)
            (root / "package.lock").write_text(VALID_DEP, encoding="utf-8")
            (root / "packages" / "app" / "package.lock").write_text(other, encoding="utf-8")
            locks, deps, errors = audit.audit_repo(root)
        self.assertEqual((locks, deps), (2, 2))
        self.assertTrue(any("conflicts with copy" in e for e in errors))

    def test_missing_lockfile_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            locks, deps, errors = audit.audit_repo(tmp)
        self.assertEqual((locks, deps), (0, 0))
        self.assertTrue(any("no package.lock" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
