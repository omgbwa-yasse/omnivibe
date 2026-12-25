# 117 Affaires juridiques — États

## Dossier
```mermaid
stateDiagram-v2
  [*] --> requested : request_advice
  [*] --> open : open_matter
  requested --> open : assign_matter
  open --> open : assign_matter (changer de responsable)
  open --> suspended : suspend_matter
  suspended --> open : resume_matter
  open --> closed : close_matter
  suspended --> closed : close_matter
  closed --> open : reopen_matter
  requested --> cancelled : cancel_matter
  open --> cancelled : cancel_matter
```

| De | Vers | Déclencheur | Permission | Règle |
|----|------|-------------|------------|-------|
| — | requested | request_advice | legal.request | RG01 |
| — | open | open_matter | legal.handle | RG01, RG04 |
| requested, open | open | assign_matter | legal.manage (ou handle pour se désigner) | — |
| open | suspended | suspend_matter | responsable / manage | motif |
| suspended | open | resume_matter | responsable / manage | — |
| open, suspended | closed | close_matter | responsable / manage | RG06, RG07 |
| closed | open | reopen_matter | legal.manage | motif |
| requested, open | cancelled | cancel_matter | legal.manage | motif |

## Audience
```mermaid
stateDiagram-v2
  [*] --> scheduled
  scheduled --> held : hold_hearing
  scheduled --> postponed : postpone_hearing (crée la suivante)
  scheduled --> cancelled : cancel_hearing
```

## Délai
`open` → `done` (complete_deadline) | `dropped` (drop_deadline, ou clôture avec P04).

Interdit : toute modification d'un dossier clos ou annulé (RG08) ; tenir une audience future de plus d'un jour ; renvoyer à une date antérieure (RG05).
