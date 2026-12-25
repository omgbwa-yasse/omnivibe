"""The two tools of module 139 for the assistant (module 8): one short description instead of every schema."""

from omni.ai_tools import Tool, register

from . import engine

DESCRIPTION = (
    "Act in Omni with the user's rights through a short command language. Read commands: "
    "`help` (your modules), `help <module>`, `help <module>/<resource>` (fields, filters, actions), "
    "`ls <module>/<resource> [field=value …] [-n 10] [-f a,b] [-s -field] [-q text]`, `get <res> <id>`, "
    "`count <res> [filters]`, `hist <res> <id>`, `find \"text\"`, `call GET <path>`, `run <tool> k=v`. "
    "Several commands in one call: one per line. Quote values with spaces. Output is tab-separated; "
    "`@module/resource/id` is a record. Discover with help before guessing names.")
WRITE_DESCRIPTION = (
    "Change data in Omni with the user's rights (the user confirms each call): "
    "`new <module>/<resource> field=value …`, `set <res> <id> field=value …`, "
    "`do <res> <id> <action> [k=v …]` (actions listed by `help <res>`), `call POST|PATCH|DELETE <path> k=v`, "
    "`run <write tool> k=v`. Several commands: one per line. Use the `omni` tool first to find ids and fields.")


def check_verb(line: str, *, write: bool) -> str:
    """The read tool never writes; the write tool never reads (each is confirmed according to its kind)."""
    try:
        cmd = engine.parse(line)
    except engine.CommandError as e:
        return f"error: {e}"
    if cmd.verb == "run":
        from omni import ai_tools
        tool = ai_tools.get(cmd.action)
        writes = bool(tool and tool.access != "read")
    else:
        writes = cmd.writes
    if writes and not write:
        return "error: this command changes data — use the omni_write tool"
    if not writes and write:
        return "error: this command only reads — use the omni tool"
    return ""


def lines_of(command: str, entity_id: int) -> list[str]:
    """One command per line (P11 at most): fewer round trips between the model and Omni."""
    from .services import setting
    lines = [x.strip() for x in str(command).splitlines() if x.strip() and not x.strip().startswith("#")]
    return lines[: int(setting("batch_lines", entity_id))]


def _batch(user, entity_id: int, command: str, *, write: bool) -> dict:
    from . import services as s
    lines = lines_of(command, entity_id)
    if not lines:
        return {"output": "error: empty command — try `help`"}
    if problem := next((p for p in (check_verb(x, write=write) for x in lines) if p), ""):
        return {"output": problem}
    outs = []
    for line in lines:
        out = s.run(user=user, entity_id=entity_id, line=line, channel="assistant", confirmed=write)["output"]
        outs.append(out if len(lines) == 1 else f"$ {line}\n{out}")
    return {"output": "\n\n".join(outs)}


def _omni(*, user, entity_id: int, command: str) -> dict:
    return _batch(user, entity_id, command, write=False)


def _omni_write(*, user, entity_id: int, command: str) -> dict:
    return _batch(user, entity_id, command, write=True)


def register_tools() -> None:
    params = {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}
    register(Tool(name="omni", module="ai_shell", access="read", description=DESCRIPTION, parameters=params,
                  handler=_omni))
    register(Tool(name="omni_write", module="ai_shell", access="write", description=WRITE_DESCRIPTION,
                  parameters=params, handler=_omni_write))
