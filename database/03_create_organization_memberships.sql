
-- ============================================
-- Roomio Database
-- File: 03_create_organization_memberships.sql
-- Description: Create organization memberships
-- ============================================

CREATE TABLE IF NOT EXISTS organization_memberships (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Related User and Organization
    organization_id BIGINT NOT NULL,
    user_id BIGINT NOT NULL,

    -- Membership Information
    membership_role VARCHAR(30) NOT NULL DEFAULT 'ADMIN',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    -- Who assigned this admin?
    assigned_by BIGINT NOT NULL,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Primary Key
    CONSTRAINT pk_organization_memberships
        PRIMARY KEY (id),

    -- Organization Foreign Key
    CONSTRAINT fk_org_memberships_organization
        FOREIGN KEY (organization_id)
        REFERENCES organizations(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- User Foreign Key
    CONSTRAINT fk_org_memberships_user
        FOREIGN KEY (user_id)
        REFERENCES users(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Assigned By Foreign Key
    CONSTRAINT fk_org_memberships_assigned_by
        FOREIGN KEY (assigned_by)
        REFERENCES users(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Role Validation
    CONSTRAINT chk_org_memberships_role
        CHECK (membership_role IN ('ADMIN')),

    -- Prevent Duplicate Membership
    CONSTRAINT uq_org_memberships_user_org
        UNIQUE (organization_id, user_id)

);

-- Index for finding organizations of a user
CREATE INDEX IF NOT EXISTS idx_org_memberships_user_id
ON organization_memberships(user_id);
