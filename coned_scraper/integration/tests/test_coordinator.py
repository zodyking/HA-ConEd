"""Unit tests for ConEdisonDataUpdateCoordinator Supervisor/Ingress lookup."""
from __future__ import annotations

import importlib
import json
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

INTEGRATION_DIR = Path(__file__).resolve().parents[1]
CONED_CONNECT_DIR = INTEGRATION_DIR / "coned_connect"


def _build_ha_stubs(*, hassio_loaded: bool) -> dict[str, types.ModuleType]:
    ha = types.ModuleType("homeassistant")
    ha_core = types.ModuleType("homeassistant.core")
    ha_core.HomeAssistant = object

    ha_helpers = types.ModuleType("homeassistant.helpers")
    ha_aiohttp = types.ModuleType("homeassistant.helpers.aiohttp_client")
    ha_aiohttp.async_get_clientsession = MagicMock()

    ha_hassio_helper = types.ModuleType("homeassistant.helpers.hassio")
    ha_hassio_helper.is_hassio = MagicMock(return_value=hassio_loaded)

    ha_network = types.ModuleType("homeassistant.helpers.network")
    ha_network.get_url = MagicMock(return_value="https://ha.example.com/")

    ha_uc = types.ModuleType("homeassistant.helpers.update_coordinator")

    class _FakeCoordinator:
        def __init__(self, *args, **kwargs):
            pass

        def __class_getitem__(cls, item):
            return cls

    ha_uc.DataUpdateCoordinator = _FakeCoordinator
    ha_uc.UpdateFailed = Exception

    aiohttp_stub = types.ModuleType("aiohttp")
    aiohttp_stub.ClientSession = object
    aiohttp_stub.ClientTimeout = lambda **kwargs: kwargs

    pkg = types.ModuleType("coned_connect")
    pkg.__path__ = [str(CONED_CONNECT_DIR)]

    stubs: dict[str, types.ModuleType] = {
        "aiohttp": aiohttp_stub,
        "homeassistant": ha,
        "homeassistant.core": ha_core,
        "homeassistant.helpers": ha_helpers,
        "homeassistant.helpers.aiohttp_client": ha_aiohttp,
        "homeassistant.helpers.hassio": ha_hassio_helper,
        "homeassistant.helpers.network": ha_network,
        "homeassistant.helpers.update_coordinator": ha_uc,
        "coned_connect": pkg,
    }

    if hassio_loaded:
        ha_components = types.ModuleType("homeassistant.components")
        ha_hassio = types.ModuleType("homeassistant.components.hassio")
        ha_hassio.get_supervisor_client = MagicMock()
        stubs["homeassistant.components"] = ha_components
        stubs["homeassistant.components.hassio"] = ha_hassio

    return stubs


def _load_coordinator_module():
    sys.modules.pop("coned_connect.coordinator", None)
    sys.modules.pop("coned_connect.const", None)
    return importlib.import_module("coned_connect.coordinator")


