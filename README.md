# Dual-Mode Agent (ECS Architecture)

A minimal demo of a dual-mode AI agent built with **ECS (Entity-Component-System)** architecture.

> Agent = Entity tree in a World  
> Identity/Skills/Steps = Components (pure data)  
> Execute/Analyze/Apply = Systems (pure functions)

## Why ECS?

Traditional OOP: `agent.execute_task()` — behavior is hard-coded in class methods.

ECS: `execute_task_system(world)` — behavior is data-driven. The agent's entire configuration is an entity tree that can be inspected, modified, and serialized at runtime.

This is the core idea from [Beet Stack](https://beetstack.dev/blog/post-10): **Application-Level Homoiconicity** — when code and data share the same representation (entity hierarchies), agents can modify themselves.

## Architecture

```
World
├── Entity 0: Agent Root
│   ├── AgentSelf { name, version }
│   ├── Identity { role, tone, constraints }
│   ├── ExecutionHistory { records[] }
│   ├── TuningHistory { entries[] }
│   └── Children { [1, 2, 3, 4, 5, 6, 7] }
│
├── Entity 1: WebSearch Skill
│   ├── Skill { type: "web_search", enabled: true, config: {...} }
│   └── Parent { 0 }
├── Entity 2: CodeExecution Skill
│   ├── Skill { type: "code_execution", enabled: false, ... }
│   └── Parent { 0 }
├── Entity 3: FileReading Skill
│   ├── Skill { type: "file_reading", enabled: false, ... }
│   └── Parent { 0 }
├── Entity 4: Understand Step
│   ├── ControlStep { name: "understand", prompt: "...", order: 1 }
│   └── Parent { 0 }
├── Entity 5: Plan Step
│   ├── ControlStep { name: "plan", prompt: "...", order: 2 }
│   └── Parent { 0 }
├── Entity 6: Execute Step
│   ├── ControlStep { name: "execute", prompt: "...", order: 3 }
│   └── Parent { 0 }
└── Entity 7: Respond Step
    ├── ControlStep { name: "respond", prompt: "...", order: 4 }
    └── Parent { 0 }
```

## Files

| File | Purpose |
|------|---------|
| `ecs.py` | Minimal ECS World implementation (entities, components, queries) |
| `components.py` | Component definitions (pure data structs) |
| `systems.py` | System functions (task execution, tuning analysis, apply changes) |
| `main.py` | Interactive CLI |

## Quick Start

```bash
python main.py
```

### Task Mode (default)
Type any task to execute:

```
[TASK] Generic Assistant v1.0.0
> Find recent papers on quantum error correction

==================================================
TASK: Find recent papers on quantum error correction
AGENT: Generic Assistant v1.0.0
==================================================

[Step 1/4] understand
  Prompt: Restate the user's goal
  Result for 'understand': User wants quantum error correction papers from 2024
  ✓ Done

[Step 2/4] plan
  Prompt: Break down into steps
  Result for 'plan': 1. Search arXiv 2. Filter by date 3. Summarize top 5
  ✓ Done
...

Satisfied? (1-5, or 'no'): 3
Notes? (optional): results too shallow, need more sources
```

### Tune Mode
When results are unsatisfactory:

```
> /tune

[→] Switched to TUNE MODE

==================================================
TUNE MODE: Analyzing execution history
==================================================
  Agent: Generic Assistant v1.0.0
  Recent executions: 3
  Low satisfaction (≤3): 2

--- Proposed Changes ---

  [1] Increase web_search max_results
      Reason: User requested deeper/more comprehensive results

  [2] Add verification step to control flow
      Reason: User noted missing source verification

  Select: 1,2

[✓] Applied 2 changes. New version: 1.1.0
```

Behind the scenes, Tune Mode is running **systems** that:
1. `analyze_history_system(world)` — queries ExecutionHistory, generates TuningProposal
2. `apply_tuning_system(world, ...)` — mutates components and spawns new entities

### Inspect the ECS World

```
> /inspect

  ECS World State:
  - Total entities: 8
  - Component types: [<class 'AgentSelf'>, <class 'Identity'>, ...]
    Entity 0: AgentSelf, Identity, History(3), Children(7)
    Entity 1: Skill(web_search), Parent(0)
    Entity 2: Skill(code_execution), Parent(0)
    Entity 3: Skill(file_reading), Parent(0)
    Entity 4: Step(understand), Parent(0)
    Entity 5: Step(plan), Parent(0)
    Entity 6: Step(execute), Parent(0)
    Entity 7: Step(respond), Parent(0)
```

### Export & Import

```
> /export
  Filename [agent-export.json]: my-agent.json
  Exported to my-agent.json
```

The export is a snapshot of the entire ECS world — all entities and their components.

## Commands

| Command | Description |
|---------|-------------|
| `<task>` | Execute task (Task Mode) |
| `/tune` | Enter Tune Mode — analyze history, propose component mutations |
| `/task` | Return to Task Mode |
| `/export` | Export ECS world snapshot to JSON |
| `/inspect` | Show all entities and their components |
| `/history` | Show recent execution records |
| `/quit` | Exit and auto-export |

## Design Principles

1. **Agent as Entity Tree** — Not an object. A collection of entities with components.
2. **Components are Pure Data** — No methods. Just structs with fields.
3. **Systems are Pure Functions** — They query the world, never own state.
4. **Self-Modification is Component Mutation** — Tune Mode doesn't edit JSON keys; it mutates components and spawns/despawns entities.
5. **Serialization is Reflection** — The world can snapshot itself because components are plain data.

## Limitations

This is a minimal Python demo. LLM calls are simulated with user input.

In a production system:
- LLM calls would be real API invocations
- Skills would call actual tools
- The ECS world would run in Bevy (Rust) for performance

## Related

- [Beet Stack](https://beetstack.dev/blog) — The design philosophy
- [Application-Level Homoiconicity](https://beetstack.dev/blog/post-10) — Code as entity trees
- [Malleable Application Framework](https://beetstack.dev/blog/post-7) — Runtime modification

## License

MIT
