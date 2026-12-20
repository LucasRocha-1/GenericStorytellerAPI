"""Event catalog + storyteller orchestrator."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence

from .brains import DirectorBrain, IBrain, MicroBrain
from .models import EventCandidate, EventContext, EventOutcome, StoryRestriction
from .restrictions import RestrictionManager


@dataclass
class CatalogEntry:
    event_id: str
    tags: List[str] = field(default_factory=list)
    base_priority: float = 0.5
    metadata: Dict[str, Any] = field(default_factory=dict)


class EventCatalog:
    """Host-owned registry of events the storyteller may propose."""

    def __init__(self) -> None:
        self._entries: Dict[str, CatalogEntry] = {}

    def register(
        self,
        event_id: str,
        tags: Optional[Sequence[str]] = None,
        base_priority: float = 0.5,
        **metadata: Any,
    ) -> None:
        self._entries[event_id] = CatalogEntry(
            event_id=event_id,
            tags=list(tags or []),
            base_priority=base_priority,
            metadata=dict(metadata),
        )

    def unregister(self, event_id: str) -> None:
        self._entries.pop(event_id, None)

    def get(self, event_id: str) -> Optional[CatalogEntry]:
        return self._entries.get(event_id)

    @property
    def all_ids(self) -> List[str]:
        return list(self._entries.keys())

    def tags_for(self, event_id: str) -> List[str]:
        e = self._entries.get(event_id)
        return list(e.tags) if e else []

    def tag_map(self) -> Dict[str, List[str]]:
        return {eid: list(e.tags) for eid, e in self._entries.items()}

    def ids_matching_tags(self, tags: Sequence[str]) -> List[str]:
        want = set(tags)
        return [
            eid
            for eid, e in self._entries.items()
            if want & set(e.tags)
        ]


class StorytellerOrchestrator:
    """
    Collects proposals from Director + micro-brains, applies restrictions,
    picks the best candidate, and routes outcome feedback.
    """

    def __init__(self, catalog: Optional[EventCatalog] = None) -> None:
        self.catalog = catalog or EventCatalog()
        self.restrictions = RestrictionManager()
        self._director: Optional[DirectorBrain] = None
        self._micro: List[IBrain] = []
        self._tension = 0.0
        self._tick = 0
        self._last_candidate: Optional[EventCandidate] = None

    # --- setup ---

    def set_director(self, director: DirectorBrain) -> None:
        self._director = director
        for m in self._micro:
            director.register_micro_brain(m)

    def add_micro_brain(self, brain: IBrain) -> None:
        self._micro.append(brain)
        if self._director:
            self._director.register_micro_brain(brain)

    def remove_micro_brain(self, brain_id: str) -> None:
        self._micro = [b for b in self._micro if b.id != brain_id]

    @property
    def tension(self) -> float:
        return self._tension

    def set_tension(self, value: float) -> None:
        self._tension = max(0.0, min(1.0, value))

    def raise_tension(self, amount: float) -> None:
        self.set_tension(self._tension + amount)

    def lower_tension(self, amount: float) -> None:
        self.set_tension(self._tension - amount)

    # --- main loop ---

    def tick(self, delta_ticks: int = 1) -> None:
        self._tick += delta_ticks
        effective = max(0.0, min(1.0, self._tension + self.restrictions.menace_bias * 0.3))
        if self._director:
            self._director.tick(self._tick, effective)
        for b in self._micro:
            b.tick(self._tick, effective)

    def propose(self, context: Optional[EventContext] = None) -> Optional[EventCandidate]:
        ctx = context or EventContext()
        ctx.tension = self._tension
        ctx.tick = self._tick
        ctx.active_restriction_ids = [r.id for r in self.restrictions.active]

        # Apply restriction bias into working tension for brains
        working_tension = max(0.0, min(1.0, ctx.tension + self.restrictions.menace_bias * 0.3))
        ctx.tension = working_tension

        tag_map = self.catalog.tag_map()
        candidates: List[EventCandidate] = []

        # Micro-brains propose on tag-filtered subsets when they declare preferred tags
        for brain in self._micro:
            preferred = getattr(brain, "_preferred_tags", None) or []
            if preferred:
                ids = self.catalog.ids_matching_tags(preferred)
            else:
                ids = self.catalog.all_ids
            if not ids:
                continue
            c = brain.propose(ctx, ids)
            if c:
                # Merge catalog tags
                c.tags = list(dict.fromkeys((c.tags or []) + tag_map.get(c.event_id, [])))
                entry = self.catalog.get(c.event_id)
                if entry:
                    c.priority = max(c.priority, entry.base_priority * 0.5 + c.priority * 0.5)
                candidates.append(c)

        # Director always gets a say over the full catalog
        if self._director and self.catalog.all_ids:
            c = self._director.propose(ctx, self.catalog.all_ids)
            if c:
                c.tags = list(dict.fromkeys((c.tags or []) + tag_map.get(c.event_id, [])))
                candidates.append(c)

        if not candidates:
            return None

        # Restrictions: filter then boost forced
        candidates = self.restrictions.filter_candidates(candidates, tag_map)
        candidates = self.restrictions.boost_forced(candidates, tag_map)

        if not candidates:
            return None

        # Pick highest priority (stable: first max)
        best = max(candidates, key=lambda x: x.priority)
        self._last_candidate = best
        return best

    def notify_outcome(self, candidate: EventCandidate, outcome: EventOutcome) -> None:
        if self._director:
            self._director.notify_outcome(candidate, outcome)
        for b in self._micro:
            b.notify_outcome(candidate, outcome)

        # Global tension response (mirrors original Director behaviour)
        if outcome == EventOutcome.PLAYER_THRIVED:
            self.lower_tension(0.08)
        elif outcome == EventOutcome.PLAYER_SUFFERED:
            self.raise_tension(0.12)
        elif outcome == EventOutcome.PLAYER_EXPLOITED:
            self.raise_tension(0.18)
        elif outcome == EventOutcome.PLAYER_IGNORED:
            self.raise_tension(0.03)

    def snapshot(self) -> Dict[str, Any]:
        return {
            "tick": self._tick,
            "tension": self._tension,
            "menace_bias": self.restrictions.menace_bias,
            "active_restrictions": [r.id for r in self.restrictions.active],
            "micro_brains": [b.id for b in self._micro],
            "catalog_size": len(self.catalog.all_ids),
            "last_candidate": (
                {
                    "event_id": self._last_candidate.event_id,
                    "priority": self._last_candidate.priority,
                    "source": self._last_candidate.source_brain_id,
                }
                if self._last_candidate
                else None
            ),
        }
