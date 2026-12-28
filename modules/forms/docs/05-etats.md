# États — module forms

Généré depuis `workflows.py`. Toute transition passe par `omni.vertical.Workflow.run` : verrou de ligne, permission, garde, horodatage, journal, événement après commit.


## Form

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> published : publish
  closed --> published : publish
  published --> closed : close
  closed --> draft : reopen
  closed --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| publish | draft, closed | published | `forms.publish_form` | forms.form.published | — | guard_publish | effect_publish |
| close | published | closed | `forms.publish_form` | forms.form.closed | — | — | — |
| reopen | closed | draft | `forms.publish_form` | — | — | — | — |

États finaux (objet verrouillé, archivable) : closed. Toute autre transition est interdite (409).

## Submission

```mermaid
stateDiagram-v2
  [*] --> received
  received --> in_progress : start
  received --> done : done
  in_progress --> done : done
  received --> rejected : reject
  in_progress --> rejected : reject
  received --> spam : spam
  in_progress --> spam : spam
  spam --> received : restore
  rejected --> received : restore
  done --> [*]
  rejected --> [*]
  spam --> [*]
```

| Action | De | Vers | Permission | Événement | Motif | Garde | Effet |
|---|---|---|---|---|---|---|---|
| start | received | in_progress | `forms.handle_submission` | — | — | — | — |
| done | received, in_progress | done | `forms.handle_submission` | — | — | — | effect_done |
| reject | received, in_progress | rejected | `forms.handle_submission` | — | oui | — | — |
| spam | received, in_progress | spam | `forms.handle_submission` | — | — | — | — |
| restore | spam, rejected | received | `forms.handle_submission` | — | — | — | — |

États finaux (objet verrouillé, archivable) : done, rejected, spam. Toute autre transition est interdite (409).
