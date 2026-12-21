"""Exercise the public client without accessing the network."""

from unittest.mock import Mock

import httpx
import pytest

from tpulse import TinkoffPulse
from tpulse.sync_client import PostClient, UserClient

BASE_URL = "https://www.tbank.ru/api/invest-gw/social/v1/"
COMMON_PARAMS = {"appName": "invest", "origin": "web", "platform": "web"}


def test_get_user_info():
    profile = {"id": "08efcec6", "nickname": "TomCapital"}

    def handle(request):
        assert request.method == "GET"
        assert request.url.copy_with(query=None) == BASE_URL + "profile/nickname/tomcapital"
        assert request.url.params == httpx.QueryParams(COMMON_PARAMS)
        assert request.headers["Content-Type"] == "application/json"
        assert request.headers["Accept"] == "application/json"
        assert request.headers["User-Agent"] == "tpulse"
        assert request.extensions["timeout"]["read"] == 3
        return httpx.Response(200, json={"status": "Ok", "payload": profile})

    with TinkoffPulse(transport=httpx.MockTransport(handle)) as client:
        assert client.get_user_info("tomcapital") == profile


@pytest.mark.parametrize(
    "method, identifier, path",
    [
        (TinkoffPulse.get_posts_by_user_id, "08efcec6", "profile/08efcec6/post"),
        (TinkoffPulse.get_posts_by_ticker, "SBER", "post/instrument/SBER"),
    ],
)
def test_posts_pagination(method, identifier, path):
    requests = []
    first = {"items": [{"id": "a"}], "hasNext": True, "nextCursor": 1797890000733000}
    last = {"items": [], "hasNext": False}

    def handle(request):
        assert request.method == "GET"
        assert request.url.copy_with(query=None) == BASE_URL + path
        requests.append(request.url.params)
        return httpx.Response(
            200, json={"status": "Ok", "payload": first if len(requests) == 1 else last}
        )

    with TinkoffPulse(transport=httpx.MockTransport(handle)) as client:
        page = method(client, identifier)
        assert page == first
        assert method(client, identifier, page["nextCursor"], limit=5, lang="ru") == last

    assert requests == [
        httpx.QueryParams(**COMMON_PARAMS, limit=30),
        httpx.QueryParams(**COMMON_PARAMS, limit=5, cursor=first["nextCursor"], lang="ru"),
    ]


def test_explicit_zero_cursor_and_custom_timeout():
    def handle(request):
        assert request.url.params["cursor"] == "0"
        assert request.extensions["timeout"]["read"] == 1.5
        return httpx.Response(200, json={"status": "Ok", "payload": {}})

    with TinkoffPulse(transport=httpx.MockTransport(handle), timeout=1.5) as client:
        assert client.get_posts_by_ticker("SBER", cursor=0) == {}


def test_custom_base_url_preserves_path_prefix():
    def handle(request):
        assert request.url.copy_with(query=None) == "https://example.test/api/profile/nickname/name"
        return httpx.Response(200, json={"status": "Ok", "payload": {"id": "123"}})

    with TinkoffPulse(
        base_url="https://example.test/api", transport=httpx.MockTransport(handle)
    ) as client:
        assert client.get_user_info("name") == {"id": "123"}


@pytest.mark.parametrize(
    "method, path",
    [
        (TinkoffPulse.get_user_info, "profile/nickname/{}"),
        (TinkoffPulse.get_posts_by_user_id, "profile/{}/post"),
        (TinkoffPulse.get_posts_by_ticker, "post/instrument/{}"),
    ],
)
def test_identifier_is_one_path_segment(method, path):
    def handle(request):
        encoded = path.format("%D1%8F%2F%3F%23%25")
        assert str(request.url.copy_with(query=None)) == BASE_URL + encoded
        return httpx.Response(200, json={"status": "Ok", "payload": {}})

    with TinkoffPulse(transport=httpx.MockTransport(handle)) as client:
        assert method(client, "я/?#%") == {}


@pytest.mark.parametrize("name", ["", ".", ".."])
def test_invalid_identifier(name):
    with TinkoffPulse(transport=httpx.MockTransport(pytest.fail)) as client:
        with pytest.raises(ValueError, match="identifier"):
            client.get_user_info(name)


@pytest.mark.parametrize(
    "body",
    [
        {"status": "Error", "payload": {"message": "Not found"}},
        {"status": "Ok"},
        {"status": "Ok", "payload": None},
        {"status": "Ok", "payload": []},
        {},
        [],
    ],
)
def test_missing_or_unsuccessful_payload(body):
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json=body))
    with TinkoffPulse(transport=transport) as client:
        assert client.get_user_info("unknown") is None


@pytest.mark.parametrize("status", [404, 429, 503])
def test_http_error_takes_precedence_over_json(status):
    transport = httpx.MockTransport(lambda request: httpx.Response(status, text="Unavailable"))
    with TinkoffPulse(transport=transport) as client:
        with pytest.raises(httpx.HTTPStatusError) as error:
            client.get_posts_by_ticker("SBER")
    assert error.value.response.status_code == status


def test_invalid_json():
    transport = httpx.MockTransport(lambda request: httpx.Response(200, text="not JSON"))
    with TinkoffPulse(transport=transport) as client:
        with pytest.raises(ValueError):
            client.get_user_info("name")


def test_timeout_propagates_and_closes_transport():
    def handle(request):
        raise httpx.ReadTimeout("timeout", request=request)

    transport = httpx.MockTransport(handle)
    transport.close = Mock()
    with pytest.raises(httpx.ReadTimeout):
        with TinkoffPulse(transport=transport) as client:
            client.get_posts_by_user_id("08efcec6")
    transport.close.assert_called_once_with()


def test_close_is_idempotent():
    transport = httpx.MockTransport(pytest.fail)
    transport.close = Mock()
    with TinkoffPulse(transport=transport) as client:
        pass
    client.close()
    transport.close.assert_called_once_with()
    with pytest.raises(RuntimeError):
        client.get_user_info("name")


def test_standalone_clients():
    def handle(request):
        if "/nickname/" in request.url.path:
            return httpx.Response(200, json={"status": "Ok", "payload": {"id": "08efcec6"}})
        return httpx.Response(200, json={"status": "Ok", "payload": {"items": []}})

    with UserClient(transport=httpx.MockTransport(handle)) as user:
        assert user.user_info("name") == {"id": "08efcec6"}
        assert user.user_posts("08efcec6") == {"items": []}
    with PostClient(transport=httpx.MockTransport(handle)) as post:
        assert post.posts("SBER") == {"items": []}
