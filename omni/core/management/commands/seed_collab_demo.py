"""Demo data of the collaboration modules: 16 Workflows, 137 Espaces de travail, 138 Messagerie électronique,
15 Messagerie interne (entity 1, the demo town hall of seed_correspondence_demo).

    python manage.py seed_collab_demo [--entity 1]

Every record goes through the module services (rules, numbering, workflows), so states are the real ones.
The demo postes and the superuser receive the rights of the four modules. Idempotent: a module that already has
data in the entity is skipped. No network: e-mails are imported from built-in samples, accounts stay paused."""

from __future__ import annotations

import datetime as dt
from email.message import EmailMessage as Mime

from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from omni.core.models import Entity, Grant, Position
from omni.vertical import assign_number
from omni.vertical_testing import module_perms

MODULES = ("workflows", "workplaces", "webmail", "chat", "ai_shell")


def put(obj, actor, rules=None, validate=None):
    """The write path of the generic resource: actor stamps, validation, rules, save."""
    created = obj.pk is None
    if created:
        obj.created_by = actor
    obj.updated_by = actor
    if validate:
        validate(obj)
    if rules:
        rules(obj, created)
    obj.save()
    return obj


class Command(BaseCommand):
    help = "Seed workflows, workspaces, webmail and chat with realistic data (entity 1)."

    def add_arguments(self, parser):
        parser.add_argument("--entity", type=int, default=1)

    def handle(self, *args, entity: int = 1, **opts):
        self.e = Entity.objects.filter(pk=entity).first()
        if self.e is None:
            raise CommandError(f"Entity {entity} not found.")
        User = get_user_model()
        self.admin = User.objects.filter(is_superuser=True).order_by("pk").first()
        self.u = {u.username: u for u in User.objects.filter(username__in=["sg", "technique", "etatcivil", "agent",
                                                                            "maire"])}
        if len(self.u) < 5:
            raise CommandError("Run seed_correspondence_demo first (users sg, technique, etatcivil, agent, maire).")
        self.today = timezone.localdate()
        self.grant_rights()
        for name in MODULES:
            if apps.is_installed(f"modules.{name}"):
                with transaction.atomic():
                    getattr(self, name)()

    # ── rights ────────────────────────────────────────────────────────────────────────────────
    def grant_rights(self):
        """Every demo poste uses the four modules; the secretary general also administers them."""
        n = 0
        for pos in Position.objects.filter(unit__entity=self.e):
            for m in (*MODULES, "ai_gateway"):            # 140: rights only, its demo is the @IA mention
                for p in module_perms(m) + (["ai_gateway.view_coverage"] if m == "ai_gateway" else []):
                    if p.endswith((".view_all", ".moderate", ".manage_channels", ".manage_account", ".admin",
                                    ".manage_tokens", ".view_coverage")) \
                            and pos.title != "Secrétaire général":
                        continue
                    _g, made = Grant.objects.get_or_create(position=pos, permission=p, scope="entity", deny=False)
                    n += made
        self.stdout.write(f"rights: {n} added")

    def skip(self, model, label):
        if model.objects.filter(entity=self.e).exists():
            self.stdout.write(f"{label}: already has data, skipped")
            return True
        return False

    # ── 16 Workflows ──────────────────────────────────────────────────────────────────────────
    def workflows(self):
        from modules.workflows import defaults
        from modules.workflows import services as s
        from modules.workflows.models import (
            Holiday,
            WorkCalendar,
            WorkflowCategory,
            WorkflowDefinition,
            WorkflowInstance,
            WorkflowStep,
            WorkflowTransition,
        )
        from modules.workflows.workflows import definition_flow, instance_flow
        if self.skip(WorkflowDefinition, "workflows"):
            return
        defaults.install(self.e)
        cal = WorkCalendar.objects.get(entity=self.e, is_default=True)
        y = self.today.year
        for d, name in [((1, 1), "Jour de l'an"), ((2, 11), "Fête de la Jeunesse"), ((5, 1), "Fête du Travail"),
                        ((5, 20), "Fête nationale"), ((8, 15), "Assomption"), ((12, 25), "Noël")]:
            for year in (y, y + 1):
                Holiday.objects.get_or_create(entity=self.e, calendar=cal, date=dt.date(year, *d),
                                              defaults={"label": name})
        cat = {c.code: c for c in WorkflowCategory.objects.filter(entity=self.e)}
        sg, tech, ec, agent, maire = (self.u[k] for k in ("sg", "technique", "etatcivil", "agent", "maire"))

        def circuit(code, name, category, form, steps, sla=10, branches=()):
            d = WorkflowDefinition.objects.create(entity=self.e, code=code, name=name, category=cat[category],
                                                  form_schema=form, sla_days=sla, created_by=sg, updated_by=sg)
            made = {}
            for n, (key, label, extra) in enumerate(steps, 1):
                made[key] = WorkflowStep.objects.create(entity=self.e, definition=d, key=key, name=label, order=n,
                                                        **extra)
            for src, outcome, cond, target in branches:
                WorkflowTransition.objects.create(entity=self.e, definition=d, source=made[src], outcome=outcome,
                                                  condition=cond, target=made.get(target), order=1)
            definition_flow.run(d, "publish", actor=sg)
            d.refresh_from_db()
            return d

        purchase = circuit(
            "achat", "Demande d'achat", "purchase",
            [{"name": "objet", "label": "Objet", "type": "text", "required": True},
             {"name": "montant", "label": "Montant (FCFA)", "type": "integer", "required": True},
             {"name": "fournisseur", "label": "Fournisseur pressenti", "type": "text"}],
            [("chef", "Avis du chef de service", {"kind": "approval", "assignment": "user", "assignee_user": tech,
                                                  "due_days": 2, "checklist": [{"label": "Trois devis joints",
                                                                                "required": True}]}),
             ("sg", "Visa du secrétaire général", {"kind": "approval", "assignment": "user", "assignee_user": sg,
                                                    "due_days": 2}),
             ("maire", "Accord du maire (au-delà de 2 000 000 FCFA)",
              {"kind": "signature", "assignment": "user", "assignee_user": maire, "due_days": 3})],
            branches=[("sg", "approved", [{"field": "montant", "op": "lte", "value": 2000000}], None)])
        leave = circuit(
            "conge", "Demande de congé", "hr",
            [{"name": "debut", "label": "Premier jour", "type": "date", "required": True},
             {"name": "fin", "label": "Dernier jour", "type": "date", "required": True},
             {"name": "motif", "label": "Motif", "type": "textarea"}],
            [("chef", "Accord du responsable", {"kind": "approval", "assignment": "user", "assignee_user": sg,
                                                "due_days": 2}),
             ("rh", "Enregistrement RH", {"kind": "task", "assignment": "user", "assignee_user": agent,
                                          "due_days": 1})], sla=5)
        circuit("acte", "Délivrance d'un acte d'état civil", "documents",
                [{"name": "type_acte", "label": "Type d'acte", "type": "choice", "required": True,
                  "options": ["Naissance", "Mariage", "Décès"]},
                 {"name": "demandeur", "label": "Demandeur", "type": "text", "required": True}],
                [("verif", "Vérification du registre", {"kind": "task", "assignment": "user", "assignee_user": ec,
                                                        "due_days": 1}),
                 ("signature", "Signature de l'officier", {"kind": "signature", "assignment": "user",
                                                           "assignee_user": maire, "due_days": 2})], sla=3)

        def request(d, by, subject, data):
            i = WorkflowInstance(entity_id=self.e.pk, definition=d, subject=subject, data=data)
            s.validate_instance(i)
            assign_number(i, module="workflows", setting="numbering.pattern", name="instance")
            i.save()
            return instance_flow.run(i, "submit", actor=by)

        def task(i):
            i.refresh_from_db()
            return i.current_step

        r1 = request(purchase, agent, "Achat de 20 chaises pour la salle des mariages",
                     {"objet": "Chaises", "montant": 850000, "fournisseur": "Mobilier Akwa"})
        t = task(r1)
        for c in t.checklist.all():
            s.tick(c, tech, {"done": True})
        s.approve(task(r1), tech, {"comment": "Devis conformes"})
        s.approve(task(r1), sg, {"comment": "Budget disponible"})          # ≤ 2 M: approved
        r2 = request(purchase, agent, "Remplacement du groupe électrogène",
                     {"objet": "Groupe électrogène 60 kVA", "montant": 14500000, "fournisseur": "Énergie Plus"})
        t = task(r2)
        for c in t.checklist.all():
            s.tick(c, tech, {"done": True})
        s.approve(task(r2), tech, {"comment": "Urgent : pannes répétées"})
        s.approve(task(r2), sg, {})                                          # → mayor's signature, waiting
        r3 = request(purchase, ec, "Fournitures de bureau T1", {"objet": "Papeterie", "montant": 320000})
        s.reject(task(r3), tech, {"comment": "Déjà couvert par le marché annuel"})
        r4 = request(leave, tech, "Congé annuel", {"debut": str(self.today + dt.timedelta(days=20)),
                                                   "fin": str(self.today + dt.timedelta(days=34)),
                                                   "motif": "Congé annuel 2027"})
        s.approve(task(r4), sg, {})
        request(leave, ec, "Congé pour événement familial",
                {"debut": str(self.today + dt.timedelta(days=5)), "fin": str(self.today + dt.timedelta(days=7))})
        self.stdout.write(f"workflows: 3 circuits, {WorkflowInstance.objects.filter(entity=self.e).count()} demandes")

    # ── 137 Espaces de travail ────────────────────────────────────────────────────────────────
    def workplaces(self):
        from modules.workplaces import defaults
        from modules.workplaces import services as s
        from modules.workplaces.models import (
            Conversation,
            Document,
            Folder,
            Invitation,
            Member,
            Message,
            Post,
            Topic,
            TopicPost,
            Workplace,
            WorkplaceTemplate,
        )
        from modules.workplaces.workflows import post_flow
        if self.skip(Workplace, "workplaces"):
            return
        defaults.install(self.e)
        tpl = {t.code: t for t in WorkplaceTemplate.objects.filter(entity=self.e)}
        sg, tech, ec, agent, maire = (self.u[k] for k in ("sg", "technique", "etatcivil", "agent", "maire"))

        def space(by, name, template, **kw):
            wp = put(Workplace(entity=self.e, name=name, template=tpl.get(template), **kw), by, s.workplace_rules,
                     s.validate_workplace)
            assign_number(wp, module="workplaces", setting="numbering.pattern", name="workplace")
            wp.save(update_fields=["number"])
            return wp

        def member(wp, user, role, by):
            return put(Member(entity=self.e, workplace=wp, user=user, role=role), by, s.member_rules)

        def doc(wp, by, name, text, folder=None):
            f = Folder.objects.filter(workplace=wp, name=folder).first() if folder else None
            return put(Document(entity=self.e, workplace=wp, folder=f, name=name,
                                file=SimpleUploadedFile(name, text.encode(), content_type="text/plain")), by,
                       s.document_rules)

        market = space(sg, "Réhabilitation du marché central", "project", visibility="entity",
                       description="Suivi des travaux de réhabilitation du marché central (lot 1 et lot 2).",
                       start_date=self.today - dt.timedelta(days=60), end_date=self.today + dt.timedelta(days=240))
        for user, role in ((tech, "admin"), (maire, "viewer"), (agent, "contributor")):
            member(market, user, role, sg)
        if self.admin:
            member(market, self.admin, "admin", sg)
        doc(market, tech, "cahier-des-charges.txt", "Cahier des charges — réhabilitation du marché central.",
            "Cadrage")
        doc(market, tech, "cr-reunion-chantier-01.txt", "Compte rendu de la réunion de chantier n° 1.",
            "Comptes rendus")
        v1 = doc(market, tech, "planning-travaux.txt", "Planning v1 : démarrage le 15 janvier.")
        s.checkout(v1, tech)
        s.checkin(v1, tech)
        doc(market, tech, "planning-travaux.txt", "Planning v2 : démarrage décalé au 1er février (saison des pluies).")
        channel = Conversation.objects.get(workplace=market, kind="channel")
        for by, body in ((sg, f"Bienvenue dans l'espace du projet. @{tech.username} pilote le suivi technique."),
                         (tech, "Le planning v2 est en ligne : démarrage décalé au 1er février."),
                         (agent, "Bien noté, je prépare les convocations pour la réunion de chantier n° 2.")):
            put(Message(entity=self.e, conversation=channel, body=body), by, s.message_rules)
        t = put(Topic(entity=self.e, workplace=market, title="Relogement provisoire des commerçants",
                      body="Où installer les commerçants pendant les travaux du lot 1 ?"), sg, s.topic_rules)
        put(TopicPost(entity=self.e, topic=t, body="Le parking nord peut accueillir 80 étals."), tech,
            s.topic_post_rules)
        p = put(Post(entity=self.e, workplace=market, title="Lancement officiel des travaux",
                     body="La cérémonie de lancement aura lieu le 1er février à 10 h."), sg, s.post_rules)
        post_flow.run(p, "publish", actor=sg)

        council = space(sg, "Commission des finances 2027", "committee",
                        description="Préparation du budget primitif 2027.")
        member(council, maire, "editor", sg)
        member(council, ec, "viewer", sg)
        if self.admin:
            member(council, self.admin, "admin", sg)
        doc(council, sg, "odj-commission-15-01.txt", "Ordre du jour de la commission du 15 janvier.",
            "Ordres du jour")
        put(Invitation(entity=self.e, workplace=council, user=tech, role="contributor",
                       message="Votre avis sur les investissements techniques serait utile."), sg,
            s.invitation_rules)

        civil = space(ec, "Équipe état civil", "team", description="Procédures et planning du service.")
        member(civil, agent, "contributor", ec)
        if self.admin:
            member(civil, self.admin, "admin", ec)
        doc(civil, ec, "procedure-acte-naissance.txt", "Procédure de délivrance d'un acte de naissance.",
            "Procédures")
        self.stdout.write(f"workplaces: 3 espaces, {Document.objects.filter(entity=self.e).count()} documents")

    # ── 138 Messagerie électronique ───────────────────────────────────────────────────────────
    def webmail(self):
        from modules.webmail import defaults
        from modules.webmail import services as s
        from modules.webmail.models import Delegate, EmailAccount, EmailMessage, EmailTag, MailFolder, SortRule
        if self.skip(EmailAccount, "webmail"):
            return
        defaults.install(self.e)
        sg, agent = self.u["sg"], self.u["agent"]
        owner = self.admin or sg
        acc = put(EmailAccount(entity=self.e, name="Courrier de la mairie", address="courrier@mairie-douala1.cm",
                               display_name="Mairie de Douala 1er", shared=True, imap_host="imap.mairie-douala1.cm",
                               smtp_host="smtp.mairie-douala1.cm", username="courrier",
                               signature="Service du courrier — Mairie de Douala 1er\nTél. 233 42 00 00"),
                  owner, s.account_rules, s.validate_account)
        assign_number(acc, module="webmail", setting="numbering.pattern", name="account")
        EmailAccount.objects.filter(pk=acc.pk).update(number=acc.number, status="paused",
                                                      status_reason="Démo : aucun serveur réel")
        acc.refresh_from_db()
        for user, send in ((agent, True), (sg, True)):
            if user != owner:
                put(Delegate(entity=self.e, account=acc, user=user, can_send=send), owner, s.child_rules)
        inbox = MailFolder.objects.get(account=acc, kind="inbox")
        offres = MailFolder.objects.create(entity=self.e, account=acc, name="Appels d'offres")
        tag = EmailTag.objects.get(entity=self.e, code="to_do")
        put(SortRule(entity=self.e, account=acc, name="Soumissions", field="subject", contains="soumission",
                     move_to=offres, add_tag=tag), owner, s.child_rules)
        samples = [
            ("Jean Mbarga <jean.mbarga@gmail.com>", "Demande de permis de bâtir — parcelle 112 Akwa",
             "Monsieur le Maire,\n\nJe sollicite un permis de bâtir pour la parcelle 112 à Akwa.\n"
             "Vous trouverez en pièce jointe le plan de masse.\n\nCordialement,\nJean Mbarga",
             ("plan-de-masse.pdf", b"%PDF-1.4 plan"), 3),
            ("Ministère de la Décentralisation <sg@minddevel.gov.cm>", "Circulaire n° 004 sur les budgets communaux",
             "Monsieur le Maire,\n\nVeuillez trouver ci-joint la circulaire relative à la préparation des budgets "
             "communaux 2027.", ("circulaire-004.pdf", b"%PDF-1.4 circulaire"), 2),
            ("BTP Wouri <contact@btpwouri.cm>", "Soumission — réhabilitation du marché central (lot 2)",
             "Madame, Monsieur,\n\nNous avons l'honneur de vous transmettre notre soumission pour le lot 2.",
             ("offre-lot2.pdf", b"%PDF-1.4 offre"), 1),
            ("Aïcha Bello <aicha.bello@yahoo.fr>", "Rendez-vous pour un acte de mariage",
             "Bonjour,\n\nNous souhaitons fixer la date de notre mariage civil en mars. Quelles sont les pièces "
             "à fournir ?\n\nMerci,\nAïcha Bello", None, 1),
            ("Aïcha Bello <aicha.bello@yahoo.fr>", "Re: Rendez-vous pour un acte de mariage",
             "Merci pour votre réponse rapide, nous viendrons jeudi.", None, 0),
        ]
        first = None
        for n, (frm, subject, body, att, days) in enumerate(samples, 1):
            m = Mime()
            m["From"], m["To"], m["Subject"] = frm, acc.address, subject
            m["Message-ID"] = f"<demo-{n}@mairie-douala1.cm>"
            m["Date"] = (timezone.now() - dt.timedelta(days=days, hours=n)).strftime("%a, %d %b %Y %H:%M:%S +0100")
            if subject.startswith("Re:") and first:
                m["In-Reply-To"] = first
            m.set_content(body)
            if att:
                m.add_attachment(att[1], maintype="application", subtype="pdf", filename=att[0])
            msg = s.import_raw(acc, inbox, m.as_bytes(), uid=n, seen=n == 2)
            if "mariage" in subject and not subject.startswith("Re:"):
                first = msg.message_id
                reply = s.reply(msg, owner, {})
                reply.body_text = ("Bonjour Madame,\n\nMunissez-vous des actes de naissance, des certificats de "
                                   "résidence et de deux témoins.\n" + reply.body_text)
                EmailMessage.objects.filter(pk=reply.pk).update(body_text=reply.body_text, status="sent",
                                                                sent_at=timezone.now() - dt.timedelta(hours=20),
                                                                folder=acc.folders.get(kind="sent"))
        s.import_raw(acc, inbox, samples_duplicate(acc.address), uid=99)     # a duplicate to decide
        EmailMessage.objects.create(entity=self.e, account=acc, folder=acc.folders.get(kind="drafts"),
                                    subject="Convocation — réunion de chantier n° 2", to="contact@btpwouri.cm",
                                    body_text="Madame, Monsieur,\n\nVous êtes convié à la réunion de chantier n° 2 "
                                              "le 3 février à 9 h.", status="draft", from_address=acc.address,
                                    created_by=owner, updated_by=owner)
        self.stdout.write(f"webmail: 1 boîte partagée, {EmailMessage.objects.filter(entity=self.e).count()} e-mails")

    # ── 15 Messagerie interne ─────────────────────────────────────────────────────────────────
    def chat(self):
        from modules.chat import defaults
        from modules.chat import services as s
        from modules.chat.models import Channel, Message
        if Message.objects.filter(entity=self.e).exists():
            self.stdout.write("chat: already has data, skipped")
            return
        defaults.install(self.e)
        sg, tech, ec, agent, maire = (self.u[k] for k in ("sg", "technique", "etatcivil", "agent", "maire"))
        people = [sg, tech, ec, agent, maire] + ([self.admin] if self.admin else [])
        general = Channel.objects.get(entity=self.e, name="general")
        for p in people:
            s.join(general, p)
        s.post(user=sg, channel=general, body="Bonjour à tous ! La messagerie interne est ouverte. 🎉")
        s.post(user=maire, channel=general, body="Excellente initiative. Merci à l'équipe informatique.")
        hello = s.post(user=agent, channel=general, body="Rappel : la réunion de service a lieu vendredi à 9 h.")
        s.react(hello, tech, {"emoji": "👍"})
        s.react(hello, ec, {"emoji": "👍"})
        ann = put(Channel(entity=self.e, kind="announce", name="annonces",
                          topic="Informations officielles de la direction"), sg, s.channel_rules, s.validate_channel)
        for p in people:
            s.join(ann, p)
        top = s.post(user=sg, channel=ann, body="Les bureaux seront fermés le 25 décembre et le 1er janvier.")
        s.pin(top, sg)
        s.post(user=tech, channel=ann, body="Noté, l'astreinte technique reste joignable.", parent_id=top.pk)
        projet = put(Channel(entity=self.e, kind="public", name="marche-central",
                             topic="Travaux du marché central"), tech, s.channel_rules, s.validate_channel)
        for p in (sg, agent, maire):
            s.join(projet, p)
        q = s.post(user=tech, channel=projet, body=f"@{sg.username} le BTP Wouri a envoyé sa soumission pour le lot 2.")
        s.post(user=sg, channel=projet, body="Parfait, on l'examine en commission mardi.", parent_id=q.pk)
        priv = put(Channel(entity=self.e, kind="private", name="direction", topic="Équipe de direction"), sg,
                   s.channel_rules, s.validate_channel)
        add_member(priv, maire, sg)
        if self.admin:
            add_member(priv, self.admin, sg)
        s.post(user=sg, channel=priv, body="Point budgétaire : le groupe électrogène attend votre signature.")
        d = s.open_discussion(actor=ec, entity_id=self.e.pk, user_ids=[agent.pk])
        s.post(user=ec, channel=d, body="Peux-tu me passer le registre des naissances de 2019 ?")
        s.post(user=agent, channel=d, body="Je te l'apporte dans 10 minutes.")
        g = s.open_discussion(actor=tech, entity_id=self.e.pk, user_ids=[sg.pk, agent.pk], name="Réunion chantier")
        s.post(user=tech, channel=g, body="On se retrouve sur le site à 8 h 30 ?")
        for p in people:
            s.set_presence(actor=p, entity_id=self.e.pk, state="available")
        s.set_presence(actor=maire, entity_id=self.e.pk, state="busy", message="En conseil municipal")
        self.stdout.write(f"chat: {Channel.objects.filter(entity=self.e).count()} canaux et discussions, "
                          f"{Message.objects.filter(entity=self.e).count()} messages")


    # ── 139 AI console ────────────────────────────────────────────────────────────────────────
    def ai_shell(self):
        from modules.ai_shell import services as sh
        from modules.ai_shell.models import AccessToken, CommandLog, PendingCommand
        from modules.chat.models import Channel
        if self.skip(CommandLog, "ai_shell"):
            return
        general = Channel.objects.filter(entity=self.e, name="general").first()
        reads = {
            "sg": ["help", "help chat", "help workflows/instances", "count chat/messages",
                   "ls workflows/instances -n 5 -s -id", 'find "permis de bâtir"'],
            "technique": ["help workplaces", "ls workplaces/workplaces -n 5 -f id,name", "count webmail/messages"],
            "etatcivil": ["ls chat/channels -n 10 -f id,name,kind", "count workflows/instances"],
            "agent": ["help", "ls chat/messages -n 3", "get chat/nope 1"],
        }
        for who, lines in reads.items():
            for line in lines:
                sh.run(user=self.u[who], entity_id=self.e.pk, line=line)
        if general:
            for who, body, decision in (
                    ("sg", "Rappel : réunion de coordination demain à 9 h en salle du conseil.", True),
                    ("technique", "Les plans du marché de Bonabéri sont dans l'espace Travaux.", True),
                    ("agent", "Message de test à ne pas publier.", False),
                    ("etatcivil", "Permanence de l'état civil prolongée jusqu'à 17 h vendredi.", None)):
                res = sh.run(user=self.u[who], entity_id=self.e.pk,
                             line=f'new chat/messages channel_id={general.pk} body="{body}"')
                if res.get("pending_id") and decision is not None:
                    sh.decide(user=self.u[who], pending=PendingCommand.objects.get(pk=res["pending_id"]),
                              confirm=decision)
        sh.issue_token(user=self.u["sg"], entity_id=self.e.pk, name="Claude Desktop — SG", scope="read")
        sh.issue_token(user=self.u["technique"], entity_id=self.e.pk, name="Agent Travaux", scope="write",
                       modules="chat,workplaces")
        self.stdout.write(f"ai_shell: {CommandLog.objects.filter(entity=self.e).count()} commands logged, "
                          f"{PendingCommand.objects.filter(entity=self.e).count()} previews, "
                          f"{AccessToken.objects.filter(entity=self.e).count()} tokens")

def add_member(channel, user, by):
    from modules.chat import services as s
    from modules.chat.models import ChannelMember
    return put(ChannelMember(entity_id=channel.entity_id, channel=channel, user=user), by, s.member_rules)


def samples_duplicate(address: str) -> bytes:
    m = Mime()
    m["From"], m["To"] = "Jean Mbarga <jean.mbarga@gmail.com>", address
    m["Subject"] = "Demande de permis de bâtir — parcelle 112 Akwa"
    m["Message-ID"] = "<demo-1@mairie-douala1.cm>"
    m["Date"] = timezone.now().strftime("%a, %d %b %Y %H:%M:%S +0100")
    m.set_content("Renvoi de ma demande.")
    return m.as_bytes()
