# GenericStorytellerAPI

Biblioteca genérica de **storytelling dirigido por Director + micro-cérebros**, extraída e abstrata do mod XenoDirector (RimWorld).

Inspirada na IA dual de *Alien: Isolation*: um Director (macro-cérebro) coordena micro-cérebros especializados, propõe eventos, aplica restrições narrativas e reage ao resultado (feedback do “jogador”/usuário).

## O que este projeto NÃO é
- Não depende de RimWorld, Unity, Godot ou qualquer engine.
- Não dispara eventos sozinho: o **host** (seu jogo, simulação ou API) decide o catálogo de eventos e como executá-los.

## Conceitos principais

| Conceito | Papel |
|----------|--------|
| `IBrain` / `DirectorBrain` / `MicroBrain` | Propositores de eventos com prioridade e tensão interna |
| `EventCandidate` | Proposta: id, prioridade, tags, chain_id, origem |
| `EventContext` | Estado atual: tensão, perfil do usuário, restrições, métricas custom |
| `StoryRestriction` | Regras data-driven (block/force tags, bias de tensão) |
| `RestrictionManager` | Filtra candidatos e aplica bias |
| `StorytellerOrchestrator` | Coleta propostas → filtra → escolhe → notifica outcome |
| `EventOutcome` | Feedback: thrived / suffered / ignored / exploited / neutral |

## Instalação rápida

```bash
cd GenericStorytellerAPI
pip install -e .
```

Ou use o pacote diretamente via `PYTHONPATH=src`.

## Uso mínimo

```python
from generic_storyteller import (
    StorytellerOrchestrator, DirectorBrain, MicroBrain, MicroBrainRole,
    EventCatalog, EventContext, EventOutcome, StoryRestriction,
)

catalog = EventCatalog()
catalog.register("raid_small", tags=["combat", "raid"], base_priority=0.6)
catalog.register("quest_rescue", tags=["narrative", "quest"], base_priority=0.5)
catalog.register("storm", tags=["natural", "weather"], base_priority=0.4)

orch = StorytellerOrchestrator(catalog)
orch.set_director(DirectorBrain())
orch.add_micro_brain(MicroBrain("combat_1", MicroBrainRole.COMBAT, preferred_tags=["combat", "raid"]))
orch.add_micro_brain(MicroBrain("narrative_1", MicroBrainRole.NARRATIVE, preferred_tags=["narrative", "quest"]))

# Restrição estilo "Nature's Wrath"
orch.restrictions.activate(StoryRestriction(
    id="natures_wrath",
    forced_tags=["natural", "weather"],
    menace_bias=0.15,
    priority=70,
))

ctx = EventContext(tension=0.4, days_passed=12, custom={"wealth": 12000})
chosen = orch.propose(ctx)
if chosen:
    print("Disparar:", chosen.event_id, "prio=", chosen.priority)
    # ... host executa o evento ...
    orch.notify_outcome(chosen, EventOutcome.PLAYER_THRIVED)
```

## Integração com jogos / APIs

1. Mantenha um `EventCatalog` com os ids/tags dos seus eventos.
2. A cada “tick” ou janela de decisão, monte um `EventContext` (tensão, métricas, perfil do usuário se tiver).
3. Chame `orchestrator.propose(ctx)`.
4. Execute o evento no seu domínio.
5. Chame `notify_outcome(...)` com o resultado percebido.

Opcionalmente conecte `UserMachineLearningAPI` no campo `ctx.user_profile` para biasing por estilo de jogador.

## Estrutura

```
src/generic_storyteller/
  __init__.py
  models.py          # EventCandidate, Context, Outcome, Restriction
  brains.py          # IBrain, Director, MicroBrain
  restrictions.py    # RestrictionManager
  orchestrator.py    # StorytellerOrchestrator + EventCatalog
examples/
  basic_demo.py
tests/
  test_core.py
```

## Licença de uso

Extraído do conceito XenoDirector para reutilização ampla. Adapte livremente nos seus projetos.
