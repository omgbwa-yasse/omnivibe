"""Skills of the assistant: instructions it reads when a request fits them.

- System skills ship with Omni (SYSTEM below): everyone sees them, nobody changes them.
- Personal skills are written or imported (a SKILL.md / .md file with a front matter) by one person, seen by them only.
- Shared skills are seen by everyone of the entity; their owner changes them and chooses who else may (SkillEditor).

Like the memory, the model reads little: the system prompt lists names and one-line descriptions only; the
`skill` tool gives the content of the one that fits (`skill get <name>`).
"""
from __future__ import annotations

import re
import shlex
from dataclasses import dataclass

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils.text import slugify
from django.utils.translation import gettext as _

from .models import Skill, SkillEditor
from .settings import setting

MAX_CONTENT = 60_000
MAX_INDEX = 80


@dataclass(frozen=True)
class SystemSkill:
    name: str
    description: str
    content: str


SYSTEM: tuple[SystemSkill, ...] = (
    SystemSkill(
        "courrier-administratif",
        "Rédiger une lettre, une note de service ou un bordereau d'envoi au style administratif.",
        """# Courrier administratif
1. Demande, si tu ne les as pas : le destinataire (titre et fonction), l'objet, les références, ce qu'on attend de lui.
2. Structure : en-tête (expéditeur, lieu et date, numéro), « Objet : », références, formule d'appel adaptée à la
   fonction (« Monsieur le Directeur, »), un paragraphe par idée, la demande précise avec son délai, formule de
   politesse proportionnée au rang, signature (nom et fonction).
3. Style : phrases courtes, voix active, pas d'abréviations, vouvoiement, aucune formule creuse.
4. Pour une note de service : destinataires, objet, décision, date d'effet, personne à contacter.
5. Relis : chaque demande a un responsable et une date.""",
    ),
    SystemSkill(
        "compte-rendu-reunion",
        "Transformer des notes ou une transcription en compte rendu de réunion avec décisions et actions.",
        """# Compte rendu de réunion
- En-tête : objet, date, lieu, présents, excusés, rédacteur.
- Pour chaque point de l'ordre du jour : l'essentiel des échanges en 2 à 4 phrases neutres (pas de verbatim),
  puis « Décision : » quand il y en a une.
- Tableau final des actions : action, responsable, échéance. Pas d'action sans responsable ni date :
  demande-les si elles manquent.
- Termine par la date de la prochaine réunion si elle est connue.""",
    ),
    SystemSkill(
        "analyse-donnees",
        "Analyser des chiffres d'Omni (ventes, dépenses, effectifs…) et en tirer des constats vérifiables.",
        """# Analyse de données
1. Lis les données dans Omni avec les commandes (`find`, `count`) : n'invente aucun chiffre.
2. Donne la période, le périmètre et la source (module/ressource) de chaque chiffre.
3. Compare : évolution par rapport à la période précédente, part de chaque catégorie, valeurs extrêmes.
4. Distingue les constats (chiffrés) des hypothèses (signalées comme telles).
5. Finis par 2 ou 3 actions possibles, chacune reliée à un constat.""",
    ),
    SystemSkill(
        "resume-document",
        "Résumer un document ou un dossier long en une page pour un décideur.",
        """# Résumé pour décideur
- Une phrase d'abord : de quoi il s'agit et ce qu'on attend du lecteur.
- Puis : contexte (2 lignes), points clés (5 au plus), chiffres importants, risques, décision demandée.
- Cite la page ou la section d'où vient chaque point important.
- Ne dépasse pas une page ; pas de jargon non expliqué.""",
    ),
)
SYSTEM_BY_NAME = {s.name: s for s in SYSTEM}


# ── Visibility and rights ─────────────────────────────────────────────────────────────────────
def visible(user, entity_id: int):
    """Personal skills of the user and shared skills of the entity."""
    return (Skill.objects.filter(entity_id=entity_id)
            .filter(Q(owner=user) | Q(scope=Skill.Scope.SHARED))
            .select_related("owner", "updated_by"))


def can_edit(user, skill: Skill) -> bool:
    if skill.owner_id == user.pk:
        return True
    return skill.scope == Skill.Scope.SHARED and skill.editors.filter(user=user).exists()


def _ensure_edit(user, skill: Skill) -> None:
    if not can_edit(user, skill):
        raise PermissionDenied(_("Only the owner of this skill, or a person they allowed, can change it."))


def _ensure_owner(user, skill: Skill) -> None:
    if skill.owner_id != user.pk:
        raise PermissionDenied(_("Only the owner of this skill can do that."))


# ── Writing ───────────────────────────────────────────────────────────────────────────────────
def _clean_name(name: str) -> str:
    slug = slugify(str(name or ""))[:64].strip("-")
    if not slug:
        raise ValidationError({"name": [_("Give the skill a name.")]})
    if slug in SYSTEM_BY_NAME:
        raise ValidationError({"name": [_("This name is taken by a system skill.")]})
    return slug


