"""Core hat-based orchestration engine.

From Post 35: Hat-based sessions achieved 94% task completion with a 2%
contradiction rate, compared to 67% completion and 34% contradictions
for monolithic sessions. The key insight: one hat, one event, then stop.
"""

from __future__ import annotations

import json
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Callable


class HatStatus(Enum):
    """Status of a hat execution."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass(frozen=True)
class HatEvent:
    """An event emitted by a hat execution.

    Events are the transitions between hats. Each hat emits exactly one event
    when it completes, and that event triggers the next hat in the pipeline.
    """

    event_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    hat_name: str = ""
    event_type: str = ""  # e.g., "plan_ready", "build_complete", "review_passed"
    payload: dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_id": self.event_id,
            "hat_name": self.hat_name,
            "event_type": self.event_type,
            "payload": self.payload,
            "timestamp": self.timestamp,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> HatEvent:
        return cls(
            event_id=data.get("event_id", uuid.uuid4().hex[:12]),
            hat_name=data.get("hat_name", ""),
            event_type=data.get("event_type", ""),
            payload=data.get("payload", {}),
            timestamp=data.get("timestamp", time.time()),
        )


@dataclass(frozen=True)
class HatResult:
    """Result of a single hat execution."""

    hat_name: str
    status: HatStatus
    event: HatEvent | None = None
    output: dict[str, Any] = field(default_factory=dict)
    duration_seconds: float = 0.0
    error: str | None = None


# Type alias for hat handler functions.
# A handler receives the triggering event and returns an event to emit.
HatHandler = Callable[[HatEvent], HatEvent]


@dataclass
class Hat:
    """A single-purpose agent role.

    Each hat represents one focused task: planning, building, reviewing, etc.
    The hat executes its handler, emits one event, and terminates.
    This is the fundamental unit of the orchestration pattern.
    """

    name: str
    description: str
    handler: HatHandler
    triggers_on: list[str] = field(default_factory=list)  # Event types that activate this hat
    max_retries: int = 1
    timeout_seconds: float = 300.0

    def execute(self, trigger_event: HatEvent) -> HatResult:
        """Execute this hat's handler with the trigger event.

        Returns a HatResult containing the emitted event or error info.
        The handler runs synchronously — each hat is a single focused operation.
        """
        start_time = time.time()
        attempts = 0

        while attempts < self.max_retries:
            attempts += 1
            try:
                emitted_event = self.handler(trigger_event)
                duration = time.time() - start_time
                return HatResult(
                    hat_name=self.name,
                    status=HatStatus.COMPLETED,
                    event=emitted_event,
                    duration_seconds=duration,
                )
            except Exception as exc:
                if attempts >= self.max_retries:
                    duration = time.time() - start_time
                    return HatResult(
                        hat_name=self.name,
                        status=HatStatus.FAILED,
                        error=str(exc),
                        duration_seconds=duration,
                    )

        duration = time.time() - start_time
        return HatResult(
            hat_name=self.name,
            status=HatStatus.FAILED,
            error="Exhausted retries",
            duration_seconds=duration,
        )


class HatOrchestrator:
    """Orchestrates hat execution through event-driven transitions.

    The orchestrator holds the hat registry and the event log. When an event
    is emitted, it finds all hats that trigger on that event type and executes
    them in sequence. Each hat gets a fresh context (the event payload),
    ensuring small contexts and reliable outputs.
    """

    def __init__(self, event_log_path: Path | None = None) -> None:
        self._hats: dict[str, Hat] = {}
        self._event_log: list[HatEvent] = []
        self._result_log: list[HatResult] = []
        self._event_log_path = event_log_path

    def register(self, hat: Hat) -> None:
        """Register a hat with the orchestrator."""
        self._hats[hat.name] = hat

    def get_hat(self, name: str) -> Hat | None:
        return self._hats.get(name)

    @property
    def hats(self) -> list[Hat]:
        return list(self._hats.values())

    @property
    def event_log(self) -> list[HatEvent]:
        return list(self._event_log)

    @property
    def result_log(self) -> list[HatResult]:
        return list(self._result_log)

    def dispatch(self, event: HatEvent) -> list[HatResult]:
        """Dispatch an event, triggering all hats that listen for it.

        This is the core loop: event -> find matching hats -> execute each ->
        collect emitted events -> dispatch those events recursively.

        The recursion terminates when no hats match the emitted events,
        or when a hat fails (breaking the chain).
        """
        self._log_event(event)
        results: list[HatResult] = []

        # Find hats triggered by this event type
        triggered_hats = [
            hat for hat in self._hats.values() if event.event_type in hat.triggers_on
        ]

        for hat in triggered_hats:
            result = hat.execute(event)
            results.append(result)
            self._result_log.append(result)

            if result.status == HatStatus.COMPLETED and result.event is not None:
                # Recursively dispatch the emitted event
                child_results = self.dispatch(result.event)
                results.extend(child_results)
            elif result.status == HatStatus.FAILED:
                # Chain breaks on failure — emit a failure event for observability
                failure_event = HatEvent(
                    hat_name=hat.name,
                    event_type=f"{hat.name}_failed",
                    payload={"error": result.error or "Unknown error"},
                )
                self._log_event(failure_event)
                break

        return results

    def run_pipeline(self, initial_event: HatEvent) -> list[HatResult]:
        """Run a full pipeline starting from an initial event.

        Convenience method that dispatches the initial event and returns
        all results from the entire chain.
        """
        return self.dispatch(initial_event)

    def _log_event(self, event: HatEvent) -> None:
        self._event_log.append(event)
        if self._event_log_path is not None:
            with open(self._event_log_path, "a") as f:
                f.write(event.to_json() + "\n")

    def summary(self) -> dict[str, Any]:
        """Returns a summary of all hat executions."""
        completed = sum(1 for r in self._result_log if r.status == HatStatus.COMPLETED)
        failed = sum(1 for r in self._result_log if r.status == HatStatus.FAILED)
        total_duration = sum(r.duration_seconds for r in self._result_log)
        return {
            "total_hats_executed": len(self._result_log),
            "completed": completed,
            "failed": failed,
            "total_events": len(self._event_log),
            "total_duration_seconds": round(total_duration, 3),
        }
