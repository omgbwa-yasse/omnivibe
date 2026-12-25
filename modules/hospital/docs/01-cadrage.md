# 01 — Cadrage : 39 Hôpital / clinique (`hospital`)

**Objet** : dossier patient, consultations, prescriptions, hospitalisations (services, lits), actes et facturation avec part de l'assureur.
**Utilisateurs** : accueil (patients), infirmier (constantes, lits), médecin (examen, diagnostic, prescription, sortie), facturation, administrateur.
**Dépendances** : 9 Contacts (personne, assureur), 17 Ventes (factures). Rendez-vous (11), Archivage (14), Laboratoire (40), Pharmacie (41) : add-ons ultérieurs.
**Normes** : CIM-10 (code diagnostic saisi), secret médical (droits séparés par objet : consultations, prescriptions ≠ facturation).

## Règles
| Code | Règle |
|------|-------|
| RG01 | Date de naissance non future ; une prise en charge exige un assureur |
| RG02 | Clôture d'une consultation seulement avec un diagnostic |
| RG03 | Admission seulement dans un lit disponible ; le lit devient occupé |
| RG04 | Une seule hospitalisation en cours par patient (aussi garanti en base) |
| RG05 | Prescription seulement sur une consultation en cours |
| RG06 | Médicament correspondant à une allergie connue : refusé sauf risque accepté par le praticien |
| RG07 | Actes modifiables jusqu'à la facturation ; prix repris du catalogue |
| RG08 | Consultation : le prix P05 est ajouté à la clôture s'il manque |
| RG09 | Sortie : nuitées × tarif du service (ou P04) ; lit « à nettoyer » (P07) |
| RG10 | Facturation : part de l'assureur (taux de prise en charge) facturée à l'assureur, le reste au patient |

## Paramètres
P01–P03 numérotation (PAT, CS, HOS), P04 nuitée par défaut, P05 consultation, P06 taxe (0 % par défaut), P07 nettoyage obligatoire.

## Écrans
Génériques `/apps/hospital` : tableau de bord (consultations du jour, hospitalisés, lits libres et à nettoyer, à facturer, facturé du mois), patients (action « dossier » = R01), services, lits, consultations, hospitalisations, prescriptions, actes.

## Hors périmètre de cette version
Rendez-vous, résultats de laboratoire et imagerie (module 40), délivrance pharmacie (41), masquage champ par champ, archivage du dossier (14), HL7/FHIR.
