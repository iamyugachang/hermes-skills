# hermes-skills

Custom [Hermes](https://github.com/abilityai/hermes) agent skills — natural language interfaces for internal tools, without MCP.

## Skills

### 🗄️ [data-science/trino](./data-science/trino/SKILL.md)

Natural language interface to [Trino](https://trino.io/) — query, explore schemas, and manage data.  
No MCP server required. Uses a self-contained Python client script called directly by Claude Code.

**Architecture:**
```
User (natural language)
  → Claude Code (loads trino skill)
    → trino_client.py (executes SQL via Python trino package)
      → Trino coordinator
```

**Features:**
- `.env`-based connection config (`~/.trino.env` or `./.trino.env`)
- `scripts/trino_client.py` — standalone CLI, callable by Claude Code
- Multiple output formats: markdown, aligned, CSV, TSV, JSON
- Natural language → SQL translation guide
- Schema discovery, query patterns, error handling
- `--dry-run` and `--limit` safety flags
- Multi-environment support (pass `--env ~/.trino-staging.env`)

**Quick setup:**
```bash
# 1. Clone this repo
git clone https://github.com/iamyugachang/hermes-skills.git

# 2. Install skill into Hermes
mkdir -p ~/.hermes/skills/data-science/trino/{templates,scripts}
cp data-science/trino/SKILL.md       ~/.hermes/skills/data-science/trino/
cp data-science/trino/templates/*    ~/.hermes/skills/data-science/trino/templates/
cp data-science/trino/scripts/*      ~/.hermes/skills/data-science/trino/scripts/

# 3. Copy the .env template and fill in your Trino connection
cp data-science/trino/templates/trino.env ~/.trino.env
nano ~/.trino.env

# 4. Install the Python trino client
pip install trino
```

**Usage in Claude Code:**
> *"query trino — show me all catalogs"*
> *"list tables in hive.analytics"*
> *"describe table hive.myschema.events"*
> *"find tables with a user_id column"*
> *"export SELECT * FROM hive.myschema.events WHERE dt='2024-01-01' to CSV"*

## License

MIT
