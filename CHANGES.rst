Changelog
=========

0.17.0
----------

* Security: upgrade ``certifi`` in ``uv.lock`` to 2026.11.20, which drops the ``emSign ECC Root CA - G3`` root, under which intermediate CA keys were compromised (GHSA-6q48-6c7w-9gw2) - `PR 736`_
* Add support for Python 3.15; drop support for end-of-life Python 3.10 - supported versions are now Python 3.11-3.15 (``requires-python >= 3.11``)
* Fix ``<h1>`` headings in HTML extracts causing ``RecursionError``, catastrophic backtracking on runs of spaces in HTML headings, wrong nesting of sections when heading levels are skipped, and unusable ``Retry-After`` values and deeply nested JSON raising non-library exceptions - `PR 756`_
* Dependabot: update the ``pre-commit`` hooks weekly, update ``gitleaks`` to v8.30.1, drop the ``prettier`` hook, whose repository is archived, and remove ``make update-pre-commit`` - `PR 748`_
* Define the version of each Python tool only once, in ``pyproject.toml``: the ``ruff`` pre-commit hooks run the locked ``ruff``, and tox installs the pinned ``testing`` dependency group - `PR 747`_
* Bump the development tools (``ruff`` 0.17.6, ``ty`` 0.0.114, ``pytest-asyncio`` 1.5.0, ``pytest-recording`` 0.15.0, ``anyio`` 4.16.0, ``types-setuptools``, and their indirect dependencies) and adjust the ``ty`` rule names and ``ty: ignore`` comments for the new diagnostics - `PR 745`_
* Dependabot: update indirect dependencies in ``uv.lock``, group ``uv`` minor and patch updates, and name the security update group explicitly - `PR 737`_
* DeepSource: drop the stale ``requirements.txt`` dependency file path - `PR 735`_
* CI: test macOS only on the oldest and newest CPython, don't cancel the test matrix on the first failure, re-run jobs that never got a hosted runner, and add an ``All tests passed`` job to use as the single required status check - `PR 734`_
* Keep the supported Python versions up to date with a weekly automated, auto-merged PR: CI matrix, ``tox.ini``, classifiers, ``requires-python``, ty/ruff/pyupgrade targets, and the code itself via pyupgrade; a change of the supported CPython versions also prepares a minor release that is published automatically once the PR is merged - `PR 733`_
* Extract ``make set-version`` from ``make prepare-release`` - `PR 733`_
* Replace ``rst2html`` (removed from PyPI) with ``docutils`` in the ``build`` dependency group - `PR 733`_

.. _PR 756: https://github.com/martin-majlis/Wikipedia-API/pull/756
.. _PR 748: https://github.com/martin-majlis/Wikipedia-API/pull/748
.. _PR 747: https://github.com/martin-majlis/Wikipedia-API/pull/747
.. _PR 745: https://github.com/martin-majlis/Wikipedia-API/pull/745
.. _PR 737: https://github.com/martin-majlis/Wikipedia-API/pull/737
.. _PR 734: https://github.com/martin-majlis/Wikipedia-API/pull/734
.. _PR 735: https://github.com/martin-majlis/Wikipedia-API/pull/735
.. _PR 736: https://github.com/martin-majlis/Wikipedia-API/pull/736
.. _PR 733: https://github.com/martin-majlis/Wikipedia-API/pull/733

0.16.0
----------

* Allow passing a custom ``transport`` to the underlying ``httpx`` client (e.g. a caching transport such as Hishel) - `PR 659`_

.. _PR 659: https://github.com/martin-majlis/Wikipedia-API/pull/659

0.15.0
----------

* Make user agent header compliant with Wikimedia Foundation User-Agent policy - `PR 590`_

.. _PR 590: https://github.com/martin-majlis/Wikipedia-API/pull/590

0.14.1
------

* pageid for images is deterministic - `PR 549`_

.. _PR 549: https://github.com/martin-majlis/Wikipedia-API/pull/549

0.14.0
------

* Add WikipediaImage, ImagesDict, and imageinfo API - `PR 525`_

.. _PR 525: https://github.com/martin-majlis/Wikipedia-API/pull/525

0.13.0
------

* Pass parameters to the underlying htttp client - `PR 520`_

.. _PR 520: https://github.com/martin-majlis/Wikipedia-API/pull/520

0.12.0
------

* Add API for coordinates, random, search, and geosearch - `PR 504`_

.. _PR 504: https://github.com/martin-majlis/Wikipedia-API/pull/504

0.11.0
------

* Introduce async support - `AsyncWikipedia` - `PR 479`_

.. _PR 502: https://github.com/martin-majlis/Wikipedia-API/pull/479

0.10.2
------

* Apply security best practices - `PR 447`_
* Increase CLI test coverage - `PR 449`_
* Increase code coverage - `PR 451`_

.. _PR 447: https://github.com/martin-majlis/Wikipedia-API/pull/447
.. _PR 449: https://github.com/martin-majlis/Wikipedia-API/pull/449
.. _PR 451: https://github.com/martin-majlis/Wikipedia-API/pull/451

0.10.1
------

* Switch to uv - `PR 432`_

.. _PR 432: https://github.com/martin-majlis/Wikipedia-API/pull/432

0.10.0
------

* Introduce command line tool - `wikipedia-cli` - `PR 402`_
* Kwargs are overwriting default API params (**breaking**) - `PR 408`_
* Handle HTTP errors, add retries (**breaking**) - `PR 417`_
* Split `__init__.py` into smaller files - `PR 422`_

