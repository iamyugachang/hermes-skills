---
name: trino
description: >
  Natural language interface to Trino — query, explore schemas, and manage data
  using the Trino CLI or Python client. No MCP required. Use for ad-hoc SQL,
  schema discovery, performance analysis, and ETL debugging.
triggers:
  - "query trino"
  - "run SQL on trino"
  - "show tables / schemas / catalogs"
  - "trino query"
  - "analyze data in trino"
  - "describe table"
  - "trino DDL"
---

# Trino Skill

## Overview

Interact with Trino via terminal using **Trino CLI** (`trino`) or **Python trino client**.
Translate natural language → SQL → execute → return results.

---

## 1. Prerequisites & Connection

### .env Setup (first-time setup)

The skill uses a `.env` file for connection settings. Priority order:
1. `~/.trino.env` (user-global, works across all projects)
2. `./.trino.env` (project-local, overrides global)

**First-time setup:**
```bash
# Copy the template
cp ~/.hermes/skills/data-science/trino/templates/trino.env ~/.trino.env

# Edit with your settings
nano ~/.trino.env   # or vim / code / any editor
```

**`.env` fields:**
```bash
TRINO_HOST=trino.your-company.com   # coordinator hostname
TRINO_PORT=443                       # 443=HTTPS, 8080=HTTP
TRINO_USER=your_username             # LDAP / SSO account
TRINO_PASSWORD=your_password         # leave empty if no auth
TRINO_HTTPS=true                     # true or false
TRINO_CATALOG=hive                   # default catalog
TRINO_SCHEMA=default                 # default schema
```

**Load `.env` in shell before running CLI:**
```bash
# One-liner loader (POSIX-compatible)
set -a; [ -f ./.trino.env ] && source ./.trino.env || source ~/.trino.env; set +a
```

**Load `.env` in Python client:**
```python
from pathlib import Path
import os

def load_trino_env():
    """Load .trino.env from project dir or home dir."""
    for path in [Path(".trino.env"), Path.home() / ".trino.env"]:
        if path.exists():
            with open(path) as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        key, _, val = line.partition("=")
                        os.environ.setdefault(key.strip(), val.strip())
            print(f"✅ Loaded Trino config from {path}")
            return
    print("⚠️  No .trino.env found. Set TRINO_* env vars manually.")

load_trino_env()
```

### Detect available tools (run first)
```bash
which trino 2>/dev/null && echo "CLI available" || echo "CLI not found"
python3 -c "import trino" 2>/dev/null && echo "Python client available" || echo "Python client not found"
```

### Install Trino CLI (if missing)
```bash
# Download the latest Trino CLI jar (replace VERSION as needed)
TRINO_VERSION=$(curl -s https://repo1.maven.org/maven2/io/trino/trino-cli/maven-metadata.xml | grep '<release>' | sed 's/.*<release>\(.*\)<\/release>.*/\1/')
curl -L "https://repo1.maven.org/maven2/io/trino/trino-cli/${TRINO_VERSION}/trino-cli-${TRINO_VERSION}-executable.jar" \
  -o ~/.local/bin/trino
chmod +x ~/.local/bin/trino
```

### Install Python client (if missing)
```bash
pip install trino
```

### Connection config (always ask user for these if not in env)
| Variable | Example | Description |
|---|---|---|
| `TRINO_HOST` | `trino.corp.example.com` | Trino coordinator hostname |
| `TRINO_PORT` | `443` or `8080` | Port (443 for HTTPS, 8080 for HTTP) |
| `TRINO_USER` | `your_ldap_user` | Username |
| `TRINO_PASSWORD` | *(prompt securely)* | Password (leave empty if no auth) |
| `TRINO_CATALOG` | `hive` / `iceberg` | Default catalog |
| `TRINO_SCHEMA` | `default` | Default schema |
| `TRINO_HTTPS` | `true` / `false` | Use HTTPS? |

Check for existing env:
```bash
env | grep -i trino
```

---

## 2. Running Queries

### Method A — trino_client.py (PRIMARY — use this first)

The skill ships a self-contained Python script at:
`~/.hermes/skills/data-science/trino/scripts/trino_client.py`

This is the preferred execution method. Claude Code calls it directly — no manual SQL needed.

