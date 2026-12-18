"""Config and probe flows against a mocked ESPHome relay action."""
from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.ledup import DOMAIN
from custom_components.ledup.protocol import CATALOG

RELAY = 'kitchen_ledup_advertise'


async def _start(hass, **user_input):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={'source': SOURCE_USER})
    if user_input:
        result = await hass.config_entries.flow.async_configure(result['flow_id'], user_input)
    return result


async def _next(hass, result, step):
    return await hass.config_entries.flow.async_configure(result['flow_id'], {'next_step_id': step})


async def test_no_relays_aborts(hass):
    async_mock_service(hass, 'esphome', 'kitchen_other_action')
    result = await _start(hass)
    assert result['type'] is FlowResultType.ABORT
    assert result['reason'] == 'no_relays'


async def test_create_duplicate_and_unload(hass):
    async_mock_service(hass, 'esphome', RELAY)
    async_mock_service(hass, 'esphome', 'kitchen_other_action')
    result = await _start(hass)
    assert result['type'] is FlowResultType.FORM
    relay = next(value for key, value in result['data_schema'].schema.items() if key == 'relay')
    assert relay.config['options'] == [RELAY]

    result = await hass.config_entries.flow.async_configure(result['flow_id'], {'product': 'wtrtd200f', 'relay': RELAY})
    assert result['type'] is FlowResultType.CREATE_ENTRY
    assert result['data'] == {'product': 'wtrtd200f', 'relay': RELAY}
    entry = result['result']
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED

    result = await _start(hass, product='wtrtd200f', relay=RELAY)
    assert result['type'] is FlowResultType.ABORT
    assert result['reason'] == 'already_configured'

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_probe_found_creates_entry_for_current_product(hass):
    calls = async_mock_service(hass, 'esphome', RELAY)
    result = await _start(hass, product='find', relay=RELAY)
    assert result['type'] is FlowResultType.MENU
    assert result['description_placeholders']['product'] == 'wtrtd200f'

    result = await _next(hass, result, 'probe_next')
    assert result['description_placeholders']['product'] == 'ptr043f'

    result = await _next(hass, result, 'probe_found')
    assert result['type'] is FlowResultType.CREATE_ENTRY
    assert result['data'] == {'product': 'ptr043f', 'relay': RELAY}
    assert len(calls) == 2
    await hass.async_block_till_done()


async def test_probe_exhausted_aborts(hass):
    calls = async_mock_service(hass, 'esphome', RELAY)
    result = await _start(hass, product='find', relay=RELAY)
    for _ in range(len(CATALOG) - 1):
        result = await _next(hass, result, 'probe_next')
        assert result['type'] is FlowResultType.MENU
    result = await _next(hass, result, 'probe_next')
    assert result['type'] is FlowResultType.ABORT
    assert result['reason'] == 'not_found'
    assert len(calls) == len(CATALOG)
