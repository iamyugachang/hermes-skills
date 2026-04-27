#!/usr/bin/env python3
"""
Trino Client — executable script for the Hermes trino skill.
Claude Code calls this directly to execute SQL against Trino.

Usage:
  python3 trino_client.py --sql "SHOW CATALOGS"
  python3 trino_client.py --sql "SELECT * FROM hive.myschema.mytable LIMIT 10"
  python3 trino_client.py --sql "DESCRIBE hive.myschema.mytable" --format markdown
  python3 trino_client.py --sql "SELECT ..." --format csv --output result.csv
  python3 trino_client.py --file query.sql
  python3 trino_client.py --env /path/to/custom.env --sql "SELECT 1"
"""

import argparse
import os
import sys
import json
from pathlib import Path


# ---------------------------------------------------------------------------
# .env loader
# ---------------------------------------------------------------------------

def load_trino_env(custom_path=None):
    """Load .trino.env — custom path > ./.trino.env > ~/.trino.env"""
    candidates = []
    if custom_path:
        candidates.append(Path(custom_path))
    candidates += [Path(".trino.env"), Path.home() / ".trino.env"]

    for path in candidates:
        if path.exists():
            with open(path) as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        key, _, val = line.partition("=")
                        # os.environ.setdefault won't overwrite existing env vars
                        os.environ.setdefault(key.strip(), val.strip())
            print(f"[trino_client] Config loaded from: {path}", file=sys.stderr)
            return str(path)

    print("[trino_client] ⚠️  No .trino.env found — using environment variables only.", file=sys.stderr)
    return None


# ---------------------------------------------------------------------------
# Connection
# ---------------------------------------------------------------------------

def get_connection():
    """Create a trino DB-API connection from env vars."""
    try:
        import trino
    except ImportError:
        print("[trino_client] ❌ Python trino package not installed. Run: pip install trino", file=sys.stderr)
        sys.exit(1)

    host = os.environ.get("TRINO_HOST")
    if not host:
        print("[trino_client] ❌ TRINO_HOST is not set. Check your .trino.env", file=sys.stderr)
        sys.exit(1)

    port     = int(os.environ.get("TRINO_PORT", 8080))
    user     = os.environ.get("TRINO_USER", os.environ.get("USER", "trino"))
    password = os.environ.get("TRINO_PASSWORD", "")
    catalog  = os.environ.get("TRINO_CATALOG", "hive")
    schema   = os.environ.get("TRINO_SCHEMA", "default")
    use_https = os.environ.get("TRINO_HTTPS", "false").lower() == "true"
    verify_ssl = os.environ.get("TRINO_VERIFY_SSL", "true").lower() == "true"

    auth = None
    if password:
        auth = trino.auth.BasicAuthentication(user, password)

    conn = trino.dbapi.connect(
        host=host,
        port=port,
        user=user,
        auth=auth,
        catalog=catalog,
        schema=schema,
        http_scheme="https" if use_https else "http",
        verify=verify_ssl,
    )
    return conn


# ---------------------------------------------------------------------------
# Output formatters
# ---------------------------------------------------------------------------

def fmt_aligned(rows, cols):
    """Pretty-print aligned table (like trino CLI default)."""
    if not rows:
        return "(no rows)"
    widths = [max(len(str(c)), max((len(str(r[i])) for r in rows), default=0)) for i, c in enumerate(cols)]
    sep = "+-" + "-+-".join("-" * w for w in widths) + "-+"
    header = "| " + " | ".join(str(c).ljust(widths[i]) for i, c in enumerate(cols)) + " |"
    lines = [sep, header, sep]
    for row in rows:
        lines.append("| " + " | ".join(str(v).ljust(widths[i]) for i, v in enumerate(row)) + " |")
    lines.append(sep)
    lines.append(f"({len(rows)} row{'s' if len(rows) != 1 else ''})")
    return "\n".join(lines)


