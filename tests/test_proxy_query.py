"""Preserve decoded query values when forwarding station requests."""

from types import SimpleNamespace
from unittest.mock import AsyncMock
from urllib.parse import parse_qsl, urlsplit

from aiohttp.test_utils import make_mocked_request
import pytest

from cloudweatherproxy.aiocloudweather.proxy import CloudWeatherProxy


@pytest.mark.parametrize(
    "path,method",
    [
        (
            "/wunderground/weatherstation/updateweatherstation.php",
            "forward_wunderground",
        ),
        ("/weathercloud/v01/set/wid/fixture", "forward_weathercloud"),
    ],
)
@pytest.mark.asyncio
async def test_forward_preserves_query_values(path, method):
    """Encoded plus, percent, spaces and duplicate keys reach the same values."""
    request = make_mocked_request(
        "GET", path + "?key=a%2Bb%2520%26c&label=two+words&empty=&key=second"
    )
    proxy = object.__new__(CloudWeatherProxy)
    proxy.session = SimpleNamespace(get=AsyncMock(return_value=object()))

    await getattr(proxy, method)(request)

    forwarded_url = proxy.session.get.call_args.args[0]
    assert parse_qsl(urlsplit(forwarded_url).query, keep_blank_values=True) == list(
        request.query.items()
    )


@pytest.mark.parametrize(
    "path,method",
    [
        (
            "/wunderground/weatherstation/updateweatherstation.php",
            "forward_wunderground",
        ),
        ("/weathercloud/v01/set", "forward_weathercloud"),
    ],
)
@pytest.mark.asyncio
async def test_forward_requires_payload(path, method):
    """An empty payload is rejected before the outbound transport is called."""
    from aiohttp import web

    proxy = object.__new__(CloudWeatherProxy)
    proxy.session = SimpleNamespace(get=AsyncMock())
    with pytest.raises(web.HTTPBadRequest):
        await getattr(proxy, method)(make_mocked_request("GET", path))
    proxy.session.get.assert_not_called()


@pytest.mark.asyncio
async def test_forward_can_retry_after_transport_failure():
    """A failed transport leaves the next request's encoded data intact."""
    request = make_mocked_request(
        "GET", "/wunderground/weatherstation/updateweatherstation.php?key=a%2520b"
    )
    response = object()
    proxy = object.__new__(CloudWeatherProxy)
    proxy.session = SimpleNamespace(
        get=AsyncMock(side_effect=[TimeoutError("fixture failure"), response])
    )
    with pytest.raises(TimeoutError):
        await proxy.forward_wunderground(request)
    assert await proxy.forward_wunderground(request) is response
    urls = [call.args[0] for call in proxy.session.get.call_args_list]
    assert urls[0] == urls[1]
    assert parse_qsl(urlsplit(urls[1]).query) == [("key", "a%20b")]


@pytest.mark.asyncio
async def test_proxy_close_is_idempotent():
    """Repeated cleanup closes the owned session once."""
    proxy = object.__new__(CloudWeatherProxy)
    session = SimpleNamespace(closed=False)

    async def close():
        session.closed = True

    session.close = AsyncMock(side_effect=close)
    proxy.session = session
    await proxy.close()
    await proxy.close()
    session.close.assert_awaited_once()
