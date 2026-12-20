"""Basic tests for GenericStorytellerAPI."""

from generic_storyteller import (
    DirectorBrain,
    EventCatalog,
    EventContext,
    EventOutcome,
    MicroBrain,
    MicroBrainRole,
    StoryRestriction,
    StorytellerOrchestrator,
)


def test_propose_and_outcome():
    cat = EventCatalog()
    cat.register("a", tags=["combat"], base_priority=0.5)
    cat.register("b", tags=["narrative"], base_priority=0.5)

    orch = StorytellerOrchestrator(cat)
    orch.set_director(DirectorBrain())
    orch.add_micro_brain(MicroBrain("c", MicroBrainRole.COMBAT, preferred_tags=["combat"]))
    orch.set_tension(0.5)

    chosen = orch.propose(EventContext())
    assert chosen is not None
    assert chosen.event_id in ("a", "b")

    before = orch.tension
    orch.notify_outcome(chosen, EventOutcome.PLAYER_SUFFERED)
    assert orch.tension > before


def test_restriction_blocks_recruit():
    cat = EventCatalog()
    cat.register("join", tags=["recruit", "social"], base_priority=0.9)
    cat.register("storm", tags=["natural"], base_priority=0.4)

    orch = StorytellerOrchestrator(cat)
    orch.set_director(DirectorBrain())
    orch.add_micro_brain(MicroBrain("s", MicroBrainRole.SOCIAL, preferred_tags=["recruit", "social"]))
    orch.restrictions.activate(StoryRestriction.single_player_isolation())

    # Forced path: many proposes should never return join
    for _ in range(10):
        c = orch.propose(EventContext())
        if c:
            assert c.event_id != "join"


def test_natures_wrath_boosts_natural():
    cat = EventCatalog()
    cat.register("raid", tags=["combat"], base_priority=0.5)
    cat.register("storm", tags=["natural", "weather"], base_priority=0.4)

    orch = StorytellerOrchestrator(cat)
    orch.set_director(DirectorBrain())
    orch.add_micro_brain(MicroBrain("n", MicroBrainRole.CROSS_MOD, preferred_tags=["natural"]))
    orch.restrictions.activate(StoryRestriction.natures_wrath())

    wins = 0
    for _ in range(15):
        c = orch.propose(EventContext(tension=0.3))
        if c and c.event_id == "storm":
            wins += 1
    assert wins >= 1
