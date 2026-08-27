-- Add unique constraint on name so we can upsert by channel
DO $$ BEGIN
    ALTER TABLE public.delivery_retry_configs ADD CONSTRAINT delivery_retry_configs_name_key UNIQUE (name);
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

-- Seed default per-channel retry configs (name = channel)
INSERT INTO public.delivery_retry_configs (name, description, max_retries, initial_delay_seconds, final_action, enabled)
VALUES
    ('whatsapp', 'Retry config for WhatsApp channel', 3, 30, 'alert', true),
    ('sms',      'Retry config for SMS channel',       5, 10, 'alert', true),
    ('email',    'Retry config for Email channel',      4, 60, 'alert', true)
ON CONFLICT (name) DO NOTHING;
