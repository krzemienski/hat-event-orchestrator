# Hat Event Orchestrator

Hat-based event-driven orchestration for AI agent coordination. The "one hat, one event, then stop" pattern that makes long-running agents reliable.

## Quick Start

```bash
pip install -e .
hat-orchestrator run "Implement user authentication with OAuth2"
```

## Architecture

Each **hat** is a single-purpose agent role (planner, builder, reviewer). A hat executes one focused task, emits one event, then terminates. Events drive transitions between hats. Small contexts produce reliable outputs.

Results from 505 topic signals: 94% task completion with 2% contradiction rate (vs 67%/34% for monolithic sessions).

## Usage

```python
from hat_event_orchestrator import HatOrchestrator, HatEvent
from hat_event_orchestrator.registry import HatRegistry

orchestrator = HatOrchestrator()
HatRegistry.build_standard_pipeline(orchestrator)

results = orchestrator.run_pipeline(HatEvent(
    hat_name="user",
    event_type="task_created",
    payload={"task": "Build login screen"},
))
```

## Standard Pipeline

`task_created` -> **Planner** -> `plan_ready` -> **Builder** -> `build_complete` -> **Reviewer** -> `review_passed` -> **Verifier** -> `task_complete`

If review fails: **Fixer** -> `build_complete` (loops back to Reviewer).

## Files

| File | Description |
|------|-------------|
| `core.py` | Hat, HatEvent, HatOrchestrator, Effect types |
| `registry.py` | Pre-built hat definitions for standard pipeline |
| `cli.py` | Command-line interface |

Part of the [Agentic Development](https://github.com/krzemienski/agentic-development-guide) blog series — Post 35.
