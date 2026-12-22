# JOI Agent

## Smart Office

This branch connects the shared agent to an Office adapter. The included demo runs against a fictional site. The model can explore the space, follow links to work rules and use JavaScript to query records or preview changes. No writes or confirmation steps are available.

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests
export JOI_URL=http://127.0.0.1:8002/v1
export JOI_MODEL=your-model-id
python -m spaces.office '이슬방 조명 지금 어때?' '장식용만 꺼줘'
```

Run `python -m spaces.office` for an interactive chat. The Office profile uses thinking for the main model, a short recovery response at the generation limit, Seoul local time and one JS tool. No separate reviewer runs. The dialogue index highlights up to five recent turns. The model can retrieve earlier evidence from the session.

### Where to adapt Office

| Change | File |
|---|---|
| Replace the sample ontology and records | [demo.json](spaces/office/demo.json) |
| Compile spaces, devices and sensor relationships | [catalog.py](spaces/office/catalog.py) |
| Define host reads and local previews | [api.py](spaces/office/api.py) and [adapter.py](spaces/office/adapter.py) |
| Configure the model and conversation history | [session.py](spaces/office/session.py) and [dialogue.py](spaces/office/dialogue.py) |
| Tune the domain | [rules](spaces/office/rules.md), [knowledge](spaces/office/project/knowledge), [experience](spaces/office/project/experience) and [document links](spaces/office/graph.json) |

For a private site, prepare an isolated directory with `spaces.office.prepare(root, files, data)`. Set `JOI_SITE` to its absolute path before importing the session module in a fresh process. Use one process per authorization scope. Pass a trusted loader to `build(load=...)` for authorized on-demand sections. Only the host should select the site directory, enforce permissions and obtain fresh readings. Do not expose the demo records as a fallback for a missing live data source.

The private Office web adapter, site definitions, model weights and chat logs are excluded.

## Shared runtime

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
python -m joi_agent --space building '2층에서 전력을 측정한 구역은 어디야?'
python -m joi_agent --space studio
```

The offline tests need no model server. The examples use fictional spaces and Korean prompts. In the interactive session, enter an empty line to end the conversation. Add `--trace` to see the generated code and observations on a trusted console.

## How a turn works

1. The model sees the conversation and one tool called `js`.
2. It can search with `ls()` and `grep()`, read mounted files with `read()` and use the functions exposed under `api`.
3. A short-lived QuickJS process evaluates each snippet. The model receives its results and can refer back to recent values with `recall()`.
4. The assistant answers from the observations. The CLI allows up to 16 JS calls per turn and uses a short recovery response at the generation limit.

## Add a space

Start with [building](spaces/building) for meters or [studio](spaces/studio) for a graph of rooms, equipment and people. Register your adapter in [spaces](spaces/__init__.py). Put data under ontology/, define Python functions with docstrings, and expose only those functions in EXPORTS. Keep application policies in the adapter. The [smart-office branch](https://github.com/Whisoo0817/JOI_Agent/tree/smart-office) includes a fuller reference application.

- [agent.py](joi_agent/agent.py) manages the conversation and tool loop.
- [environment.py](joi_agent/environment.py) mounts files and generates API documentation.
- [worker.py](joi_agent/worker.py) runs JavaScript with memory, time and output limits.
- [continuity.py](joi_agent/continuity.py) and [related.py](joi_agent/related.py) support optional turn history and document links.

## Deployment boundaries

Use trusted Python adapters and a trusted model endpoint. Prompts and tool results reach that endpoint. Filter data on the server before mounting it and isolate conversations by user, permissions and site. Keep adapters read-only. A host may retry a snippet to load missing data, so calls must be safe to repeat. QuickJS resource limits alone do not isolate hostile tenants. Do not commit live snapshots, credentials or transcripts.
