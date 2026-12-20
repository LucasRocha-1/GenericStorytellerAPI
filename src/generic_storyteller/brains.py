"""Director and micro-brain implementations."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional, Sequence

from .models import (
    EventCandidate,
    EventContext,
    EventOutcome,
    MicroBrainRole,
)


class IBrain(ABC):
    """Common contract for Director and micro-brains."""

    @property
    @abstractmethod
    def id(self) -> str: ...

    @property
    @abstractmethod
    def type_name(self) -> str: ...

    @property
    @abstractmethod
    def is_temporary(self) -> bool: ...

    @property
    @abstractmethod
    def current_internal_tension(self) -> float: ...

    @abstractmethod
    def tick(self, tick: int, tension: float) -> None:
        """Cheap periodic update."""

    @abstractmethod
    def propose(self, context: EventContext, available_event_ids: Sequence[str]) -> Optional[EventCandidate]:
        """Return a candidate or None."""

    def notify_outcome(self, candidate: EventCandidate, outcome: EventOutcome) -> None:
        """Optional learning / adaptation hook."""
        return None


class DirectorBrain(IBrain):
    """
    Macro-brain: knows global tension, coordinates micro-brains,
    never 'cheats' — only prioritises / filters / points.
    """

    def __init__(self, brain_id: str = "director_main") -> None:
        self._id = brain_id
        self._tension = 0.0
        self._micro_brains: List[IBrain] = []
        self._last_coord_tick = 0
        self._sequence_index = 0

    @property
    def id(self) -> str:
        return self._id

    @property
    def type_name(self) -> str:
        return "Director"

    @property
    def is_temporary(self) -> bool:
        return False

    @property
    def current_internal_tension(self) -> float:
        return self._tension

    def register_micro_brain(self, brain: IBrain) -> None:
        if brain not in self._micro_brains:
            self._micro_brains.append(brain)

    def unregister_micro_brain(self, brain: IBrain) -> None:
        if brain in self._micro_brains:
            self._micro_brains.remove(brain)

    def tick(self, tick: int, tension: float) -> None:
        self._tension = max(0.0, min(1.0, tension))
        if tick - self._last_coord_tick > 600:
            self._last_coord_tick = tick
            # Host can react to high tension by spawning temporary brains externally

    def propose(self, context: EventContext, available_event_ids: Sequence[str]) -> Optional[EventCandidate]:
        # Director prefers high-priority structural events when tension is high
        if not available_event_ids:
            return None
        # Mild bias: higher tension → slightly higher priority on first available
        base = 0.35 + 0.4 * context.tension
        event_id = available_event_ids[0]
        return EventCandidate(
            event_id=event_id,
            priority=base,
            source_brain_id=self.id,
            tags=[],
            narrative_tag="director_default",
        )

    def notify_outcome(self, candidate: EventCandidate, outcome: EventOutcome) -> None:
        # Tension is owned by the orchestrator; director only observes
        pass

    @property
    def micro_brains(self) -> Sequence[IBrain]:
        return tuple(self._micro_brains)


class MicroBrain(IBrain):
    """Specialised proposer focused on a role and preferred tags."""

    def __init__(
        self,
        brain_id: str,
        role: MicroBrainRole = MicroBrainRole.GENERIC,
        preferred_tags: Optional[Sequence[str]] = None,
        base_priority: float = 0.55,
        temporary: bool = False,
    ) -> None:
        self._id = brain_id
        self._role = role
        self._preferred_tags = list(preferred_tags or [])
        self._base_priority = base_priority
        self._temporary = temporary
        self._tension = 0.0
        self._outcome_boost = 0.0  # small adaptation from feedback

    @property
    def id(self) -> str:
        return self._id

    @property
    def type_name(self) -> str:
        return f"Micro_{self._role.value}"

    @property
    def is_temporary(self) -> bool:
        return self._temporary

    @property
    def role(self) -> MicroBrainRole:
        return self._role

    @property
    def current_internal_tension(self) -> float:
        return self._tension

    def tick(self, tick: int, tension: float) -> None:
        self._tension = tension

    def propose(self, context: EventContext, available_event_ids: Sequence[str]) -> Optional[EventCandidate]:
        if not available_event_ids:
            return None

        # Prefer events whose tags intersect preferred_tags (host should pass tag info via catalog)
        # Here we only have ids; catalog matching is done by orchestrator before calling.
        # Micro-brain simply scores with role bias + outcome adaptation.
        prio = self._base_priority + 0.15 * context.tension + self._outcome_boost
        prio = max(0.0, min(1.5, prio))

        # Style bias if user profile is present (duck-typed)
        profile = context.user_profile
        if profile is not None:
            style = getattr(profile, "style", None)
            if style is not None:
                style_name = style.value if hasattr(style, "value") else str(style)
                if self._role == MicroBrainRole.COMBAT and style_name in ("aggressive", "Aggressive"):
                    prio += 0.12
                if self._role == MicroBrainRole.NARRATIVE and style_name in ("story_driven", "StoryDriven"):
                    prio += 0.12
                if style_name in ("cautious", "Cautious") and self._role == MicroBrainRole.COMBAT:
                    prio -= 0.1

        event_id = available_event_ids[0]
        return EventCandidate(
            event_id=event_id,
            priority=prio,
            source_brain_id=self.id,
            tags=list(self._preferred_tags),
            narrative_tag=self._role.value,
        )

    def notify_outcome(self, candidate: EventCandidate, outcome: EventOutcome) -> None:
        if candidate.source_brain_id != self.id:
            return
        if outcome == EventOutcome.PLAYER_THRIVED:
            self._outcome_boost = max(-0.2, self._outcome_boost - 0.03)
        elif outcome == EventOutcome.PLAYER_SUFFERED:
            self._outcome_boost = min(0.25, self._outcome_boost + 0.05)
        elif outcome == EventOutcome.PLAYER_EXPLOITED:
            self._outcome_boost = min(0.3, self._outcome_boost + 0.08)
