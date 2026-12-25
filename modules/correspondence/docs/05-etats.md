# 116 Correspondances — Étape 5 : diagramme d'états

Statut : validé (« finalise », 29/11/2026).

## Objet `Mail`

```mermaid
stateDiagram-v2
  [*] --> registered : A01/A02 register
  [*] --> assigned : A01 register (unité fournie)
  registered --> assigned : A03 assign
  assigned --> assigned : A04 reassign
  in_progress --> assigned : A04 reassign
  assigned --> in_progress : A06 start
  assigned --> answered : A07 answer
  in_progress --> answered : A07 answer
  in_progress --> closed : A08 close
  answered --> closed : A08 close
  registered --> closed : A08 close (sortant uniquement)
  registered --> dismissed : A09 dismiss
  assigned --> dismissed : A09 dismiss
  in_progress --> dismissed : A09 dismiss
  closed --> [*]
  dismissed --> [*]
```

États (`Mail.Status`, énumération fermée) : `registered`, `assigned`, `in_progress`, `answered`, `closed`, `dismissed`.

## Tableau des transitions

| De | Vers | Déclencheur (action) | Permission | Condition | Événement |
|----|------|----------------------|------------|-----------|-----------|
| — | registered | `register` (A01, A02) | `correspondence.add_mail` | Données valides | `mail.registered` |
| — | assigned | `register` avec unité (A01) | `add_mail` **et** `assign_mail` | Sens `in` | `mail.registered`, `mail.assigned` |
| registered | assigned | `assign` (A03) | `correspondence.assign_mail` | Sens `in` ; unité de l'entité | `mail.assigned` |
| assigned, in_progress | assigned | `assign` (A04) | `correspondence.assign_mail` | Unité différente de l'actuelle | `mail.assigned` |
| assigned | in_progress | `start` (A06) | `correspondence.process_mail` | Périmètre couvre l'unité imputée | `mail.started` |
| assigned, in_progress | answered | `answer` (A07) | `correspondence.process_mail` **et** `add_mail` | Sens `in` ; pas déjà répondu | `mail.registered` (sortant), `mail.answered` |
| in_progress, answered | closed | `close` (A08) | `correspondence.close_mail` | Sens `in` | `mail.closed` |
| registered | closed | `close` (A08) | `correspondence.close_mail` | Sens `out` | `mail.closed` |
| registered, assigned, in_progress | dismissed | `dismiss` (A09) | `correspondence.dismiss_mail` | Sens `in` ; motif non vide | `mail.dismissed` |

Autres actions (sans changement d'état) : `set_due_date` (A05, `assign_mail`), `update` (A10, `change_mail`), interdites sur `closed` et `dismissed`.

## Transitions interdites (testées une à une)

| Interdit | Raison |
|----------|--------|
| Toute transition depuis `closed` ou `dismissed` | États finaux |
| `registered → in_progress` | Il faut d'abord imputer |
| `registered → answered` | Idem |
| `answered → in_progress`, `answered → assigned`, `answered → dismissed` | Réponse déjà envoyée |
| `assigned → closed` | Il faut prendre en charge ou répondre |
| Courrier sortant : `assign`, `start`, `answer`, `dismiss` | Le circuit d'imputation ne concerne que l'entrant |
| Modifier `status` directement par l'API | Seuls les services changent l'état |
| Modifier `number`, `date`, `direction` après enregistrement | Registre chronologique |
| Supprimer un courrier | Registre : on clôture ou on classe, on ne supprime pas |
