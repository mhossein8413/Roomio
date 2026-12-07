
import json

from django.core.serializers.json import DjangoJSONEncoder


def log_activity(
    *,
    cursor,
    actor_user_id,
    actor_role,
    action,
    entity_type,
    entity_id=None,
    organization_id=None,
    changes=None,
):
    """
    Insert an activity log using the current database cursor.

    This function must be called inside the same transaction
    as the business operation being audited.
    """

    if changes is None:
        changes = {}

    if not isinstance(changes, dict):
        raise ValueError("Activity changes must be a dictionary.")

    changes_json = json.dumps(
        changes,
        cls=DjangoJSONEncoder,
        ensure_ascii=False,
    )

    cursor.execute(
        """
        INSERT INTO public.activity_logs (
            actor_user_id,
            actor_role,
            action,
            entity_type,
            entity_id,
            organization_id,
            changes
        )
        VALUES (
            %s,
            %s,
            %s,
            %s,
            %s,
            %s,
            %s::jsonb
        )
        RETURNING id
        """,
        [
            actor_user_id,
            actor_role,
            action,
            entity_type,
            entity_id,
            organization_id,
            changes_json,
        ],
    )

    return cursor.fetchone()[0]
