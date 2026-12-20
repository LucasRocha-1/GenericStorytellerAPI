"""Data models for the generic storyteller."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Dict, List, Optional, Sequence


class MicroBrainRole(str, Enum):
    COMBAT = "combat"
    NARRATIVE = "narrative"
    ECONOMY = "economy"
    SOCIAL = "social"
    ANOMALY = "anomaly"
    CROSS_MOD = "cross_mod"
    GENERIC = "generic"


class EventOutcome(str, Enum):
    """Feedback after an event was resolved by the host."""

    PLAYER_THRIVED = "player_thrived"  # handled well / strengthened
    PLAYER_SUFFERED = "player_suffered"  # significant losses
    PLAYER_IGNORED = "player_ignored"  # little perceived impact
    PLAYER_EXPLOITED = "player_exploited"  # player "broke" the event
    NEUTRAL = "neutral"


@dataclass
class EventCandidate:
    """A proposal from a brain to fire an event."""

    event_id: str
    priority: float  # 0..1+
    source_brain_id: str
    tags: List[str] = field(default_factory=list)
    narrative_tag: Optional[str] = None
    chain_id: Optional[str] = None
    suggested_points: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.priority = float(self.priority)
        if self.tags is None:
            self.tags = []


@dataclass
class EventContext:
    """Snapshot of world / session state passed to brains."""

    tension: float = 0.0  # menace / pressure gauge 0..1
    days_passed: int = 0
    user_profile: Any = None  # optional UserReactionProfile from UserMachineLearningAPI
    active_restriction_ids: Sequence[str] = field(default_factory=list)
    custom: Dict[str, Any] = field(default_factory=dict)
    tick: int = 0

    def get(self, key: str, default: Any = None) -> Any:
        return self.custom.get(key, default)


@dataclass
class StoryRestriction:
    """Declarative narrative constraint (data-driven)."""

    id: str
    label: str = ""
    description: str = ""
    is_active: bool = True
    blocked_tags: List[str] = field(default_factory=list)
    forced_tags: List[str] = field(default_factory=list)
    forced_event_ids: List[str] = field(default_factory=list)
    allowed_tags: List[str] = field(default_factory=list)  # if non-empty, only these
    block_recruitment_style: bool = False  # generic flag for hosts that care
    force_sequence: bool = False
    menace_bias: float = 0.0  # permanent tension bias -1..+1
    priority: int = 50

    @staticmethod
    def single_player_isolation() -> "StoryRestriction":
        return StoryRestriction(
            id="single",
            label="Single",
            description="No new companions / recruits allowed.",
            blocked_tags=["recruit", "join", "refugee", "companion"],
            block_recruitment_style=True,
            priority=100,
        )

    @staticmethod
    def natures_wrath() -> "StoryRestriction":
        return StoryRestriction(
            id="natures_wrath",
            label="Nature's Wrath",
            description="Natural disasters and weather events are prioritised.",
            forced_tags=["natural", "weather", "disaster"],
            force_sequence=True,
            menace_bias=0.15,
            priority=70,
        )

    @staticmethod
    def horror_mode() -> "StoryRestriction":
        return StoryRestriction(
            id="horror",
            label="Horror / Undead",
            description="Force horror-themed content; bias tension up.",
            forced_tags=["horror", "undead", "anomaly"],
            allowed_tags=["horror", "undead", "anomaly", "combat"],
            menace_bias=0.25,
            priority=80,
        )