```bash
SCRIPT=~/.hermes/skills/data-science/trino/scripts/trino_client.py

# Basic query — returns markdown table
python3 $SCRIPT --sql "SHOW CATALOGS"

# Schema discovery
python3 $SCRIPT --sql "SHOW SCHEMAS FROM hive"
python3 $SCRIPT --sql "SHOW TABLES FROM hive.myschema"
python3 $SCRIPT --sql "DESCRIBE hive.myschema.mytable"

# Data query with safety limit
python3 $SCRIPT --sql "SELECT * FROM hive.myschema.events" --limit 100

# Export to CSV
python3 $SCRIPT --sql "SELECT * FROM hive.myschema.events" --format csv --output results.csv

# Export to JSON
python3 $SCRIPT --sql "SELECT user_id, count(*) FROM t GROUP BY 1" --format json

# Use a .sql file
python3 $SCRIPT --file my_query.sql

# Dry run — show SQL without executing
python3 $SCRIPT --sql "DROP TABLE hive.myschema.old" --dry-run

# Override catalog/schema inline
python3 $SCRIPT --sql "SHOW TABLES" --catalog iceberg --schema analytics

# Use a custom env file (e.g. staging environment)
python3 $SCRIPT --sql "SELECT 1" --env ~/.trino-staging.env
```

**All output formats:**
| Flag | Description |
|---|---|
| `--format markdown` | Markdown table *(default)* |
| `--format aligned` | Aligned ASCII table (like psql) |
| `--format csv` | CSV with header |
| `--format tsv` | TSV with header |
| `--format json` | JSON array of objects |

### Method B — Trino CLI (fallback if Python client unavailable)
```bash
# Basic query
trino --server https://${TRINO_HOST}:${TRINO_PORT} \
      --user ${TRINO_USER} \
      --password \
      --catalog ${TRINO_CATALOG} \
      --schema ${TRINO_SCHEMA} \
      --execute "SELECT * FROM my_table LIMIT 10"

# Output as TSV for easier parsing
trino ... --execute "SELECT ..." --output-format TSV_HEADER

# With SSL (if self-signed cert)
trino ... --insecure

# No password (internal/trusted network)
trino --server http://${TRINO_HOST}:${TRINO_PORT} \
      --user ${TRINO_USER} \
      --execute "SHOW CATALOGS"
```

### Method C — Python script (for custom programmatic logic)
```python
import trino
import os, json, pandas as pd

conn = trino.dbapi.connect(
    host=os.environ["TRINO_HOST"],
    port=int(os.environ.get("TRINO_PORT", 8080)),
    user=os.environ["TRINO_USER"],
    auth=trino.auth.BasicAuthentication(
        os.environ["TRINO_USER"],
        os.environ.get("TRINO_PASSWORD", "")
    ) if os.environ.get("TRINO_PASSWORD") else None,
    catalog=os.environ.get("TRINO_CATALOG", "hive"),
    schema=os.environ.get("TRINO_SCHEMA", "default"),
    http_scheme="https" if os.environ.get("TRINO_HTTPS", "false").lower() == "true" else "http",
    verify=False,  # set True in production
)

cur = conn.cursor()
cur.execute("SELECT * FROM my_table LIMIT 10")
rows = cur.fetchall()
cols = [d[0] for d in cur.description]
df = pd.DataFrame(rows, columns=cols)
print(df.to_markdown(index=False))
```

---

## 3. Schema Discovery (Natural Language → SQL)

| User says | SQL to run |
|---|---|
| "show all catalogs" | `SHOW CATALOGS` |
| "list databases/schemas in X" | `SHOW SCHEMAS FROM X` |
| "list tables in X.Y" | `SHOW TABLES FROM X.Y` |
| "describe table X.Y.Z" | `DESCRIBE X.Y.Z` or `SHOW COLUMNS FROM X.Y.Z` |
| "sample table X" | `SELECT * FROM X LIMIT 20` |
| "count rows in X" | `SELECT COUNT(*) FROM X` |
| "show partitions of X" | `SHOW PARTITIONS FROM X` |
| "find tables with column X" | `SELECT table_schema, table_name FROM information_schema.columns WHERE column_name = 'X'` |
| "table stats / size" | `SHOW STATS FOR X` |

