"""Pre-built hat definitions for common agent workflows.

These are the hats that survived 505 topic signals across 696MB of Ralph
orchestrator logs. Each hat is a single-purpose role with clear input/output contracts.
"""

from __future__ import annotations

from hat_event_orchestrator.core import Hat, HatEvent, HatOrchestrator


class HatRegistry:
    """Factory for common hat configurations.

    Provides pre-built hats for the standard agent workflow:
    plan -> build -> review -> fix (loop) -> complete
    """

    @staticmethod
    def planner(handler=None) -> Hat:
        """The Planner hat: analyzes requirements and produces a plan.

        Triggers on: task_created
        Emits: plan_ready
        """

        def default_handler(event: HatEvent) -> HatEvent:
            task = event.payload.get("task", "")
            return HatEvent(
                hat_name="planner",
                event_type="plan_ready",
                payload={
                    "task": task,
                    "plan": f"Implementation plan for: {task}",
                    "steps": ["analyze", "implement", "validate"],
                },
            )

        return Hat(
            name="planner",
            description="Analyzes requirements and produces an implementation plan",
            handler=handler or default_handler,
            triggers_on=["task_created"],
        )

    @staticmethod
    def builder(handler=None) -> Hat:
        """The Builder hat: implements code based on a plan.

        Triggers on: plan_ready
        Emits: build_complete
        """

        def default_handler(event: HatEvent) -> HatEvent:
            plan = event.payload.get("plan", "")
            return HatEvent(
                hat_name="builder",
                event_type="build_complete",
                payload={
                    "plan": plan,
                    "artifacts": [],
                    "files_changed": 0,
                },
            )

        return Hat(
            name="builder",
            description="Implements code based on the plan",
            handler=handler or default_handler,
            triggers_on=["plan_ready"],
        )

    @staticmethod
    def reviewer(handler=None) -> Hat:
        """The Reviewer hat: reviews completed work for correctness.

        Triggers on: build_complete
        Emits: review_passed or review_failed
        """

        def default_handler(event: HatEvent) -> HatEvent:
            return HatEvent(
                hat_name="reviewer",
                event_type="review_passed",
                payload={
                    "verdict": "approved",
                    "issues": [],
                },
            )

        return Hat(
            name="reviewer",
            description="Reviews completed work for correctness and quality",
            handler=handler or default_handler,
            triggers_on=["build_complete"],
        )

    @staticmethod
    def fixer(handler=None) -> Hat:
        """The Fixer hat: addresses issues found during review.

        Triggers on: review_failed
        Emits: build_complete (cycles back to review)
        """

        def default_handler(event: HatEvent) -> HatEvent:
            issues = event.payload.get("issues", [])
            return HatEvent(
                hat_name="fixer",
                event_type="build_complete",
                payload={
                    "fixed_issues": issues,
                    "files_changed": len(issues),
                },
            )

        return Hat(
            name="fixer",
            description="Fixes issues found during review",
            handler=handler or default_handler,
            triggers_on=["review_failed"],
            max_retries=3,
        )

    @staticmethod
    def verifier(handler=None) -> Hat:
        """The Verifier hat: validates the final result with evidence.

        Triggers on: review_passed
        Emits: task_complete
        """

        def default_handler(event: HatEvent) -> HatEvent:
            return HatEvent(
                hat_name="verifier",
                event_type="task_complete",
                payload={
                    "evidence": ["build_passed", "review_approved"],
                    "verified": True,
                },
            )

        return Hat(
            name="verifier",
            description="Validates the final result with evidence",
            handler=handler or default_handler,
            triggers_on=["review_passed"],
        )

    @classmethod
    def build_standard_pipeline(cls, orchestrator: HatOrchestrator) -> None:
        """Registers the standard plan->build->review->verify pipeline."""
        orchestrator.register(cls.planner())
        orchestrator.register(cls.builder())
        orchestrator.register(cls.reviewer())
        orchestrator.register(cls.fixer())
        orchestrator.register(cls.verifier())
