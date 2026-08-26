-- Migration: add segment_id FK to nasabah_preferences
ALTER TABLE public.nasabah_preferences
    ADD COLUMN IF NOT EXISTS segment_id uuid NULL;

-- Add FK only if it doesn't already exist
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.table_constraints
        WHERE constraint_name = 'nasabah_preferences_segment_id_fkey'
          AND table_name = 'nasabah_preferences'
    ) THEN
        ALTER TABLE public.nasabah_preferences
            ADD CONSTRAINT nasabah_preferences_segment_id_fkey
            FOREIGN KEY (segment_id) REFERENCES public.bni_notification_templates(id) ON DELETE SET NULL;
    END IF;
END $$;
