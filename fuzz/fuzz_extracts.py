"""Fuzz the parsing of page extracts into summary and sections.

The extract is free text written by anybody who can edit Wikipedia, so no input
may raise, hang, or produce a broken section tree.
"""

import sys

import atheris

with atheris.instrument_imports():
    import wikipediaapi

# Fragments of both markup formats, so that headings are generated often.
TOKENS = [
    " ",
    "\n",
    "\n\n",
    "==",
    "===",
    "======",
    "<h1>",
    "<h2>",
    "<h3",
    "<h6>",
    "</h1>",
    "</h2>",
    "</h3>",
    ">",
    "<span>",
    '<span id="a">',
    "<span></span>",
    "</span>",
    "<span>Edit</span>",
    "<p>",
    "Title",
]

WIKIS = [
    wikipediaapi.Wikipedia("Wikipedia-API-fuzzer", "en", extract_format=extract_format)
    for extract_format in (wikipediaapi.ExtractFormat.WIKI, wikipediaapi.ExtractFormat.HTML)
]


def consume_extract(fdp: atheris.FuzzedDataProvider) -> str:
    parts = []
    while fdp.remaining_bytes() > 0:
        if fdp.ConsumeBool():
            parts.append(fdp.PickValueInList(TOKENS))
        else:
            parts.append(fdp.ConsumeUnicode(8))
    return "".join(parts)


def test_one_input(data: bytes) -> None:
    fdp = atheris.FuzzedDataProvider(data)
    wiki = fdp.PickValueInList(WIKIS)
    entry = {"pageid": 1, "ns": 0, "title": "Fuzz", "extract": consume_extract(fdp)}
    wiki._get = lambda language, params: {"query": {"pages": {"1": entry}}}
    page = wiki.page("Fuzz")

    assert isinstance(page.summary, str)

    # Every section is reachable exactly once and is nested below a lower level.
    seen: set[int] = set()
    stack = [(None, section) for section in page.sections]
    while stack:
        parent, section = stack.pop()
        assert id(section) not in seen, "section tree contains a cycle"
        seen.add(id(section))
        assert parent is None or parent.level < section.level
        assert section in page.sections_by_title(section.title)
        stack.extend((section, child) for child in section.sections)

    assert isinstance(page.text, str)
    repr(page.sections)


if __name__ == "__main__":
    atheris.Setup(sys.argv, test_one_input)
    atheris.Fuzz()
