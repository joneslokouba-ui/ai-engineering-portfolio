# Architecture

```mermaid
flowchart TD
    U[User message] --> G1[Guardrail 1: redact input]
    G1 --> H[(History + saved preferences)]
    H --> G2[Guardrail 2: scrub outgoing request]
    G2 --> L[LLM via LLMClient]
    L -->|final text| R[Reply + trace]
    L -->|tool call| G3{Guardrail 3: tool-call check}
    G3 -->|reject| B[BLOCKED message to model]
    G3 -->|tier 2| A{Human approval}
    A -->|declined| D[DECLINED message to model]
    A -->|approved| T[Run tool]
    G3 -->|allow| T
    T --> G4[Guardrail 4: sanitize output]
    G4 --> H
    B --> H
    D --> H
    H -.->|step budget| S[Stop: budget exhausted]
```

Every box that is not the LLM is plain Python with unit tests. Every transition writes a trace
event.