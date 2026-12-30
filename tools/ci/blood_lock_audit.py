#!/usr/bin/env python3
"""Offline audit of Blood ``package.lock`` files (issue #77, F-007).

Dependabot cannot parse Blood lockfiles, so this script is the CI gate for
Blood dependency pins. It verifies structure and policy, not advisories.
"""

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
LOCK_GLOBS = ("package.lock", "packages/*/package.lock")

ALLOWED_REPOS = frozenset({"https://github.com/anomalyco/blood.git"})
ALLOWED_FFI_PACKAGES = frozenset({"ui", "ui.app"})
ALLOWED_CALLBACKS = frozenset({"blood_ui_live_relayout_cb"})

HEX40 = re.compile(r"^[0-9a-f]{40}$")
BLAKE3 = re.compile(r"^blake3:[0-9a-f]{64}$")
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
TAG_REF = re.compile(r"^refs/tags/v\d+\.\d+\.\d+$")
REL_PATH = re.compile(r"^pkg/[a-z0-9][a-z0-9._/-]*$")
DEP_RE = re.compile(r"LockedDep\s*\{(.*?)\n\s*\}", re.S)
FIELD_RE = re.compile(r"^\s*([a-z_]+):\s*(.*?)\s*$", re.M)
STRING_RE = re.compile(r'"([^"]*)"')

REQUIRED_FIELDS = ("name", "url", "version", "commit", "hash", "path")


def _unquote(raw):
    if len(raw) >= 2 and raw[0] == '"' and raw[-1] == '"':
        return raw[1:-1]
    return raw


def parse_lock(text):
    """Return a list of field dicts, one per LockedDep block."""
    deps = []
    for match in DEP_RE.finditer(text):
        fields = {}
        for key, value in FIELD_RE.findall(match.group(1)):
            fields[key] = value
        deps.append(fields)
    return deps


def audit_lock_text(name, text):
    """Audit one lockfile's text; return (parsed deps, error list)."""
    deps = []
    errors = []
    seen = {}
    for index, fields in enumerate(parse_lock(text), start=1):
        dep_name = _unquote(fields.get("name", ""))
        label = f"{name}: LockedDep #{index} ({dep_name or 'unnamed'})"
        for key in REQUIRED_FIELDS:
            if not _unquote(fields.get(key, "")):
                errors.append(f"{label}: missing {key}")
        commit = _unquote(fields.get("commit", ""))
        digest = _unquote(fields.get("hash", ""))
        version = _unquote(fields.get("version", ""))
        url = _unquote(fields.get("url", ""))
        path = _unquote(fields.get("path", ""))
        ref = _unquote(fields.get("ref", ""))
        if commit and not HEX40.match(commit):
            errors.append(f"{label}: commit is not a 40-char lowercase SHA")
        if digest and not BLAKE3.match(digest):
            errors.append(f"{label}: hash is not blake3:<64 lowercase hex>")
        if version and not SEMVER.match(version):
            errors.append(f"{label}: version is not x.y.z")
        if url and url not in ALLOWED_REPOS:
            errors.append(f"{label}: source repo is not allowlisted: {url}")
        if path and (not REL_PATH.match(path) or ".." in path.split("/")):
            errors.append(f"{label}: path is outside pkg/: {path}")
        if ref and not TAG_REF.match(ref):
            errors.append(f"{label}: ref is not a version tag: {ref}")
        if fields.get("allow_ffi") == "true" and dep_name not in ALLOWED_FFI_PACKAGES:
            errors.append(f"{label}: allow_ffi is not allowlisted for this package")
        callbacks = STRING_RE.findall(fields.get("allow_callbacks", ""))
        for callback in callbacks:
            if callback not in ALLOWED_CALLBACKS:
                errors.append(f"{label}: callback is not allowlisted: {callback}")
        key = dep_name
        if key:
            if key in seen:
                errors.append(f"{label}: duplicate package name in lockfile")
            seen[key] = (url, version, commit, digest, path)
        deps.append(
            {
                "name": dep_name,
                "url": url,
                "version": version,
                "commit": commit,
                "hash": digest,
                "path": path,
            }
        )
    return deps, errors


def audit_repo(root=ROOT):
    """Audit every lockfile under root; return (lock count, dep count, errors)."""
    root = pathlib.Path(root)
    paths = []
    for pattern in LOCK_GLOBS:
        paths.extend(sorted(root.glob(pattern)))
    paths = sorted(set(paths), key=lambda p: p.relative_to(root).as_posix())
    if not paths:
        return 0, 0, ["no package.lock found"]
    errors = []
    seen = {}
    total = 0
    for path in paths:
        rel = path.relative_to(root).as_posix()
        deps, lock_errors = audit_lock_text(rel, path.read_text(encoding="utf-8"))
        errors.extend(lock_errors)
        for dep in deps:
            total += 1
            key = dep["name"]
            if not key:
                continue
            signature = (dep["url"], dep["version"], dep["commit"], dep["hash"], dep["path"])
            if key in seen and seen[key][0] != signature:
                errors.append(f"{rel}: {key} conflicts with copy in {seen[key][1]}")
            else:
                seen.setdefault(key, (signature, rel))
    return len(paths), total, errors


def main():
    lock_count, dep_count, errors = audit_repo()
    if errors:
        for error in errors:
            print(f"FAIL: {error}")
        return 1
    print(f"blood lock audit OK: {lock_count} lockfiles, {dep_count} deps")
    return 0


if __name__ == "__main__":
    sys.exit(main())
