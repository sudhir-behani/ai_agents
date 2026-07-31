# Debugging arxiv-agent Line by Line

Three ways to step through the code, from quickest to most powerful.

---

## 0. First: rule out network issues

Before debugging application code, confirm the network path actually
works — a hang that looks like a code bug is very often a proxy silently
dropping the connection (see the earlier troubleshooting in this repo).

```cmd
python diagnose_network.py
```

This checks DNS resolution → TCP connect → a real HTTPS request to
`export.arxiv.org`, independent of any arxiv-agent code, and tells you
plainly whether the problem is network or application.

`src/tools/arxiv_search.py` now also sets a 15-second socket timeout, so
`search`/`ask`/`chat` will fail with a clear error after 15s instead of
hanging forever if the network is the culprit.

---

## 1. Quickest: print/logging statements

Fastest way to see what's happening without any tooling. Add temporary
prints wherever you're curious:

```python
# in src/tools/arxiv_search.py
print(f"[DEBUG] about to call client.results() with query={query!r}")
paper_iter = list(client.results(search))
print(f"[DEBUG] got {len(paper_iter)} results back")
```

To see the actual HTTP requests going out (useful for proxy debugging),
turn on `requests`/`urllib3` debug logging at the top of `cli.py`:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
logging.getLogger("urllib3").setLevel(logging.DEBUG)
```

This prints every outbound HTTP request, including which host/port it's
connecting to and how long it waits — you'll see it visibly stall on the
CONNECT if a proxy is the problem.

---

## 2. `pdb` — Python's built-in interactive debugger

### Option A: drop a breakpoint into the code

Add this line anywhere you want execution to pause:
```python
breakpoint()
```
(This is the modern equivalent of `import pdb; pdb.set_trace()` — Python
3.7+.)

Example — pause right before the network call in `arxiv_search.py`:
```python
client = arxiv.Client()
breakpoint()          # <-- execution stops here
paper_iter = list(client.results(search))
```

Then just run the CLI normally:
```cmd
python cli.py search "LoRA finetuning" --max 5
```

When it hits `breakpoint()`, you get an interactive `(Pdb)` prompt. Key
commands:

| Command | Action |
|---|---|
| `n` | next line (step over) |
| `s` | step into a function call |
| `c` | continue running until the next breakpoint |
| `l` | list source code around current line |
| `p variable_name` | print a variable's value |
| `pp variable_name` | pretty-print (good for dicts/lists) |
| `w` | show the call stack (where am I?) |
| `q` | quit the debugger |

Example session:
```
(Pdb) p query
'LoRA finetuning'
(Pdb) p max_results
5
(Pdb) s
--Call--
> arxiv/client.py(120)results()
(Pdb) n
...
```

### Option B: run the whole script under pdb (no code changes needed)

```cmd
python -m pdb cli.py search "LoRA finetuning" --max 5
```

This starts paused at the very first line. Useful commands to get moving:
```
(Pdb) b src/tools/arxiv_search.py:49
(Pdb) c
```
`b <file>:<line>` sets a breakpoint at a specific line, then `c` runs
until it hits that line.

---

## 3. VS Code debugger (recommended for exploring the whole call stack visually)

1. Open the `arxiv-agent/` folder in VS Code
2. Install the official **Python** extension if you haven't
3. Create `.vscode/launch.json` with:

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Debug: search command",
      "type": "debugpy",
      "request": "launch",
      "program": "${workspaceFolder}/cli.py",
      "args": ["search", "LoRA finetuning", "--max", "5"],
      "console": "integratedTerminal",
      "justMyCode": false
    },
    {
      "name": "Debug: ask command",
      "type": "debugpy",
      "request": "launch",
      "program": "${workspaceFolder}/cli.py",
      "args": ["ask", "What is LoRA?"],
      "console": "integratedTerminal",
      "justMyCode": false,
      "envFile": "${workspaceFolder}/.env"
    },
    {
      "name": "Debug: chat command",
      "type": "debugpy",
      "request": "launch",
      "program": "${workspaceFolder}/cli.py",
      "args": ["chat"],
      "console": "integratedTerminal",
      "justMyCode": false,
      "envFile": "${workspaceFolder}/.env"
    }
  ]
}
```

- `"justMyCode": false` lets you step INTO library code (e.g. inside the
  `arxiv` package itself, or LangGraph internals) instead of skipping over
  it — very useful for understanding "all the internals" as you asked.
- `envFile` loads your `.env` so `GROQ_API_KEY` is available for `ask`/`chat`.

4. Make sure VS Code is using the `.venv` interpreter: bottom-right corner
   of the window → click the Python version → select
   `.venv\Scripts\python.exe` (Windows) or `.venv/bin/python` (macOS/Linux).
5. Click in the gutter (left of the line numbers) to set breakpoints —
   good starting points:
   - `cli.py` → inside the `search()` or `ask()` command function
   - `src/tools/arxiv_search.py` → the `client.results(search)` call
   - `src/agent/memory_agent.py` → `llm_node()` and `tool_node()`, to see
     the LangGraph loop decide what to do at each step
6. Press **F5** to start debugging. Execution stops at your breakpoints.
7. Use the Debug toolbar / keyboard shortcuts:
   - **F10** — step over
   - **F11** — step into
   - **Shift+F11** — step out
   - **F5** — continue
   - Hover over any variable to see its value; the **Variables** panel
     (left sidebar) shows the full local scope at each pause
   - The **Call Stack** panel shows exactly how you got to the current
     line — invaluable for understanding how `cli.py` → `memory_agent.py`
     → `arxiv_search.py` fit together

---

## Good places to set breakpoints to understand this codebase

| File | Function | Why |
|---|---|---|
| `cli.py` | `search()`, `ask()`, `chat()` | Entry points — see how CLI args flow into the agent/tools |
| `src/tools/arxiv_search.py` | `search_arxiv_papers()` | See the raw ArXiv API call and result parsing |
| `src/agent/memory_agent.py` | `llm_node()` | See what the LLM decides — does it call a tool or answer directly? |
| `src/agent/memory_agent.py` | `tool_node()` | See a tool actually get invoked with the LLM's chosen arguments |
| `src/agent/memory_agent.py` | `should_continue()` | See the router decide: loop back to the LLM, or END? |
| `src/agent/memory_agent.py` | `build_graph()` | See the LangGraph wiring — nodes and edges — all in one place |
