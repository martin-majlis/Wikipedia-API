#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Keep the CI Python version matrix in sync with upstream Python releases.

The set of versions is derived from:

* https://endoflife.date/api/python.json - CPython cycles that are released
  and not yet end-of-life,
* actions/python-versions ``versions-manifest.json`` - only versions that
  ``actions/setup-python`` can install on Linux, Windows and macOS are kept,
* https://downloads.python.org/pypy/versions.json - the newest stable PyPy.

The result is written to:

* ``.github/workflows/matrix.json`` (the ``python`` key),
* ``tox.ini`` (``envlist``),
* ``pyproject.toml`` (``Programming Language :: Python :: 3.N`` classifiers,
  ``[project] requires-python``, ``[tool.ty.environment] python-version`` and
  ``[tool.ruff] target-version``),
* ``.pre-commit-config.yaml`` (the pyupgrade ``--py3N-plus`` argument),
* ``AGENTS.md``, ``CLAUDE.md``, ``CONTRIBUTING.rst``, ``DEVELOPMENT.rst``
  (``Python 3.N+`` and ``(supported: ...)`` mentions).

The minimum supported version is the oldest CPython in the matrix. After this
script raises it, run ``uv lock`` and the pyupgrade/ruff pre-commit hooks so the
lock file and the code follow (``make run-update-python-matrix`` does all of it).

When the set of supported CPython versions changes (which changes the package
metadata), a minor release is prepared as well: with ``--release-version-file``
a bullet is added to the ``Unreleased`` section of ``CHANGES.rst`` and the next
minor version (e.g. ``0.17.0``) is written to the given file, ready for
``make set-version``. A PyPy-only change does not trigger a release.

Usage::

    uv run scripts/update_python_matrix.py           # update files, print summary
    uv run scripts/update_python_matrix.py --check   # exit 1 if files are stale
    uv run scripts/update_python_matrix.py --release-version-file VERSION.txt
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

EOL_URL = "https://endoflife.date/api/python.json"
MANIFEST_URL = (
    "https://raw.githubusercontent.com/actions/python-versions/main/versions-manifest.json"
)
PYPY_URL = "https://downloads.python.org/pypy/versions.json"

REPO_ROOT = Path(__file__).resolve().parent.parent
MATRIX_PATH = REPO_ROOT / ".github" / "workflows" / "matrix.json"
TOX_PATH = REPO_ROOT / "tox.ini"
PYPROJECT_PATH = REPO_ROOT / "pyproject.toml"
PRECOMMIT_PATH = REPO_ROOT / ".pre-commit-config.yaml"
VERSION_PATH = REPO_ROOT / "wikipediaapi" / "_version.py"
CHANGES_PATH = REPO_ROOT / "CHANGES.rst"
DOC_PATHS = tuple(
    REPO_ROOT / name for name in ("AGENTS.md", "CLAUDE.md", "CONTRIBUTING.rst", "DEVELOPMENT.rst")
)

MIN_CPYTHON_VERSIONS = 3
CPYTHON_PLATFORMS = frozenset({"linux", "win32", "darwin"})

_CLASSIFIER_BLOCK_RE = re.compile(
    r'(?P<indent>[ \t]*)"Programming Language :: Python :: 3\.\d+",\n'
    r'(?:[ \t]*"Programming Language :: Python :: 3\.\d+",\n)*'
)
_ENVLIST_RE = re.compile(r"^envlist\s*=.*$", re.MULTILINE)
_PYUPGRADE_ARG_RE = re.compile(r'"--py3\d+(?:-plus)?"')
_DOC_MIN_RE = re.compile(r"Python 3\.\d+\+")
_DOC_SUPPORTED_RE = re.compile(r"\(supported: 3\.\d+(?:, 3\.\d+)*\)")


@dataclass(frozen=True)
class Versions:
    """Python versions the CI matrix should contain."""

    cpython: list[str]
    pypy: str

    def matrix(self) -> list[str]:
        """Return the ``python`` list for ``matrix.json``."""
        return [*self.cpython, f"pypy{self.pypy}"]

    @property
    def minimum(self) -> str:
        """Return the oldest supported CPython version, e.g. ``3.11``."""
        return self.cpython[0]


def _minor_key(version: str) -> tuple[int, ...]:
    """Return a sort key for a dotted version, e.g. ``"3.10"`` -> ``(3, 10)``."""
    return tuple(int(part) for part in version.split("."))


