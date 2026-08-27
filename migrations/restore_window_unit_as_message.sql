ALTER TABLE public.rate_limit_config
    ADD COLUMN IF NOT EXISTS window_unit varchar(20) NOT NULL DEFAULT 'message';

UPDATE public.rate_limit_config SET window_unit = 'message';
