-- Creates the application role and databases. Safe to run more than once.
-- Run with psql as the database administrator. Reads the values from the environment,
-- so the password never appears in a command line.
\set ON_ERROR_STOP on
\getenv app_user POSTGRES_APP_USER
\getenv app_password POSTGRES_APP_PASSWORD
\getenv app_db POSTGRES_DB

SELECT format('CREATE ROLE %I LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION', :'app_user')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :'app_user') \gexec
SELECT format('ALTER ROLE %I PASSWORD %L', :'app_user', :'app_password') \gexec

SELECT format('CREATE DATABASE %I', :'app_db')
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = :'app_db') \gexec
SELECT format('CREATE DATABASE %I', :'app_db' || '_test')
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = :'app_db' || '_test') \gexec

SELECT format('REVOKE ALL ON DATABASE %I FROM PUBLIC', d) FROM unnest(ARRAY[:'app_db', :'app_db' || '_test']) AS d \gexec
SELECT format('GRANT CONNECT ON DATABASE %I TO %I', d, :'app_user') FROM unnest(ARRAY[:'app_db', :'app_db' || '_test']) AS d \gexec

-- The application role runs the migrations, so it may create objects in the public schema only.
\connect :"app_db"
GRANT USAGE, CREATE ON SCHEMA public TO :"app_user";
\set test_db :app_db _test
\connect :"test_db"
GRANT USAGE, CREATE ON SCHEMA public TO :"app_user";
