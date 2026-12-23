# Azure o3-deep-research — engine reference

## Where it lives (discovered 2026-07-16)

The Foundry project `runsacreage-0p-0706` (eastus2, resource
`runsacreage-0p-0706-resource`) has gpt-4o, gpt-5.4-mini/nano, gpt-5.6-luna/sol/terra —
**but NOT o3-deep-research**. The `o3-deep-research` deployment (model version
2025-06-26) lives on a **connected** Azure OpenAI resource:

- **Resource:** `runs-mq75bc6d-norwayeast` (region **norwayeast**)
- **Host:** `https://runs-mq75bc6d-norwayeast.openai.azure.com` (resolves; returns 401
  with the eastus2 keys → needs its OWN key)
- **Deployment name:** `o3-deep-research`

The eastus2 keys do NOT authenticate against it. Get the norwayeast key from Foundry:
**Models + endpoints → runs-mq75bc6d-norwayeast row → Get endpoint → copy Target URI + Key.**

### .env keys to add
```
AZURE_DEEPRESEARCH_ENDPOINT=https://runs-mq75bc6d-norwayeast.openai.azure.com
AZURE_DEEPRESEARCH_API_KEY=<key from Get endpoint>
AZURE_DEEPRESEARCH_DEPLOYMENT=o3-deep-research
# Grounding-with-Bing connection id (required for web browsing):
AZURE_BING_CONNECTION_ID=<see below>
```

## o3-deep-research needs a Grounding-with-Bing connection

`o3-deep-research` does not browse on its own. It runs as a **tool** that pairs the model
with a **Grounding with Bing Search** connection. Without a Bing connection it either
errors or answers from parametric memory only (defeats the purpose). Confirm a Bing
grounding connection exists in the Foundry project (Management center → Connected
resources → Grounding with Bing Search) and copy its connection id.

## How to call it (Azure AI Foundry Agents API)

Deep Research is an **agent + tool**, not a plain chat call. Flow:
1. Create an agent on the norwayeast endpoint with a `deep_research` tool that references
   `deep_research_model = o3-deep-research` and `bing_grounding_connections = [<conn id>]`.
   (Use a fast model like gpt-4o as the agent's base model for the clarifier step.)
2. Create a thread, add the research prompt as a user message.
3. Create a run; poll until complete (deep research runs are long — minutes, async).
4. Read the final assistant message (report + inline citations).

Minimal REST shape (api-version `2025-04-01-preview` or later on the norwayeast host):
```
POST {ENDPOINT}/openai/assistants?api-version=...
  { "model": "gpt-4o",
    "tools": [{ "type": "deep_research",
      "deep_research": { "deep_research_model": "o3-deep-research",
        "bing_grounding_connections": [{ "connection_id": "<AZURE_BING_CONNECTION_ID>" }] } }] }
POST {ENDPOINT}/openai/threads?api-version=...
POST {ENDPOINT}/openai/threads/{thread_id}/messages   { "role":"user", "content": "<filled prompt>" }
POST {ENDPOINT}/openai/threads/{thread_id}/runs        { "assistant_id": "<id>" }
GET  {ENDPOINT}/openai/threads/{thread_id}/runs/{run_id}   # poll status==completed
GET  {ENDPOINT}/openai/threads/{thread_id}/messages        # read result
```
Prefer the `azure-ai-projects` / `openai` Python SDK's `DeepResearchTool` over hand-rolled
REST if available. The runner script for this project is `run_deep_research_azure.py`.

## Fallback
If `o3-deep-research` returns `DeploymentNotFound` or no Bing connection exists, run the
filled prompt through the web-enabled `/market-research` skill instead and note the engine
used in the report header.
