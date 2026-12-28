from omni.vertical import seed

from .models import Genre, SchoolLevel

LEVELS = ["SIL", "CP", "CE1", "CE2", "CM1", "CM2", "6e", "5e", "4e", "3e", "2nde", "1re", "Terminale"]


def install(entity) -> int:
    n = seed(
        Genre,
        entity,
        [
            {"code": c, "name": nm}
            for c, nm in [
                ("scolaire", "Manuels scolaires"),
                ("parascolaire", "Parascolaire"),
                ("roman", "Romans"),
                ("jeunesse", "Jeunesse"),
                ("bd", "Bandes dessinées"),
                ("religion", "Religion"),
                ("essai", "Essais et sciences humaines"),
                ("pratique", "Vie pratique"),
                ("dictionnaire", "Dictionnaires"),
            ]
        ],
    )
    n += seed(SchoolLevel, entity, [{"code": lv.lower().replace(" ", "-"), "name": lv} for lv in LEVELS])
    return n
