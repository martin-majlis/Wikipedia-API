"""Fuzz the parsers of MediaWiki API responses.

Responses have the structure documented by MediaWiki, but their values, their
optional keys, the number of entries and pagination are chosen by the fuzzer.
"""

import sys
from typing import Any

import atheris

with atheris.instrument_imports():
    import wikipediaapi

WIKI = wikipediaapi.Wikipedia("Wikipedia-API-fuzzer", "en")

# name of the query -> continuation parameter of the paginated queries
PAGE_PROPS = {
    "info": None,
    "langlinks": None,
    "categories": None,
    "links": "plcontinue",
    "coordinates": None,
    "images": None,
}
PAGE_LISTS = {"backlinks": "blcontinue", "categorymembers": "cmcontinue"}
STANDALONE_LISTS = ["geosearch", "random", "search"]


def consume_entry(fdp: atheris.FuzzedDataProvider) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "title": fdp.ConsumeUnicode(16),
        "*": fdp.ConsumeUnicode(16),
        "lang": fdp.ConsumeUnicode(4),
        "url": fdp.ConsumeUnicode(16),
        "ns": fdp.ConsumeInt(4),
        "pageid": fdp.ConsumeInt(4),
        "lat": fdp.ConsumeFloat(),
        "lon": fdp.ConsumeFloat(),
    }
    optional = {
        "id": fdp.ConsumeInt(4),
        "primary": "",
        "globe": fdp.ConsumeUnicode(8),
        "dist": fdp.ConsumeFloat(),
        "snippet": fdp.ConsumeUnicode(16),
        "size": fdp.ConsumeInt(4),
        "wordcount": fdp.ConsumeInt(4),
        "timestamp": fdp.ConsumeUnicode(16),
    }
    entry.update({key: value for key, value in optional.items() if fdp.ConsumeBool()})
    return entry


def consume_entries(fdp: atheris.FuzzedDataProvider) -> list[dict[str, Any]]:
    return [consume_entry(fdp) for _ in range(fdp.ConsumeIntInRange(0, 4))]


def respond(*responses: dict[str, Any]) -> None:
    queue = list(responses)
    WIKI._get = lambda language, params: queue.pop(0)


def fuzz_page_prop(fdp: atheris.FuzzedDataProvider, name: str) -> None:
    page = WIKI.page(fdp.ConsumeUnicode(16))
    if fdp.ConsumeBool():
        respond({"query": {"pages": {"-1": {"title": page.title, "ns": 0, "missing": ""}}}})
        if name == "info":
            assert page.pageid < 0
        else:
            assert not getattr(page, name)
        return

    entries = consume_entries(fdp)
    entry = {"pageid": 1, "ns": 0, "title": page.title, name: entries}
    first: dict[str, Any] = {"query": {"pages": {"1": entry}}}
    continue_key = PAGE_PROPS[name]
    if continue_key and fdp.ConsumeBool():
        more = consume_entries(fdp)
        first["continue"] = {continue_key: fdp.ConsumeUnicode(8)}
        respond(first, {"query": {"pages": {"1": {name: more}}}})
        entries = entries + more
    else:
        respond(first)

    if name == "info":
        assert page.pageid == 1
        return
    result = getattr(page, name)
    if name == "coordinates":
        assert len(result) == len(entries)
    else:
        key = "lang" if name == "langlinks" else "title"
        assert set(result) == {item[key] for item in entries}
    repr(result)


def fuzz_page_list(fdp: atheris.FuzzedDataProvider, name: str) -> None:
    page = WIKI.page(fdp.ConsumeUnicode(16))
    entries = consume_entries(fdp)
    first: dict[str, Any] = {"query": {name: entries}}
    if fdp.ConsumeBool():
        more = consume_entries(fdp)
        first["continue"] = {PAGE_LISTS[name]: fdp.ConsumeUnicode(8)}
        respond(first, {"query": {name: more}})
        entries = entries + more
    else:
        respond(first)
    assert set(getattr(page, name)) == {item["title"] for item in entries}


def fuzz_standalone_list(fdp: atheris.FuzzedDataProvider, name: str) -> None:
    entries = consume_entries(fdp)
    titles = {item["title"] for item in entries}
    respond({"query": {name: entries, "searchinfo": {"totalhits": fdp.ConsumeInt(4)}}})
    if name == "geosearch":
        assert set(WIKI.geosearch(coord=wikipediaapi.GeoPoint(0.0, 0.0))) == titles
    elif name == "random":
        assert set(WIKI.random()) == titles
    else:
        assert set(WIKI.search(fdp.ConsumeUnicode(16)).pages) == titles


def fuzz_imageinfo(fdp: atheris.FuzzedDataProvider) -> None:
    image = WIKI._make_image(fdp.ConsumeUnicode(16), ns=wikipediaapi.Namespace.FILE, language="en")
    entries = consume_entries(fdp)
    entry: dict[str, Any] = {"ns": 6, "title": image.title, "imageinfo": entries}
    if fdp.ConsumeBool():
        entry["known"] = ""
    pageid = fdp.PickValueInList(["1", "-1"])
    respond({"query": {"pages": {pageid: entry}}})
    result = image.imageinfo
    assert len(result) in (0, len(entries))
    repr(result)


def test_one_input(data: bytes) -> None:
    fdp = atheris.FuzzedDataProvider(data)
    name = fdp.PickValueInList([*PAGE_PROPS, *PAGE_LISTS, *STANDALONE_LISTS, "imageinfo"])
    if name in PAGE_PROPS:
        fuzz_page_prop(fdp, name)
    elif name in PAGE_LISTS:
        fuzz_page_list(fdp, name)
    elif name in STANDALONE_LISTS:
        fuzz_standalone_list(fdp, name)
    else:
        fuzz_imageinfo(fdp)


if __name__ == "__main__":
    atheris.Setup(sys.argv, test_one_input)
    atheris.Fuzz()
