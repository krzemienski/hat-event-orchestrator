"""Hat-based event-driven orchestration for AI agent coordination.

The 'one hat, one event, then stop' pattern that makes long-running agents reliable.
Each iteration wears one hat (planner, builder, reviewer), performs one focused task,
emits one event, then terminates. Small contexts produce reliable outputs.
"""

from hat_event_orchestrator.core import (
    Hat,
    HatEvent,
    HatOrchestrator,
    HatResult,
    HatStatus,
)
from hat_event_orchestrator.registry import HatRegistry

__all__ = [
    "Hat",
    "HatEvent",
    "HatOrchestrator",
    "HatRegistry",
    "HatResult",
    "HatStatus",
]
