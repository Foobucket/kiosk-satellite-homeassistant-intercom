"""Resolve a Companion notification entity to its actionable notify service."""
from homeassistant.helpers import entity_registry as er

# The Mobile App integration's registry and notification data keys. Importing
# its package merely for these constants loads its entire dependency tree.
MOBILE_APP = 'mobile_app'
ATTR_WEBHOOK_ID = 'webhook_id'
DATA_NOTIFY = 'notify'


def mobile_notify_target(hass, entity_id):
    """Return registry ID and matching legacy action, or None if unavailable.

    The notify entity's send_message action accepts only title and message. The
    Companion app's per-device action also supports actionable notification data.
    Match the registered action's target to the entry's webhook, rather than
    guessing an action name from the entity ID or device name.
    """
    entity = er.async_get(hass).async_get(entity_id)
    if not entity or entity.domain != 'notify' or entity.platform != MOBILE_APP or entity.disabled_by:
        return None
    entry = hass.config_entries.async_get_entry(entity.config_entry_id) if entity.config_entry_id else None
    if not entry or entry.domain != MOBILE_APP:
        return None
    webhook = entry.data.get(ATTR_WEBHOOK_ID)
    if not webhook:
        return None
    service = hass.data.get(MOBILE_APP, {}).get(DATA_NOTIFY)
    for action, target in getattr(service, 'registered_targets', {}).items():
        if action.startswith('mobile_app_') and target == webhook and hass.services.has_service('notify', action):
            return entity.id, action
    return None