---

## 4. Common Query Patterns

### Inspect query plan
```sql
EXPLAIN (TYPE DISTRIBUTED) SELECT ...;
EXPLAIN ANALYZE SELECT ...;   -- run & show actual stats
```

### Session properties
```sql
SHOW SESSION;
SET SESSION hive.parquet_use_column_names=true;
```

### Table properties / metadata
```sql
SHOW CREATE TABLE catalog.schema.table;
SELECT * FROM "catalog".information_schema.tables WHERE table_schema = 'myschema';
SELECT * FROM "catalog".information_schema.columns WHERE table_name = 'mytable';
```

### Create / insert
```sql
CREATE TABLE IF NOT EXISTS hive.myschema.newtable AS
SELECT * FROM hive.myschema.source LIMIT 0;

INSERT INTO hive.myschema.newtable SELECT ...;
```

### Partition management (Hive/Iceberg)
```sql
-- Hive
SELECT * FROM "hive"."$partitions".myschema.mytable;

-- Iceberg snapshots
SELECT * FROM hive.myschema."mytable$snapshots" ORDER BY committed_at DESC;
SELECT * FROM hive.myschema."mytable$history";
```

---

## 5. Workflow: Natural Language Request → Execution

When the user makes a natural language request, follow this sequence:

1. **Clarify connection** — confirm `TRINO_HOST`, `TRINO_USER`, catalog/schema if not set
2. **Translate** — map the request to SQL (show your SQL before running)
3. **Execute** — use CLI or Python client
4. **Format output** — present as table (markdown) or summarize key figures
5. **Follow-up** — offer to refine, export, or explore further

### Example flow
> "show me the 5 biggest tables by row count in the hive.analytics schema"

```sql
SELECT table_name,
       row_count
FROM hive.analytics."$tables"        -- Iceberg
-- or: use SHOW STATS FOR each table (Hive)
ORDER BY row_count DESC
LIMIT 5;
```

If that fails, fall back to:
```python
tables = run_query("SHOW TABLES FROM hive.analytics")
for t in tables:
    count = run_query(f"SELECT COUNT(*) FROM hive.analytics.{t}")
    ...
```

---

## 6. Error Handling & Pitfalls

| Error | Likely cause | Fix |
|---|---|---|
| `Authentication failed` | Wrong user/password | Check `TRINO_USER` / `TRINO_PASSWORD` |
| `SSL handshake failed` | Cert issue | Add `--insecure` (CLI) or `verify=False` (Python) |
| `Catalog does not exist` | Wrong catalog name | Run `SHOW CATALOGS` to list available |
| `Query exceeded memory limit` | Large result set | Add `LIMIT`, use `TABLESAMPLE`, or push down filters |
| `SYNTAX_ERROR` | Dialect difference | Trino uses ANSI SQL — avoid MySQL/HiveQL-specific syntax |
| Hanging query | Long-running | Use `EXPLAIN` first; add partition filters |
| `--password` prompt in CI | Non-interactive | Use `TRINO_PASSWORD` env var or `--password-file` |

### Always show SQL before running
Never silently execute — display the SQL and get confirmation for write operations (INSERT, CREATE, DROP, ALTER).

### Write operations — confirm before executing
```
⚠️  This will modify data:
    DROP TABLE hive.analytics.old_table
    
Proceed? (yes/no)
```

---

## 7. Output Formatting

- Use `--output-format TSV_HEADER` for machine-readable output
- Use `--output-format ALIGNED` (default) for human-readable
- For large results, pipe through `head -n 50` or `less`
- Convert to pandas DataFrame for statistical summaries
- Use markdown tables when reporting back to user

---

## 8. Quick Reference Cheatsheet

```bash
# Test connection
trino --server http://HOST:PORT --user USER --execute "SELECT 1"

# List everything
trino ... --execute "SHOW CATALOGS"
trino ... --execute "SHOW SCHEMAS FROM hive"
trino ... --execute "SHOW TABLES FROM hive.myschema"

# Describe
trino ... --execute "DESCRIBE hive.myschema.mytable"

# Export query to CSV
trino ... --execute "SELECT * FROM t" --output-format CSV > output.csv

# Run SQL file
trino ... --file my_query.sql
```
