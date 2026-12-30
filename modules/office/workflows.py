"""Events of module 147 (docs/05-etats.md)."""
from omni.vertical import declare

M = "office"
declare(M, [f"{M}.{e}" for e in ("document.shared", "document.changed", "comment.added", "documents.transferred")])
