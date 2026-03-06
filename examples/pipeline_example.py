"""Example: Running the standard hat pipeline for a feature task."""

from hat_event_orchestrator.core import Hat, HatEvent, HatOrchestrator
from hat_event_orchestrator.registry import HatRegistry


def main() -> None:
    # Create orchestrator
    orchestrator = HatOrchestrator()

    # Register the standard pipeline (plan -> build -> review -> verify)
    HatRegistry.build_standard_pipeline(orchestrator)

    # Or register custom hats:
    def security_handler(event: HatEvent) -> HatEvent:
        """Custom security review hat."""
        print(f"  [security] Scanning artifacts from {event.hat_name}...")
        return HatEvent(
            hat_name="security",
            event_type="security_passed",
            payload={"vulnerabilities": 0, "scan_type": "SAST"},
        )

    orchestrator.register(Hat(
        name="security",
        description="Security scan of build artifacts",
        handler=security_handler,
        triggers_on=["review_passed"],
    ))

    # Start the pipeline with a task
    initial_event = HatEvent(
        hat_name="user",
        event_type="task_created",
        payload={"task": "Implement user authentication with OAuth2"},
    )

    print("Starting hat pipeline...")
    print("=" * 60)

    results = orchestrator.run_pipeline(initial_event)

    print("=" * 60)
    print(f"\nPipeline complete:")
    for result in results:
        status = "PASS" if result.status.value == "completed" else "FAIL"
        print(f"  [{status}] {result.hat_name} ({result.duration_seconds:.3f}s)")

    summary = orchestrator.summary()
    print(f"\nSummary: {summary['completed']}/{summary['total_hats_executed']} hats completed")
    print(f"Events: {summary['total_events']}")


if __name__ == "__main__":
    main()
