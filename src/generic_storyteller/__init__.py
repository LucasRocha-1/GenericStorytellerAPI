"""GenericStorytellerAPI — Director + micro-brain event orchestration."""

from .models import (
    EventCandidate,
    EventContext,
    EventOutcome,
    StoryRestriction,
    MicroBrainRole,
)
from .brains import IBrain, DirectorBrain, MicroBrain
from .restrictions import RestrictionManager
from .orchestrator import EventCatalog, StorytellerOrchestrator

__all__ = [
    "EventCandidate",
    "EventContext",
    "EventOutcome",
    "StoryRestriction",
    "MicroBrainRole",
    "IBrain",
    "DirectorBrain",
    "MicroBrain",
    "RestrictionManager",
    "EventCatalog",
    "StorytellerOrchestrator",
]

__version__ = "1.0.0"
