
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
