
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

