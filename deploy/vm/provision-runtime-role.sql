\set ON_ERROR_STOP on

SELECT format(
    'CREATE ROLE %I LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS',
    :'runtime_user',
    :'runtime_password'
)
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :'runtime_user')
\gexec

SELECT format(
    'ALTER ROLE %I WITH LOGIN PASSWORD %L NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS',
    :'runtime_user',
    :'runtime_password'
)
\gexec

SELECT format('REVOKE %I FROM %I', granted.rolname, :'runtime_user')
FROM pg_auth_members membership
JOIN pg_roles granted ON granted.oid = membership.roleid
JOIN pg_roles member ON member.oid = membership.member
WHERE member.rolname = :'runtime_user'
\gexec

SELECT NOT EXISTS (
    SELECT 1 FROM pg_class object
    JOIN pg_roles owner ON owner.oid = object.relowner
    JOIN pg_namespace namespace ON namespace.oid = object.relnamespace
    WHERE owner.rolname = :'runtime_user'
      AND namespace.nspname = 'public'
    UNION ALL
    SELECT 1 FROM pg_proc object
    JOIN pg_roles owner ON owner.oid = object.proowner
    JOIN pg_namespace namespace ON namespace.oid = object.pronamespace
    WHERE owner.rolname = :'runtime_user'
      AND namespace.nspname = 'public'
) AS runtime_owns_no_application_objects
\gset

\if :runtime_owns_no_application_objects
\else
\echo 'Runtime database role owns application objects; refusing unsafe provisioning.'
\quit 1
\endif

REVOKE ALL ON DATABASE :"database_name" FROM :"runtime_user";
GRANT CONNECT ON DATABASE :"database_name" TO :"runtime_user";
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON SCHEMA public FROM :"runtime_user";
GRANT USAGE ON SCHEMA public TO :"runtime_user";

GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public
TO :"runtime_user";
REVOKE INSERT, UPDATE, DELETE ON TABLE public.alembic_version
FROM :"runtime_user";
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO :"runtime_user";

ALTER DEFAULT PRIVILEGES FOR ROLE :"owner_user" IN SCHEMA public
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO :"runtime_user";
ALTER DEFAULT PRIVILEGES FOR ROLE :"owner_user" IN SCHEMA public
GRANT USAGE, SELECT ON SEQUENCES TO :"runtime_user";
