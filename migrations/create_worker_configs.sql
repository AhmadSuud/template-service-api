-- migrations/create_worker_configs.sql

CREATE TABLE IF NOT EXISTS public.worker_configs (
    id                     uuid DEFAULT gen_random_uuid() PRIMARY KEY,
    name                   text UNIQUE NOT NULL,
    worker_type            varchar(50) NOT NULL CHECK (worker_type IN ('etl', 'broadcast')),
    topics                 text[] NOT NULL DEFAULT '{}',
    description            text,
    portainer_endpoint_id   int,
    portainer_container_ids text[] NOT NULL DEFAULT '{}',
    created_at              timestamptz DEFAULT now() NOT NULL,
    updated_at             timestamptz DEFAULT now() NOT NULL
);

-- set_updated_at() already exists from 001_rbac.sql
CREATE TRIGGER trg_worker_configs_updated_at
    BEFORE UPDATE ON worker_configs
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
