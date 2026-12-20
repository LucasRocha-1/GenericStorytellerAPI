"""Tag-based narrative restriction engine."""

from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Sequence

from .models import EventCandidate, StoryRestriction


class RestrictionManager:
    """
    Holds active StoryRestrictions and filters / biases candidates.
    Pure data + rules — no engine dependency.
    """

    def __init__(self) -> None:
        self._by_id: Dict[str, StoryRestriction] = {}

    def activate(self, restriction: StoryRestriction) -> None:
        restriction.is_active = True
        self._by_id[restriction.id] = restriction

    def deactivate(self, restriction_id: str) -> None:
        r = self._by_id.get(restriction_id)
        if r:
            r.is_active = False

    def remove(self, restriction_id: str) -> None:
        self._by_id.pop(restriction_id, None)

    def get(self, restriction_id: str) -> Optional[StoryRestriction]:
        return self._by_id.get(restriction_id)

    def is_active(self, restriction_id: str) -> bool:
        r = self._by_id.get(restriction_id)
        return bool(r and r.is_active)

    @property
    def active(self) -> List[StoryRestriction]:
        return [r for r in self._by_id.values() if r.is_active]

    @property
    def menace_bias(self) -> float:
        """Combined tension bias from all active restrictions."""
        return sum(r.menace_bias for r in self.active)

    def filter_candidates(
        self,
        candidates: Sequence[EventCandidate],
        event_tags: Dict[str, Sequence[str]],
    ) -> List[EventCandidate]:
        """
        Drop candidates blocked by any active restriction.
        event_tags: event_id -> list of tags known by the host/catalog.
        """
        if not self.active:
            return list(candidates)

        result: List[EventCandidate] = []
        for c in candidates:
            tags = set(event_tags.get(c.event_id, c.tags or []))
            if self._is_blocked(c.event_id, tags):
                continue
            if not self._passes_allowed(tags):
                continue
            result.append(c)
        return result

    def boost_forced(
        self,
        candidates: Sequence[EventCandidate],
        event_tags: Dict[str, Sequence[str]],
    ) -> List[EventCandidate]:
        """Raise priority of candidates matching forced tags / ids."""
        if not self.active:
            return list(candidates)

        forced_ids = set()
        forced_tags = set()
        for r in sorted(self.active, key=lambda x: -x.priority):
            forced_ids.update(r.forced_event_ids)
            forced_tags.update(r.forced_tags)

        out: List[EventCandidate] = []
        for c in candidates:
            tags = set(event_tags.get(c.event_id, c.tags or []))
            boost = 0.0
            if c.event_id in forced_ids:
                boost = 0.35
            elif tags & forced_tags:
                boost = 0.25
            if boost:
                c = EventCandidate(
                    event_id=c.event_id,
                    priority=c.priority + boost,
                    source_brain_id=c.source_brain_id,
                    tags=list(c.tags),
                    narrative_tag=c.narrative_tag or "forced_by_restriction",
                    chain_id=c.chain_id,
                    suggested_points=c.suggested_points,
                    metadata=dict(c.metadata),
                )
            out.append(c)
        return out

    def _is_blocked(self, event_id: str, tags: set) -> bool:
        for r in self.active:
            if event_id in r.forced_event_ids:
                continue  # forced overrides block for same id
            blocked = set(r.blocked_tags)
            if tags & blocked:
                return True
        return False

    def _passes_allowed(self, tags: set) -> bool:
        """If any active restriction has allowed_tags, candidate must match at least one."""
        for r in self.active:
            if r.allowed_tags:
                if not (tags & set(r.allowed_tags)):
                    return False
        return True
