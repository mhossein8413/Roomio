
-- ============================================
-- Roomio Database
-- File: 01_create_users.sql
-- Description: Create users table
-- ============================================

CREATE TABLE IF NOT EXISTS users (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Basic Information
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,

    -- Authentication Information
    email VARCHAR(254) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,

    -- User Permissions and Status
    is_super_admin BOOLEAN NOT NULL DEFAULT FALSE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    -- Verification Information
    email_verified_at TIMESTAMPTZ NULL,

    -- Login Information
    last_login_at TIMESTAMPTZ NULL,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Constraints
    CONSTRAINT pk_users PRIMARY KEY (id),

    CONSTRAINT chk_users_first_name
        CHECK (TRIM(first_name) <> ''),

    CONSTRAINT chk_users_last_name
        CHECK (TRIM(last_name) <> ''),

    CONSTRAINT chk_users_email
        CHECK (TRIM(email) <> ''),

    CONSTRAINT chk_users_password_hash
        CHECK (TRIM(password_hash) <> '')

);

-- Email must be unique regardless of letter case
CREATE UNIQUE INDEX IF NOT EXISTS uq_users_email
ON users (LOWER(TRIM(email)));


BEGIN;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM public.student_registry
        WHERE user_id IS NULL
    ) THEN
        RAISE EXCEPTION
        'Some student registry records have no linked user.';
    END IF;
END;
$$;


ALTER TABLE public.student_registry
    DROP CONSTRAINT IF EXISTS chk_student_registry_claim;


ALTER TABLE public.student_registry
    ALTER COLUMN user_id SET NOT NULL;


ALTER TABLE public.student_registry
    ADD CONSTRAINT chk_student_registry_claim
    CHECK (
        user_id IS NOT NULL
        AND (
            (
                verification_status = 'PENDING'
                AND claimed_at IS NULL
            )
            OR
            (
                verification_status = 'VERIFIED'
                AND claimed_at IS NOT NULL
            )
            OR
            verification_status = 'REVOKED'
        )
    );


COMMIT;

-- ============================================
-- Roomio Database
-- File: 02_create_organizations.sql
-- Description: Create organizations table
-- ============================================

CREATE TABLE IF NOT EXISTS organizations (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Organization Information
    name VARCHAR(150) NOT NULL,
    organization_type VARCHAR(30) NOT NULL,
    description TEXT,

    -- Contact Information
    contact_phone VARCHAR(20),
    contact_email VARCHAR(254),
    address TEXT,

    -- Status
    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    -- Creator (Super Admin)
    created_by BIGINT NOT NULL,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Constraints
    CONSTRAINT pk_organizations
        PRIMARY KEY (id),

    CONSTRAINT fk_organizations_created_by
        FOREIGN KEY (created_by)
        REFERENCES users(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    CONSTRAINT chk_organizations_name
        CHECK (TRIM(name) <> ''),

    CONSTRAINT chk_organizations_type
        CHECK (
            organization_type IN (
                'UNIVERSITY',
                'PRIVATE_OPERATOR',
                'INDIVIDUAL_OWNER'
            )
        ),

    CONSTRAINT chk_organizations_phone
        CHECK (
            contact_phone IS NULL
            OR TRIM(contact_phone) <> ''
        ),

    CONSTRAINT chk_organizations_email
        CHECK (
            contact_email IS NULL
            OR TRIM(contact_email) <> ''
        )
);

BEGIN;

-- Remove the temporary test account
DELETE FROM public.users
WHERE email = 'login.test@roomio.local';


-- Make sure no old user records remain
-- The previously inspected record was only the temporary test account.
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM public.users) THEN
        RAISE EXCEPTION
        'Users table contains other records. Review them before migration.';
    END IF;
END;
$$;


-- Add username, role and password-change flag
ALTER TABLE public.users
    ADD COLUMN IF NOT EXISTS username VARCHAR(80),
    ADD COLUMN IF NOT EXISTS role VARCHAR(30),
    ADD COLUMN IF NOT EXISTS must_change_password BOOLEAN
        NOT NULL DEFAULT FALSE;


-- Username and role are required for every account
ALTER TABLE public.users
    ALTER COLUMN username SET NOT NULL,
    ALTER COLUMN role SET NOT NULL;