def _minor(version: str) -> str:
    """Return the ``major.minor`` part of a version, e.g. ``"3.14.2"`` -> ``"3.14"``."""
    return ".".join(version.split(".")[:2])


def _parse_date(value: object) -> datetime.date | None:
    """Return ``value`` as a date if it is an ISO date string, otherwise ``None``."""
    if not isinstance(value, str):
        return None
    try:
        return datetime.date.fromisoformat(value)
    except ValueError:
        return None


def supported_cpython(eol_data: list[dict[str, Any]], today: datetime.date) -> list[str]:
    """Return CPython minor versions that are released and not end-of-life."""
    result = []
    for cycle in eol_data:
        name = cycle.get("cycle")
        if not isinstance(name, str) or not re.fullmatch(r"3\.\d+", name):
            continue
        released = _parse_date(cycle.get("releaseDate"))
        eol = cycle.get("eol")
        if released is None or released > today:
            continue
        if eol is True:
            continue
        eol_date = _parse_date(eol)
        if eol_date is not None and eol_date <= today:
            continue
        result.append(name)
    return sorted(result, key=_minor_key)


def installable_cpython(manifest: list[dict[str, Any]]) -> set[str]:
    """Return minor versions with a stable build for every CI platform."""
    result = set()
    for release in manifest:
        if not release.get("stable"):
            continue
        version = release.get("version")
        if not isinstance(version, str):
            continue
        platforms = {f.get("platform") for f in release.get("files", [])}
        if CPYTHON_PLATFORMS <= platforms:
            result.add(_minor(version))
    return result


def newest_pypy(pypy_data: list[dict[str, Any]]) -> str:
    """Return the highest Python minor version with a stable PyPy for every platform."""
    candidates = set()
    for release in pypy_data:
        if not release.get("stable"):
            continue
        version = release.get("python_version")
        if not isinstance(version, str):
            continue
        platforms = {str(f.get("platform", "")) for f in release.get("files", [])}
        has_windows = any(p.startswith("win") for p in platforms)
        if {"linux", "darwin"} <= platforms and has_windows:
            candidates.add(_minor(version))
    if not candidates:
        raise ValueError("no stable PyPy release found")
    return max(candidates, key=_minor_key)


def compute_versions(
    eol_data: list[dict[str, Any]],
    manifest: list[dict[str, Any]],
    pypy_data: list[dict[str, Any]],
    today: datetime.date,
) -> Versions:
    """Combine all sources into the versions the matrix should contain."""
    installable = installable_cpython(manifest)
    cpython = [v for v in supported_cpython(eol_data, today) if v in installable]
    if len(cpython) < MIN_CPYTHON_VERSIONS:
        raise ValueError(
            f"only {len(cpython)} CPython versions found ({cpython}); "
            f"refusing to shrink the matrix below {MIN_CPYTHON_VERSIONS}"
        )
    return Versions(cpython=cpython, pypy=newest_pypy(pypy_data))


def render_matrix(text: str, versions: Versions) -> str:
    """Return ``matrix.json`` content with the ``python`` key replaced."""
    data = json.loads(text)
    data["python"] = versions.matrix()
    lines = [f"  {json.dumps(key)}: {json.dumps(value)}" for key, value in data.items()]
    return "{\n" + ",\n".join(lines) + "\n}\n"


def _tox_env(version: str) -> str:
    """Return the tox/pyupgrade suffix for a version, e.g. ``"3.11"`` -> ``"311"``."""
    return version.replace(".", "")


def render_tox(text: str, versions: Versions) -> str:
    """Return ``tox.ini`` content with ``envlist`` regenerated."""
    envs = [f"py{_tox_env(v)}" for v in versions.cpython]
    envs.append(f"pypy{_tox_env(versions.pypy)}")
    new_text, count = _ENVLIST_RE.subn(f"envlist = {', '.join(envs)}", text, count=1)
    if count != 1:
        raise ValueError("envlist not found in tox.ini")
    return new_text


def _sub_in_section(text: str, section: str, pattern: str, replacement: str) -> str:
    """Replace the single ``pattern`` match inside TOML table ``[section]``."""
    header = re.search(rf"^\[{re.escape(section)}\]\s*$", text, re.MULTILINE)
    if header is None:
        raise ValueError(f"[{section}] not found in pyproject.toml")
    next_header = re.compile(r"^\[", re.MULTILINE).search(text, header.end())
    end = next_header.start() if next_header else len(text)
    body, count = re.subn(pattern, replacement, text[header.end() : end], count=1, flags=re.M)
    if count != 1:
        raise ValueError(f"{pattern!r} not found in [{section}] of pyproject.toml")
    return text[: header.end()] + body + text[end:]


