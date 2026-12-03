Contributing
============

Thank you for your interest in contributing to Wikipedia-API! This guide will help you get started with setting up the development environment and making contributions.

Prerequisites
-------------

* **Python 3.10+** (supported: 3.10, 3.11, 3.12, 3.13, 3.14)
* **Make**
* **uv** (Python package manager and installer)

Getting Started
---------------

1. Clone the repository::

    git clone https://github.com/martin-majlis/Wikipedia-API.git
    cd Wikipedia-API

2. Install all dependencies using uv::

    make requirements-all

   Or install individual dependency groups:

   * **Runtime dependencies:** ``make requirements`` (installs core dependencies)
   * **Dev dependencies:** ``make requirements-dev`` (installs ruff, coverage, ty, pre-commit, tox, etc.;
     pre-commit and tox only on Python 3.11+, because the fixed releases of their
     dependency ``filelock`` need it, so use Python 3.11+ for ``.venv/``)
   * **Doc dependencies:** ``make requirements-doc`` (installs sphinx)
   * **Build dependencies:** ``make requirements-build`` (installs rst2html, setuptools, wheel)

   Note: uv automatically creates and manages a virtual environment in ``.venv/``.

Development Workflow
--------------------

1. Create a new branch for your feature or bugfix::

    git checkout -b feature-name

2. Make your changes following the coding standards (see Linting & Type Checking section)

3. Run tests to ensure your changes don't break existing functionality::

    make run-tests

4. Run linting and type checking::

    make run-pre-commit

5. Commit your changes with a descriptive commit message

6. Push your branch and create a pull request

Testing
-------

Run Tests
~~~~~~~~~

The main test command runs both unit tests and CLI verification tests::

    make run-tests

* The unit tests are executed via ``uv run pytest tests/``. All test files are in the ``tests/`` directory and follow the ``*_test.py`` naming pattern.
* The CLI verification tests are run using ``./tests/cli/test_cli.sh verify``.

CLI Tests
~~~~~~~~~

You can run the CLI tests independently:

* **Verify CLI:** ``make run-test-cli-verify``
  - This runs the CLI tests to verify that the output matches the recorded snapshots. It uses ``./tests/cli/test_cli.sh verify``.

* **Record CLI Snapshots:** ``make run-test-cli-record``
  - This command updates the CLI test snapshots with the current output. Use this when you have intentionally changed the CLI's output. It runs ``./tests/cli/test_cli.sh record``.

Test Coverage
~~~~~~~~~~~~~

Run tests with coverage to generate a coverage report and ``coverage.xml`` for the ``wikipediaapi`` package::

    make run-coverage

This uses pytest with pytest-cov to generate coverage reports.

Multi-Python Testing
~~~~~~~~~~~~~~~~~~~~~

Run the test suite against every supported Python version via tox::

    make run-tox

tox itself needs Python 3.11+, but it still tests Python 3.10 when
``python3.10`` is on ``PATH``.

The supported versions are kept up to date by the weekly
``update-python-matrix.yml`` workflow, which opens an auto-merged PR when a new
Python is released or an old one reaches end-of-life. It updates
``.github/workflows/matrix.json``, the ``tox.ini`` envlist, the ``pyproject.toml``
classifiers, ``requires-python`` and the ty/ruff/pyupgrade targets, re-locks
``uv.lock`` and upgrades the code with pyupgrade.

When the set of supported CPython versions changes, the same PR also prepares a
minor release (a ``CHANGES.rst`` entry plus ``make set-version``) and is labelled
``automated-release``. After it is merged, ``automated-release.yml`` creates the
GitHub release, which publishes the package to PyPI. Anything already listed under
``Unreleased`` ships in that release too. A PyPy-only change is merged without a
release. To run the update locally::

    make run-update-python-matrix

Linting & Type Checking
------------------------

Run All Pre-commit Hooks
~~~~~~~~~~~~~~~~~~~~~~~~~

This runs ruff (lint + format), ty, pyupgrade, and other checks (trailing whitespace, YAML validation, etc.).::

    make run-pre-commit

Tool Versions
~~~~~~~~~~~~~

The versions of the Python tools (ruff, ty, pyupgrade, pytest, ...) are pinned
only in ``pyproject.toml`` and locked in ``uv.lock``. The pre-commit hooks run
them via ``uv run`` and tox installs the ``testing`` dependency group, so do not
repeat a version in ``.pre-commit-config.yaml`` or ``tox.ini``.

Individual Checks
~~~~~~~~~~~~~~~~~

* **Type checking:** ``make run-type-check`` (runs ``uv run ty check wikipediaapi/``)
* **Linting & formatting:** ``make run-ruff`` (runs ``ruff check`` and ``ruff format --check``)

Building
--------

Build the source distribution package::

    make build-package

Generate PyPI HTML documentation preview::

    make pypi-html

Generate Sphinx HTML documentation::

    make html

Pre-release Check
-----------------

Run the full validation suite (pre-commit, type check, ruff, coverage, pypi-html, tox, example)::

    make pre-release-check

Project Structure
-----------------

* ``wikipediaapi/`` — Main package (single ``__init__.py`` module)
* ``tests/`` — Unit tests (``*test.py`` files, ``mock_data.py`` for test fixtures)
* ``pyproject.toml`` — Package metadata, dependencies, and build configuration
* ``Makefile`` — All build, test, and release commands
* ``tox.ini`` — Multi-Python test configuration
* ``.pre-commit-config.yaml`` — Pre-commit hook definitions

Coding Standards
----------------

* Follow PEP 8 style guidelines
* Use type hints where appropriate
* Write tests for new functionality
* Keep code coverage high
* Use descriptive commit messages
* Update documentation for API changes

Submitting Pull Requests
------------------------

1. Ensure all tests pass
2. Run the full pre-commit check suite
3. Update documentation if necessary
4. Provide a clear description of your changes
5. Link to any relevant issues

Release Process
---------------

The project maintainer handles releases using::

    make release

This creates a new release as well as a git tag.

Getting Help
------------

If you need help with development:

* Check existing issues on GitHub
* Read the project documentation
* Review the test files for examples
* Study the existing codebase structure

Thank you for contributing to Wikipedia-API!
