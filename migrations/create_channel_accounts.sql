CREATE TABLE IF NOT EXISTS public.channel_accounts (
    id         uuid DEFAULT gen_random_uuid() PRIMARY KEY,
    channel    varchar(50) NOT NULL,
    name       varchar(255) NOT NULL,
    is_default bool DEFAULT false NOT NULL,
    enabled    bool DEFAULT true NOT NULL,
    config     jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz DEFAULT now() NOT NULL,
    updated_at timestamptz DEFAULT now() NOT NULL
);
