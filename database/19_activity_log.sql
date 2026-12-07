BEGIN;

CREATE TABLE IF NOT EXISTS public.activity_logs (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- User who performed the action
    actor_user_id BIGINT NOT NULL,

    -- User role at the time of the action
    actor_role VARCHAR(30) NOT NULL,

    -- Activity information
    action VARCHAR(60) NOT NULL,
    entity_type VARCHAR(40) NOT NULL,
    entity_id BIGINT NULL,

    -- Related organization
    organization_id BIGINT NULL,

    -- Before/after changes
    changes JSONB NOT NULL DEFAULT '{}'::jsonb,

    -- Timestamp
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Constraints
    CONSTRAINT pk_activity_logs
        PRIMARY KEY (id),

    CONSTRAINT fk_activity_logs_actor
        FOREIGN KEY (actor_user_id)
        REFERENCES public.users(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    CONSTRAINT fk_activity_logs_organization
        FOREIGN KEY (organization_id)
        REFERENCES public.organizations(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    CONSTRAINT chk_activity_logs_actor_role
        CHECK (
            actor_role IN (
                'SUPER_ADMIN',
                'ORGANIZATION_ADMIN',
                'STUDENT'
            )
        ),

    CONSTRAINT chk_activity_logs_action
        CHECK (TRIM(action) <> ''),

    CONSTRAINT chk_activity_logs_entity_type
        CHECK (TRIM(entity_type) <> ''),

    CONSTRAINT chk_activity_logs_changes
        CHECK (jsonb_typeof(changes) = 'object')

);


-- Index for recent activities
CREATE INDEX IF NOT EXISTS idx_activity_logs_created_at
ON public.activity_logs (created_at DESC, id DESC);


-- Index for activities performed by a user
CREATE INDEX IF NOT EXISTS idx_activity_logs_actor
ON public.activity_logs (actor_user_id, created_at DESC);


-- Index for organization-related activities
CREATE INDEX IF NOT EXISTS idx_activity_logs_organization
ON public.activity_logs (organization_id, created_at DESC);


-- Index for filtering by activity type
CREATE INDEX IF NOT EXISTS idx_activity_logs_action
ON public.activity_logs (action, created_at DESC);


COMMIT;