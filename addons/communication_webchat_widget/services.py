"""Website chat widget.

RG01 — a widget belongs to an inbox channel of kind "webchat"; its public key goes in one <script> line on the
       site; only the allowed websites may use it (none listed: all), checked on the Origin header.
RG02 — the visitor's messages are filed by the inbox's own service `receive` (numbered conversation, contact or
       CRM lead, agent assigned, first-response deadline): the widget adds no rule of its own.
RG03 — the agents answer from the inbox as for any channel; a webchat answer is "delivered" to the bubble, which
       fetches the new answers every few seconds (`poll`).
RG04 — at most P01 messages per visitor per minute (10); a message is at most 2 000 characters.
"""
from __future__ import annotations

import datetime as dt
import re

from django.db.models.signals import pre_save
from django.dispatch import receiver
from django.utils import timezone

from omni.core.settings import get_setting
from omni.sector import RuleError

from .models import Session, Widget


@receiver(pre_save, sender=Widget)
def _check(sender, instance: Widget, **_):
    if instance.channel.kind != "webchat":
        raise RuleError("RG01", "Choose an inbox channel of kind « website chat ».", "channel")
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", instance.color or ""):
        raise RuleError("RG01", "Colour expected as #rrggbb.", "color")
    instance.entity_id = instance.channel.entity_id


def allowed(w: Widget, origin: str) -> bool:
    host = re.sub(r"^https?://", "", origin or "").split("/")[0].split(":")[0].lower()
    return not w.allowed_origins or host in {o.lower() for o in w.allowed_origins}


def _limit(entity_id) -> int:
    try:
        return int(get_setting("communication_webchat_widget", "per_minute", entity=entity_id) or 10)
    except Exception:  # noqa: BLE001
        return 10


def start(w: Widget, *, name: str = "", email: str = "", page: str = "") -> Session:
    if w.ask_email and not email:
        raise RuleError("RG02", "Votre courriel permet de vous répondre.", "email")
    return Session.objects.create(entity_id=w.entity_id, widget=w, name=name[:150], email=email[:254], page=page[:300])


def send(s: Session, body: str):
    from modules.communication.models import Message
    from modules.communication.services import receive
    body = (body or "").strip()[:2000]
    if not body:
        raise RuleError("RG04", "Message vide.")
    if s.conversation_id and Message.objects.filter(
            conversation_id=s.conversation_id, direction="in",
            created_at__gte=timezone.now() - dt.timedelta(minutes=1)).count() >= _limit(s.entity_id):
        raise RuleError("RG04", "Trop de messages : patientez un instant.")
    msg = receive(channel=s.widget.channel, address=s.email or f"webchat:{s.token[:12]}", body=body,
                  name=s.name or "Visiteur du site", subject=f"Discussion depuis {s.page[:150]}" if s.page else "")
    if s.conversation_id != msg.conversation_id:
        s.conversation_id = msg.conversation_id
    s.save()
    return msg


def poll(s: Session, after: int = 0) -> list[dict]:
    from modules.communication.models import Message
    if not s.conversation_id:
        return []
    qs = Message.objects.filter(conversation_id=s.conversation_id, pk__gt=after).exclude(direction="note")
    return [{"id": m.pk, "from": "me" if m.direction == "in" else "agent", "body": m.body,
             "at": m.created_at.isoformat()} for m in qs.order_by("pk")[:100]]


def send_outbound(conv, msg, data: dict) -> bool:
    """Sender of module 73: the bubble fetches the answer itself."""
    if conv.channel.kind != "webchat" or not Widget.objects.filter(channel=conv.channel).exists():
        return False
    msg.delivery, msg.error = "sent", ""
    msg.save(update_fields=["delivery", "error", "updated_at"])
    return True


SCRIPT = r"""(function(){var K=%(key)s,A=%(api)s,C=%(color)s,T=%(title)s,G=%(greeting)s,E=%(ask)s;
var S=localStorage.getItem("omni_chat_"+K),L=0,box,list,inp,timer;
function el(t,s,x){var e=document.createElement(t);if(s)e.style.cssText=s;if(x)e.textContent=x;return e}
function add(f,b){var m=el("div","margin:4px 0;padding:6px 10px;border-radius:10px;max-width:80%%;white-space:pre-wrap;"+(f=="me"?"margin-left:auto;background:"+C+";color:#fff":"background:#f1f5f9"),b);list.appendChild(m);list.scrollTop=1e6}
function api(p,o){return fetch(A+p,o).then(function(r){return r.json().then(function(j){if(!r.ok)throw j;return j})})}
function poll(){if(!S)return;api("/messages?session="+S+"&after="+L).then(function(j){j.results.forEach(function(m){L=m.id;add(m.from,m.body)})}).catch(function(){})}
function send(){var b=inp.value.trim();if(!b)return;var go=function(){api("/messages",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({session:S,body:b})}).then(function(){inp.value="";poll()}).catch(function(e){add("agent",(e&&e.detail)||"Erreur")})};
if(S)return go();var mail=E?prompt("Votre courriel, pour vous répondre :"):"";if(E&&!mail)return;
api("/start",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email:mail||"",page:location.href})}).then(function(j){S=j.session;localStorage.setItem("omni_chat_"+K,S);go()}).catch(function(e){add("agent",(e&&e.detail)||"Erreur")})}
var btn=el("button","position:fixed;right:20px;bottom:20px;width:56px;height:56px;border-radius:50%%;border:0;background:"+C+";color:#fff;font-size:24px;cursor:pointer;z-index:99999;box-shadow:0 4px 12px #0003","\uD83D\uDCAC");
btn.setAttribute("aria-label",T);document.body.appendChild(btn);
btn.onclick=function(){if(box){box.remove();box=null;clearInterval(timer);return}
box=el("div","position:fixed;right:20px;bottom:88px;width:320px;height:420px;background:#fff;border-radius:12px;box-shadow:0 8px 24px #0003;display:flex;flex-direction:column;font:14px system-ui;z-index:99999");
box.appendChild(el("div","background:"+C+";color:#fff;padding:12px;border-radius:12px 12px 0 0;font-weight:600",T));
list=el("div","flex:1;overflow:auto;padding:10px");box.appendChild(list);add("agent",G);
var f=el("form","display:flex;border-top:1px solid #e5e7eb");inp=el("input","flex:1;border:0;padding:10px;font:inherit");inp.placeholder="Votre message";
f.appendChild(inp);f.appendChild(el("button","border:0;background:none;color:"+C+";font-weight:600;padding:0 12px;cursor:pointer","Envoyer"));
f.onsubmit=function(e){e.preventDefault();send()};box.appendChild(f);document.body.appendChild(box);L=0;poll();timer=setInterval(poll,4000)}})();"""


def script(w: Widget, api_base: str) -> str:
    import json
    return SCRIPT % {"key": json.dumps(w.key), "api": json.dumps(api_base), "color": json.dumps(w.color),
                     "title": json.dumps(w.title), "greeting": json.dumps(w.greeting),
                     "ask": "true" if w.ask_email else "false"}