def render_pyproject(text: str, versions: Versions) -> str:
    """Return ``pyproject.toml`` with classifiers and minimum versions regenerated."""
    match = _CLASSIFIER_BLOCK_RE.search(text)
    if match is None:
        raise ValueError("Python 3.N classifiers not found in pyproject.toml")
    indent = match.group("indent")
    block = "".join(f'{indent}"Programming Language :: Python :: {v}",\n' for v in versions.cpython)
    text = text[: match.start()] + block + text[match.end() :]
    minimum = versions.minimum
    text = _sub_in_section(
        text, "project", r'^requires-python = ".*"$', f'requires-python = ">={minimum}"'
    )
    text = _sub_in_section(
        text, "tool.ty.environment", r'^python-version = ".*"$', f'python-version = "{minimum}"'
    )
    return _sub_in_section(
        text, "tool.ruff", r'^target-version = ".*"$', f'target-version = "py{_tox_env(minimum)}"'
    )


def render_precommit(text: str, versions: Versions) -> str:
    """Return ``.pre-commit-config.yaml`` with the pyupgrade target regenerated."""
    new_text, count = _PYUPGRADE_ARG_RE.subn(
        f'"--py{_tox_env(versions.minimum)}-plus"', text, count=1
    )
    if count != 1:
        raise ValueError("pyupgrade --py3N-plus argument not found in .pre-commit-config.yaml")
    return new_text


def render_doc(text: str, versions: Versions) -> str:
    """Return a doc with ``Python 3.N+`` and ``(supported: ...)`` regenerated."""
    text = _DOC_MIN_RE.sub(f"Python {versions.minimum}+", text)
    return _DOC_SUPPORTED_RE.sub(f"(supported: {', '.join(versions.cpython)})", text)


def _fetch_json(url: str) -> list[dict[str, Any]]:
    """Download ``url`` and return its JSON body, which must be a list.

    Only ``https://`` URLs are accepted, so ``urlopen`` can never be pointed at
    ``file://`` or a custom scheme.
    """
    if urllib.parse.urlsplit(url).scheme != "https":
        raise RuntimeError(f"refusing to fetch non-HTTPS URL: {url}")
    request = urllib.request.Request(url, headers={"User-Agent": "update-python-matrix"})
    try:
        # The scheme is checked to be https above.
        with urllib.request.urlopen(request, timeout=30) as response:  # skipcq: BAN-B310
            data = json.load(response)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"failed to fetch {url}: {exc}") from exc
    if not isinstance(data, list):
        raise RuntimeError(f"unexpected response from {url}: expected a JSON list")
    return data


def summarize(old: list[str], new: list[str]) -> str:
    """Return a Markdown summary of the matrix change."""
    added = [v for v in new if v not in old]
    removed = [v for v in old if v not in new]
    lines = ["Automated update of the CI Python version matrix.", ""]
    if added:
        lines.append(f"- Added: {', '.join(f'`{v}`' for v in added)}")
    if removed:
        lines.append(f"- Removed: {', '.join(f'`{v}`' for v in removed)}")
    lines += [
        "",
        f"New matrix: {', '.join(f'`{v}`' for v in new)}",
        "",
        "Sources: endoflife.date (supported CPython), actions/python-versions "
        "(installable on all runners), downloads.python.org (newest stable PyPy).",
        f"Minimum supported Python: `{new[0]}` (requires-python, ty, ruff, pyupgrade "
        "and docs updated; code upgraded with pyupgrade).",
    ]
    return "\n".join(lines) + "\n"


def next_minor_version(version_py: str) -> str:
    """Return the next minor version for ``_version.py`` content, e.g. ``0.17.0``."""
    match = re.search(r"^__version__ = \((\d+), *(\d+), *(\d+)\)", version_py, re.MULTILINE)
    if match is None:
        raise ValueError("__version__ tuple not found in wikipediaapi/_version.py")
    major, minor = int(match.group(1)), int(match.group(2))
    return f"{major}.{minor + 1}.0"


