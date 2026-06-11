# OSCAR MCP Server

MCP server that connects **Claude Desktop** with your CPAP data stored in **OSCAR** (Open Source CPAP Analysis Reporter).

---

## What it does

Gives Claude **7 tools** to query your CPAP therapy:

| Tool | Description |
|---|---|
| `get_oscar_status` | Verifies OSCAR is installed and finds your profile |
| `list_imported_machines` | Lists imported machines |
| `list_available_dates` | Shows which nights have data |
| `get_daily_summary` | Summary for a specific night |
| `get_oscar_csv_data` | Reads data from a CSV exported from OSCAR |
| `analyze_therapy_trend` | Calculates averages for AHI, hours, leak, pressure |
| `get_bmc_g2s_config_reference` | Quick reference for optimal device configuration |

---

## Installation

### Step 1: Verify Python is installed

Open **Terminal** on macOS and run:

```bash
python3 --version
```

If it shows `Python 3.11.x` or higher, you're good to go.
If not, install from https://www.python.org/downloads/ or with `brew install python`.

### Step 2: Create a virtual environment

```bash
cd ~/Documents
mkdir oscar_mcp
cd oscar_mcp
python3 -m venv venv
source venv/bin/activate
```

You should see `(venv)` at the start of your terminal prompt.

### Step 3: Install dependencies

```bash
pip install mcp
```

### Step 4: Save the server code

Copy `server.py` to `~/Documents/oscar_mcp/server.py`.

### Step 5: Test the server

```bash
python3 server.py
```

If it starts without errors and waits, it's working. Press `Ctrl+C` to stop.

### Step 6: Connect with Claude Desktop

Open the Claude Desktop config file:

```bash
open ~/Library/Application\ Support/Claude/claude_desktop_config.json
```

If the file doesn't exist, create it. Paste the following (replace `YOUR_USERNAME` with your actual username):

```json
{
  "mcpServers": {
    "oscar-cpap": {
      "command": "/Users/YOUR_USERNAME/Documents/oscar_mcp/venv/bin/python",
      "args": [
        "/Users/YOUR_USERNAME/Documents/oscar_mcp/server.py"
      ]
    }
  }
}
```

To find your username, run `whoami` in the terminal.

### Step 7: Restart Claude Desktop

Fully quit Claude (Cmd+Q) and reopen it. If everything is set up correctly, you'll see a tools icon at the bottom of the chat.

---

## Connecting to Cursor

Open or create `~/.cursor/mcp.json` and add:

```json
{
  "mcpServers": {
    "oscar-cpap": {
      "command": "/Users/YOUR_USERNAME/Documents/oscar_mcp/venv/bin/python",
      "args": [
        "/Users/YOUR_USERNAME/Documents/oscar_mcp/server.py"
      ]
    }
  }
}
```

Replace `YOUR_USERNAME` with your actual username (`whoami` in the terminal). Restart Cursor — the tools will be available in the Agent panel.

---

## Usage

You can now ask Claude things like:

- *"Is OSCAR connected?"* → calls `get_oscar_status`
- *"Show me nights with data from the last month"*
- *"Analyze my trend for the last 7 days"*
- *"What is my optimal device configuration?"*

### For detailed analysis

OSCAR stores data in its own binary format. For detailed analysis, export from OSCAR:

1. Open OSCAR
2. Menu: **File → Export → Daily Details (CSV)**
3. Save it, for example, to `~/Downloads/oscar_export.csv`
4. Ask Claude: *"Analyze the CSV at ~/Downloads/oscar_export.csv"*

---

## Troubleshooting

**No tools icon in Claude:**
- Verify the path in `claude_desktop_config.json` is correct
- Check logs at `~/Library/Logs/Claude/`

**Error "OSCAR not found":**
- Open OSCAR at least once so it creates its folder
- Verify it exists at `~/Library/Application Support/OSCAR/`

**Python error on startup:**
- Make sure the venv is activated (`source venv/bin/activate`)
- Reinstall: `pip install --upgrade mcp`

---

## License

GPLv3 — compatible with OSCAR.
