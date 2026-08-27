
UPDATE public.rate_limit_config SET queue_behavior = 'delay' WHERE queue_behavior = 'queue';
