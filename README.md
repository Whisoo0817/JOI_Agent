# JOI Agent

## Smart Office

This branch adds [the Office adapter](spaces/office) and [its tests](tests/test_office.py) to `main`. Both branches share the same [engine](joi_agent), building example and studio example. The Office demo runs against a fictional site. The model can explore the space, follow links to work rules and use JavaScript to query records or preview changes. No writes or confirmation steps are available.

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests
export JOI_URL=http://127.0.0.1:8002/v1
export JOI_MODEL=your-model-id
python -m spaces.office
```

The last command starts an interactive chat. The Office profile uses thinking for the main model, a short recovery response at the generation limit, Seoul local time and one JS tool. No separate reviewer runs. The dialogue index highlights up to five recent turns. The model can retrieve earlier evidence from the session.

### Where to adapt Office

| Change | File |
|---|---|
| Replace the sample ontology and records | [demo.json](spaces/office/demo.json) |
| Compile spaces, devices and sensor relationships | [catalog.py](spaces/office/catalog.py) |
| Define host reads and local previews | [api.py](spaces/office/api.py) and [adapter.py](spaces/office/adapter.py) |
| Configure the model and conversation history | [session.py](spaces/office/session.py) and [dialogue.py](spaces/office/dialogue.py) |
| Tune the domain | [rules](spaces/office/rules.md), [knowledge](spaces/office/project/knowledge), [experience](spaces/office/project/experience) and [document links](spaces/office/graph.json) |

### Use a private site

The [shared entry point](joi_agent/session.py) loads the [Office profile](spaces/office/session.py) from this branch. Keep the site directory private and run a fresh process per authorization scope. The host supplies authorized data and a loader for any sections that need fresh readings.

```python
import os
from pathlib import Path

from joi_agent.session import build
from spaces.office import prepare


def start_office(root, files, data, load):
    site = Path(root).resolve()
    prepare(site, files, data)
    os.environ["JOI_SITE"] = str(site)
    return build("office", load=load)
```

Use an empty directory for each new site. The worker reads the same prepared files as the host. Only the host chooses the site, enforces permissions and refreshes readings. Do not use demo records as a fallback. Run `python -m spaces.office` exclusively for the fictional demo.

The private Office web adapter, site definitions, model weights and chat logs are excluded.

## Common engine

JOI Agent lets a model answer questions about a space by writing short JavaScript queries. Each adapter exposes a file tree of authorized records, relationships and API documentation. The model can answer directly, ask a question or run another query.

### Building and studio examples

Use Python 3.11 and a local OpenAI-compatible model with tool calling and the enable_thinking template option. Run these commands from the repository root.

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests
export JOI_URL=http://127.0.0.1:8002/v1
export JOI_MODEL=your-model-id
python -m joi_agent --space building 'Which zones on the second floor have power meters?'
python -m joi_agent --space studio
```

The offline tests need no model server. The examples use fictional spaces. The default agent responds in Korean. In the interactive session, enter an empty line to end the conversation. Add `--trace` to see the generated code and observations on a trusted console.

## How a turn works

1. The model sees the conversation, a compact file index and one tool called `js`.
2. It can search with `ls()` and `grep()`, read mounted files with `read()` and use the functions exposed under `api`.
3. A short-lived QuickJS process evaluates each snippet. The model receives its results and can refer back to recent values with `recall()`.
4. The assistant answers from the observations. The CLI allows up to 16 JS calls per turn and uses a short recovery response at the generation limit.

The runtime builds the index once per conversation from the mounted paths. It shows the root folders, filenames under `ontology/` and `api/`, and examples of valid `read()` calls. Large listings use `ls()` hints. Nested files and optional `project/` guides stay available on demand. Building the index does not read file contents or call space APIs.

## Add a space

Start a domain branch from `main`. Add one trusted Python package under `spaces/` and restart the process. The CLI and the JS worker discover the same packages without a registration step. Keep local data outside the repository.

For example, a greenhouse can start with two files.

**`spaces/greenhouse/ontology/beds.json`**

```json
[{"id": "north", "crop": "basil"}]
```

**`spaces/greenhouse/__init__.py`**

```python
from joi_agent.session import Profile


def moisture():
    """Latest soil moisture percentages by bed ID. A missing reading is unknown."""
    return {"north": 42}


EXPORTS = (moisture,)
GUIDE = "Join moisture readings to ontology/beds.json by bed ID."


def profile():
    return Profile(time_zone="Asia/Seoul", budget=8)
```

Run `python -m joi_agent --space greenhouse "Which bed grows basil?"`. The model can read the bed list and call `api.moisture()`. For larger domains, keep `__init__.py` and move the adapter definitions into `adapter.py` in the same folder. When present, that module supplies the whole adapter.

| What you need | Where it belongs |
|---|---|
| Space definitions and relationships | JSON and Markdown under `ontology/`, or set `ONTOLOGY` to a prepared directory |
| Read functions and previews | Functions with docstrings in the adapter's `EXPORTS` tuple |
| Domain instructions | `GUIDE` extends the default prompt. `Profile(system_prompt=...)` replaces the default instructions. The runtime still adds the file index, and the turn number to each user message |
| Searchable rules, examples and JS helpers | Set `PROJECT` to a directory containing Markdown, JSON, JS or TypeScript files |
| Links from observations to documents | Set `Profile(links=...)` to the path of a [relationship manifest](joi_agent/related.py) |
| Conversation memory | Pass a factory returning a new [Continuity](joi_agent/continuity.py) instance to `Profile(memory_factory=...)` |
| Model and tool settings | Optional `profile()` returning a [Profile](joi_agent/session.py) with thinking, token limit, JS call budget, tool description, time zone and recovery handler |

### Embed the agent

```python
from joi_agent.session import build

agent = build("building", instructions="Report power in kW.")
print(agent.ask("Which zones have meters?")["answer"])
```

Use a new conversation for each user and authorization scope. The host can supply trusted `instructions`, prior user and assistant text in `history`, and a `load(section)` callback for missing data. Passing `profile=` replaces the adapter's profile. The default prompts and output-limit recovery use Korean. Domain packages can supply their own prompts and recovery handler.

### Shared runtime

- [agent.py](joi_agent/agent.py) manages the conversation and tool loop.
- [environment.py](joi_agent/environment.py) mounts files and generates API documentation.
- [worker.py](joi_agent/worker.py) runs JavaScript with memory, time and output limits.
- [continuity.py](joi_agent/continuity.py) and [related.py](joi_agent/related.py) support optional turn history and document links.

## Deployment boundaries

Use trusted Python adapters and a trusted model endpoint. Prompts and tool results reach that endpoint. Filter data on the server before mounting it and isolate conversations by user, permissions and site. Keep adapters read-only. A host may retry a snippet to load missing data, so calls must be safe to repeat. QuickJS resource limits alone do not isolate hostile tenants. Do not commit live snapshots, credentials or transcripts.
