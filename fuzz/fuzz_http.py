"""Fuzz title handling and the processing of HTTP responses.

Requests are answered in-process by ``httpx.MockTransport``; nothing is sent
over the network. Whatever the server returns, the client has to either return
the decoded JSON or raise a ``WikipediaException``.
"""

import sys
from typing import Any

import atheris

with atheris.instrument_imports():
    import httpx

    import wikipediaapi

JSON_TOKENS = [b"{", b"}", b"[", b"]", b":", b",", b'"', b'"query"', b"1", b"e999", b"null"]
STATUS_CODES = [200, 301, 404, 429, 500, 503]
MAX_BODY_LEN = 1_000_000

# Filled in by test_one_input() and used by handle_request()
response: dict[str, Any] = {}
requests: list[httpx.Request] = []


def handle_request(request: httpx.Request) -> httpx.Response:
    requests.append(request)
    return httpx.Response(**response)


WIKI = wikipediaapi.Wikipedia(
    "Wikipedia-API-fuzzer",
    "en",
    max_retries=0,
    transport=httpx.MockTransport(handle_request),
)


def consume_retry_after(fdp: atheris.FuzzedDataProvider) -> bytes:
    # Mostly a number, possibly very long, with a few arbitrary bytes.
    parts = []
    for _ in range(fdp.ConsumeIntInRange(0, 4)):
        if fdp.ConsumeBool():
            parts.append(b"9" * fdp.ConsumeIntInRange(1, 500))
        else:
            parts.append(fdp.ConsumeBytes(1))
    return b"".join(parts)


def consume_body(fdp: atheris.FuzzedDataProvider) -> bytes:
    body = b""
    while fdp.remaining_bytes() > 0 and len(body) < MAX_BODY_LEN:
        if fdp.ConsumeBool():
            # Repetitions reach deeply nested documents with short inputs.
            body += fdp.PickValueInList(JSON_TOKENS) * fdp.ConsumeIntInRange(1, 100_000)
        else:
            body += fdp.ConsumeBytes(8)
    return body


def test_one_input(data: bytes) -> None:
    fdp = atheris.FuzzedDataProvider(data)
    title = fdp.ConsumeUnicodeNoSurrogates(64)
    unquote = fdp.ConsumeBool()
    status_code = fdp.PickValueInList(STATUS_CODES)
    retry_after = consume_retry_after(fdp)
    response.update(
        status_code=status_code,
        headers=[(b"Retry-After", retry_after)],
        content=consume_body(fdp),
    )
    requests.clear()

    page = WIKI.page(title, unquote=unquote)
    params = WIKI._construct_params(page, WIKI._info_params(page))
    try:
        WIKI._get(page.language, params)
    except wikipediaapi.WikipediaException:
        pass

    # The title reaches the server unchanged and cannot inject other parameters.
    assert requests[0].url.host == "en.wikipedia.org"
    assert requests[0].url.params.get_list("titles") == [page.title]


if __name__ == "__main__":
    atheris.Setup(sys.argv, test_one_input)
    atheris.Fuzz()
