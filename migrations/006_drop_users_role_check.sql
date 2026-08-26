-- migrations/006_drop_users_role_check.sql
-- Drops the hardcoded CHECK constraint so roles can be any string.
-- Run once: psql -d <db> -f migrations/006_drop_users_role_check.sql

ALTER TABLE users DROP CONSTRAINT IF EXISTS users_role_check;