def _ensure_sharing(entity_id: int, scope: str) -> None:
    if scope == Skill.Scope.SHARED and not setting("skills.sharing", entity_id):
        raise ValidationError({"scope": [_("Sharing skills is turned off in this organization.")]})


def _check(fields: dict) -> None:
    from .memory import check_text
    if not str(fields.get("description", "")).strip():
        raise ValidationError({"description": [_("Say in one line when the assistant should use it.")]})
    content = str(fields.get("content", ""))
    if not content.strip():
        raise ValidationError({"content": [_("Write the instructions of the skill.")]})
    if len(content) > MAX_CONTENT:
        raise ValidationError({"content": [_("A skill holds at most %(n)s characters.") % {"n": MAX_CONTENT}]})
    try:
        check_text(content)
    except ValidationError:
        raise ValidationError({"content": [_("A skill never holds a password, key, bank or card number.")]})


@transaction.atomic
def create(*, user, entity_id: int, name: str, description: str, content: str,
           scope: str = Skill.Scope.PERSONAL, imported_from: str = "") -> Skill:
    slug = _clean_name(name)
    if scope not in Skill.Scope.values:
        raise ValidationError({"scope": [_("Unknown visibility.")]})
    _ensure_sharing(entity_id, scope)
    _check({"description": description, "content": content})
    if Skill.objects.filter(entity_id=entity_id, owner=user, name=slug).exists():
        raise ValidationError({"name": [_("You already have a skill with this name.")]})
    return Skill.objects.create(entity_id=entity_id, owner=user, scope=scope, name=slug,
                                description=description.strip()[:300], content=content,
                                imported_from=imported_from[:200], updated_by=user)


@transaction.atomic
def update(skill: Skill, *, user, **fields) -> Skill:
    """Content, description, name, active: owner or allowed editor. Visibility: owner only."""
    _ensure_edit(user, skill)
    if "scope" in fields and fields["scope"] != skill.scope:
        _ensure_owner(user, skill)
        if fields["scope"] not in Skill.Scope.values:
            raise ValidationError({"scope": [_("Unknown visibility.")]})
        _ensure_sharing(skill.entity_id, fields["scope"])
        skill.scope = fields["scope"]
        if skill.scope == Skill.Scope.PERSONAL:
            skill.editors.all().delete()          # back to private: nobody else may edit it
    if "name" in fields:
        slug = _clean_name(fields["name"])
        if slug != skill.name and Skill.objects.filter(entity_id=skill.entity_id, owner=skill.owner,
                                                       name=slug).exists():
            raise ValidationError({"name": [_("A skill with this name already exists.")]})
        skill.name = slug
    for f in ("description", "content"):
        if f in fields:
            setattr(skill, f, str(fields[f]))
    if "is_active" in fields:
        skill.is_active = bool(fields["is_active"])
    _check({"description": skill.description, "content": skill.content})
    skill.description = skill.description.strip()[:300]
    skill.updated_by = user
    skill.save()
    return skill


def delete(skill: Skill, *, user) -> None:
    _ensure_owner(user, skill)
    skill.delete()


@transaction.atomic
def set_editors(skill: Skill, *, user, user_ids: list[int]) -> list[int]:
    """The owner of a shared skill chooses who else may change it (people of the same entity)."""
    _ensure_owner(user, skill)
    if skill.scope != Skill.Scope.SHARED:
        raise ValidationError({"editors": [_("Share the skill with the organization first.")]})
    from omni.core.permissions import accessible_entities
    wanted = {int(i) for i in user_ids if int(i) != skill.owner_id}
    users = get_user_model().objects.filter(pk__in=wanted, is_active=True)
    ok = {u.pk for u in users if accessible_entities(u).filter(pk=skill.entity_id).exists()}
    if missing := wanted - ok:
        raise ValidationError({"editors": [_("Unknown people: %(ids)s.") % {"ids": sorted(missing)}]})
    skill.editors.exclude(user_id__in=ok).delete()
    for uid in ok - set(skill.editors.values_list("user_id", flat=True)):
        SkillEditor.objects.create(skill=skill, user_id=uid)
    return sorted(ok)


# ── Import (SKILL.md, or any Markdown file) ───────────────────────────────────────────────────
_FRONT = re.compile(r"\A---\s*\n(.*?)\n---\s*\n?", re.S)


def parse(text: str, filename: str = "") -> dict:
    """A Markdown file, with an optional front matter `name:` / `description:` (the SKILL.md format)."""
    text = text.replace("\r\n", "\n").lstrip("\ufeff")
    meta: dict[str, str] = {}
    if m := _FRONT.match(text):
        for line in m.group(1).splitlines():
            if ":" in line and not line.startswith((" ", "\t")):
                k, v = line.split(":", 1)
                meta[k.strip().lower()] = v.strip().strip("\"'")
        text = text[m.end():]
    name = meta.get("name") or re.sub(r"(?i)(^|[/\\])skill\.md$", "", filename).rsplit("/", 1)[-1]
    name = re.sub(r"(?i)\.(md|markdown|txt)$", "", name)
    if not name or name.lower() == "skill":
        h = re.search(r"^#\s+(.+)$", text, re.M)
        name = h.group(1) if h else ""
    description = meta.get("description", "")
    if not description:
        para = next((p.strip() for p in text.split("\n\n") if p.strip() and not p.lstrip().startswith("#")), "")
        description = para.splitlines()[0] if para else ""
    return {"name": name, "description": description[:300], "content": text.strip()}


