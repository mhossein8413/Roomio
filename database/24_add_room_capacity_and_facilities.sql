BEGIN;

-- Capacity is derived from the number of active rows in public.beds.
-- Keep room form facilities and maintenance state on the room record.
ALTER TABLE public.rooms
    ADD COLUMN IF NOT EXISTS facilities JSONB NOT NULL DEFAULT '[]'::jsonb,
    ADD COLUMN IF NOT EXISTS is_under_maintenance BOOLEAN NOT NULL DEFAULT FALSE;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'chk_rooms_facilities_array'
          AND conrelid = 'public.rooms'::regclass
    ) THEN
        ALTER TABLE public.rooms
            ADD CONSTRAINT chk_rooms_facilities_array
            CHECK (jsonb_typeof(facilities) = 'array');
    END IF;
END $$;

COMMIT;
