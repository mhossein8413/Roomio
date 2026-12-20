BEGIN;

-- Building metadata used by the organization-admin frontend.
-- Existing rows remain nullable until their administrators fill in the values.
ALTER TABLE public.blocks
    ADD COLUMN IF NOT EXISTS code VARCHAR(30),
    ADD COLUMN IF NOT EXISTS floor_count SMALLINT;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'chk_blocks_code_not_blank'
          AND conrelid = 'public.blocks'::regclass
    ) THEN
        ALTER TABLE public.blocks
            ADD CONSTRAINT chk_blocks_code_not_blank
            CHECK (code IS NULL OR LENGTH(BTRIM(code)) > 0);
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'chk_blocks_floor_count'
          AND conrelid = 'public.blocks'::regclass
    ) THEN
        ALTER TABLE public.blocks
            ADD CONSTRAINT chk_blocks_floor_count
            CHECK (floor_count IS NULL OR floor_count BETWEEN 1 AND 30);
    END IF;
END $$;

-- Codes are unique within an organization, case-insensitively.
CREATE UNIQUE INDEX IF NOT EXISTS uq_blocks_org_code_ci
    ON public.blocks (organization_id, LOWER(BTRIM(code)))
    WHERE code IS NOT NULL;

COMMIT;