def import_file(*, user, entity_id: int, filename: str, data: bytes, scope: str = Skill.Scope.PERSONAL) -> Skill:
    if not re.search(r"(?i)\.(md|markdown|txt)$", filename or ""):
        raise ValidationError({"file": [_("Import a Markdown file (.md), such as a SKILL.md.")]})
    if len(data) > MAX_CONTENT * 2:
        raise ValidationError({"file": [_("This file is too large for a skill.")]})
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise ValidationError({"file": [_("The file must be UTF-8 text.")]})
    fields = parse(text, filename)
    return create(user=user, entity_id=entity_id, scope=scope, imported_from=filename, **fields)


# ── What the model sees ───────────────────────────────────────────────────────────────────────
# Add-ons that ship skills (e.g. ai_skills) register a provider: fn(entity_id) -> list[SystemSkill].
PROVIDERS: list = []
MAX_INJECTED = 90_000


def register_provider(fn) -> None:
    if fn not in PROVIDERS:
        PROVIDERS.append(fn)


def _provided(entity_id: int) -> list[SystemSkill]:
    out: list[SystemSkill] = []
    for fn in PROVIDERS:
        try:
            out.extend(fn(entity_id) or [])
        except Exception:  # noqa: BLE001 — a failing add-on never breaks the assistant
            continue
    return out


def available(user, entity_id: int) -> list[tuple[str, str]]:
    """(reference, description) of every skill the model may use for this person: system first."""
    out = [(s.name, s.description) for s in SYSTEM]
    out += [(s.name, s.description[:160]) for s in _provided(entity_id)]
    for s in visible(user, entity_id).filter(is_active=True).order_by("scope", "name"):
        ref = s.name if s.owner_id == user.pk else f"{s.owner.get_username()}/{s.name}"
        out.append((ref, s.description))
    return out[:MAX_INDEX]


def index_line(user, entity_id: int) -> str:
    if not setting("skills.enabled", entity_id):
        return ""
    rows = available(user, entity_id)
    if not rows:
        return ""
    listing = "\n".join(f"- {ref}: {desc}" for ref, desc in rows)
    return ("Skills (instructions written for recurring tasks). When a request fits one, read it first with the "
            "`skill` tool (`skill get <name>`) and follow it:\n" + listing)


def find(user, entity_id: int, ref: str) -> SystemSkill | Skill | None:
    ref = ref.strip()
    if ref in SYSTEM_BY_NAME:
        return SYSTEM_BY_NAME[ref]
    for s in _provided(entity_id):
        if s.name == ref:
            return s
    qs = visible(user, entity_id).filter(is_active=True)
    if "/" in ref:
        owner, name = ref.split("/", 1)
        return qs.filter(owner__username=owner, name=name, scope=Skill.Scope.SHARED).first()
    return qs.filter(owner=user, name=ref).first() or qs.filter(name=ref, scope=Skill.Scope.SHARED).first()


def injected(user, entity_id: int, names: list[str]) -> tuple[str, list[str]]:
    """Full text of the skills a screen asked for (the website editor's actions): put in the system prompt of
    that turn, so the model follows them without having to find and load them. Returns (text, names loaded)."""
    parts, loaded, size = [], [], 0
    for name in names[:8]:
        s = find(user, entity_id, str(name))
        if s is None:
            continue
        body = s.content
        if size + len(body) > MAX_INJECTED:
            body = body[: max(0, MAX_INJECTED - size)]
        if not body:
            break
        parts.append(f"<skill name=\"{s.name}\">\n{body}\n</skill>")
        loaded.append(s.name)
        size += len(body)
    if not parts:
        return "", []
    head = ("Skills loaded for this request (already read for you: follow them in order, the first one leads; "
            "do not call `skill get` for them):")
    return head + "\n" + "\n".join(parts), loaded


def run(*, user, entity_id: int, command: str) -> str:
    """`skill` (list) | `skill get <name>`."""
    if not setting("skills.enabled", entity_id):
        return "skills are off"
    try:
        words = shlex.split(str(command or "skill"))
    except ValueError:
        words = str(command).split()
    if words and words[0] == "skill":
        words = words[1:]
    if not words or words[0] in ("ls", "list"):
        return "\n".join(f"{r}: {d}" for r, d in available(user, entity_id)) or "(no skill)"
    if words[0] == "get" and len(words) > 1:
        s = find(user, entity_id, words[1])
        return s.content if s else f"error: no skill named {words[1]}"
    return "verbs: skill | skill get <name>"
