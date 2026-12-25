# 125 Protection des données personnelles — Référentiel métier

## Matrice de conformité (RGPD ; les lois nationales alignées suivent la même structure)
| Article | Exigence | Couverture | Champ ou fonction |
|---------|----------|-----------|-------------------|
| Art. 5 | Principes (limitation des finalités, minimisation, conservation limitée) | Oui | `Processing.purpose`, `data_categories`, `retention` (obligatoire pour activer, RG04) |
| Art. 6 | Base légale | Oui | `Processing.legal_basis` (obligatoire, RG02) |
| Art. 7 | Preuve du consentement | Add-on | `privacy_consents` |
| Art. 9 | Données sensibles | Oui | `DataCategory.sensitive` ⇒ AIPD exigée (RG03) |
| Art. 12 §3 | Délai d'un mois, prolongeable de deux mois avec motif | Oui | `SubjectRequest.due_on`, `extend_request` (P03, P04, RG06) |
| Art. 12 §4 | Refus motivé | Oui | `reject_request` (RG08) |
| Art. 12 §6 | Vérification de l'identité | Oui | `verify_identity` (RG07) |
| Art. 15–21 | Accès, rectification, effacement, limitation, portabilité, opposition | Oui | `SubjectRequest.kind`, recherche des données (F07) |
| Art. 25 | Protection dès la conception | Partiel | AIPD et mesures par traitement |
| Art. 28 | Sous-traitants | Partiel | `Processing.processors` (texte) ; registre détaillé en add-on |
| Art. 30 | Registre des activités de traitement | Oui | `Processing` (tous les champs de l'art. 30 §1) |
| Art. 32 | Sécurité | Oui | `Processing.security_measures` |
| Art. 33 | Notification à l'autorité dans les 72 h | Oui | `Breach.notify_deadline` (P05), `notify_authority`, justification du retard (RG11) |
| Art. 33 §5 | Documentation de toute violation | Oui | `Breach`, même sans notification |
| Art. 34 | Communication aux personnes si risque élevé | Oui | `notify_subjects` ou motif d'exemption (RG11) |
| Art. 35 | Analyse d'impact | Oui | `ImpactAssessment` |
| Art. 36 | Consultation préalable | Oui | signalée quand le risque résiduel est élevé (RG12) |
| Art. 37–39 | Délégué à la protection des données | Oui | droit `privacy.manage`, contrôle C01 |
| Art. 44–49 | Transferts hors zone | Oui | `transfer_countries`, `transfer_safeguard` (RG05) |
| ISO/IEC 27701 §7.2.8 | Registres | Oui | Registre, journal |

## Logiciels de référence
| Fonction | OneTrust | Logiciels open source de type registre RGPD | Décision |
|----------|----------|---------------------------------------------|----------|
| Registre art. 30 | Oui | Oui | Retenu |
| Demandes des personnes et délais | Oui | Partiel | Retenu, avec la recherche des données dans les modules Omni |
| Violations et délai de 72 h | Oui | Partiel | Retenu, avec un compte à rebours en heures |
| AIPD | Oui | Oui (méthode CNIL) | Retenu, simplifié en risques et mesures |
| Consentements, bannière | Oui | Non | Add-on |

## Glossaire
| Terme | Nom technique |
|-------|---------------|
| Catégorie de données (identité, santé, financier…) | `DataCategory` |
| Traitement (activité de traitement) | `Processing` |
| Base légale | `Processing.legal_basis` |
| Demande d'exercice de droits | `SubjectRequest` |
| Violation de données | `Breach` |
| Analyse d'impact (AIPD, DPIA) | `ImpactAssessment` |
| Journal | `PrivacyNote` |

## Liste de profondeur
| Dimension | Couverture |
|-----------|-----------|
| D01 Référentiels | Catégories de données, bases légales (liste fermée du règlement) |
| D02 Types | Le type de demande porte son comportement (recherche, effacement) |
| D03 Métadonnées | Exclu : les champs de l'art. 30 sont normés |
| D04 Entrée | Saisie du registre, demandes, signalement d'une violation par tout salarié |
| D05 Vie | Revue annuelle, prolongation, évaluation, validation de l'AIPD |
| D06 Physique | Exclu |
| D07 Numérique | Pièces en add-on ; pas de copie de pièce d'identité |
| D08 Mouvements | Exclu |
| D09 Masse | Exclu |
| D10 Sortie | Traitement retiré, demande close, violation close, identité effacée après conservation |
| D11 Conformité | Cœur du module |
| D12 Organisation | Unité propriétaire du traitement, droits par unité |
| D13 Collaboration | Personne chargée de la demande, journal |
| D14 Interopérabilité | Fournisseurs de recherche déclarés par les modules ; export JSON du registre |
| D15 Publication | Portail en add-on |
| D16 Recherche | Recherche globale ; recherche des données d'une personne |
| D17 Pilotage | R01–R03, 6 indicateurs |
| D18 Exploitation | Valeurs par défaut, commande quotidienne |

Le module compte 6 classes. C'est volontaire : consentements, sous-traitants et pièces relèvent d'add-ons, et le module s'appuie sur le journal du noyau.
