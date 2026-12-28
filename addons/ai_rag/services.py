"""Sourced answers: the assistant reads the documents of every module and cites them.

No module is changed: the add-on gives the assistant one tool (omni/ai_tools.py), `sources`, which looks in
the text of the files attached to any record (search_fulltext), in the archived documents (archives_fulltext,
when installed) and in the records themselves (global search, module 122) — always with the rights of the person
who asks. The model answers from the excerpts and gives the [n] reference of each one it used.

RG01 — only what the user may open is returned (each source keeps the rights of its module).
RG02 — at most P01 excerpts of P02 characters each are sent to the model.
RG03 — each excerpt carries its reference: name, module and link, so that the answer can be checked.
"""
from __future__ import annotations

from omni.core.settings import get_setting

INSTRUCTIONS = ("Answer only from these excerpts. After each statement put the number of the excerpt it comes "
                "from, like [1]. At the end, list the sources used with their link. If the excerpts do not "
                "answer the question, say so.")


def _cut(text: str, size: int) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= size else text[:size].rsplit(" ", 1)[0] + " …"


def gather(user, entity_id: int, question: str) -> list[dict]:
    limit = int(get_setting("ai_rag", "max_sources", entity=entity_id) or 8)
    size = int(get_setting("ai_rag", "excerpt_chars", entity=entity_id) or 600)
    found: list[dict] = []
    from addons.search_fulltext.services import search as files
    for r in files(user, question, limit=limit, entity_id=entity_id):
        found.append({"title": r["name"], "module": r["module"], "link": r["link"], "text": r["snippet"]})
    try:
        from addons.archives_fulltext.services import search as archived
    except ImportError:
        archived = None
    if archived:
        try:
            for r in archived(user, question, limit=limit, entity_id=entity_id):
                found.append({"title": r["title"], "module": "archives", "link": f"/archives/{r['id']}",
                              "text": r["snippet"]})
        except Exception:  # noqa: BLE001 — archives not installed for this entity
            pass
    from omni import search as registry
    for module, hits in registry.search(user=user, query=question, limit=3).items():
        for h in hits:
            found.append({"title": h.get("title", ""), "module": module, "link": h.get("link", ""),
                          "text": h.get("subtitle", "")})
    seen, out = set(), []
    for f in found:
        key = (f["title"], f["link"])
        if key in seen:
            continue
        seen.add(key)
        out.append({**f, "text": _cut(f["text"], size)})
    return out[:limit]


def sources(*, user, entity_id: int, question: str = "") -> dict:
    rows = gather(user, entity_id, question)
    if not rows:
        return {"output": "No document matches. Tell the user no source was found."}
    lines = [f"[{i}] {r['title']} ({r['module']}) {r['link']}\n{r['text']}" for i, r in enumerate(rows, 1)]
    return {"output": INSTRUCTIONS + "\n\n" + "\n\n".join(lines), "sources": rows}


def register() -> None:
    from omni.ai_tools import Tool, register as add
    add(Tool(
        name="sources", module="ai_rag", access="read", handler=sources,
        description=("Search the documents and records of all modules the user may open, and get numbered "
                     "excerpts to answer with citations. Use it for any question about the content of "
                     "documents, contracts, mails, reports or files."),
        parameters={"type": "object", "properties": {"question": {"type": "string"}}, "required": ["question"]}))
