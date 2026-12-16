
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


BEGIN;

-- 1. Extend student personal and academic information.
ALTER TABLE public.student_profiles
    ADD COLUMN IF NOT EXISTS major VARCHAR(150),
    ADD COLUMN IF NOT EXISTS degree VARCHAR(30),
    ADD COLUMN IF NOT EXISTS entry_year SMALLINT,
    ADD COLUMN IF NOT EXISTS gender VARCHAR(20),
    ADD COLUMN IF NOT EXISTS description TEXT;

-- 2. Add student profile validation constraints.
ALTER TABLE public.student_profiles
    DROP CONSTRAINT IF EXISTS chk_student_profiles_major,
    DROP CONSTRAINT IF EXISTS chk_student_profiles_degree,
    DROP CONSTRAINT IF EXISTS chk_student_profiles_entry_year,
    DROP CONSTRAINT IF EXISTS chk_student_profiles_gender,
    DROP CONSTRAINT IF EXISTS chk_student_profiles_description;

ALTER TABLE public.student_profiles
    ADD CONSTRAINT chk_student_profiles_major
        CHECK (major IS NULL OR TRIM(major) <> ''),

    ADD CONSTRAINT chk_student_profiles_degree
        CHECK (
            degree IS NULL
            OR degree IN (
                'ASSOCIATE',
                'BACHELOR',
                'MASTER',
                'DOCTORATE'
            )
        ),

    ADD CONSTRAINT chk_student_profiles_entry_year
        CHECK (
            entry_year IS NULL
            OR entry_year BETWEEN 1300 AND 1500
        ),

    ADD CONSTRAINT chk_student_profiles_gender
        CHECK (
            gender IS NULL
            OR gender IN (
                'MALE',
                'FEMALE',
                'OTHER',
                'PREFER_NOT_TO_SAY'
            )
        ),

    ADD CONSTRAINT chk_student_profiles_description
        CHECK (
            description IS NULL
            OR TRIM(description) <> ''
        );


-- 3. Support all sleep schedule options in the frontend.
ALTER TABLE public.lifestyle_profiles
    DROP CONSTRAINT IF EXISTS chk_lifestyle_sleep_schedule;

ALTER TABLE public.lifestyle_profiles
    ADD CONSTRAINT chk_lifestyle_sleep_schedule
        CHECK (
            sleep_schedule IS NULL
            OR sleep_schedule IN (
                'EARLY_SLEEPER',
                'NORMAL',
                'NIGHT_OWL',
                'VARIABLE'
            )
        );


-- 4. Support generic smoking and prefer-not-to-say options.
ALTER TABLE public.lifestyle_profiles
    DROP CONSTRAINT IF EXISTS chk_lifestyle_smoking;

ALTER TABLE public.lifestyle_profiles
    ADD CONSTRAINT chk_lifestyle_smoking
        CHECK (
            smoking_habit IS NULL
            OR smoking_habit IN (
                'NONE',
                'CIGARETTE',
                'HOOKAH',
                'BOTH',
                'YES',
                'PREFER_NOT_TO_SAY'
            )
        );


-- 5. Guest policy is optional in the current frontend
-- profile completion form, so it must not block completion.
ALTER TABLE public.lifestyle_profiles
    DROP CONSTRAINT IF EXISTS chk_lifestyle_completion;

ALTER TABLE public.lifestyle_profiles
    ADD CONSTRAINT chk_lifestyle_completion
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
                AND smoking_habit IS NOT NULL
            )
        );

COMMIT;
