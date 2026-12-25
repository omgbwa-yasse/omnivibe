"""Idempotent defaults of module 136 (T11): levels of description, carrier types of every family, access periods
(generic values, overridden by the country pack), containers, formats (PRONOM), reader categories, treatments,
reproductions and a thesaurus seed. Never overwrites a customisation (omni.vertical.seed)."""

from decimal import Decimal as D

from omni.vertical import seed

from .models import (
    AccessRule,
    ContainerType,
    DescriptionLevel,
    FileFormat,
    IndexTerm,
    MediumType,
    ReaderCategory,
    ReproductionType,
    TreatmentType,
)

LEVELS = [("fonds", "Fonds", 1), ("subfonds", "Sous-fonds", 2), ("series", "Série", 3),
          ("subseries", "Sous-série", 4), ("file", "Dossier", 5), ("item", "Pièce", 6)]

# code, name, family, holds data, lifespan, T min, T max, RH min, RH max, equipment, risk, migration target
MEDIA = [
    ("paper", "Papier", "paper", False, None, 16, 20, 45, 55, "", "low", "Numérisation TIFF / PDF/A"),
    ("parchment", "Parchemin", "paper", False, None, 16, 20, 50, 60, "", "low", "Numérisation TIFF"),
    ("register", "Registre relié", "paper", False, None, 16, 20, 45, 55, "", "low", "Numérisation TIFF / PDF/A"),
    ("map", "Carte et plan", "paper", False, None, 16, 20, 45, 55, "", "low", "Numérisation TIFF grand format"),
    ("poster", "Affiche", "paper", False, None, 16, 20, 45, 55, "", "low", "Numérisation TIFF"),
    ("print", "Tirage photographique", "photo", False, None, 15, 18, 30, 40, "", "low", "Numérisation TIFF"),
    ("glass_neg", "Négatif sur verre", "photo", False, None, 15, 18, 30, 40, "", "medium", "Numérisation TIFF"),
    ("film_neg", "Négatif souple", "photo", False, 50, 2, 8, 30, 40, "", "medium", "Numérisation TIFF"),
    ("slide", "Diapositive", "photo", False, 50, 2, 8, 30, 40, "Projecteur / scanner", "medium", "TIFF"),
    ("microfilm", "Microfilm", "photo", False, 500, 15, 18, 30, 40, "Lecteur de microfilm", "low", "TIFF"),
    ("microfiche", "Microfiche", "photo", False, 500, 15, 18, 30, 40, "Lecteur de microfiche", "low", "TIFF"),
    ("cd_rom", "CD-ROM pressé", "optical", True, 25, 15, 20, 30, 50, "Lecteur CD", "medium", "Image ISO + fichiers"),
    ("cd_audio", "CD audio", "optical", True, 25, 15, 20, 30, 50, "Lecteur CD", "medium", "WAV / BWF"),
    ("cd_r", "CD-R gravé", "optical", True, 10, 15, 20, 30, 50, "Lecteur CD", "high", "Image ISO + fichiers"),
    ("dvd", "DVD vidéo", "optical", True, 20, 15, 20, 30, 50, "Lecteur DVD", "medium", "MKV / FFV1"),
    ("dvd_r", "DVD-R gravé", "optical", True, 10, 15, 20, 30, 50, "Lecteur DVD", "high", "Image ISO + fichiers"),
    ("bluray", "Blu-ray", "optical", True, 20, 15, 20, 30, 50, "Lecteur Blu-ray", "medium", "Image ISO"),
    ("mdisc", "M-DISC", "optical", True, 100, 15, 20, 30, 50, "Lecteur DVD / Blu-ray", "low", "Image ISO"),
    ("reel_audio", "Bande audio (bobine)", "magnetic", True, 30, 8, 12, 30, 40, "Magnétophone à bandes", "high",
     "WAV / BWF 96 kHz 24 bits"),
    ("cassette", "Cassette audio", "magnetic", True, 30, 8, 12, 30, 40, "Lecteur de cassettes", "high", "WAV / BWF"),
    ("vhs", "Cassette VHS", "magnetic", True, 20, 8, 12, 30, 40, "Magnétoscope VHS", "high", "MKV / FFV1"),
    ("betacam", "Betacam", "magnetic", True, 20, 8, 12, 30, 40, "Magnétoscope Betacam", "high", "MKV / FFV1"),
    ("umatic", "U-matic", "magnetic", True, 20, 8, 12, 30, 40, "Magnétoscope U-matic", "high", "MKV / FFV1"),
    ("lto", "Bande LTO", "magnetic", True, 30, 16, 25, 20, 50, "Lecteur LTO de la génération", "medium",
     "Recopie sur LTO récent"),
    ("floppy35", "Disquette 3,5\"", "magnetic", True, 10, 15, 20, 30, 50, "Lecteur de disquettes 3,5\"", "high",
     "Image disque + fichiers"),
    ("floppy525", "Disquette 5,25\"", "magnetic", True, 10, 15, 20, 30, 50, "Lecteur de disquettes 5,25\"",
     "high", "Image disque + fichiers"),
    ("hdd", "Disque dur", "magnetic", True, 5, 15, 25, 20, 50, "Station d'accueil, bloqueur d'écriture", "medium",
     "Image disque + fichiers"),
    ("usb", "Clé USB", "electronic", True, 10, 15, 25, 20, 50, "Port USB, bloqueur d'écriture", "medium",
     "Fichiers"),
    ("memory_card", "Carte mémoire", "electronic", True, 10, 15, 25, 20, 50, "Lecteur de cartes", "medium",
     "Fichiers"),
    ("ssd", "SSD", "electronic", True, 5, 15, 25, 20, 50, "Station d'accueil", "medium", "Image disque"),
    ("vinyl", "Disque vinyle", "mechanical", True, 100, 15, 20, 35, 45, "Platine vinyle", "medium", "WAV / BWF"),
    ("shellac78", "Disque 78 tours", "mechanical", True, 100, 15, 20, 35, 45, "Platine 78 tours", "high",
     "WAV / BWF"),
    ("cylinder", "Cylindre phonographique", "mechanical", True, 100, 15, 20, 35, 45, "Phonographe", "high",
     "WAV / BWF"),
    ("file", "Fichier nativement numérique", "digital", False, None, None, None, None, None, "", "low",
     "Format pérenne"),
    ("seal", "Sceau", "object", False, None, 16, 20, 45, 55, "", "low", ""),
    ("object", "Objet", "object", False, None, 16, 20, 45, 55, "", "low", ""),
]

