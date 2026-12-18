"""A button press sends the encoded payload through the relay and persists counters."""
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
)

from custom_components.ledup import DOMAIN
from custom_components.ledup.button import AD_HEADER
from custom_components.ledup.protocol import CATALOG, command_bytes, encode_payload

RELAY = 'kitchen_ledup_advertise'


async def test_press_sends_payload_and_persists_counters(hass, hass_storage):
    calls = async_mock_service(hass, 'esphome', RELAY)
    entry = MockConfigEntry(domain=DOMAIN, title='LEDUP wtrtd200f', unique_id='wtrtd200f',
                            data={'product': 'wtrtd200f', 'relay': RELAY})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    entity_id = er.async_get(hass).async_get_entity_id('button', DOMAIN, 'wtrtd200f_5')

    for _ in range(2):
        await hass.services.async_call('button', 'press', {'entity_id': entity_id}, blocking=True)

    # First send is the PROTOCOL.md worked example (packet 1, click 0), checked against the native encoder.
    second = encode_payload(command_bytes(CATALOG['wtrtd200f']['page'], 5, 1), 2)
    assert [call.data['adv'] for call in calls] == [
        list(AD_HEADER + bytes.fromhex('6db643645d16fb6d1a1cffbdaefab7aa')),
        list(AD_HEADER + second),
    ]
    assert hass_storage[DOMAIN]['data'] == {'packet': 3, 'click:wtrtd200f:5': 2}
