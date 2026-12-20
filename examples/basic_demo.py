#!/usr/bin/env python3
"""Minimal demo of GenericStorytellerAPI."""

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


def main() -> None:
    catalog = EventCatalog()
    catalog.register("raid_small", tags=["combat", "raid"], base_priority=0.55)
    catalog.register("raid_big", tags=["combat", "raid", "hard"], base_priority=0.7)
    catalog.register("quest_rescue", tags=["narrative", "quest"], base_priority=0.5)
    catalog.register("storm", tags=["natural", "weather"], base_priority=0.45)
    catalog.register("trader", tags=["economy", "social"], base_priority=0.4)
    catalog.register("join_wanderer", tags=["recruit", "social"], base_priority=0.5)

    orch = StorytellerOrchestrator(catalog)
    orch.set_director(DirectorBrain())
    orch.add_micro_brain(
        MicroBrain("combat", MicroBrainRole.COMBAT, preferred_tags=["combat", "raid"], base_priority=0.6)
    )
    orch.add_micro_brain(
        MicroBrain("story", MicroBrainRole.NARRATIVE, preferred_tags=["narrative", "quest"], base_priority=0.55)
    )
    orch.add_micro_brain(
        MicroBrain("nature", MicroBrainRole.CROSS_MOD, preferred_tags=["natural", "weather"], base_priority=0.5)
    )

    # Activate Nature's Wrath style restriction
    orch.restrictions.activate(StoryRestriction.natures_wrath())
    orch.set_tension(0.35)

    print("=== Propose under Nature's Wrath ===")
    for i in range(5):
        orch.tick(120)
        ctx = EventContext(days_passed=i * 2, custom={"wealth": 8000 + i * 500})
        chosen = orch.propose(ctx)
        if not chosen:
            print(f"  [{i}] (none)")
            continue
        print(f"  [{i}] {chosen.event_id:16} prio={chosen.priority:.2f} from={chosen.source_brain_id}")
        # Simulate mixed outcomes
        outcome = [
            EventOutcome.PLAYER_THRIVED,
            EventOutcome.PLAYER_SUFFERED,
            EventOutcome.NEUTRAL,
            EventOutcome.PLAYER_EXPLOITED,
            EventOutcome.PLAYER_IGNORED,
        ][i % 5]
        orch.notify_outcome(chosen, outcome)

    print("\nSnapshot:", orch.snapshot())

    # Switch to Single (block recruit)
    orch.restrictions.deactivate("natures_wrath")
    orch.restrictions.activate(StoryRestriction.single_player_isolation())
    print("\n=== Propose under Single (recruit blocked) ===")
    for i in range(3):
        chosen = orch.propose(EventContext(tension=orch.tension))
        print(" ", chosen.event_id if chosen else None, "prio=", getattr(chosen, "priority", None))


if __name__ == "__main__":
    main()
