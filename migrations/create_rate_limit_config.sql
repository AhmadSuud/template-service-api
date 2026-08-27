CREATE TABLE IF NOT EXISTS public.rate_limit_config (
    channel varchar(50) PRIMARY KEY,
    is_enabled bool DEFAULT true NOT NULL,
    max_requests int NOT NULL DEFAULT 100,
    window_unit varchar(20) NOT NULL DEFAULT 'minute',
    queue_behavior varchar(20) NOT NULL DEFAULT 'queue',
    throttle_ms int NOT NULL DEFAULT 0,
    updated_at timestamp DEFAULT now() NOT NULL
);

INSERT INTO public.rate_limit_config (channel, is_enabled, max_requests, window_unit, queue_behavior, throttle_ms)
VALUES
    ('email',    true, 1000, 'minute', 'queue', 0),
    ('whatsapp', true,  100, 'minute', 'queue', 0),
    ('sms',      true,  500, 'minute', 'queue', 0)
ON CONFLICT (channel) DO NOTHING;
