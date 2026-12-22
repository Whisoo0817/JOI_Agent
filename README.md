# JOI Agent

JOI Agent lets a model answer questions about a space by writing short JavaScript queries. Each adapter exposes a file tree of authorized records, relationships and API documentation. The model can answer directly, ask a question or run another query.

## Quick start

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
