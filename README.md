<img width="569" height="413" alt="image" src="https://github.com/user-attachments/assets/0c31a98a-6e1f-4123-87aa-d1c2725ba293" />

## R.O.B.I.N
Research-Oriented Bot & Insight Navigator

CLI using pocketflow to answer user query. It can make decisions such as researching the web, read web pages or prompting the user for further context.

### Pocketflow

LLM Agents are graphs...
Minimalistic framework for building graphs

### Tools and frameworks

- `Pocketflow`
- `Typer`
- `Rich`

### Glossary

- **Node**: Defines the current behaviour. For example, a decision node might be responsible for which node should be the next one. Another node might be responsible for calling an external API.
  - `prep`: prepares the shared store for usage in `exec` and/or `post`
  - `exec`: Execute the job (i.e. api/llm request, ...)
  - `post`: Write to shared store and tell where to go next in the flow
- **Flow**: Builds the connections between the nodes.
- **Shared store**: Self-explanatory :) holds common variables between the nodes.

### Hackday pocketflow graph

```mermaid
stateDiagram-v2
    [*] --> Decision
    Decision --> WebSearch
    Decision --> Location
    Decision --> UserInput
    Decision --> ReadWebPage



    Location --> Decision
    UserInput --> Decision
    ReadWebPage --> Decision


    Decision --> Answer
    Answer --> [*]
```

### Setup guide

#### Install uv (skip if you already have it)

`brew install uv`

#### Setup

```bash
cd /Users/rmr/Documents/repos/private/ai-hackday-pocketflow
uv venv
source .venv/bin/activate
uv sync
```

#### Environment variables

```bash
# Add env (append if you already have .env)
cat >> .env <<'EOF'
OPENAI_API_KEY=sk-your_openai_key
LANGFUSE_SECRET_KEY=your_langfuse_secret
LANGFUSE_PUBLIC_KEY=your_langfuse_public
LANGFUSE_HOST=http`://cloud.langfuse.com
USE_LANGFUSE=true
EOF
```

If you don’t want Langfuse, set USE_LANGFUSE=false (but keep the keys present to satisfy settings).

#### Run
`robotin`

### Example usage
<img width="947" height="788" alt="image" src="https://github.com/user-attachments/assets/7c9f60e6-92dd-47ac-9394-a24896e96829" />
