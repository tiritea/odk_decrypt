# DigitalOcean Database Setup

Instructions for creating a new database and user on an existing DigitalOcean managed PostgreSQL cluster.

## When to Use

When the user asks to:
- Create a new database on their DO PostgreSQL cluster
- Set up a database user with full privileges
- Get a DATABASE_URL connection string

## Steps

### 1. List clusters to get the cluster ID

```bash
doctl databases list
```

Ask the user which cluster to use if there are multiple.

### 2. Create the database

```bash
doctl databases db create <cluster-id> <db-name>
```

### 3. Create the user

```bash
doctl databases user create <cluster-id> <user-name>
```

**Important:** Save the password from the output immediately — it cannot be retrieved later.

### 4. Get connection details

```bash
doctl databases connection <cluster-id> --format Host,Port,User,Password
```

### 5. Grant privileges

Connect as doadmin directly to the new database and grant all privileges in one command:

```bash
PGPASSWORD='<doadmin-password>' psql \
  -h <host> \
  -p <port> \
  -U doadmin \
  -d <db-name> \
  --set=sslmode=require \
  -c "
GRANT ALL PRIVILEGES ON DATABASE <db-name> TO <user-name>;
GRANT ALL PRIVILEGES ON SCHEMA public TO <user-name>;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL PRIVILEGES ON TABLES TO <user-name>;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL PRIVILEGES ON SEQUENCES TO <user-name>;
"
```

### 6. Verify permissions

Test that the new user can create and drop tables:

```bash
PGPASSWORD='<user-password>' psql \
  -h <host> \
  -p <port> \
  -U <user-name> \
  -d <db-name> \
  --set=sslmode=require \
  -c "CREATE TABLE IF NOT EXISTS _test (id SERIAL); DROP TABLE _test; SELECT 'OK' as status;"
```

### 7. Provide the final DATABASE_URL

```
DATABASE_URL=postgresql://<user-name>:<user-password>@<host>:<port>/<db-name>?sslmode=require
```

This can be added to the app's environment variables via the DigitalOcean web UI (see `DEPLOYMENT.md`).
