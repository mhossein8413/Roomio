BEGIN;

-- Add password reset OTP fields to users.
ALTER TABLE public.users
    ADD COLUMN IF NOT EXISTS password_reset_code_hash CHAR(64) NULL,
    ADD COLUMN IF NOT EXISTS password_reset_expires_at TIMESTAMPTZ NULL,
    ADD COLUMN IF NOT EXISTS password_reset_attempts SMALLINT
        NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS password_reset_last_sent_at TIMESTAMPTZ NULL;


-- Validate SHA-256 HMAC hash format.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'chk_users_password_reset_hash'
          AND conrelid = 'public.users'::regclass
    ) THEN
        ALTER TABLE public.users
            ADD CONSTRAINT chk_users_password_reset_hash
            CHECK (
                password_reset_code_hash IS NULL
                OR password_reset_code_hash ~ '^[0-9a-f]{64}$'
            );
    END IF;
END $$;


-- Hash and expiration must either both exist or both be NULL.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'chk_users_password_reset_pair'
          AND conrelid = 'public.users'::regclass
    ) THEN
        ALTER TABLE public.users
            ADD CONSTRAINT chk_users_password_reset_pair
            CHECK (
                (
                    password_reset_code_hash IS NULL
                    AND password_reset_expires_at IS NULL
                )
                OR
                (
                    password_reset_code_hash IS NOT NULL
                    AND password_reset_expires_at IS NOT NULL
                )
            );
    END IF;
END $$;


-- Limit verification attempts to five.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'chk_users_password_reset_attempts'
          AND conrelid = 'public.users'::regclass
    ) THEN
        ALTER TABLE public.users
            ADD CONSTRAINT chk_users_password_reset_attempts
            CHECK (
                password_reset_attempts BETWEEN 0 AND 5
            );
    END IF;
END $$;


COMMIT;