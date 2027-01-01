#!/usr/bin/env python3
"""Version sync guard: package.blood, app APP_VERSION, release tag and built exe must agree."""
import argparse
import os
import re
import struct
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def read_versions(root: Path):
    pkg = (root / "packages/app/package.blood").read_text(encoding="utf-8")
    m = re.search(r'(?m)^\s*version:\s*"([^"]+)"', pkg)
    if not m:
        raise ValueError("packages/app/package.blood has no version")
    main = (root / "packages/app/main.blood").read_text(encoding="utf-8")
    m2 = re.search(r'const APP_VERSION:\s*str\s*=\s*"([^"]+)"', main)
    if not m2:
        raise ValueError("packages/app/main.blood has no APP_VERSION")
    return m.group(1), m2.group(1)


def parse_pe_versions(data: bytes):
    key = "VS_VERSION_INFO".encode("utf-16le")
    pos = data.find(key)
    if pos < 0:
        raise ValueError("VS_VERSION_INFO not found")
    off = pos + len(key)
    off = (off + 3) & ~3
    # VS_FIXEDFILEINFO (52 bytes) follows the key with no length prefix in standard resources.
    for cand in range(off, min(off + 16, len(data) - 52) + 1):
        sig, _struc, fms, fls, pms, pls = struct.unpack_from("<6I", data, cand)
        if sig != 0xFEEF04BD:
            continue
        file_ver = (fms >> 16, fms & 0xFFFF, fls >> 16)
        prod_ver = (pms >> 16, pms & 0xFFFF, pls >> 16)
        return file_ver, prod_ver
    raise ValueError("VS_FIXEDFILEINFO not found")


def semver_tuple(v: str):
    v = v.strip().lstrip("vV")
    parts = v.split(".")
    if len(parts) != 3 or not all(p.isdigit() for p in parts):
        raise ValueError(f"not a 3-part version: {v}")
    return tuple(int(p) for p in parts)


def check(root: Path, exe: Path | None = None, tag: str | None = None):
    errors = []
    pkg, app = read_versions(root)
    if pkg != app:
        errors.append(f"package.blood version {pkg} != APP_VERSION {app}")
    try:
        want = semver_tuple(pkg)
    except ValueError as e:
        return [str(e)]
    if exe is not None:
        try:
            fv, pv = parse_pe_versions(exe.read_bytes())
            if fv != want or pv != want:
                errors.append(f"{exe}: FileVersion {fv} / ProductVersion {pv} != {want} (0.4.0.0 expected)")
        except Exception as e:
            errors.append(f"{exe}: cannot read version resource: {e}")
    rel = (root / ".github/workflows/release.yml").read_text(encoding="utf-8")
    if "Stamp package version" not in rel or "packages/app/package.blood" not in rel:
        errors.append("release.yml no longer stamps packages/app/package.blood")
    if "lit-browser-$env:VERSION-windows-x64" not in rel:
        errors.append("release.yml artifact name is not tied to VERSION")
    tag = tag or (os.environ.get("GITHUB_REF_NAME", "") if os.environ.get("GITHUB_REF_TYPE") == "tag" else "")
    if tag and tag.startswith("v"):
        try:
            if semver_tuple(tag) != want:
                errors.append(f"release tag {tag} != package version {pkg}")
        except ValueError as e:
            errors.append(str(e))
    return errors


def self_test():
    # Round-trip the version-resource parser and prove it rejects a 0.0.1.0 stamp.
    def blob(fv, pv):
        key = "VS_VERSION_INFO".encode("utf-16le") + b"\0\0"
        pad = b"\0" * (-len(key) % 4)
        fixed = struct.pack("<13I", 0xFEEF04BD, 0x10000,
                            (fv[0] << 16) | fv[1], (fv[2] << 16), (pv[0] << 16) | pv[1], (pv[2] << 16),
                            0x3F, 0, 0x40004, 1, 0, 0, 0)
        return struct.pack("<HH", 52, 0) + key + pad + fixed
    assert parse_pe_versions(blob((0, 4, 0), (0, 4, 0))) == ((0, 4, 0), (0, 4, 0))
    assert parse_pe_versions(blob((0, 0, 1), (0, 0, 1))) != ((0, 4, 0), (0, 4, 0))
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "packages/app").mkdir(parents=True)
        (root / ".github/workflows").mkdir(parents=True)
        (root / "packages/app/package.blood").write_text('Package {\n    version: "0.4.0"\n}\n', encoding="utf-8")
        (root / "packages/app/main.blood").write_text('const APP_VERSION: str = "0.4.0"\n', encoding="utf-8")
        (root / ".github/workflows/release.yml").write_text(
            "Stamp package version\npackages/app/package.blood\nlit-browser-$env:VERSION-windows-x64\n", encoding="utf-8")
        assert check(root) == []
        (root / "packages/app/main.blood").write_text('const APP_VERSION: str = "0.0.1"\n', encoding="utf-8")
        assert any("APP_VERSION" in e for e in check(root))
        exe = root / "lit-browser.exe"
        exe.write_bytes(blob((0, 0, 1), (0, 0, 1)))
        (root / "packages/app/main.blood").write_text('const APP_VERSION: str = "0.4.0"\n', encoding="utf-8")
        assert any("FileVersion" in e for e in check(root, exe))
        exe.write_bytes(blob((0, 4, 0), (0, 4, 0)))
        assert check(root, exe) == []
    print("version_sync self-test: ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exe", action="append", default=[])
    ap.add_argument("--tag", default="")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--root", default=str(ROOT))
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return 0
    errors = check(Path(a.root), Path(a.exe[0]) if a.exe else None, a.tag)
    for e in errors:
        print("FAIL:", e)
    if errors:
        return 1
    pkg, app = read_versions(Path(a.root))
    print(f"version sync: package={pkg} APP_VERSION={app} ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
