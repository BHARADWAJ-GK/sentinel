-- SENTINEL PostgreSQL Initialization
-- Runs once when database is first created

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

SET timezone = 'UTC';

GRANT ALL PRIVILEGES ON DATABASE sentinel_db TO sentinel;
GRANT ALL ON SCHEMA public TO sentinel;

DO $$
BEGIN
    RAISE NOTICE 'SENTINEL database initialized at %', NOW();
END $$;
