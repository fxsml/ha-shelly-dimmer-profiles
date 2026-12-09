"""Shelly Dimmer Profiles: time-based brightness, ramps and pre-set brightness."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import (
    CONF_RAMP,
    CONF_RAMP_DURATION,
    CONF_RAMP_DURATION_LEGACY,
    CONF_RESUME,
    CONF_RESUME_LEGACY,
    SUBENTRY_SLOT,
)
from .controller import ProfileController

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.SWITCH]

type ProfileConfigEntry = ConfigEntry[ProfileController]


async def async_setup_entry(hass: HomeAssistant, entry: ProfileConfigEntry) -> bool:
    """Set up a dimmer profile."""
    controller = ProfileController(hass, entry)
    await controller.async_setup()
    entry.runtime_data = controller
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def async_migrate_entry(hass: HomeAssistant, entry: ProfileConfigEntry) -> bool:
    """Migrate older config entries."""
    if entry.version > 1:
        return False
    if entry.minor_version < 2:
        # 1.2: ramp duration and pause time in seconds instead of minutes.
        for subentry in list(entry.subentries.values()):
            if subentry.subentry_type != SUBENTRY_SLOT:
                continue
            ramp = dict(subentry.data.get(CONF_RAMP) or {})
            changed = False
            for legacy, key in (
                (CONF_RAMP_DURATION_LEGACY, CONF_RAMP_DURATION),
                (CONF_RESUME_LEGACY, CONF_RESUME),
            ):
                if legacy in ramp:
                    ramp[key] = round(float(ramp.pop(legacy)) * 60)
                    changed = True
            if not changed:
                continue
            hass.config_entries.async_update_subentry(
                entry, subentry, data={**subentry.data, CONF_RAMP: ramp}
            )
        hass.config_entries.async_update_entry(entry, minor_version=2)
    return True


async def _async_reload(hass: HomeAssistant, entry: ProfileConfigEntry) -> None:
    """Reload when time slots change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ProfileConfigEntry) -> bool:
    """Unload a dimmer profile."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.async_shutdown()
    return unloaded