def changelog_bullet(old_cpython: list[str], versions: Versions) -> str:
    """Return the ``CHANGES.rst`` bullet describing the CPython support change."""
    added = [v for v in versions.cpython if v not in old_cpython]
    removed = [v for v in old_cpython if v not in versions.cpython]
    parts = []
    if added:
        parts.append(f"add support for Python {', '.join(added)}")
    if removed:
        parts.append(f"drop support for end-of-life Python {', '.join(removed)}")
    supported = f"{versions.cpython[0]}-{versions.cpython[-1]}"
    text = "; ".join(parts)
    return (
        f"* {text[0].upper()}{text[1:]} - supported versions are now Python {supported} "
        f"(``requires-python >= {versions.minimum}``)\n"
    )


def render_changelog(text: str, bullet: str) -> str:
    """Return ``CHANGES.rst`` with ``bullet`` added to the ``Unreleased`` section."""
    unreleased = re.search(r"^Unreleased\n-+\n\n", text, re.MULTILINE)
    if unreleased is not None:
        return text[: unreleased.end()] + bullet + text[unreleased.end() :]
    title = re.search(r"\A(?:.*\n)=+\n\n", text)
    if title is None:
        raise ValueError("title not found in CHANGES.rst")
    section = "Unreleased\n----------\n\n" + bullet + "\n"
    return text[: title.end()] + section + text[title.end() :]


def _cpython_from_matrix(matrix: list[str]) -> list[str]:
    """Return the CPython entries of a ``matrix.json`` ``python`` list (no PyPy)."""
    return [v for v in matrix if not v.startswith("pypy")]


def main(argv: list[str] | None = None) -> int:
    """Run the CLI."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--check",
        action="store_true",
        help="do not write anything; exit with status 1 if any file is out of date",
    )
    parser.add_argument(
        "--release-version-file",
        type=Path,
        metavar="PATH",
        help=(
            "if the supported CPython versions change, add a CHANGES.rst entry and "
            "write the next minor version to PATH (PATH is left empty otherwise)"
        ),
    )
    args = parser.parse_args(argv)

    try:
        versions = compute_versions(
            _fetch_json(EOL_URL),
            _fetch_json(MANIFEST_URL),
            _fetch_json(PYPY_URL),
            datetime.date.today(),
        )
    except (RuntimeError, ValueError) as exc:
        print(f"update_python_matrix: error: {exc}", file=sys.stderr)
        return 2

    renderers = {
        MATRIX_PATH: render_matrix,
        TOX_PATH: render_tox,
        PYPROJECT_PATH: render_pyproject,
        PRECOMMIT_PATH: render_precommit,
        **dict.fromkeys(DOC_PATHS, render_doc),
    }
    old_matrix = json.loads(MATRIX_PATH.read_text(encoding="utf-8"))["python"]
    stale = []
    for path, render in renderers.items():
        current = path.read_text(encoding="utf-8")
        try:
            updated = render(current, versions)
        except ValueError as exc:
            print(f"update_python_matrix: error: {exc}", file=sys.stderr)
            return 2
        if updated != current:
            stale.append(path)
            if not args.check:
                path.write_text(updated, encoding="utf-8", newline="\n")

    if not stale:
        print(f"Python matrix is up to date: {', '.join(versions.matrix())}", file=sys.stderr)
        return 0
    if args.check:
        names = ", ".join(str(p.relative_to(REPO_ROOT)) for p in stale)
        print(f"Out of date: {names}", file=sys.stderr)
        print(summarize(old_matrix, versions.matrix()), file=sys.stderr)
        return 1
    summary = summarize(old_matrix, versions.matrix())
    old_cpython = _cpython_from_matrix(old_matrix)
    if args.release_version_file is not None:
        release_version = ""
        if old_cpython != versions.cpython:
            try:
                release_version = next_minor_version(VERSION_PATH.read_text(encoding="utf-8"))
                bullet = changelog_bullet(old_cpython, versions)
                CHANGES_PATH.write_text(
                    render_changelog(CHANGES_PATH.read_text(encoding="utf-8"), bullet),
                    encoding="utf-8",
                    newline="\n",
                )
            except ValueError as exc:
                print(f"update_python_matrix: error: {exc}", file=sys.stderr)
                return 2
            summary += (
                f"\nSupported CPython versions changed, so this PR also prepares "
                f"release **{release_version}** (minor bump). After it is merged, the "
                f"GitHub release `v{release_version}` is created automatically, which "
                f"publishes the package to PyPI.\n"
            )
        args.release_version_file.write_text(release_version, encoding="utf-8")
    print(summary, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
