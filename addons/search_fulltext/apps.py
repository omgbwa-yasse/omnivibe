from omni.apps import OmniModuleConfig


class SearchFulltextConfig(OmniModuleConfig):
    default = True
    name = "addons.search_fulltext"
    label = "omni_search_fulltext"
    verbose_name = "Recherche dans le contenu des fichiers"

    def ready(self):
        super().ready()
        from omni.search import register

        from . import services
        register("search_fulltext", services.provider)  # global search (module 122)
