"""Module 140 plugs itself into module 139 (catalog of every route) and module 8 (lean history, rules)."""

from omni import ai_tools

from . import services as s


def _install() -> None:
    try:
        from modules.ai_shell import engine
    except ImportError:                                      # module 139 off: nothing to plug into
        return
    engine.set_catalog(s.GatewayCatalog())


_install()
ai_tools.set_history_shaper(s.shape)
ai_tools.set_system_addendum(s.addendum)


def _plug_mentions() -> None:
    """RG09: the AI answers when it is tagged in a chat channel, a workplace conversation or a record's notes."""
    from omni.events import bus
    from omni.vertical import note_posted

    from . import mentions

    bus.subscribe("chat.message.posted", mentions.on_chat)
    bus.subscribe("workplaces.message.posted", mentions.on_workplaces)
    note_posted.connect(mentions.on_note, weak=False, dispatch_uid="ai_gateway.note_posted")
    ai_tools.on_answer(mentions.on_answer)


_plug_mentions()