-- Username validation
ALTER TABLE public.users
    ADD CONSTRAINT chk_users_username
    CHECK (TRIM(username) <> '');


-- Role validation
ALTER TABLE public.users
    ADD CONSTRAINT chk_users_role
    CHECK (
        role IN (
            'SUPER_ADMIN',
            'ORGANIZATION_ADMIN',
            'STUDENT'
        )
    );


-- Globally unique usernames
CREATE UNIQUE INDEX uq_users_username
ON public.users (LOWER(TRIM(username)));


COMMIT;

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

-- ============================================
-- Roomio Database
-- File: 04_create_student_registry.sql
-- Description: Create student registry table
-- ============================================

CREATE TABLE IF NOT EXISTS student_registry (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Organization
    organization_id BIGINT NOT NULL,

    -- Student Information
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    student_number VARCHAR(50) NOT NULL,
    national_id_hash CHAR(64) NOT NULL,
    phone_number VARCHAR(20) NOT NULL,
    student_email VARCHAR(254) NOT NULL,

    -- Linked User Account
    user_id BIGINT NULL,

    -- Verification
    verification_status VARCHAR(20)
        NOT NULL DEFAULT 'PENDING',

    -- Registration Information
    created_by BIGINT NOT NULL,
    claimed_at TIMESTAMPTZ NULL,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Primary Key
    CONSTRAINT pk_student_registry
        PRIMARY KEY (id),

    -- Organization Foreign Key
    CONSTRAINT fk_student_registry_organization
        FOREIGN KEY (organization_id)
        REFERENCES organizations(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- User Foreign Key
    CONSTRAINT fk_student_registry_user
        FOREIGN KEY (user_id)
        REFERENCES users(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Creator Foreign Key
    CONSTRAINT fk_student_registry_created_by
        FOREIGN KEY (created_by)
        REFERENCES users(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Verification Status
    CONSTRAINT chk_student_registry_status
        CHECK (
            verification_status IN (
                'PENDING',
                'VERIFIED',
                'REVOKED'
            )
        ),

    -- Valid Registration State
    CONSTRAINT chk_student_registry_claim
        CHECK (
            (
                verification_status = 'PENDING'
                AND user_id IS NULL
                AND claimed_at IS NULL
            )
            OR
            (
                verification_status = 'VERIFIED'
                AND user_id IS NOT NULL
                AND claimed_at IS NOT NULL
            )
            OR
            (
                verification_status = 'REVOKED'
            )
        ),

    -- Required Text Validation
    CONSTRAINT chk_student_registry_first_name
        CHECK (TRIM(first_name) <> ''),

    CONSTRAINT chk_student_registry_last_name
        CHECK (TRIM(last_name) <> ''),

    CONSTRAINT chk_student_registry_student_number
        CHECK (TRIM(student_number) <> ''),

    CONSTRAINT chk_student_registry_phone
        CHECK (TRIM(phone_number) <> ''),

    CONSTRAINT chk_student_registry_email
        CHECK (TRIM(student_email) <> ''),

    CONSTRAINT chk_student_registry_national_hash
        CHECK (national_id_hash ~ '^[0-9a-f]{64}$'),

    -- Unique Student Per Organization
    CONSTRAINT uq_student_registry_org_number
        UNIQUE (organization_id, student_number),

    CONSTRAINT uq_student_registry_org_national_id
        UNIQUE (organization_id, national_id_hash),

    CONSTRAINT uq_student_registry_org_user
        UNIQUE (organization_id, user_id)

);

-- Case-insensitive unique student email per organization
CREATE UNIQUE INDEX IF NOT EXISTS uq_student_registry_org_email
ON student_registry (
    organization_id,
    LOWER(TRIM(student_email))
);

-- Index for admin-created records
CREATE INDEX IF NOT EXISTS idx_student_registry_created_by
ON student_registry(created_by);

-- ============================================
-- Roomio Database
-- File: 05_create_student_profiles.sql
-- Description: Create student profiles table
-- ============================================

CREATE TABLE IF NOT EXISTS student_profiles (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Related User
    user_id BIGINT NOT NULL,

    -- Personal Information
    father_name VARCHAR(100),
    birth_date DATE,
    sibling_count SMALLINT,

    -- Profile Image
    profile_image VARCHAR(500),

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Primary Key
    CONSTRAINT pk_student_profiles
        PRIMARY KEY (id),

    -- User Relationship
    CONSTRAINT fk_student_profiles_user
        FOREIGN KEY (user_id)
        REFERENCES users(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- One Profile Per User
    CONSTRAINT uq_student_profiles_user
        UNIQUE (user_id),

    -- Validation
    CONSTRAINT chk_student_profiles_siblings
        CHECK (
            sibling_count IS NULL
            OR sibling_count >= 0
        ),

    CONSTRAINT chk_student_profiles_father_name
        CHECK (
            father_name IS NULL
            OR TRIM(father_name) <> ''
        )

);

-- ============================================
-- Roomio Database
-- File: 06_create_lifestyle_profiles.sql
-- Description: Create lifestyle profiles table
-- ============================================

CREATE TABLE IF NOT EXISTS lifestyle_profiles (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Related Student Profile
    student_profile_id BIGINT NOT NULL,

    -- Lifestyle Information
    sleep_schedule VARCHAR(30),
    cleanliness_sensitivity SMALLINT,
    noise_tolerance SMALLINT,
    study_habits VARCHAR(100),
    social_level SMALLINT,
    guest_policy VARCHAR(100),
    smoking_habit VARCHAR(20),

    -- Multiple Values
    sensitivities JSONB NOT NULL DEFAULT '[]'::jsonb,
    interests JSONB NOT NULL DEFAULT '[]'::jsonb,

    -- Profile Completion
    is_completed BOOLEAN NOT NULL DEFAULT FALSE,
    completed_at TIMESTAMPTZ NULL,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Primary Key
    CONSTRAINT pk_lifestyle_profiles
        PRIMARY KEY (id),

    -- Student Profile Relationship
    CONSTRAINT fk_lifestyle_profiles_student
        FOREIGN KEY (student_profile_id)
        REFERENCES student_profiles(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- One Lifestyle Profile Per Student
    CONSTRAINT uq_lifestyle_profiles_student
        UNIQUE (student_profile_id),

    -- Sleep Schedule Validation
    CONSTRAINT chk_lifestyle_sleep_schedule
        CHECK (
            sleep_schedule IS NULL
            OR sleep_schedule IN (
                'EARLY_SLEEPER',
                'NORMAL',
                'NIGHT_OWL'
            )
        ),

    -- Numeric Range Validation
    CONSTRAINT chk_lifestyle_cleanliness
        CHECK (
            cleanliness_sensitivity IS NULL
            OR cleanliness_sensitivity BETWEEN 1 AND 5
        ),

    CONSTRAINT chk_lifestyle_noise
        CHECK (
            noise_tolerance IS NULL
            OR noise_tolerance BETWEEN 1 AND 5
        ),

    CONSTRAINT chk_lifestyle_social
        CHECK (
            social_level IS NULL
            OR social_level BETWEEN 1 AND 5
        ),

    -- Smoking Habit Validation
    CONSTRAINT chk_lifestyle_smoking
        CHECK (
            smoking_habit IS NULL
            OR smoking_habit IN (
                'NONE',
                'CIGARETTE',
                'HOOKAH',
                'BOTH'
            )
        ),

    -- JSONB Validation
    CONSTRAINT chk_lifestyle_sensitivities
        CHECK (
            jsonb_typeof(sensitivities) = 'array'
        ),

    CONSTRAINT chk_lifestyle_interests
        CHECK (
            jsonb_typeof(interests) = 'array'
        ),

    -- Completion Validation
    CONSTRAINT chk_lifestyle_completion
        CHECK (
            (
                is_completed = FALSE
                AND completed_at IS NULL
            )
            OR
            (
                is_completed = TRUE
                AND completed_at IS NOT NULL
                AND sleep_schedule IS NOT NULL
                AND cleanliness_sensitivity IS NOT NULL
                AND noise_tolerance IS NOT NULL
                AND study_habits IS NOT NULL
                AND social_level IS NOT NULL
                AND guest_policy IS NOT NULL
                AND smoking_habit IS NOT NULL
            )
        )

);


-- ============================================
-- Roomio Database
-- File: 07_create_blocks.sql
-- Description: Create blocks table
-- ============================================

CREATE TABLE IF NOT EXISTS blocks (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Organization Relationship
    organization_id BIGINT NOT NULL,

    -- Block Information
    name VARCHAR(100) NOT NULL,
    description TEXT,

    -- Status
    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    -- Creator
    created_by BIGINT NOT NULL,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Primary Key
    CONSTRAINT pk_blocks
        PRIMARY KEY (id),

    -- Organization Foreign Key
    CONSTRAINT fk_blocks_organization
        FOREIGN KEY (organization_id)
        REFERENCES organizations(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Creator Foreign Key
    CONSTRAINT fk_blocks_created_by
        FOREIGN KEY (created_by)
        REFERENCES users(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Name Validation
    CONSTRAINT chk_blocks_name
        CHECK (TRIM(name) <> '')

);

-- Unique block name within each organization
CREATE UNIQUE INDEX IF NOT EXISTS uq_blocks_org_name
ON blocks (
    organization_id,
    LOWER(TRIM(name))
);

-- ============================================
-- Roomio Database
-- File: 08_create_rooms.sql
-- Description: Create rooms table
-- ============================================

CREATE TABLE IF NOT EXISTS rooms (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Block Relationship
    block_id BIGINT NOT NULL,

    -- Room Information
    room_number VARCHAR(20) NOT NULL,
    floor_number SMALLINT,
    description TEXT,

    -- Status
    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    -- Creator
    created_by BIGINT NOT NULL,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Primary Key
    CONSTRAINT pk_rooms
        PRIMARY KEY (id),

    -- Block Foreign Key
    CONSTRAINT fk_rooms_block
        FOREIGN KEY (block_id)
        REFERENCES blocks(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Creator Foreign Key
    CONSTRAINT fk_rooms_created_by
        FOREIGN KEY (created_by)
        REFERENCES users(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Room Number Validation
    CONSTRAINT chk_rooms_room_number
        CHECK (TRIM(room_number) <> '')

);

-- Unique room number within each block
CREATE UNIQUE INDEX IF NOT EXISTS uq_rooms_block_number
ON rooms (
    block_id,
    LOWER(TRIM(room_number))
);

-- ============================================
-- Roomio Database
-- File: 09_create_beds.sql
-- Description: Create beds table
-- ============================================

CREATE TABLE IF NOT EXISTS beds (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Room Relationship
    room_id BIGINT NOT NULL,

    -- Bed Information
    bed_number VARCHAR(20) NOT NULL,
    description TEXT,

    -- Status
    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    -- Creator
    created_by BIGINT NOT NULL,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Primary Key
    CONSTRAINT pk_beds
        PRIMARY KEY (id),

    -- Room Foreign Key
    CONSTRAINT fk_beds_room
        FOREIGN KEY (room_id)
        REFERENCES rooms(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Creator Foreign Key
    CONSTRAINT fk_beds_created_by
        FOREIGN KEY (created_by)
        REFERENCES users(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Bed Number Validation
    CONSTRAINT chk_beds_number
        CHECK (TRIM(bed_number) <> '')

);

-- Unique bed number within each room
CREATE UNIQUE INDEX IF NOT EXISTS uq_beds_room_number
ON beds (
    room_id,
    LOWER(TRIM(bed_number))
);

-- Index for finding beds in a room
CREATE INDEX IF NOT EXISTS idx_beds_room_id
ON beds(room_id);

-- ============================================
-- Roomio Database
-- File: 10_create_amenities.sql
-- Description: Create amenities table
-- ============================================

CREATE TABLE IF NOT EXISTS amenities (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Amenity Information
    code VARCHAR(50) NOT NULL,
    name VARCHAR(100) NOT NULL,
    description TEXT,

    -- Status
    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Primary Key
    CONSTRAINT pk_amenities
        PRIMARY KEY (id),

    -- Unique Amenity Code
    CONSTRAINT uq_amenities_code
        UNIQUE (code),

    -- Code Validation
    CONSTRAINT chk_amenities_code
        CHECK (code ~ '^[A-Z][A-Z0-9_]*$'),

    -- Name Validation
    CONSTRAINT chk_amenities_name
        CHECK (TRIM(name) <> '')

);

-- ============================================
-- Roomio Database
-- File: 11_create_room_amenities.sql
-- Description: Create room amenities table
-- ============================================

CREATE TABLE IF NOT EXISTS room_amenities (

    -- Room Relationship
    room_id BIGINT NOT NULL,

    -- Amenity Relationship
    amenity_id BIGINT NOT NULL,

    -- User who assigned the amenity
    created_by BIGINT NOT NULL,

    -- Timestamp
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Composite Primary Key
    CONSTRAINT pk_room_amenities
        PRIMARY KEY (room_id, amenity_id),

    -- Room Foreign Key
    CONSTRAINT fk_room_amenities_room
        FOREIGN KEY (room_id)
        REFERENCES rooms(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Amenity Foreign Key
    CONSTRAINT fk_room_amenities_amenity
        FOREIGN KEY (amenity_id)
        REFERENCES amenities(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Creator Foreign Key
    CONSTRAINT fk_room_amenities_created_by
        FOREIGN KEY (created_by)
        REFERENCES users(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT

);

-- Index for finding rooms that have a specific amenity
CREATE INDEX IF NOT EXISTS idx_room_amenities_amenity_id
ON room_amenities(amenity_id);

-- ============================================
-- Roomio Database
-- File: 12_create_bed_reservations.sql
-- Description: Create bed reservations table
-- ============================================

-- Required for exclusion constraints
CREATE EXTENSION IF NOT EXISTS btree_gist;


CREATE TABLE IF NOT EXISTS bed_reservations (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Student and Bed Relationships
    student_profile_id BIGINT NOT NULL,
    bed_id BIGINT NOT NULL,

    -- Reservation Period
    start_date DATE NOT NULL,
    end_date DATE NULL,

    -- Reservation Status
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING',

    -- Review Information
    reviewed_by BIGINT NULL,
    reviewed_at TIMESTAMPTZ NULL,
    decision_note TEXT,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,


    -- Primary Key
    CONSTRAINT pk_bed_reservations
        PRIMARY KEY (id),


    -- Student Profile Foreign Key
    CONSTRAINT fk_bed_reservations_student
        FOREIGN KEY (student_profile_id)
        REFERENCES student_profiles(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,


    -- Bed Foreign Key
    CONSTRAINT fk_bed_reservations_bed
        FOREIGN KEY (bed_id)
        REFERENCES beds(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,


    -- Reviewer Foreign Key
    CONSTRAINT fk_bed_reservations_reviewer
        FOREIGN KEY (reviewed_by)
        REFERENCES users(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,


    -- Status Validation
    CONSTRAINT chk_bed_reservations_status
        CHECK (
            status IN (
                'PENDING',
                'APPROVED',
                'REJECTED',
                'CANCELLED',
                'COMPLETED'
            )
        ),


    -- Date Validation
    CONSTRAINT chk_bed_reservations_dates
        CHECK (
            end_date IS NULL
            OR end_date > start_date
        ),


    -- Reviewer and Review Date Must Both Be NULL or NOT NULL
    CONSTRAINT chk_bed_reservations_review_pair
        CHECK (
            (reviewed_by IS NULL AND reviewed_at IS NULL)
            OR
            (reviewed_by IS NOT NULL AND reviewed_at IS NOT NULL)
        ),


    -- Reviewed Status Validation
    CONSTRAINT chk_bed_reservations_review_status
        CHECK (
            status NOT IN (
                'APPROVED',
                'REJECTED',
                'COMPLETED'
            )
            OR
            (
                reviewed_by IS NOT NULL
                AND reviewed_at IS NOT NULL
            )
        ),


    -- Completed Reservation Must Have End Date
    CONSTRAINT chk_bed_reservations_completed
        CHECK (
            status <> 'COMPLETED'
            OR end_date IS NOT NULL
        ),


    -- Pending Reservations Cannot Be Reviewed
    CONSTRAINT chk_bed_reservations_pending
        CHECK (
            status <> 'PENDING'
            OR (
                reviewed_by IS NULL
                AND reviewed_at IS NULL
            )
        )

);


-- Prevent overlapping approved reservations for the same bed
ALTER TABLE bed_reservations
ADD CONSTRAINT ex_bed_reservations_bed_period
EXCLUDE USING GIST (
    bed_id WITH =,
    daterange(start_date, end_date, '[)') WITH &&
)
WHERE (
    status IN ('APPROVED', 'COMPLETED')
);


-- Prevent overlapping approved reservations for the same student
ALTER TABLE bed_reservations
ADD CONSTRAINT ex_bed_reservations_student_period
EXCLUDE USING GIST (
    student_profile_id WITH =,
    daterange(start_date, end_date, '[)') WITH &&
)
WHERE (
    status IN ('APPROVED', 'COMPLETED')
);


-- Indexes
CREATE INDEX IF NOT EXISTS idx_bed_reservations_student
ON bed_reservations(student_profile_id);

CREATE INDEX IF NOT EXISTS idx_bed_reservations_bed
ON bed_reservations(bed_id);

CREATE INDEX IF NOT EXISTS idx_bed_reservations_status
ON bed_reservations(status);


-- ============================================
-- Roomio Database
-- File: 13_create_relocation_requests.sql
-- Description: Create relocation requests table
-- ============================================

CREATE TABLE IF NOT EXISTS relocation_requests (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Current Reservation
    current_reservation_id BIGINT NOT NULL,

    -- Requested Destination
    requested_bed_id BIGINT NULL,
    requested_move_date DATE NULL,

    -- Request Information
    reason TEXT NOT NULL,

    -- Request Status
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING',

    -- Review Information
    reviewed_by BIGINT NULL,
    reviewed_at TIMESTAMPTZ NULL,
    decision_note TEXT,

    -- New Reservation After Approval
    resulting_reservation_id BIGINT NULL,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Primary Key
    CONSTRAINT pk_relocation_requests
        PRIMARY KEY (id),

    -- Current Reservation Foreign Key
    CONSTRAINT fk_relocation_current_reservation
        FOREIGN KEY (current_reservation_id)
        REFERENCES bed_reservations(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Requested Bed Foreign Key
    CONSTRAINT fk_relocation_requested_bed
        FOREIGN KEY (requested_bed_id)
        REFERENCES beds(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Reviewer Foreign Key
    CONSTRAINT fk_relocation_reviewed_by
        FOREIGN KEY (reviewed_by)
        REFERENCES users(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Resulting Reservation Foreign Key
    CONSTRAINT fk_relocation_resulting_reservation
        FOREIGN KEY (resulting_reservation_id)
        REFERENCES bed_reservations(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Status Validation
    CONSTRAINT chk_relocation_status
        CHECK (
            status IN (
                'PENDING',
                'APPROVED',
                'REJECTED',
                'CANCELLED'
            )
        ),

    -- Reason Validation
    CONSTRAINT chk_relocation_reason
        CHECK (TRIM(reason) <> ''),

    -- Review Information Validation
    CONSTRAINT chk_relocation_review_pair
        CHECK (
            (reviewed_by IS NULL AND reviewed_at IS NULL)
            OR
            (reviewed_by IS NOT NULL AND reviewed_at IS NOT NULL)
        ),

    -- Approved and Rejected Requests Must Be Reviewed
    CONSTRAINT chk_relocation_review_status
        CHECK (
            status NOT IN ('APPROVED', 'REJECTED')
            OR (
                reviewed_by IS NOT NULL
                AND reviewed_at IS NOT NULL
            )
        ),

    -- Resulting Reservation Validation
    CONSTRAINT chk_relocation_result
        CHECK (
            (
                status = 'APPROVED'
                AND resulting_reservation_id IS NOT NULL
            )
            OR
            (
                status <> 'APPROVED'
                AND resulting_reservation_id IS NULL
            )
        ),

    -- Prevent Linking the Same Reservation
    CONSTRAINT chk_relocation_different_reservations
        CHECK (
            resulting_reservation_id IS NULL
            OR resulting_reservation_id <> current_reservation_id
        )

);

-- Index for finding requests by current reservation
CREATE INDEX IF NOT EXISTS idx_relocation_current_reservation
ON relocation_requests(current_reservation_id);

-- Index for finding requests by requested bed
CREATE INDEX IF NOT EXISTS idx_relocation_requested_bed
ON relocation_requests(requested_bed_id);

-- Index for filtering requests by status
CREATE INDEX IF NOT EXISTS idx_relocation_status
ON relocation_requests(status);

-- Only one pending relocation request per current reservation
CREATE UNIQUE INDEX IF NOT EXISTS uq_relocation_pending_reservation
ON relocation_requests(current_reservation_id)
WHERE status = 'PENDING';

-- ============================================
-- Roomio Database
-- File: 14_create_student_reviews.sql
-- Description: Create student reviews table
-- ============================================

CREATE TABLE IF NOT EXISTS student_reviews (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Reviewer and Reviewed Reservations
    reviewer_reservation_id BIGINT NOT NULL,
    reviewed_reservation_id BIGINT NOT NULL,

    -- Review Information
    rating SMALLINT NOT NULL,
    comment TEXT,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Primary Key
    CONSTRAINT pk_student_reviews
        PRIMARY KEY (id),

    -- Reviewer Reservation Foreign Key
    CONSTRAINT fk_student_reviews_reviewer
        FOREIGN KEY (reviewer_reservation_id)
        REFERENCES bed_reservations(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Reviewed Reservation Foreign Key
    CONSTRAINT fk_student_reviews_reviewed
        FOREIGN KEY (reviewed_reservation_id)
        REFERENCES bed_reservations(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Rating Validation
    CONSTRAINT chk_student_reviews_rating
        CHECK (rating BETWEEN 1 AND 5),

    -- Prevent Same Reservation Review
    CONSTRAINT chk_student_reviews_different_reservations
        CHECK (
            reviewer_reservation_id <> reviewed_reservation_id
        ),

    -- Prevent Duplicate Review for the Same Stay Pair
    CONSTRAINT uq_student_reviews_reservation_pair
        UNIQUE (
            reviewer_reservation_id,
            reviewed_reservation_id
        ),

    -- Comment Validation
    CONSTRAINT chk_student_reviews_comment
        CHECK (
            comment IS NULL
            OR TRIM(comment) <> ''
        )

);

-- Index for finding reviews received by a reservation
CREATE INDEX IF NOT EXISTS idx_student_reviews_reviewed
ON student_reviews(reviewed_reservation_id);


-- ============================================
-- Roomio Database
-- File: 15_create_room_reviews.sql
-- Description: Create room reviews table
-- ============================================

CREATE TABLE IF NOT EXISTS room_reviews (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Related Reservation
    reservation_id BIGINT NOT NULL,

    -- Review Information
    rating SMALLINT NOT NULL,
    comment TEXT,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Primary Key
    CONSTRAINT pk_room_reviews
        PRIMARY KEY (id),

    -- Reservation Foreign Key
    CONSTRAINT fk_room_reviews_reservation
        FOREIGN KEY (reservation_id)
        REFERENCES bed_reservations(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- One Room Review Per Reservation
    CONSTRAINT uq_room_reviews_reservation
        UNIQUE (reservation_id),

    -- Rating Validation
    CONSTRAINT chk_room_reviews_rating
        CHECK (rating BETWEEN 1 AND 5),

    -- Comment Validation
    CONSTRAINT chk_room_reviews_comment
        CHECK (
            comment IS NULL
            OR TRIM(comment) <> ''
        )

);

-- ============================================
-- Roomio Database
-- File: 16_create_room_conversations.sql
-- Description: Create room conversations table
-- ============================================

CREATE TABLE IF NOT EXISTS room_conversations (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Room Relationship
    room_id BIGINT NOT NULL,

    -- Conversation Period
    started_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ended_at TIMESTAMPTZ NULL,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Primary Key
    CONSTRAINT pk_room_conversations
        PRIMARY KEY (id),

    -- Room Foreign Key
    CONSTRAINT fk_room_conversations_room
        FOREIGN KEY (room_id)
        REFERENCES rooms(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Date Validation
    CONSTRAINT chk_room_conversations_dates
        CHECK (
            ended_at IS NULL
            OR ended_at >= started_at
        )

);

-- Only one active conversation per room
CREATE UNIQUE INDEX IF NOT EXISTS uq_room_conversations_active_room
ON room_conversations(room_id)
WHERE ended_at IS NULL;

-- Index for retrieving conversations of a room
CREATE INDEX IF NOT EXISTS idx_room_conversations_room_created
ON room_conversations(room_id, created_at DESC);

-- ============================================
-- Roomio Database
-- File: 17_create_messages.sql
-- Description: Create messages table
-- ============================================

CREATE TABLE IF NOT EXISTS messages (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Conversation Relationship
    conversation_id BIGINT NOT NULL,

    -- Sender Relationship
    sender_user_id BIGINT NOT NULL,

    -- Message Content
    content TEXT NOT NULL,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Primary Key
    CONSTRAINT pk_messages
        PRIMARY KEY (id),

    -- Conversation Foreign Key
    CONSTRAINT fk_messages_conversation
        FOREIGN KEY (conversation_id)
        REFERENCES room_conversations(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Sender Foreign Key
    CONSTRAINT fk_messages_sender
        FOREIGN KEY (sender_user_id)
        REFERENCES users(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Content Validation
    CONSTRAINT chk_messages_content
        CHECK (TRIM(content) <> '')

);

-- Retrieve messages of a conversation in chronological order
CREATE INDEX IF NOT EXISTS idx_messages_conversation_created
ON messages(conversation_id, created_at, id);

-- Find messages sent by a specific user
CREATE INDEX IF NOT EXISTS idx_messages_sender
ON messages(sender_user_id);

-- ============================================
-- Roomio Database
-- File: 18_create_room_tasks.sql
-- Description: Create room tasks table
-- ============================================

CREATE TABLE IF NOT EXISTS room_tasks (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Room Relationship
    room_id BIGINT NOT NULL,

    -- Task Information
    title VARCHAR(150) NOT NULL,
    description TEXT,

    -- Assigned Student's Reservation
    assigned_to_reservation_id BIGINT NULL,

    -- Task Creator
    created_by BIGINT NOT NULL,

    -- Task Status
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING',

    -- Task Deadline
    due_at TIMESTAMPTZ NULL,

    -- Completion Information
    completed_at TIMESTAMPTZ NULL,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Primary Key
    CONSTRAINT pk_room_tasks
        PRIMARY KEY (id),

    -- Room Foreign Key
    CONSTRAINT fk_room_tasks_room
        FOREIGN KEY (room_id)
        REFERENCES rooms(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Assigned Reservation Foreign Key
    CONSTRAINT fk_room_tasks_assigned_reservation
        FOREIGN KEY (assigned_to_reservation_id)
        REFERENCES bed_reservations(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Creator Foreign Key
    CONSTRAINT fk_room_tasks_creator
        FOREIGN KEY (created_by)
        REFERENCES users(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Status Validation
    CONSTRAINT chk_room_tasks_status
        CHECK (
            status IN (
                'PENDING',
                'IN_PROGRESS',
                'COMPLETED',
                'CANCELLED'
            )
        ),

    -- Title Validation
    CONSTRAINT chk_room_tasks_title
        CHECK (TRIM(title) <> ''),

    -- Description Validation
    CONSTRAINT chk_room_tasks_description
        CHECK (
            description IS NULL
            OR TRIM(description) <> ''
        ),

    -- Completion Validation
    CONSTRAINT chk_room_tasks_completion
        CHECK (
            (
                status = 'COMPLETED'
                AND completed_at IS NOT NULL
            )
            OR
            (
                status <> 'COMPLETED'
                AND completed_at IS NULL
            )
        )

);

-- Index for retrieving tasks of a room
CREATE INDEX IF NOT EXISTS idx_room_tasks_room_id
ON room_tasks(room_id);

-- Index for finding tasks assigned to a reservation
CREATE INDEX IF NOT EXISTS idx_room_tasks_assigned_reservation
ON room_tasks(assigned_to_reservation_id);

-- Index for filtering tasks by status
CREATE INDEX IF NOT EXISTS idx_room_tasks_status
ON room_tasks(status);

-- Index for retrieving upcoming tasks
CREATE INDEX IF NOT EXISTS idx_room_tasks_due_at
ON room_tasks(due_at);

19 activity log table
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
