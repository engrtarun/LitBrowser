"""D-001 gate: fail the build if a forbidden runtime file enters the change set.

D-001: LIT Browser product runtime is Blood only. No C/C++/Rust/JS/Node/Python
shims, DLLs, sidecars, or HTML chrome in the shipped product.

Allowed by path prefix: tools/, docs/, .github/. The C++ engine under
packages/engine is legacy and is deleted as of D-001; the new engine there is
pure Blood (.blood files only).
"""
from __future__ import annotations

import sys
from pathlib import Path

FORBIDDEN_EXTS = {
    ".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".rs", ".js", ".mjs",
    ".cjs", ".ts", ".tsx", ".jsx", ".py", ".html", ".htm", ".dll", ".so",
    ".dylib", ".node",
}
ALLOWED_PREFIXES = ("tools/", "docs/", ".github/")
# D-001 runtime allowlist: the Blood-built engine and Microsoft's WebView2 loader only.
RUNTIME_ALLOW = {"litengine.dll", "WebView2Loader.dll"}
ROOT = Path(__file__).resolve().parents[2]


def is_forbidden(rel: str) -> bool:
    if rel.startswith(ALLOWED_PREFIXES):
        return False
    if "/" not in rel and rel in RUNTIME_ALLOW:
        return False
    suffix = Path(rel).suffix.lower()
    if rel.startswith("packages/engine/"):
        # Pure-Blood engine package: only .blood sources/manifests allowed here.
        return suffix != ".blood"
    return suffix in FORBIDDEN_EXTS


def main() -> int:
    if "--self-test" in sys.argv[1:]:
        assert not is_forbidden("litengine.dll")
        assert not is_forbidden("WebView2Loader.dll")
        assert is_forbidden("evil.dll")
        assert is_forbidden("sub/litengine.dll")
        print("d001-ban self-test OK")
        return 0
    names = [a for a in sys.argv[1:] if not a.startswith("-")]
    bad = [n for n in names if is_forbidden(n.replace("\\", "/"))]
    if bad:
        print("D-001 violation: forbidden runtime files in change set:")
        for n in bad:
            print(f"  {n}")
        print("Locked decision D-001: Blood only. See docs/DECISIONS.md.")
        return 1
    print(f"d001-ban OK ({len(names)} files checked)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