class CoordinatorIngressTests(unittest.IsolatedAsyncioTestCase):
    async def test_returns_none_when_not_supervised(self) -> None:
        stubs = _build_ha_stubs(hassio_loaded=False)
        with patch.dict(sys.modules, stubs, clear=False):
            sys.modules.pop("homeassistant.components.hassio", None)
            mod = _load_coordinator_module()
            coordinator = mod.ConEdisonDataUpdateCoordinator(
                MagicMock(), "http://9a4bbad0-coned-scraper:8000"
            )

            result = await coordinator._get_ingress_url()

            self.assertIsNone(result)
            self.assertNotIn("homeassistant.components.hassio", sys.modules)
            stubs["homeassistant.helpers.aiohttp_client"].async_get_clientsession.assert_not_called()

    async def test_fetches_ingress_url_via_supervisor_client_and_caches(self) -> None:
        stubs = _build_ha_stubs(hassio_loaded=True)
        mock_client = MagicMock()
        mock_client.addons.addon_info = AsyncMock(
            return_value=types.SimpleNamespace(ingress_url="/api/hassio_ingress/tok1/")
        )
        stubs["homeassistant.components.hassio"].get_supervisor_client.return_value = mock_client

        with patch.dict(sys.modules, stubs, clear=False):
            mod = _load_coordinator_module()
            hass = MagicMock()
            coordinator = mod.ConEdisonDataUpdateCoordinator(
                hass, "http://9a4bbad0-coned-scraper:8000"
            )

            first = await coordinator._get_ingress_url()
            second = await coordinator._get_ingress_url()

            self.assertEqual(first, "/api/hassio_ingress/tok1")
            self.assertEqual(second, "/api/hassio_ingress/tok1")
            stubs["homeassistant.components.hassio"].get_supervisor_client.assert_called_once_with(hass)
            mock_client.addons.addon_info.assert_awaited_once_with(mod.ADDON_SLUG)
            stubs["homeassistant.helpers.aiohttp_client"].async_get_clientsession.assert_not_called()

    async def test_returns_none_when_ingress_url_is_none(self) -> None:
        stubs = _build_ha_stubs(hassio_loaded=True)
        mock_client = MagicMock()
        mock_client.addons.addon_info = AsyncMock(
            return_value=types.SimpleNamespace(ingress_url=None)
        )
        stubs["homeassistant.components.hassio"].get_supervisor_client.return_value = mock_client

        with patch.dict(sys.modules, stubs, clear=False):
            mod = _load_coordinator_module()
            coordinator = mod.ConEdisonDataUpdateCoordinator(
                MagicMock(), "http://9a4bbad0-coned-scraper:8000"
            )

            result = await coordinator._get_ingress_url()

            self.assertIsNone(result)

    async def test_handles_supervisor_error_gracefully(self) -> None:
        stubs = _build_ha_stubs(hassio_loaded=True)
        mock_client = MagicMock()
        mock_client.addons.addon_info = AsyncMock(side_effect=RuntimeError("supervisor unavailable"))
        stubs["homeassistant.components.hassio"].get_supervisor_client.return_value = mock_client

        with patch.dict(sys.modules, stubs, clear=False):
            mod = _load_coordinator_module()
            coordinator = mod.ConEdisonDataUpdateCoordinator(
                MagicMock(), "http://9a4bbad0-coned-scraper:8000"
            )

            result = await coordinator._get_ingress_url()

            self.assertIsNone(result)

    async def test_attach_pdf_url_builds_clean_ingress_url(self) -> None:
        stubs = _build_ha_stubs(hassio_loaded=True)
        mock_client = MagicMock()
        mock_client.addons.addon_info = AsyncMock(
            return_value=types.SimpleNamespace(ingress_url="/api/hassio_ingress/tok3/")
        )
        stubs["homeassistant.components.hassio"].get_supervisor_client.return_value = mock_client

        response_cm = MagicMock()
        response_cm.__aenter__ = AsyncMock(return_value=types.SimpleNamespace(status=200))
        response_cm.__aexit__ = AsyncMock(return_value=False)
        session = MagicMock()
        session.get.return_value = response_cm

        with patch.dict(sys.modules, stubs, clear=False):
            mod = _load_coordinator_module()
            coordinator = mod.ConEdisonDataUpdateCoordinator(
                MagicMock(), "http://9a4bbad0-coned-scraper:8000"
            )
            data: dict = {}

            await coordinator._attach_pdf_url(session, data)

            self.assertEqual(data["bill_pdf_url"], "Check attributes")
            self.assertEqual(
                data["bill_pdf_url_data"],
                {"url": "https://ha.example.com/api/hassio_ingress/tok3/api/bill-document"},
            )

    def test_manifest_declares_hassio_after_dependency(self) -> None:
        manifest = json.loads((CONED_CONNECT_DIR / "manifest.json").read_text(encoding="utf-8"))
        self.assertIn("hassio", manifest.get("after_dependencies", []))
        self.assertNotIn("hassio", manifest.get("dependencies", []))


if __name__ == "__main__":
    unittest.main()
