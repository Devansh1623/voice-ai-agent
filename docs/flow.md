# Flow diagram

```mermaid
flowchart TD
    A([Start]) --> N[next_call<br/>take the next visit]
    N -->|visit left| C[Calling agent<br/>1 confirm, 2 cancel, 3 reschedule]
    N -->|no visits left| F[Decision agent: fill_schedule<br/>open slots go to the waiting list]
    F --> Z([End])

    C -->|confirm or reschedule| D[Detail agent<br/>one question, reply becomes JSON]
    C -->|cancel| S[Decision agent<br/>keep, move or cancel, with a reason]
    C -->|no answer, wrong key,<br/>danger, do not call| H[Human handoff]

    D -->|something still missing| D
    D -->|customer asks a question| Q[FAQ agent - RAG]
    D -->|all details known| S
    D -->|danger, unclear, model failed| H

    Q -->|answer found| D
    Q -->|not in the FAQ| H
    H -->|only a question: call goes on| D
    H -->|call is over| N
    S --> N
```
