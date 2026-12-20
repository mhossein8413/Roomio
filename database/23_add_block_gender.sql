BEGIN;

ALTER TABLE public.blocks
    ADD COLUMN IF NOT EXISTS gender VARCHAR(10);

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'chk_blocks_gender'
          AND conrelid = 'public.blocks'::regclass
    ) THEN
        ALTER TABLE public.blocks
            ADD CONSTRAINT chk_blocks_gender
            CHECK (gender IS NULL OR gender IN ('MALE', 'FEMALE'));
    END IF;
END $$;

-- Safely infer legacy block gender only when every current/future pending
-- or approved reservation belongs to a student with the same binary gender.
-- Ambiguous/empty blocks stay NULL and must be assigned by their manager.
WITH reservation_genders AS (
    SELECT
        b.id AS block_id,
        COUNT(DISTINCT sp.gender) AS distinct_gender_count,
        COUNT(*) FILTER (
            WHERE sp.gender IS NULL OR sp.gender NOT IN ('MALE', 'FEMALE')
        ) AS unknown_gender_count,
        MIN(sp.gender) FILTER (
            WHERE sp.gender IN ('MALE', 'FEMALE')
        ) AS inferred_gender
    FROM public.blocks b
    JOIN public.rooms r ON r.block_id = b.id
    JOIN public.beds bd ON bd.room_id = r.id
    JOIN public.bed_reservations br ON br.bed_id = bd.id
    JOIN public.student_profiles sp ON sp.id = br.student_profile_id
    WHERE br.status IN ('PENDING', 'APPROVED')
      AND (br.end_date IS NULL OR br.end_date > CURRENT_DATE)
    GROUP BY b.id
)
UPDATE public.blocks b
SET gender = rg.inferred_gender,
    updated_at = CURRENT_TIMESTAMP
FROM reservation_genders rg
WHERE b.id = rg.block_id
  AND b.gender IS NULL
  AND rg.distinct_gender_count = 1
  AND rg.unknown_gender_count = 0;

CREATE OR REPLACE FUNCTION public.prevent_block_gender_change()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF OLD.gender IS NOT NULL AND NEW.gender IS DISTINCT FROM OLD.gender THEN
        RAISE EXCEPTION 'Block gender is immutable after initial assignment'
            USING ERRCODE = '23514', CONSTRAINT = 'chk_blocks_gender_immutable';
    END IF;
    RETURN NEW;
END;
$$;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_trigger
        WHERE tgname = 'trg_blocks_gender_immutable'
          AND tgrelid = 'public.blocks'::regclass
          AND NOT tgisinternal
    ) THEN
        CREATE TRIGGER trg_blocks_gender_immutable
        BEFORE UPDATE OF gender ON public.blocks
        FOR EACH ROW
        EXECUTE FUNCTION public.prevent_block_gender_change();
    END IF;
END $$;

COMMIT;

-- After applying this migration, check legacy blocks that still need a
-- manager-selected gender:
-- SELECT id, organization_id, name FROM public.blocks WHERE gender IS NULL;
