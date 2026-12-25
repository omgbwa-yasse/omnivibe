# 01 — Cadrage : 109 Cabinet paramédical (`paramedical`)

**Objet** : disciplines (kinésithérapie, psychologie, nutrition, orthophonie, ostéopathie), dossiers confidentiels, forfaits de séances, séances réalisées, manquées ou annulées.

## Règles
- RG01 Un forfait compte au moins une séance et n'est facturé qu'une fois
- RG02 Pas de chevauchement de séances pour un praticien
- RG03 Une séance utilise le plus ancien forfait ouvert, sinon elle est facturée au prix de la discipline
- RG04 Séance manquée facturée (P02)
- RG05 Annulation gratuite seulement P03 heures avant (24 h)
- RG06 Pas de séance ni de forfait sur un dossier fermé

## Écrans
Génériques `/apps/paramedical` : tableau de bord et une liste par type de fiche, création dans une fenêtre.

## Hors périmètre de cette version
Bilans normés, prescriptions médicales, téléconsultation, prise en charge des mutuelles.
