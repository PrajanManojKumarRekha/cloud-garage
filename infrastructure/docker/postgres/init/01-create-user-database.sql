SELECT format('CREATE DATABASE %I OWNER %I', 'garage_user', current_user)
WHERE NOT EXISTS (
    SELECT FROM pg_database WHERE datname = 'garage_user'
)\gexec
