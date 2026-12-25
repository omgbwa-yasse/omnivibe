# 01 — Cadrage : 52 Clinique vétérinaire (`veterinary`)

**Objet** : animaux et propriétaires (puce, poids), consultations, soins et médicaments sortis du stock, vaccinations et rappels.

## Règles
- RG01 Puce de 15 chiffres (ISO 11784), unique ; naissance non future
- RG02 Soins modifiables seulement pendant la consultation
- RG03 Clôture avec diagnostic ; prix de consultation P02 si aucun soin
- RG04 Prochain rappel = date du vaccin + intervalle
- RG05 Les médicaments sortent du stock ; poids reporté sur l'animal ; facture au propriétaire
- RG06 Pas de soin pour un animal décédé

## Écrans
Génériques `/apps/veterinary` : tableau de bord et une liste par type de fiche, création dans une fenêtre.

## Hors périmètre de cette version
Hospitalisation, chirurgie, élevages (traitement de troupeaux), ordonnances vétérinaires, rappels par SMS.
