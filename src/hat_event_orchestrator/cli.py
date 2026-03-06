"""CLI interface for the hat-event orchestrator."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from hat_event_orchestrator.core import HatEvent, HatOrchestrator
from hat_event_orchestrator.registry import HatRegistry


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="hat-orchestrator",
        description="Hat-based event-driven orchestration for AI agents",
    )
    subparsers = parser.add_subparsers(dest="command")

    # run: execute a pipeline
    run_parser = subparsers.add_parser("run", help="Run the standard hat pipeline")
    run_parser.add_argument("task", help="Task description to process")
    run_parser.add_argument(
        "--event-log", type=Path, help="Path to write event log"
    )

    # list: show registered hats
    subparsers.add_parser("list", help="List available hats in the standard pipeline")

    # replay: replay events from a log file
    replay_parser = subparsers.add_parser("replay", help="Replay events from a log file")
    replay_parser.add_argument("log_file", type=Path, help="Event log file to replay")

    args = parser.parse_args(argv)

    if args.command == "run":
        _run_pipeline(args.task, args.event_log)
    elif args.command == "list":
        _list_hats()
    elif args.command == "replay":
        _replay_events(args.log_file)
    else:
        parser.print_help()
        sys.exit(1)


def _run_pipeline(task: str, event_log_path: Path | None) -> None:
    orchestrator = HatOrchestrator(event_log_path=event_log_path)
    HatRegistry.build_standard_pipeline(orchestrator)

    initial_event = HatEvent(
        hat_name="user",
        event_type="task_created",
        payload={"task": task},
    )

    print(f"Starting pipeline for: {task}")
    print("-" * 60)

    results = orchestrator.run_pipeline(initial_event)

    for result in results:
        status_icon = "+" if result.status.value == "completed" else "x"
        print(f"  [{status_icon}] {result.hat_name}: {result.status.value} ({result.duration_seconds:.3f}s)")
        if result.error:
            print(f"      Error: {result.error}")

    print("-" * 60)
    summary = orchestrator.summary()
    print(f"Completed: {summary['completed']}/{summary['total_hats_executed']} hats")
    print(f"Events emitted: {summary['total_events']}")
    print(f"Total duration: {summary['total_duration_seconds']}s")


def _list_hats() -> None:
    orchestrator = HatOrchestrator()
    HatRegistry.build_standard_pipeline(orchestrator)
    print("Standard Pipeline Hats:")
    print("-" * 60)
    for hat in orchestrator.hats:
        triggers = ", ".join(hat.triggers_on) if hat.triggers_on else "manual"
        print(f"  {hat.name:12s}  triggers_on=[{triggers}]")
        print(f"  {'':12s}  {hat.description}")
        print()


def _replay_events(log_file: Path) -> None:
    if not log_file.exists():
        print(f"Error: Event log not found: {log_file}")
        sys.exit(1)

    events: list[dict] = []
    with open(log_file) as f:
        for line in f:
            line = line.strip()
            if line:
                events.append(json.loads(line))

    print(f"Replaying {len(events)} events from {log_file}")
    print("-" * 60)
    for event_data in events:
        event = HatEvent.from_dict(event_data)
        print(f"  [{event.hat_name}] -> {event.event_type}")
        if event.payload:
            for key, value in event.payload.items():
                val_str = str(value)[:60]
                print(f"    {key}: {val_str}")


if __name__ == "__main__":
    main()