def fmt_markdown(rows, cols):
    """Markdown table."""
    if not rows:
        return "*(no rows)*"
    widths = [max(len(str(c)), max((len(str(r[i])) for r in rows), default=0)) for i, c in enumerate(cols)]
    header = "| " + " | ".join(str(c).ljust(widths[i]) for i, c in enumerate(cols)) + " |"
    sep    = "| " + " | ".join("-" * widths[i] for i in range(len(cols))) + " |"
    lines  = [header, sep]
    for row in rows:
        lines.append("| " + " | ".join(str(v).ljust(widths[i]) for i, v in enumerate(row)) + " |")
    lines.append(f"\n*{len(rows)} row{'s' if len(rows) != 1 else ''}*")
    return "\n".join(lines)


def fmt_csv(rows, cols):
    import csv, io
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(cols)
    w.writerows(rows)
    return buf.getvalue()


def fmt_tsv(rows, cols):
    lines = ["\t".join(str(c) for c in cols)]
    lines += ["\t".join(str(v) for v in row) for row in rows]
    return "\n".join(lines)


def fmt_json(rows, cols):
    return json.dumps([dict(zip(cols, row)) for row in rows], default=str, ensure_ascii=False, indent=2)


FORMATTERS = {
    "aligned":  fmt_aligned,
    "markdown": fmt_markdown,
    "csv":      fmt_csv,
    "tsv":      fmt_tsv,
    "json":     fmt_json,
}


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Trino client for Hermes skills — execute SQL and return results."
    )
    parser.add_argument("--sql",    help="SQL statement to execute")
    parser.add_argument("--file",   help="Path to a .sql file to execute")
    parser.add_argument("--format", choices=list(FORMATTERS), default="markdown",
                        help="Output format (default: markdown)")
    parser.add_argument("--output", help="Write results to this file instead of stdout")
    parser.add_argument("--env",    help="Path to custom .env file (overrides auto-detection)")
    parser.add_argument("--catalog", help="Override TRINO_CATALOG from env")
    parser.add_argument("--schema",  help="Override TRINO_SCHEMA from env")
    parser.add_argument("--limit",  type=int, default=None,
                        help="Append LIMIT N to the query (safety cap)")
    parser.add_argument("--dry-run", action="store_true",
                        help="Print the SQL that would be executed, but don't run it")
    args = parser.parse_args()

    # Load config
    load_trino_env(args.env)

    # Override catalog/schema if provided
    if args.catalog:
        os.environ["TRINO_CATALOG"] = args.catalog
    if args.schema:
        os.environ["TRINO_SCHEMA"] = args.schema

    # Resolve SQL
    if args.file:
        with open(args.file) as f:
            sql = f.read().strip()
    elif args.sql:
        sql = args.sql.strip()
    else:
        parser.error("Provide --sql or --file")

    # Safety limit
    if args.limit and "LIMIT" not in sql.upper():
        sql = f"{sql}\nLIMIT {args.limit}"

    if args.dry_run:
        print("-- DRY RUN --")
        print(sql)
        return

    # Execute
    conn = get_connection()
    cur  = conn.cursor()

    try:
        cur.execute(sql)
    except Exception as e:
        print(f"[trino_client] ❌ Query failed: {e}", file=sys.stderr)
        sys.exit(1)

    # Fetch results (if the statement returns rows)
    try:
        rows = cur.fetchall()
        cols = [d[0] for d in cur.description] if cur.description else []
    except Exception:
        # DDL / DML statements (CREATE, INSERT, DROP) don't return rows
        print("[trino_client] ✅ Statement executed successfully (no result set).")
        return

    # Format
    formatter = FORMATTERS[args.format]
    result = formatter(rows, cols)

    # Output
    if args.output:
        with open(args.output, "w") as f:
            f.write(result)
        print(f"[trino_client] ✅ Results written to {args.output} ({len(rows)} rows)")
    else:
        print(result)


if __name__ == "__main__":
    main()