# Generic access periods (common in civil-law archives laws); the country pack replaces them.
ACCESS = [
    ("open", "Communicable immédiatement", 0, "none", ""),
    ("g25", "25 ans après le document", 25, "end", ""),
    ("g50", "50 ans (secret de la défense, vie privée)", 50, "end", ""),
    ("g75", "75 ans (état civil, justice, statistique)", 75, "end", ""),
    ("g100", "100 ans (mineurs, actes de notaires)", 100, "end", ""),
    ("medical", "25 ans après le décès (dossiers médicaux)", 25, "death", ""),
    ("birth120", "120 ans après la naissance", 120, "birth", ""),
]
CONTAINERS = [
    ("box10", "Boîte d'archives 10 cm", "10", "25", "33", "0.100"),
    ("box15", "Boîte d'archives 15 cm", "15", "25", "33", "0.150"),
    ("map_drawer", "Tiroir de meuble à plans", "120", "90", "5", "1.200"),
    ("cd_box", "Boîte de 20 CD/DVD", "14", "13", "25", "0.150"),
    ("tape_can", "Boîte de bande / film", "30", "30", "5", "0.300"),
    ("vhs_box", "Boîte de 10 cassettes VHS", "20", "11", "21", "0.200"),
    ("register_shelf", "Registre à plat", "35", "45", "8", "0.450"),
]
FORMATS = [
    ("pdfa2", "PDF/A-2", "fmt/476", "application/pdf", "pdf", "low", True),
    ("pdf", "PDF", "fmt/276", "application/pdf", "pdf", "medium", False),
    ("tiff", "TIFF", "fmt/353", "image/tiff", "tif,tiff", "low", True),
    ("jpeg", "JPEG", "fmt/43", "image/jpeg", "jpg,jpeg", "medium", False),
    ("jp2", "JPEG 2000", "x-fmt/392", "image/jp2", "jp2", "low", True),
    ("png", "PNG", "fmt/13", "image/png", "png", "low", True),
    ("wav", "WAVE / BWF", "fmt/141", "audio/x-wav", "wav", "low", True),
    ("mp3", "MP3", "fmt/134", "audio/mpeg", "mp3", "medium", False),
    ("mkv", "Matroska FFV1", "fmt/569", "video/x-matroska", "mkv", "low", True),
    ("mp4", "MPEG-4", "fmt/199", "video/mp4", "mp4", "medium", False),
    ("odt", "OpenDocument texte", "fmt/290", "application/vnd.oasis.opendocument.text", "odt", "low", True),
    ("docx", "Word (OOXML)", "fmt/412",
     "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "docx", "medium", False),
    ("doc", "Word 97-2003", "fmt/40", "application/msword", "doc", "high", False),
    ("xlsx", "Excel (OOXML)", "fmt/214", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
     "xlsx", "medium", False),
    ("csv", "CSV", "x-fmt/18", "text/csv", "csv", "low", True),
    ("xml", "XML", "fmt/101", "application/xml", "xml", "low", True),
    ("txt", "Texte brut UTF-8", "x-fmt/111", "text/plain", "txt", "low", True),
    ("iso", "Image disque ISO 9660", "fmt/468", "application/x-iso9660-image", "iso", "low", True),
]
MIGRATE = {"pdf": "pdfa2", "jpeg": "tiff", "mp3": "wav", "mp4": "mkv", "doc": "odt", "docx": "odt"}
READERS = [("researcher", "Chercheur", 20, True), ("student", "Étudiant", 10, True),
           ("genealogist", "Généalogiste", 15, True), ("administration", "Administration", 50, True),
           ("public", "Grand public", 5, False)]
TREATMENTS = [("dusting", "Dépoussiérage"), ("rehousing", "Reconditionnement"), ("deacid", "Désacidification"),
              ("repair", "Restauration (comblement, doublage)"), ("binding", "Reliure"),
              ("freezing", "Désinsectisation par congélation"), ("mould", "Traitement des moisissures"),
              ("tape_baking", "Étuvage de bande magnétique"), ("disc_cleaning", "Nettoyage de disque")]
REPROS = [("photocopy", "Photocopie", "100"), ("scan", "Numérisation à la demande", "500"),
          ("photo", "Photographie par le lecteur", "0"), ("certified", "Copie certifiée conforme", "2000"),
          ("file_copy", "Copie de fichier numérique", "1000")]
TERMS = [("administration", "Administration", "subject"), ("education", "Enseignement", "subject"),
         ("health", "Santé", "subject"), ("justice", "Justice", "subject"), ("land", "Foncier", "subject"),
         ("religion", "Cultes", "subject"), ("colonial", "Période coloniale", "subject"),
         ("minutes", "Procès-verbaux", "genre"), ("correspondence", "Correspondance", "genre"),
         ("photographs", "Photographies", "genre"), ("sound", "Enregistrements sonores", "genre")]


def install(entity) -> int:
    n = seed(DescriptionLevel, entity, [{"code": c, "name": name, "rank": r} for c, name, r in LEVELS])
    n += seed(MediumType, entity, [
        {"code": c, "name": name, "family": fam, "holds_data": data, "lifespan_years": life,
         "temperature_min": tmin, "temperature_max": tmax, "humidity_min": hmin, "humidity_max": hmax,
         "reader_required": reader, "obsolescence_risk": risk, "migration_target": target}
        for c, name, fam, data, life, tmin, tmax, hmin, hmax, reader, risk, target in MEDIA])
    n += seed(AccessRule, entity, [{"code": c, "name": name, "delay_years": y, "basis": b, "legal_reference": ref}
                                   for c, name, y, b, ref in ACCESS])
    n += seed(ContainerType, entity, [{"code": c, "name": name, "width_cm": D(w), "depth_cm": D(d),
                                       "height_cm": D(h), "linear_m": D(lm)} for c, name, w, d, h, lm in CONTAINERS])
    n += seed(FileFormat, entity, [{"code": c, "name": name, "puid": puid, "mime_type": mime, "extensions": ext,
                                    "preservation_risk": risk, "is_preferred": pref}
                                   for c, name, puid, mime, ext, risk, pref in FORMATS])
    formats = {f.code: f for f in FileFormat.objects.filter(entity=entity)}
    for src, dst in MIGRATE.items():
        if src in formats and dst in formats and formats[src].migrate_to_id is None:
            FileFormat.objects.filter(pk=formats[src].pk).update(migrate_to=formats[dst])
    n += seed(ReaderCategory, entity, [{"code": c, "name": name, "daily_limit": lim, "may_reproduce": rep}
                                       for c, name, lim, rep in READERS])
    n += seed(TreatmentType, entity, [{"code": c, "name": name} for c, name in TREATMENTS])
    n += seed(ReproductionType, entity, [{"code": c, "name": name, "unit_price": D(p)} for c, name, p in REPROS])
    n += seed(IndexTerm, entity, [{"code": c, "name": name, "kind": k} for c, name, k in TERMS])
    return n
