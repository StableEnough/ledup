import pytest
from pytest_homeassistant_custom_component.common import MockModule, mock_integration


@pytest.fixture(autouse=True)
def ledup_env(enable_custom_integrations, hass):
    # manifest depends on esphome; the real integration needs a device, the relay action is mocked per test.
    mock_integration(hass, MockModule('esphome'))
