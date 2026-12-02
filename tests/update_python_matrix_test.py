"""Tests for scripts/update_python_matrix.py (no network access)."""

import datetime
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

import pytest

SCRIPT_PATH = Path(__file__).resolve().parent.parent / "scripts" / "update_python_matrix.py"


def _load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("update_python_matrix", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


upm = _load_script()

TODAY = datetime.date(2026, 12, 2)

EOL_DATA = [
    {"cycle": "3.16", "releaseDate": "2027-10-01", "eol": "2032-10-31"},
    {"cycle": "3.15", "releaseDate": "2026-10-09", "eol": "2031-10-31"},
    {"cycle": "3.14", "releaseDate": "2025-10-07", "eol": "2030-10-31"},
    {"cycle": "3.13", "releaseDate": "2024-10-07", "eol": "2029-10-31"},
    {"cycle": "3.12", "releaseDate": "2023-10-02", "eol": "2028-10-31"},
    {"cycle": "3.11", "releaseDate": "2022-10-24", "eol": "2027-10-31"},
    {"cycle": "3.10", "releaseDate": "2021-10-04", "eol": "2026-10-01"},
    {"cycle": "2.7", "releaseDate": "2010-07-03", "eol": "2020-01-01"},
]

ALL_PLATFORMS = [{"platform": p} for p in ("linux", "win32", "darwin")]


def _manifest(*versions: str) -> list[dict]:
    return [{"version": v, "stable": True, "files": ALL_PLATFORMS} for v in versions]


MANIFEST = _manifest("3.15.2", "3.14.10", "3.13.9", "3.12.12", "3.11.14", "3.10.19")

PYPY_FILES = [{"platform": p} for p in ("linux", "darwin", "win64")]
PYPY_DATA = [
    {"python_version": "3.13.1", "stable": False, "files": PYPY_FILES},
    {"python_version": "3.12.15", "stable": True, "files": PYPY_FILES},
    {"python_version": "3.11.17", "stable": True, "files": PYPY_FILES},
]

VERSIONS = upm.Versions(cpython=["3.11", "3.12", "3.13", "3.14", "3.15"], pypy="3.12")


class TestComputeVersions:
    def test_drops_eol_and_unreleased(self) -> None:
        versions = upm.compute_versions(EOL_DATA, MANIFEST, PYPY_DATA, TODAY)
        assert versions == VERSIONS
        assert versions.matrix() == ["3.11", "3.12", "3.13", "3.14", "3.15", "pypy3.12"]

    def test_skips_version_not_installable_yet(self) -> None:
        manifest = _manifest("3.14.10", "3.13.9", "3.12.12", "3.11.14")
        manifest.append({"version": "3.15.0", "stable": True, "files": ALL_PLATFORMS[:1]})
        manifest.append({"version": "3.15.1", "stable": False, "files": ALL_PLATFORMS})
        versions = upm.compute_versions(EOL_DATA, manifest, PYPY_DATA, TODAY)
        assert versions.cpython == ["3.11", "3.12", "3.13", "3.14"]

    def test_eol_true_is_dropped(self) -> None:
        eol_data = [*EOL_DATA, {"cycle": "3.9", "releaseDate": "2020-10-05", "eol": True}]
        assert "3.9" not in upm.supported_cpython(eol_data, TODAY)

    def test_refuses_to_shrink_matrix(self) -> None:
        with pytest.raises(ValueError, match="refusing"):
            upm.compute_versions(EOL_DATA, _manifest("3.14.1"), PYPY_DATA, TODAY)

    def test_pypy_picks_highest_stable(self) -> None:
        assert upm.newest_pypy(PYPY_DATA) == "3.12"

    def test_pypy_requires_all_platforms(self) -> None:
        data = [
            {"python_version": "3.12.1", "stable": True, "files": PYPY_FILES[:2]},
            {"python_version": "3.11.1", "stable": True, "files": PYPY_FILES},
        ]
        assert upm.newest_pypy(data) == "3.11"

    def test_pypy_none_found(self) -> None:
        with pytest.raises(ValueError):
            upm.newest_pypy([])


class TestRender:
    def test_matrix_keeps_os_and_format(self) -> None:
        old = (
            "{\n"
            '  "os": ["ubuntu-latest", "windows-latest", "macos-latest"],\n'
            '  "python": ["3.10", "3.11", "3.12", "3.13", "3.14", "pypy3.10"]\n'
            "}\n"
        )
        new = upm.render_matrix(old, VERSIONS)
        assert new == (
            "{\n"
            '  "os": ["ubuntu-latest", "windows-latest", "macos-latest"],\n'
            '  "python": ["3.11", "3.12", "3.13", "3.14", "3.15", "pypy3.12"]\n'
            "}\n"
        )
        assert json.loads(new)["os"] == json.loads(old)["os"]

    def test_matrix_unchanged_is_identical(self) -> None:
        text = upm.render_matrix('{"os": ["x"], "python": []}', VERSIONS)
        assert upm.render_matrix(text, VERSIONS) == text

    def test_tox(self) -> None:
        old = "[tox]\nenvlist = py310, py311, pypy310\n\n[testenv]\ndeps =\n    pytest\n"
        assert upm.render_tox(old, VERSIONS) == (
            "[tox]\nenvlist = py311, py312, py313, py314, py315, pypy312\n\n"
            "[testenv]\ndeps =\n    pytest\n"
        )

    def test_tox_missing_envlist(self) -> None:
        with pytest.raises(ValueError):
            upm.render_tox("[tox]\n", VERSIONS)

    PYPROJECT = (
        "[project]\n"
        'name = "x"\n'
        "classifiers = [\n"
        '    "Programming Language :: Python :: 3",\n'
        '    "Programming Language :: Python :: 3.10",\n'
        '    "Programming Language :: Python :: 3.11",\n'
        '    "Programming Language :: Python :: Implementation :: PyPy",\n'
        "]\n"
        'requires-python = ">=3.10"\n'
        "\n"
        "[tool.doc-build]\n"
        'requires-python = ">=3.12"\n'
        "\n"
        "[tool.ruff]\n"
        "line-length = 100\n"
        'target-version = "py310"\n'
        "\n"
        "[tool.ty.environment]\n"
        'python-version = "3.10"\n'
    )

    def test_pyproject(self) -> None:
        new = upm.render_pyproject(
            self.PYPROJECT, upm.Versions(cpython=["3.11", "3.12"], pypy="3.12")
        )
        assert new == (
            "[project]\n"
            'name = "x"\n'
            "classifiers = [\n"
            '    "Programming Language :: Python :: 3",\n'
            '    "Programming Language :: Python :: 3.11",\n'
            '    "Programming Language :: Python :: 3.12",\n'
            '    "Programming Language :: Python :: Implementation :: PyPy",\n'
            "]\n"
            'requires-python = ">=3.11"\n'
            "\n"
            "[tool.doc-build]\n"
            'requires-python = ">=3.12"\n'
            "\n"
            "[tool.ruff]\n"
            "line-length = 100\n"
            'target-version = "py311"\n'
            "\n"
            "[tool.ty.environment]\n"
            'python-version = "3.11"\n'
        )

    def test_pyproject_missing_classifiers(self) -> None:
        with pytest.raises(ValueError, match="classifiers"):
            upm.render_pyproject("classifiers = []\n", VERSIONS)

    @pytest.mark.parametrize("section", ["[project]", "[tool.ruff]", "[tool.ty.environment]"])
    def test_pyproject_missing_section(self, section: str) -> None:
        text = self.PYPROJECT.replace(section, "[renamed]")
        with pytest.raises(ValueError, match="not found"):
            upm.render_pyproject(text, VERSIONS)

    def test_pyproject_missing_key(self) -> None:
        text = self.PYPROJECT.replace('target-version = "py310"', "")
        with pytest.raises(ValueError, match="target-version"):
            upm.render_pyproject(text, VERSIONS)

    @pytest.mark.parametrize("arg", ["--py310", "--py310-plus"])
    def test_precommit(self, arg: str) -> None:
        old = f'      - id: pyupgrade\n        args: ["{arg}"]\n'
        assert upm.render_precommit(old, VERSIONS) == (
            '      - id: pyupgrade\n        args: ["--py311-plus"]\n'
        )

    def test_precommit_missing_arg(self) -> None:
        with pytest.raises(ValueError):
            upm.render_precommit("repos: []\n", VERSIONS)

    def test_doc(self) -> None:
        old = (
            "- **Python 3.10+** (supported: 3.10, 3.11, 3.12, 3.13, 3.14)\nRequires Python 3.10+.\n"
        )
        assert upm.render_doc(old, VERSIONS) == (
            "- **Python 3.11+** (supported: 3.11, 3.12, 3.13, 3.14, 3.15)\nRequires Python 3.11+.\n"
        )

    def test_repo_files_render(self) -> None:
        # The real files must contain the sections the script rewrites.
        upm.render_matrix(upm.MATRIX_PATH.read_text(encoding="utf-8"), VERSIONS)
        upm.render_tox(upm.TOX_PATH.read_text(encoding="utf-8"), VERSIONS)
        upm.render_pyproject(upm.PYPROJECT_PATH.read_text(encoding="utf-8"), VERSIONS)
        upm.render_precommit(upm.PRECOMMIT_PATH.read_text(encoding="utf-8"), VERSIONS)
        for path in upm.DOC_PATHS:
            assert "Python 3." in upm.render_doc(path.read_text(encoding="utf-8"), VERSIONS)


def test_summarize() -> None:
    summary = upm.summarize(["3.10", "3.11", "pypy3.10"], ["3.11", "3.15", "pypy3.12"])
    assert "- Added: `3.15`, `pypy3.12`" in summary
    assert "- Removed: `3.10`, `pypy3.10`" in summary


class TestRelease:
    def test_next_minor_version(self) -> None:
        text = '"""Version."""\n\n__version__ = (0, 16, 3)\n__version_str__ = "x"\n'
        assert upm.next_minor_version(text) == "0.17.0"

    def test_next_minor_version_missing(self) -> None:
        with pytest.raises(ValueError):
            upm.next_minor_version("VERSION = '1.0'\n")

    def test_changelog_bullet_add_and_drop(self) -> None:
        bullet = upm.changelog_bullet(["3.10", "3.11", "3.12", "3.13", "3.14"], VERSIONS)
        assert bullet == (
            "* Add support for Python 3.15; drop support for end-of-life Python 3.10"
            " - supported versions are now Python 3.11-3.15"
            " (``requires-python >= 3.11``)\n"
        )

    def test_changelog_bullet_drop_only(self) -> None:
        bullet = upm.changelog_bullet(["3.10", *VERSIONS.cpython], VERSIONS)
        assert bullet.startswith("* Drop support for end-of-life Python 3.10 - ")

    def test_changelog_existing_unreleased(self) -> None:
        old = "Changelog\n=========\n\nUnreleased\n----------\n\n* Other change\n\n0.16.0\n"
        assert upm.render_changelog(old, "* New\n") == (
            "Changelog\n=========\n\nUnreleased\n----------\n\n* New\n* Other change\n\n0.16.0\n"
        )

    def test_changelog_creates_unreleased(self) -> None:
        old = "Changelog\n=========\n\n0.16.0\n------\n\n* Old\n"
        assert upm.render_changelog(old, "* New\n") == (
            "Changelog\n=========\n\nUnreleased\n----------\n\n* New\n\n0.16.0\n------\n\n* Old\n"
        )

    def test_changelog_missing_title(self) -> None:
        with pytest.raises(ValueError):
            upm.render_changelog("no title here\n", "* New\n")

    def test_repo_files(self) -> None:
        assert upm.next_minor_version(upm.VERSION_PATH.read_text(encoding="utf-8")).endswith(".0")
        assert "* New\n" in upm.render_changelog(
            upm.CHANGES_PATH.read_text(encoding="utf-8"), "* New\n"
        )


@pytest.mark.parametrize("url", ["file:///etc/passwd", "http://example.com/x.json", "ftp://x/y"])
def test_fetch_json_rejects_non_https(url: str) -> None:
    with pytest.raises(RuntimeError, match="non-HTTPS"):
        upm._fetch_json(url)
