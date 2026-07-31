# Running & Testing arxiv-agent with a Python Virtual Environment

This avoids Docker entirely — no container networking, no Docker Desktop
proxy popups. Everything runs directly with your system's Python and
whatever proxy/network config Windows (or macOS/Linux) already has set up
for normal apps.

> ⚠️ **Security note:** the original `.env.example` in this repo contained
> what looks like a live Groq API key, not a placeholder. It's been
> replaced with a placeholder. If that key is real, rotate it now at
> https://console.groq.com.

---

## 0. Prerequisites

- Python 3.12+ installed and on PATH (`python --version` should print 3.12.x)
- A free Groq API key from https://console.groq.com (only needed for
  `ask`/`chat` — not needed for `search` or the tool tests)

Check Python is installed:
```cmd
python --version
```
If that fails, install Python 3.12 from https://www.python.org/downloads/
and make sure "Add python.exe to PATH" is checked during install.

---

## 1. One-command setup

From the project root:

**Windows (cmd.exe):**
```cmd
setup.bat
```

**Windows (PowerShell):**
```powershell
.\setup.ps1
```
If PowerShell blocks it with an execution-policy error, run once (as
Administrator):
```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

**macOS / Linux:**
```bash
bash setup.sh
```

Each script:
1. Creates a `.venv/` virtual environment
2. Activates it
3. Installs everything in `requirements.txt`
4. Installs `pytest` for testing
5. Copies `.env.example` → `.env` if `.env` doesn't exist yet

After it finishes, **open `.env`** and paste your real key:
```
GROQ_API_KEY=gsk_your_actual_key_here
```

---

## 2. Activate the venv in future terminal sessions

The setup script activates it for you once, but every *new* terminal
window needs to reactivate it:

| Shell | Command |
|---|---|
| cmd.exe | `.venv\Scripts\activate.bat` |
| PowerShell | `.venv\Scripts\Activate.ps1` |
| macOS/Linux | `source .venv/bin/activate` |

You'll know it's active because your prompt gets a `(.venv)` prefix.

---

## 3. Run the CLI

### One-shot search (no LLM call, no API key required)
```cmd
python cli.py search "LoRA finetuning" --max 5
```

### One-shot question (calls the LLM — needs GROQ_API_KEY in .env)
```cmd
python cli.py ask "What is LoRA?"
```

### Interactive chat (needs GROQ_API_KEY in .env)
```cmd
python cli.py chat
```
Type `quit` to exit, `new` to start a fresh thread.

### Resume a previous chat thread
```cmd
python cli.py chat --thread session-1234567890
```

---

## 3.5 Test each API independently (do this before anything else)

There are two separate external APIs in play — ArXiv (no key needed) and
Groq (needs `GROQ_API_KEY`). Testing them independently makes it obvious
whether a problem is "network," "bad key," or "app code."

### a) ArXiv API — no key required
```cmd
python diagnose_network.py
```
Checks DNS → TCP connect → a real HTTPS request to `export.arxiv.org`,
completely outside the app's own code. If this fails, it's a network/
proxy issue, not a bug in arxiv-agent.

### b) Groq API — needs GROQ_API_KEY in .env
```cmd
python test_groq_key.py
```
Sends one minimal request directly to Groq via `langchain-groq`, bypassing
the agent/LangGraph loop entirely. Prints a response and exits 0 if your
key and network path to `api.groq.com` both work. If this fails, it's
your key or the network to Groq specifically — not ArXiv, not the agent
logic.

### c) Both together, via the CLI itself
```cmd
python cli.py search "LoRA finetuning" --max 5
REM ^ ArXiv only, no key needed

python cli.py ask "What is LoRA?"
REM ^ ArXiv + Groq + the full agent loop
```
If (a) and (b) both pass individually but `ask` still fails, the problem
is in the agent wiring (`src/agent/memory_agent.py`) rather than either
external API — see `DEBUGGING.md` to step through `llm_node()` and
`tool_node()` and see exactly where it breaks.

---

## 4. Run the test suite

```cmd
pytest tests/ -v
```

This runs:
- `tests/test_tools.py` — calls the real, free, public ArXiv API to verify
  `search_arxiv_papers` and `fetch_paper_details` work. Needs normal
  internet access, but no API key.
- `tests/test_agent_smoke.py` — verifies the LangGraph agent graph
  compiles (`build_graph()`), without calling the LLM.

To also exercise the full pipeline end-to-end (LLM included):
```cmd
python cli.py ask "What is the difference between LoRA and QLoRA?"
```
If this returns a coherent, formatted answer in the terminal panel, the
full pipeline — ArXiv tools → LangGraph agent → Groq LLM → CLI rendering
— works end to end.

---

## 5. If pip or the app can't reach the internet (corporate proxy)

Since there's no Docker layer now, this is the same proxy config any
Python tool on your machine already needs. A few ways to handle it:

**a) If Windows already has a system proxy configured** (Settings →
Network & Internet → Proxy), pip and `requests`/`arxiv`/`langchain-groq`
will usually pick it up automatically — no extra steps needed.

**b) If not, set it explicitly for the current terminal session:**
```cmd
set HTTP_PROXY=http://USERNAME:PASSWORD@proxyhost:port
set HTTPS_PROXY=http://USERNAME:PASSWORD@proxyhost:port
```
(PowerShell: `$env:HTTP_PROXY = "..."` / `$env:HTTPS_PROXY = "..."`)

If your password has special characters (`@`, `:`, `/`, `#`), URL-encode
them: `@` → `%40`, `:` → `%3A`, `/` → `%2F`.

**c) To point pip specifically at the proxy** (useful if `setup.bat`
fails during the `pip install` step):
```cmd
pip install --proxy http://USERNAME:PASSWORD@proxyhost:port -r requirements.txt
```

**d) To persist it for pip permanently**, create/edit
`%APPDATA%\pip\pip.ini` (Windows) or `~/.pip/pip.conf` (macOS/Linux):
```ini
[global]
proxy = http://USERNAME:PASSWORD@proxyhost:port
```

---

## 6. Troubleshooting

| Symptom | Likely cause |
|---|---|
| `python` not recognized | Python not installed or not on PATH — reinstall with "Add to PATH" checked |
| `ModuleNotFoundError: No module named 'src'` | Run `python cli.py ...` from the project root, not from inside `src/` |
| `pip install` hangs or times out | Corporate proxy blocking pip — see Section 5 |
| Agent hangs / errors calling the LLM | `GROQ_API_KEY` missing/invalid in `.env`, or `.env` wasn't loaded — confirm you're running from the project root |
| `search` works but `ask`/`chat` don't | `search` never touches the LLM; `ask`/`chat` do and need a valid `GROQ_API_KEY` |
| Empty search results | Network/proxy blocking `export.arxiv.org` — see Section 5 |

---

## Optional: Docker version

A `Dockerfile` and `docker-compose.yml` are still included in this repo
if you want to try Docker again later (e.g. from a non-corporate network,
or once your proxy credentials are sorted). See the comments in those
files — the commands are the same as the venv ones, just prefixed with
`docker run --rm arxiv-agent:latest ...` after `docker build -t arxiv-agent:latest .`
