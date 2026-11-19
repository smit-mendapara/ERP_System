import datetime
import decimal
import json
import uuid
from typing import Any, Dict, Optional, Sequence
from django.contrib.auth import get_user_model
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models
from .models import ActivityLog, ActionChoices, ModuleChoices

User = get_user_model()

SENSITIVE_FIELD_NAMES = {
    'password',
    'password1',
    'password2',
    'new_password',
    'old_password',
    'token',
    'raw_token',
    'invitation_token',
    'otp',
    'secret',
    'cookie',
    'cookies',
    'csrf',
    'csrftoken',
    'csrf_token',
    'sessionid',
    'authorization',
    'api_key',
    'private_key',
    'secret_key',
    'auth_token',
}


def get_client_ip(request) -> Optional[str]:
    """
    Extract the remote client IP address from request headers.
    """
    if not request:
        return None
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        # First IP in comma-separated proxy list is the original client IP
        ip = x_forwarded_for.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip or None


def sanitize_sensitive_data(val: Any) -> Any:
    """
    Recursively sanitize dictionaries and sequences to redact confidential information.
    """
    if isinstance(val, dict):
        cleaned = {}
        for k, v in val.items():
            if str(k).lower() in SENSITIVE_FIELD_NAMES:
                cleaned[k] = '[REDACTED]'
            else:
                cleaned[k] = sanitize_sensitive_data(v)
        return cleaned
    elif isinstance(val, (list, tuple, set)):
        return [sanitize_sensitive_data(item) for item in val]
    elif isinstance(val, (uuid.UUID, datetime.date, datetime.datetime, datetime.time, decimal.Decimal)):
        return str(val)
    elif isinstance(val, models.Model):
        return str(val)
    return val


def to_json_serializable(val: Any) -> Any:
    """
    Safely serialize any Python data structure to standard JSON-compatible types.
    """
    if val is None or isinstance(val, (bool, int, float, str)):
        return val
    if isinstance(val, (uuid.UUID, datetime.date, datetime.datetime, datetime.time, decimal.Decimal)):
        return str(val)
    if isinstance(val, models.Model):
        return str(val)
    if isinstance(val, dict):
        return {str(k): to_json_serializable(v) for k, v in val.items()}
    if isinstance(val, (list, tuple, set)):
        return [to_json_serializable(item) for item in val]
    try:
        # Fallback to DjangoJSONEncoder
        return json.loads(json.dumps(val, cls=DjangoJSONEncoder))
    except Exception:
        return str(val)


def compute_field_changes(
    old_instance: Any,
    new_data_or_instance: Any,
    fields_to_track: Sequence[str]
) -> Dict[str, Dict[str, Any]]:
    """
    Compute before/after differences between an existing instance and updated state.
    Only records fields that actually changed. Redacts sensitive fields automatically.
    """
    changes = {}

    for field in fields_to_track:
        # Get old value
        if hasattr(old_instance, field):
            old_val = getattr(old_instance, field)
        elif isinstance(old_instance, dict):
            old_val = old_instance.get(field)
        else:
            old_val = None

        # Get new value
        if hasattr(new_data_or_instance, field):
            new_val = getattr(new_data_or_instance, field)
        elif isinstance(new_data_or_instance, dict):
            new_val = new_data_or_instance.get(field)
        else:
            continue

        # Handle Model instances or choices
        if isinstance(old_val, models.Model):
            old_compare = str(old_val.pk)
            old_display = str(old_val)
        else:
            old_compare = old_val
            old_display = old_val

        if isinstance(new_val, models.Model):
            new_compare = str(new_val.pk)
            new_display = str(new_val)
        else:
            new_compare = new_val
            new_display = new_val

        if old_compare != new_compare:
            if field.lower() in SENSITIVE_FIELD_NAMES:
                changes[field] = {
                    'old': '[REDACTED]',
                    'new': '[REDACTED]'
                }
            else:
                changes[field] = {
                    'old': to_json_serializable(old_display),
                    'new': to_json_serializable(new_display)
                }

    return changes


def log_activity(
    *,
    actor: Optional[Any] = None,
    action: str,
    module: str,
    entity_type: str = "",
    entity_id: Any = "",
    entity_display: str = "",
    description: str = "",
    changes: Optional[Dict[str, Any]] = None,
    metadata: Optional[Dict[str, Any]] = None,
    request: Optional[Any] = None,
) -> ActivityLog:
    """
    Centralized service function to record an immutable ActivityLog entry.
    """
    # 1. Resolve actor from request if not explicitly provided
    if actor is None and request and hasattr(request, 'user'):
        actor = request.user

    # 2. Extract snapshot of actor details
    actor_instance = None
    actor_name = "System"
    actor_username = "system"

    if actor and getattr(actor, 'is_authenticated', False):
        actor_instance = actor
        actor_name = actor.get_full_name() or actor.username
        actor_username = actor.username
    elif isinstance(actor, str):
        actor_username = actor
        actor_name = actor

    # 3. Capture request metadata
    ip_address = get_client_ip(request)
    user_agent = ""
    if request:
        user_agent = request.META.get('HTTP_USER_AGENT', '')[:500]

    # 4. Clean and sanitize changes and metadata
    cleaned_changes = sanitize_sensitive_data(to_json_serializable(changes or {}))
    cleaned_metadata = sanitize_sensitive_data(to_json_serializable(metadata or {}))

    # 5. Format entity_id as string
    entity_id_str = str(entity_id) if entity_id is not None else ""

    # 6. Normalize action and module
    valid_action = action if action in ActionChoices.values else ActionChoices.OTHER
    valid_module = module if module in ModuleChoices.values else ModuleChoices.AUTH

    # 7. Persist immutable record
    log_entry = ActivityLog.objects.create(
        actor=actor_instance,
        actor_name=actor_name,
        actor_username=actor_username,
        action=valid_action,
        module=valid_module,
        entity_type=entity_type or "",
        entity_id=entity_id_str,
        entity_display=entity_display or "",
        description=description or "",
        changes=cleaned_changes,
        metadata=cleaned_metadata,
        ip_address=ip_address,
        user_agent=user_agent,
    )

    return log_entry
