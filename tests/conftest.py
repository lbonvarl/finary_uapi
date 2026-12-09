import json
from collections.abc import Callable, Iterator
from unittest.mock import Mock

import pytest
from curl_cffi import requests

from finary_uapi._types import Session


@pytest.fixture(autouse=True)
def block_live_requests(monkeypatch: pytest.MonkeyPatch) -> None:
    def unexpected_request(*args: object, **kwargs: object) -> None:
        pytest.fail("Tests must stub HTTP requests")

    monkeypatch.setattr(requests.Session, "request", unexpected_request)


@pytest.fixture
def http(monkeypatch: pytest.MonkeyPatch) -> Mock:
    """Capture curl_cffi requests before they reach the network."""
    request = Mock(side_effect=AssertionError("No HTTP response configured"))
    monkeypatch.setattr(requests.Session, "request", request)
    return request


@pytest.fixture
def session() -> Iterator[Session]:
    with Session() as session:
        yield session


@pytest.fixture
def response() -> Callable[..., requests.Response]:
    def make_response(payload: object = None, status: int = 200) -> requests.Response:
        reply = requests.Response()
        reply.status_code = status
        if payload is not None:
            reply.content = json.dumps(payload).encode("utf-8")
        return reply

    return make_response
