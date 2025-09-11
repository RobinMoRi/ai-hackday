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
