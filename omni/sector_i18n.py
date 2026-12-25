"""French labels of the business modules built on omni.sector (objects, fields, choices).

The models keep English source strings (gettext_lazy); this table gives the French interface its
words without a compiled catalogue per module. `fr(text)` returns the French label, `fr_plural(text)`
the plural of an object name ("type de chambre" → "types de chambre").
"""
from __future__ import annotations

FR: dict[str, str] = {
    # ── generic ─────────────────────────────────────────────────────────────
    "ID": "ID", "entity": "entité", "created at": "créé le", "updated at": "modifié le", "created by": "créé par",
    "code": "code", "name": "nom", "label": "libellé", "title": "titre", "description": "description",
    "notes": "notes", "date": "date", "state": "état", "status": "statut", "kind": "type", "type": "type",
    "number": "numéro", "order": "ordre", "active": "actif", "default": "par défaut", "reason": "motif",
    "amount": "montant", "price": "prix", "total": "total", "currency": "devise", "quantity": "quantité",
    "start": "début", "end": "fin", "from": "du", "to": "au", "duration": "durée", "capacity": "capacité",
    "customer": "client", "contact": "contact", "supplier": "fournisseur", "product": "article",
    "warehouse": "magasin", "lot": "lot", "invoice": "facture", "reference": "référence", "origin": "origine",
    "unit price": "prix unitaire", "unit cost": "coût unitaire", "discount %": "remise %", "cost": "coût",
    "category": "catégorie", "user": "utilisateur", "location": "lieu", "year": "année", "level": "niveau",
    "result": "résultat", "score": "note", "points": "points", "percent": "pourcentage", "weight": "poids",
    "content": "contenu", "URL": "URL", "values": "valeurs", "template": "modèle", "source": "origine",
    "method": "moyen", "payment": "paiement", "payments": "paiements", "document": "document",
    "Module and record that created it": "Module et fiche à l'origine",
    # common states
    "Draft": "Brouillon", "Posted": "Validé", "Accepted": "Accepté", "Partially paid": "Partiellement payé",
    "Paid": "Payé", "Cancelled": "Annulé", "cancelled": "annulé", "Confirmed": "Confirmé",
    "confirmed": "confirmé", "Done": "Terminé", "done": "fait", "Open": "Ouvert", "open": "ouvert",
    "Closed": "Clôturé", "closed": "clôturé", "Pending": "En attente", "Refused": "Refusé",
    "Planned": "Planifié", "Received": "Reçu", "received": "reçu", "Active": "Actif", "Valid": "Valide",
    "Void": "Annulé", "Ready": "Prêt", "Delivered": "Livré", "Expired": "Expiré", "Suspended": "Suspendu",
    "Completed": "Terminé", "Failed": "Échoué", "Validated": "Validé", "Published": "Publié",
    "published": "publié", "Archived": "Archivé", "Booked": "Réservé", "Waiting": "En attente",
    "Waiting list": "Liste d'attente", "Scheduled": "Programmé", "Played": "Joué", "Postponed": "Reporté",
    "Other": "Autre", "Once": "Une fois", "Monthly": "Mensuel", "Yearly": "Annuel", "Free": "Libre",
    "Occupied": "Occupé", "Reserved": "Réservé", "Returned": "Rendu", "returned": "rendu", "Out": "Sorti",
    "Used": "Usagé", "New": "Neuf", "Sold": "Vendu", "sold": "vendu", "Refunded": "Remboursé",
    "Proposed": "Proposé", "Running": "En cours", "Withdrawn": "Abandonné", "Transferred": "Transféré",
    "Abandoned": "Abandonné", "Called": "Appelé", "Boarded": "Embarqué", "Attended": "Présent",
    "Absent": "Absent", "absent": "absent", "Late": "En retard", "late": "en retard", "Excused": "Excusé",
    # ── 17 Sales ────────────────────────────────────────────────────────────
    "sales document": "pièce de vente", "sales line": "ligne de vente", "Quote": "Devis", "quote": "devis",
    "Order": "Commande", "Invoice": "Facture", "Credit note": "Avoir", "credit note": "avoir",
    "due date": "échéance", "untaxed amount": "montant HT", "tax amount": "montant des taxes",
    "amount paid": "montant payé", "subtotal": "sous-total", "tax rate %": "taux de taxe %",
    # ── 19 Stock ────────────────────────────────────────────────────────────
    "Internal": "Interne", "Vehicle": "Véhicule", "vehicle": "véhicule", "Tank": "Cuve", "tank": "cuve",
    "Transit": "Transit", "expiry date": "date de péremption", "production date": "date de production",
    "quant": "stock disponible", "average cost": "coût moyen", "stock move": "mouvement de stock",
    "Receipt": "Réception", "Issue / sale": "Sortie / vente", "Transfer": "Transfert",
    "Inventory adjustment": "Ajustement d'inventaire", "Loss / waste": "Perte / casse",
    "Production consumption": "Consommation de production", "Production output": "Entrée de production",
    "Customer return": "Retour client", "reorder rule": "règle de réapprovisionnement", "minimum": "minimum",
    "maximum": "maximum", "inventory": "inventaire", "inventory line": "ligne d'inventaire",
    "theoretical quantity": "quantité théorique", "counted quantity": "quantité comptée",
    # ── 18 Purchases ────────────────────────────────────────────────────────
    "purchase order": "bon de commande", "purchase line": "ligne d'achat", "Partially received":
    "Partiellement reçu", "expected date": "date prévue", "supplier price": "prix fournisseur",
    "lead time (days)": "délai (jours)", "minimum quantity": "quantité minimale",
    # ── 20 POS ──────────────────────────────────────────────────────────────
    "pos register": "caisse", "pos session": "session de caisse", "pos order": "ticket de caisse",
    "pos order line": "ligne de ticket", "pos payment": "règlement en caisse", "opened at": "ouvert le",
    "closed at": "clôturé le", "opening cash": "fond de caisse", "expected cash": "espèces attendues",
    "counted cash": "espèces comptées", "difference": "écart", "ticket number": "numéro de ticket",
    "change given": "monnaie rendue", "Cash": "Espèces", "Card": "Carte", "Mobile money": "Mobile money",
    "Customer credit": "Crédit client", "Voucher": "Bon d'achat",
    # ── 11 Appointments ─────────────────────────────────────────────────────
    "bookable service": "prestation réservable", "duration (min)": "durée (min)", "provider": "prestataire",
    "availability": "disponibilité", "weekday (0=Monday)": "jour (0 = lundi)", "appointment": "rendez-vous",
    "No show": "Absent", "cancellation reason": "motif d'annulation",
    # ── 76 Contracts ────────────────────────────────────────────────────────
    "contract type": "type de contrat", "default term (months)": "durée par défaut (mois)",
    "tacit renewal": "tacite reconduction", "notice (days)": "préavis (jours)", "contract": "contrat",
    "In force": "En vigueur", "Terminated": "Résilié", "party": "cocontractant",
    "billing periodicity": "périodicité de facturation", "signed on": "signé le",
    "terminated on": "résilié le", "termination reason": "motif de résiliation",
    "amount consumed": "montant consommé", "amendment": "avenant", "new end": "nouvelle fin",
    "new amount": "nouveau montant",
    # ── 79 Memberships ──────────────────────────────────────────────────────
    "membership category": "catégorie d'adhésion", "dues amount": "montant de la cotisation",
    "period (months)": "période (mois)", "minimum age": "âge minimum", "maximum age": "âge maximum",
    "member": "adhérent", "Pending dues": "Cotisation en attente", "Lapsed": "Échu", "Resigned": "Démissionnaire",
    "member number": "numéro d'adhérent", "birth date": "date de naissance", "joined on": "adhésion le",
    "dues paid until": "cotisation payée jusqu'au", "dues": "cotisation", "period start": "début de période",
    "period end": "fin de période", "paid on": "payé le",
    # ── 75 Subscriptions ────────────────────────────────────────────────────
    "plan": "formule", "price per period": "prix par période", "trial days": "jours d'essai",
    "access rights": "droits d'accès", "subscription": "abonnement", "Trial": "Essai",
    "Suspended (unpaid)": "Suspendu (impayé)", "current period end": "fin de la période en cours",
    "automatic renewal": "renouvellement automatique", "cancelled on": "résilié le",
    "last invoice": "dernière facture",
    'e.g. ["gym", "pool"]: read by gym / park access control':
        'ex. ["gym", "piscine"] : lu par le contrôle d\'accès salle / parc',
    # ── 42 School ───────────────────────────────────────────────────────────
    "school year": "année scolaire", "current": "en cours", "next level": "niveau suivant",
    "subject": "matière", "school class": "classe", "main teacher": "professeur principal",
    "class subject": "matière de la classe", "coefficient": "coefficient", "teacher": "enseignant",
    "student": "élève", "guardian": "parent / tuteur", "registration number": "matricule",
    "gender": "sexe", "enrollment": "inscription", "Enrolled": "Inscrit",
    "end-of-year decision": "décision de fin d'année", "Promoted": "Admis", "Repeats": "Redouble",
    "Excluded": "Exclu", "term": "trimestre", "assessment": "évaluation", "max score": "barème",
    "grade": "note", "report card": "bulletin", "average": "moyenne", "rank": "rang",
    "class size": "effectif", "averages per subject": "moyennes par matière", "appreciation": "appréciation",
    "fee item": "frais de scolarité", "fee invoice": "facture de frais", "fee": "frais",
    "attendance entry": "absence / retard", "hours": "heures", "Empty = every level": "Vide = tous les niveaux",
    "Parent or guardian billed for fees": "Parent ou tuteur facturé pour les frais",
    # ── 43 E-learning ───────────────────────────────────────────────────────
    "course": "cours", "instructor": "formateur", "pass mark %": "seuil de réussite %", "lesson": "leçon",
    "Text": "Texte", "Video": "Vidéo", "File": "Fichier", "file": "fichier", "Link": "Lien",
    "quiz": "quiz", "max attempts": "tentatives max.", "time limit": "durée limite", "question": "question",
    "several correct answers": "plusieurs bonnes réponses", "choice": "réponse proposée", "answer": "réponse",
    "correct": "correcte", "assignment": "devoir", "instructions": "consignes", "due": "à rendre le",
    "accept late work": "accepter les retards", "course enrollment": "inscription au cours",
    "learner": "apprenant", "enrolled at": "inscrit le", "progress %": "progression %",
    "completed at": "terminé le", "lesson progress": "leçon suivie", "quiz attempt": "tentative de quiz",
    "answers": "réponses", "submitted at": "rendu le", "submission": "copie rendue",
    "file or link": "fichier ou lien", "feedback": "commentaire",
    # ── 53 Training center ──────────────────────────────────────────────────
    "training program": "programme de formation", "objectives": "objectifs",
    "duration (hours)": "durée (heures)", "price per trainee": "prix par stagiaire",
    "passing score /20": "note de réussite /20", "trainer": "formateur", "specialties": "spécialités",
    "daily rate": "tarif journalier", "training session": "session de formation",
    "Open for registration": "Inscriptions ouvertes", "minimum participants": "participants minimum",
    "registration": "inscription", "Not certified": "Non certifié", "trainee": "stagiaire",
    "payer": "payeur", "assessment /20": "évaluation /20", "attendance record": "émargement",
    "present": "présent", "certificate": "attestation", "issued on": "délivré le",
    "attendance %": "assiduité %", "Empty = attendance-only certificate":
    "Vide = attestation sur la seule assiduité", "Empty = program price": "Vide = prix du programme",
    "Employer or funding body": "Employeur ou financeur",
    # ── 106 University ──────────────────────────────────────────────────────
    "faculty": "faculté", "program": "parcours", "degree": "grade", "Licence (bachelor)": "Licence",
    "Master": "Master", "Doctorate": "Doctorat", "number of semesters": "nombre de semestres",
    "credits required": "crédits requis", "teaching unit": "unité d'enseignement (UE)",
    "semester": "semestre", "ECTS credits": "crédits ECTS", "mandatory": "obligatoire",
    "continuous assessment weight %": "poids du contrôle continu %",
    "academic registration": "inscription administrative", "academic year": "année universitaire",
    "year of study": "année d'études", "Graduated": "Diplômé", "unit registration": "inscription pédagogique",
    "continuous assessment /20": "contrôle continu /20", "final /20": "note finale /20",
    "Compensated": "Compensée", "credits earned": "crédits acquis", "exam session": "session d'examens",
    "First session": "Session normale", "Resit": "Rattrapage", "deliberated": "délibérée",
    "exam mark": "note d'examen", "exam /20": "examen /20", "diploma": "diplôme", "awarded on": "délivré le",
    "credits": "crédits", "honours": "mention",
    # ── 44 Shop ─────────────────────────────────────────────────────────────
    "attribute": "attribut", "variant": "déclinaison", "attributes": "attributs",
    "price extra": "supplément de prix", "promotion": "promotion", "loyalty account": "compte fidélité",
    # ── 45 Restaurant ───────────────────────────────────────────────────────
    "floor": "salle / étage", "table": "table", "seats": "couverts", "kitchen station": "poste de cuisine",
    "menu item": "plat", "Starter": "Entrée", "Main": "Plat", "Dessert": "Dessert", "Drink": "Boisson",
    "station": "poste", "available": "disponible", "recipe line": "ligne de recette",
    "ingredient": "ingrédient", "quantity per portion": "quantité par portion",
    "restaurant order": "commande restaurant", "covers": "couverts", "waiter": "serveur",
    "takeaway": "à emporter", "order line": "ligne de commande", "kitchen": "cuisine",
    "Not sent": "Non envoyé", "In preparation": "En préparation", "Served": "Servi", "sent at": "envoyé le",
    "Sold product (service kind: stock is consumed by the recipe)":
        "Article vendu (type service : le stock est consommé par la recette)",
    # ── 54 Bakery ───────────────────────────────────────────────────────────
    "recipe": "recette", "yield per batch": "rendement par fournée", "shelf life (days)": "conservation (jours)",
    "recipe ingredient": "ingrédient de recette", "quantity per batch": "quantité par fournée",
    "production order": "ordre de production", "batches": "fournées", "quantity produced": "quantité produite",
    "Produced": "Produit", "loss record": "perte", "Unsold": "Invendu", "Burnt / failed": "Brûlé / raté",
    "Donated": "Donné", "Finished product": "Produit fini",
    # ── 55 Fuel station ─────────────────────────────────────────────────────
    "capacity (L)": "capacité (L)", "alert level (L)": "seuil d'alerte (L)", "pump": "pompe",
    "current index": "index actuel", "shift": "poste (équipe)", "team": "équipe", "attendant": "pompiste",
    "cash declared": "espèces déclarées", "amount due": "montant dû",
    "shortage (−) / surplus (+)": "manquant (−) / excédent (+)", "pump reading": "relevé de pompe",
    "opening index": "index d'ouverture", "closing index": "index de fermeture",
    "price per litre": "prix au litre", "litres sold": "litres vendus", "tank dip": "jaugeage",
    "measured at": "mesuré le", "measured volume (L)": "volume mesuré (L)", "book volume (L)":
    "volume théorique (L)", "variance (L)": "écart (L)", "delivery": "livraison", "volume (L)": "volume (L)",
    "cost per litre": "coût au litre", "delivery note": "bon de livraison",
    # ── 56 Hardware store ───────────────────────────────────────────────────
    "sale unit": "unité de vente", "unit": "unité", "stock units per sale unit": "unités de stock par unité de vente",
    "price per sale unit": "prix par unité de vente", "price tier": "palier de prix",
    "from quantity (stock units)": "à partir de (unités de stock)", "credit account": "compte crédit",
    "credit limit": "plafond de crédit", "payment within (days)": "paiement sous (jours)", "blocked": "bloqué",
    # ── 90 Wholesale ────────────────────────────────────────────────────────
    "price list": "liste de prix", "default discount %": "remise par défaut %",
    "price list item": "prix de la liste", "from quantity": "à partir de", "sales rep": "commercial",
    "commission %": "commission %", "van": "véhicule", "route": "tournée-type", "weekday": "jour",
    "tour": "tournée", "On the road": "En tournée", "loaded": "chargé", "cash collected": "espèces collectées",
    "customer return": "retour client", "Damaged": "Abîmé", "Order error": "Erreur de commande",
    "back to stock": "remis en stock", "rep": "commercial",
    # ── 91 Car dealer ───────────────────────────────────────────────────────
    "In stock": "En stock", "VIN": "numéro de série (VIN)", "make": "marque", "model": "modèle",
    "mileage (km)": "kilométrage", "condition": "état", "colour": "couleur", "purchase cost": "coût d'achat",
    "list price": "prix catalogue", "test drive": "essai", "driving licence": "permis de conduire",
    "trade in": "reprise", "valuation": "estimation", "stock vehicle": "véhicule en stock",
    "vehicle sale": "vente de véhicule", "agreed price": "prix convenu", "down payment": "apport",
    "lender": "organisme de financement", "financing months": "durée du crédit (mois)",
    "annual rate %": "taux annuel %", "monthly payment": "mensualité",
    # ── 94 Catering ─────────────────────────────────────────────────────────
    "equipment": "matériel", "quantity owned": "quantité possédée",
    "rental price per unit": "prix de location unitaire", "replacement price per unit": "prix de remplacement unitaire",
    "event quote": "devis d'événement", "event name": "événement", "event": "événement",
    "event date": "date de l'événement", "venue address": "adresse du lieu", "guests": "invités",
    "deposit %": "acompte %", "sales quote": "devis de vente", "deposit invoice": "facture d'acompte",
    "quote menu line": "ligne de menu", "portions per guest": "portions par invité",
    "price per portion": "prix par portion", "equipment booking": "réservation de matériel",
    # ── 46 Hotel ────────────────────────────────────────────────────────────
    "room type": "type de chambre", "max guests": "personnes max.", "nightly rate": "prix de la nuit",
    "room": "chambre", "housekeeping": "ménage", "Clean": "Propre", "Dirty": "Sale",
    "Out of order": "Hors service", "occupied": "occupée", "reservation": "réservation",
    "In house": "En séjour", "Departed": "Parti", "guest": "client", "arrival": "arrivée",
    "departure": "départ", "adults": "adultes", "children": "enfants", "rate": "tarif", "channel": "canal",
    "Direct": "Direct", "Phone": "Téléphone", "Online agency": "Agence en ligne", "Company": "Entreprise",
    "folio charge": "consommation", "housekeeping task": "tâche de ménage", "Departure clean": "Ménage de départ",
    "Stay-over": "Recouche", "Maintenance": "Maintenance",
    "Restaurant, minibar, blanchisserie…": "Restaurant, minibar, blanchisserie…",
    # ── 57 Beauty salon ─────────────────────────────────────────────────────
    "treatment": "soin", "service": "prestation", "Hair": "Coiffure", "Nails": "Ongles", "Face": "Visage",
    "Body / massage": "Corps / massage", "Make-up": "Maquillage", "stylist": "esthéticien(ne)",
    "package": "forfait", "sessions": "séances", "validity (days)": "validité (jours)",
    "package balance": "solde de forfait", "remaining sessions": "séances restantes",
    "expires on": "expire le", "visit": "passage", "paid with package": "payé par forfait",
    "commission": "commission",
    # ── 58 Gym ──────────────────────────────────────────────────────────────
    "access card": "carte d'accès", "card / QR code": "carte / QR code", "access log": "passage au tourniquet",
    "card code": "code carte", "at": "à", "granted": "autorisé", "coach": "coach",
    "gym class": "cours collectif", "room ": "salle", "class booking": "réservation de cours",
    # ── 59 Events ───────────────────────────────────────────────────────────
    "On sale": "En vente", "venue": "lieu", "organiser": "organisateur", "budget": "budget",
    "ticket type": "type de billet", "quota": "quota", "sale start": "début des ventes",
    "sale end": "fin des ventes", "ticket": "billet", "holder": "détenteur", "Checked in": "Contrôlé",
    "checked in at": "contrôlé le", "event vendor": "prestataire d'événement", "vendor": "prestataire",
    "rental item": "article de location", "price per day": "prix par jour", "rental": "location",
    # ── 60 Travel agency ────────────────────────────────────────────────────
    "travel package": "forfait voyage", "destination": "destination", "nights": "nuits",
    "price per person": "prix par personne", "components": "composantes", "travel file": "dossier voyage",
    "Travelled": "Voyagé", "travellers": "voyageurs", "travel booking": "prestation de voyage",
    "Flight": "Vol", "Hotel": "Hôtel", "Transfer ": "Transfert", "Visa": "Visa", "Insurance": "Assurance",
    "supplier reference / PNR": "référence fournisseur / PNR", "supplier cost": "coût fournisseur",
    "selling price": "prix de vente", "return": "retour",
    # ── 110 Sports club ─────────────────────────────────────────────────────
    "season": "saison", "age category": "catégorie d'âge", "licence": "licence",
    "licence number": "numéro de licence", "medical certificate": "certificat médical",
    "opponent club": "club adverse", "competition": "compétition", "match": "match", "home": "domicile",
    "away": "extérieur", "kick-off": "coup d'envoi", "home score": "score domicile",
    "away score": "score extérieur",
    # ── 111 Cinema ──────────────────────────────────────────────────────────
    "hall": "salle", "rows": "rangées", "seats per row": "sièges par rangée",
    "unusable seats": "sièges inutilisables", "premium rows": "rangées premium", "show": "spectacle",
    "Film": "Film", "Play": "Théâtre", "Concert": "Concert", "age rating": "classification",
    "screening": "séance", "standard price": "prix standard", "premium price": "prix premium",
    "version": "version", "seat ticket": "place vendue", "seat": "siège",
    # ── 112 Leisure park ────────────────────────────────────────────────────
    "park ticket type": "type de billet parc", "entries allowed": "entrées autorisées",
    "park ticket": "billet parc", "valid on": "valable le", "entries used": "entrées utilisées",
    "attraction": "attraction", "riders per cycle": "places par cycle", "cycle (min)": "cycle (min)",
    "minimum height (cm)": "taille minimale (cm)", "queue entry": "file d'attente virtuelle",
    "ticket or pass code": "code billet ou pass", "party size": "nombre de personnes", "time slot": "créneau",
    "entry log": "passage à l'entrée",
    # ── 113 Laundry ─────────────────────────────────────────────────────────
    "laundry service": "tarif pressing", "item": "article", "Wash & iron": "Lavage et repassage",
    "Dry cleaning": "Nettoyage à sec", "Ironing only": "Repassage seul", "Dyeing": "Teinture",
    "express price": "prix express", "turnaround (hours)": "délai (heures)", "deposit": "dépôt",
    "promised for": "promis pour", "express": "express", "advance paid": "acompte versé",
    "Picked up": "Retiré", "deposit item": "article déposé", "tag": "étiquette",
    "defects noted at reception": "défauts constatés au dépôt", "stage": "étape", "Washing": "Lavage",
    "Ironing": "Repassage", "claim": "réclamation", "compensation": "dédommagement",
    "received at": "reçu le",
    # ── 114 Funeral ─────────────────────────────────────────────────────────
    "deceased file": "dossier funéraire", "deceased": "défunt", "date of death": "date du décès",
    "place of death": "lieu du décès", "death certificate": "acte de décès", "family contact": "famille (contact)",
    "pre need contract": "contrat prévoyance", "Invoiced": "Facturé", "file service": "prestation du dossier",
    "ceremony place": "lieu de cérémonie", "ceremony": "cérémonie", "Viewing / wake": "Veillée / présentation",
    "Religious service": "Office religieux", "Burial": "Inhumation", "Cremation": "Crémation",
    "Body transfer": "Transfert du corps", "place": "lieu", "external place": "lieu extérieur",
    "officiant": "officiant",
    # ── 115 Repair shop ─────────────────────────────────────────────────────
    "repair ticket": "fiche de réparation", "Diagnosed — awaiting approval": "Diagnostiqué — en attente d'accord",
    "Approved — in repair": "Accepté — en réparation", "Quote refused": "Devis refusé",
    "Repaired — ready": "Réparé — prêt", "Unrepairable": "Irréparable", "device": "appareil",
    "Computer": "Ordinateur", "TV": "Téléviseur", "Household appliance": "Électroménager",
    "brand": "marque", "serial / IMEI": "n° de série / IMEI", "reported issue": "panne signalée",
    "accessories left": "accessoires déposés", "condition at reception": "état au dépôt",
    "diagnosis": "diagnostic", "labour": "main-d'œuvre", "under warranty of": "sous garantie de",
    "warranty until": "garantie jusqu'au", "part line": "pièce", "taken from stock": "sortie du stock",
    "Earlier repair whose warranty covers this one": "Réparation antérieure dont la garantie couvre celle-ci",
}


def fr(text: str) -> str:
    return FR.get(text) or FR.get(text.lower()) or text


def fr_plural(singular_en: str) -> str:
    """Plural of a French object name: the first word takes the plural mark."""
    label = fr(singular_en)
    head, _, rest = label.partition(" ")
    if head.endswith(("s", "x", "z")):
        plural = head
    elif head.endswith("al"):
        plural = head[:-2] + "aux"
    elif head.endswith(("eau", "au")):
        plural = head + "x"
    else:
        plural = head + "s"
    return f"{plural} {rest}".strip()