.. _PR 402: https://github.com/martin-majlis/Wikipedia-API/pull/402
.. _PR 408: https://github.com/martin-majlis/Wikipedia-API/pull/408
.. _PR 417: https://github.com/martin-majlis/Wikipedia-API/pull/417
.. _PR 422: https://github.com/martin-majlis/Wikipedia-API/pull/422

0.9.0
-----

* Drop support for Python 3.9 - `PR 378`_
* Add support for Python 3.14 - `PR 378`_
* Update dependencies

.. _PR 378: https://github.com/martin-majlis/Wikipedia-API/pull/378

0.8.1
-----

* More user friendly error messages to make ChatGPT users happy

0.8.0
-----

* Allow specifying language variant - `Issue 209`_
* Allow passing additional parameters for API calls.
* This breaks the API since `variant` is now the third parameter.

.. _Issue 209: https://github.com/martin-majlis/Wikipedia-API/issues/209

0.7.3
-----

* Regenerate stable documentation

0.7.2
-----

* Add support for Python 3.13
* Regenerate stable documentation

0.7.1
-----

* Drop support for Python 3.8

0.6.9
-----

* Update dependencies
* Add tests for more platforms

0.6.0
-----

* Make user agent mandatory - `Issue 63`_
* This breaks the API since `user_agent` is now the first parameter.

.. _Issue 63: https://github.com/martin-majlis/Wikipedia-API/issues/63


0.5.8
-----

* Adds support for retrieving all sections with given name - `Issue 39`_

.. _Issue 39: https://github.com/martin-majlis/Wikipedia-API/issues/39

0.5.4
-----

* Namespace could be arbitrary integer - `Issue 29`_

.. _Issue 29: https://github.com/martin-majlis/Wikipedia-API/issues/29


0.5.3
-----

* Adds persistent HTTP connection - `Issue 26`_
    * Downloading 50 pages reduced from 13s to 8s => 40% speed up

.. _Issue 26: https://github.com/martin-majlis/Wikipedia-API/issues/26


0.5.2
-----

* Adds namespaces 102 - 105 - `Issue 24`_

.. _Issue 24: https://github.com/martin-majlis/Wikipedia-API/issues/24

0.5.1
-----

* Adds tox for testing different Python versions

0.5.0
-----

* Allows modifying API call parameters
* Fixes `Issue 16`_ - hidden categories
* Fixes `Issue 21`_ - summary extraction

.. _Issue 16: https://github.com/martin-majlis/Wikipedia-API/issues/16
.. _Issue 21: https://github.com/martin-majlis/Wikipedia-API/issues/21


0.4.5
-----

* Handles missing sections correctly
* Fixes `Issue 20`_

.. _Issue 20: https://github.com/martin-majlis/Wikipedia-API/issues/20


0.4.4
-----
* Uses HTTPS directly instead of HTTP to avoid redirect

0.4.3
-----
* Correctly extracts text from pages without sections
* Adds support for quoted page titles

.. code:: python

    api = wikipediaapi.Wikipedia(
        language='hi',
    )
    python = api.article(
        title='%E0%A4%AA%E0%A4%BE%E0%A4%87%E0%A4%A5%E0%A4%A8',
        unquote=True,
    )
    print(python.summary)

0.4.2
-----
* Adds support for Python 3.4 by not using f-strings

0.4.1
-----
* Uses code style enforced by flake8
* Increased code coverage

0.4.0
-----
* Uses type annotations => minimal requirement is now Python 3.5
* Adds possibility to use more parameters for `request`_. For example:

.. code:: python

    api = wikipediaapi.Wikipedia(
        language='en',
        proxies={'http': 'http://localhost:1234'}
    )

* Extends documentation

.. _request: http://docs.python-requests.org/en/master/api/#requests.request

0.3.4
-----
* Adds support for `property Categorymembers`_
* Adds property ``text`` for retrieving complete text of the page

.. _property Categorymembers: https://www.mediawiki.org/wiki/API:Categorymembers

0.3.3
-----
* Added support for `request timeout`_
* Add header: Accept-Encoding: gzip

.. _request timeout: https://github.com/martin-majlis/Wikipedia-API/issues/1

0.3.2
-----
* Added support for `property Categories`_

.. _property Categories: https://www.mediawiki.org/wiki/API:Categories

0.3.1
-----
* Removing ``WikipediaLangLink``
* Page keeps track of its own language, so it's easier to jump between different translations of the same page

0.3.0
-----
* Rename directory from ``wikipedia`` to ``wikipediaapi`` to avoid collisions

0.2.4
-----
* Handle redirects properly

0.2.3
-----
* Usage method ``page`` instead of ``article`` in ``Wikipedia``

0.2.2
-----
* Added support for `property Links`_

.. _property Links: https://www.mediawiki.org/wiki/API:Links

0.2.1
-----
* Added support for `property Langlinks`_

.. _property Langlinks: https://www.mediawiki.org/wiki/API:Langlinks

0.2.0
-----
* Use properties instead of functions
* Added support for `property Info`_

.. _property Info: https://www.mediawiki.org/wiki/API:Info

0.1.6
-----
* Support for extracting texts with HTML markdown
* Added initial version of unit tests

0.1.4
-----
* It's possible to extract summary and sections of the page
* Added support for `property Extracts`_

.. _property Extracts: https://www.mediawiki.org/wiki/Extension:TextExtracts#API
