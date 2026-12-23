# JOI Agent

## General and Office

Both profiles use the [same engine](joi_agent) and [physical site](spaces/general/demo.json). The model explores a virtual file tree, follows document links and runs short JavaScript queries. Changes are local previews. This branch has no external writes or confirmation workflow.

| Profile | Available information | Example behavior |
|---|---|---|
| [General](spaces/general) | Places, devices, sensors, manual routines and hub automation records | Asks which room to use when a request depends on a personal calendar. |
| [Office](spaces/office) | The same physical site plus people, calendar events, tasks, attendance, leave and messaging records | Can match the first meeting on a user's calendar to the lights in its room. |

### Try the fictional site

Use Python 3.11 and a local OpenAI-compatible model with tool calling and the enable_thinking template option. The tests run offline.

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests
export JOI_URL=http://127.0.0.1:8002/v1
export JOI_MODEL=your-model-id
python -m spaces.general "What is the temperature in each room?"
python -m spaces.office "What is the temperature in each room?"
```

Omit the question to start an interactive conversation. Each command creates a fresh private directory. The [Office demo](spaces/office/__init__.py) combines the physical site with [additional records](spaces/office/demo.json). Use `spaces.office.demo()` to load the complete example in Python.

### Where to customize a profile

| Change | Location |
|---|---|
| Define room membership, lighting roles and representative sensors | [Shared catalog compiler](spaces/general/catalog.py) |
| Add physical reads or preview behavior | [Hub functions](spaces/general/hub.py) and each profile's exports |
| Share device rules, experience and JavaScript helpers | [Shared documents](spaces/general/shared) |
| Change the General prompt, project files or links | [Rules](spaces/general/rules.md), [project](spaces/general/project), [graph](spaces/general/graph.json) |
| Add workplace operations | [Office reads](spaces/office/api.py) and [adapter](spaces/office/adapter.py) |
| Change the Office prompt, project files or links | [Rules](spaces/office/rules.md), [project](spaces/office/project), [graph](spaces/office/graph.json) |
| Adjust conversation settings and draft history | [General session](spaces/general/session.py), [shared history](spaces/general/dialogue.py), [Office session](spaces/office/session.py) and [Office history](spaces/office/dialogue.py) |

Each adapter mounts the shared directory and its own project directory under `project/`. Duplicate relative paths fail at startup. Each profile has a separate link manifest. When adding a shared document, connect it in both manifests if both profiles should recommend it.

### Use a private site

Run a **fresh process and empty private directory per user, profile and site**. Choose the profile in the trusted host. Supply authorized physical records to both profiles and add workplace records only for Office. The host owns permissions and must keep workplace information out of physical records. Keep conversation text, observations, and previous actions scoped to the same user, profile and site.

```python
import os
from pathlib import Path

from joi_agent.session import build
from spaces import general, office


def start(root, profile, files, data, load=None):
    adapter = {"general": general, "office": office}[profile]
    site = Path(root).resolve()
    adapter.prepare(site, files, data)
    os.environ["JOI_SITE"] = str(site)
    return build(profile, load=load)
```

General prepares only physical collections and the current time. To refresh a snapshot, call the selected package's `write_snapshot(site, data)` with the complete authorized data. A profile marker prevents accidentally loading or refreshing another profile's directory. Rebuild old directories with `prepare` before use. Never switch `JOI_SITE` in a running session.

The private web adapter, site definitions, model weights and chat logs are excluded.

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
| Searchable rules, examples and JS helpers | Set `PROJECT` to a directory or a tuple of directories containing Markdown, JSON, JS or TypeScript files |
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
