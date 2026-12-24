BEGIN;

-- Keep block names/codes unique among active blocks only.
-- This allows a new block to reuse the name/code of a legacy soft-deleted block.
DROP INDEX IF EXISTS public.uq_blocks_org_name;
CREATE UNIQUE INDEX uq_blocks_org_name
    ON public.blocks (organization_id, LOWER(BTRIM(name)))
    WHERE is_active = TRUE;

DROP INDEX IF EXISTS public.uq_blocks_org_code_ci;
CREATE UNIQUE INDEX uq_blocks_org_code_ci
    ON public.blocks (organization_id, LOWER(BTRIM(code)))
    WHERE code IS NOT NULL AND is_active = TRUE;

COMMIT;
