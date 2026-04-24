# Dual-Mode Agent

A minimal demo of a dual-mode AI agent: **Task Mode** for execution, **Tune Mode** for self-optimization.

Inspired by the [Beet Stack](https://beetstack.dev/blog) design philosophy — agents as data (JSON), not code.

## Concept

```
Agent = one JSON file (identity + skills + control_flow)

User tries task → not satisfied → /tune → agent analyzes history → proposes diff → user confirms
         ↓ satisfied                                                        ↓ retry
    export JSON ✓                                                   repeat until happy
```

## Quick Start

```bash
python main.py
```

This creates a default `agent.json` and starts the interactive shell.

## Usage

### Task Mode (default)
Type any task description to execute:

```
[TASK] Generic Assistant v1.0.0
> Find recent papers on quantum error correction

==================================================
TASK: Find recent papers on quantum error correction
AGENT: Generic Assistant v1.0.0
==================================================

[Step 1/4] understand
  Prompt: Restate the user's goal and identify what needs to be done
  Enter result: 'User wants recent quantum error correction papers'
  ✓ Done

[Step 2/4] plan
  Prompt: Break down the task into specific steps
  Enter result: '1. Search arXiv 2. Filter by date 3. Summarize top 5'
  ✓ Done

...

Satisfied? (1-5, or 'no'): 3
Any notes? (optional): results too shallow, need more sources
```

### Tune Mode
When results are unsatisfactory, switch to Tune Mode:

```
> /tune

[→] Switched to TUNE MODE

==================================================
TUNE MODE: Analyzing recent performance
==================================================
  Recent executions: 3
  Low satisfaction (≤3): 2
  Failed: 0

--- Proposed Changes ---

  [1] Increase search result depth
      Reason: User requested deeper/more comprehensive results
      Action: replace at skills.web_search.max_results

  [2] Add a verification step to control flow
      Reason: User noted missing source verification in recent tasks
      Action: append at control_flow.steps

  [0] Reject all
  [a] Accept all

  Select (comma-separated, e.g., 1,2 or a): 1,2

[✓] Applied 2 changes. New version: 1.1.0

Use /task to return to Task Mode
```

### Export & Share
When satisfied, export your tuned agent:

```bash
> /export my-research-agent.json
```

Later, or on another machine:

```bash
python main.py --import my-research-agent.json
```

Or share the JSON file with others — it's self-contained.

## Commands

| Command | Description |
|---------|-------------|
| `<task>` | Execute a task (Task Mode) |
| `/tune` | Enter Tune Mode — analyze history and propose improvements |
| `/task` | Return to Task Mode |
| `/export [file]` | Export agent config to JSON |
| `/show` | Show current agent config |
| `/history` | Show recent execution history |
| `/diff` | Show changes from original config |
| `/quit` | Exit and auto-export |

## Agent JSON Structure

```json
{
  "agent_id": "unique-id",
  "name": "Agent Name",
  "version": "1.0.0",
  "identity": {
    "role": "System prompt...",
    "tone": "concise",
    "constraints": ["rule 1", "rule 2"]
  },
  "skills": {
    "web_search": { "enabled": true, "max_results": 10 },
    "code_execution": { "enabled": false }
  },
  "control_flow": {
    "steps": [
      { "name": "understand", "prompt": "..." },
      { "name": "execute", "prompt": "..." }
    ]
  },
  "tuning_history": []
}
```

## Design Principles

1. **Agent as Data** — The entire agent is a JSON file. No code changes needed to modify behavior.
2. **User-Driven Evolution** — The user decides when to optimize, not an autonomous loop.
3. **Transparent** — Every proposed change shows a clear diff and rationale.
4. **Portable** — Share tuned agents like sharing Vim configs or Photoshop presets.
5. **Reversible** — Full `tuning_history` keeps audit trail; any version restorable.

## Limitations (Demo)

This is a minimal demo. LLM calls are simulated with user input. In a production version:
- Steps would invoke actual LLM APIs
- Skills would call real tools (search, code execution, etc.)
- Tune Mode would use LLM reflection for more sophisticated analysis

## Related

- [Beet Stack Blog](https://beetstack.dev/blog) — The design philosophy behind this pattern
- [Application-Level Homoiconicity](https://beetstack.dev/blog/post-10) — Code as data, agents as entity trees

## License

MIT
