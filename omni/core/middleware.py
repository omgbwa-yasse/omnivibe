"""Fixe l'entité courante pour le cloisonnement (équivalent de `company_id` + `ir.rule` d' ).

En PostgreSQL, l'identifiant est aussi poussé dans `SET LOCAL omni.entity_id`
pour que les politiques Row-Level Security filtrent au niveau base.
"""
import contextvars

current_entity = contextvars.ContextVar("current_entity", default=None)


class CurrentEntityMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        entity_id = request.headers.get("X-Omni-Entity") or request.session.get("entity_id")
        token = current_entity.set(int(entity_id) if entity_id else None)
        try:
            return self.get_response(request)
        finally:
            current_entity.reset(token)
