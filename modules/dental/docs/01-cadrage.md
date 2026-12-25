# 01 — Cadrage : 51 Cabinet dentaire (`dental`)

**Objet** : patients (alertes médicales, rythme de contrôle), schéma dentaire FDI, plans de traitement (devis → accord → soins → facture), rappels de contrôle.

## Règles
- RG01 Numérotation FDI valide (11–48, dents de lait 51–85)
- RG02 Devis figé après accord ; soins ajoutés seulement au devis
- RG03 Un soin n'est réalisé qu'après l'accord du patient
- RG04 Le plan se termine quand tous les soins sont faits
- RG05 Le schéma dentaire est mis à jour par les soins
- RG06 Facture au patient et prochain contrôle (rythme du patient ou P02, 6 mois)

## Écrans
Génériques `/apps/dental` : tableau de bord et une liste par type de fiche, création dans une fenêtre.

## Hors périmètre de cette version
Radiographies, prise en charge des mutuelles, prothésiste, rendez-vous (module 11).
