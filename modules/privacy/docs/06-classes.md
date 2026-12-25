# 125 Protection des données personnelles — Classes

```mermaid
classDiagram
  class DataCategory { code; labels; sensitive; is_active }
  class Processing { UUID; number; name; purpose; legal_basis; legitimate_interest; data_categories; subjects; recipients; processors; transfer_countries; transfer_safeguard; retention; security_measures; unit; owner; dpia_required; status; activated_on; next_review_on; retired_reason; last_reminder }
  class ImpactAssessment { UUID; processing; version; status; necessity; risks; measures; residual_risk; prior_consultation; author; reviewed_by; reviewed_at; review_note }
  class SubjectRequest { UUID; number; kind; requester_name; requester_contact; channel; description; received_on; due_on; extended_on; extension_reason; identity_verified_at; identity_verified_by; identity_method; handler; status; response; rejection_reason; answered_on; closed_on; processings; purged; last_reminder }
  class Breach { UUID; number; title; description; discovered_at; declared_by; nature; data_categories; subjects_count; consequences; measures; risk; notify_deadline; authority_notified_at; authority_reference; late_reason; subjects_notified_at; subjects_exemption; status; processings; closed_at; last_reminder }
  class PrivacyNote { UUID; request; breach; author; at; text; automatic }
  Processing "*" --> "*" DataCategory
  Processing "1" --> "*" ImpactAssessment
  SubjectRequest "*" --> "*" Processing
  Breach "*" --> "*" Processing
  Breach "*" --> "*" DataCategory
  SubjectRequest "1" --> "*" PrivacyNote
  Breach "1" --> "*" PrivacyNote
```

| Classe | Champ | Type | Remarque |
|--------|-------|------|----------|
| DataCategory | sensitive | booléen | art. 9 ⇒ RG03 |
| Processing | legal_basis | consent / contract / legal_obligation / vital_interest / public_task / legitimate_interest | RG02 |
| Processing | status | draft / active / retired | — |
| ImpactAssessment | residual_risk | low / medium / high | RG12 |
| SubjectRequest | kind | access / rectification / erasure / restriction / portability / objection / withdrawal | — |
| SubjectRequest | requester_name, requester_contact, description | texte | **sensible** : masqué (RG14), effacé après P09 |
| SubjectRequest | status | received / in_progress / answered / rejected / closed | — |
| Breach | nature | liste de confidentiality / integrity / availability | — |
| Breach | risk | unassessed / none / risk / high | RG11 |
| Breach | notify_deadline | date et heure | RG10 |
| Breach | description, consequences | texte | **sensible** : DPO et déclarant seulement |
