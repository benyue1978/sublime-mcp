from scripts import build_release
from sublime_mcp_server.config import DEFAULT_CONFIG, resolve_server_config


class FakeSettings:
    def __init__(self, values):
        self._values = values

    def get(self, key, default=None):
        return self._values.get(key, default)


def test_resolve_server_config_returns_defaults() -> None:
    config = resolve_server_config(FakeSettings({}))

    assert config == DEFAULT_CONFIG


def test_resolve_server_config_applies_port_overrides() -> None:
    config = resolve_server_config(
        FakeSettings(
            {
                "bridge_host": "127.0.0.1",
                "bridge_port": 7001,
                "mcp_host": "127.0.0.1",
                "mcp_port": 7002,
            }
        )
    )

    assert config.bridge_port == 7001
    assert config.mcp_port == 7002


def test_package_metadata_requires_sublime_4171() -> None:
    assert build_release.package_metadata()["sublime_text"] == ">=4171"
