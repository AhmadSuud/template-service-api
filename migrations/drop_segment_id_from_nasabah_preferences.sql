-- Revert: remove segment_id FK column, use kode_segmen join instead
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.table_constraints
        WHERE constraint_name = 'nasabah_preferences_segment_id_fkey'
          AND table_name = 'nasabah_preferences'
    ) THEN
        ALTER TABLE public.nasabah_preferences
            DROP CONSTRAINT nasabah_preferences_segment_id_fkey;
    END IF;
END $$;

ALTER TABLE public.nasabah_preferences
    DROP COLUMN IF EXISTS segment_id;
