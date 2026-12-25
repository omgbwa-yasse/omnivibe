"""Insurance brokerage (module 67) v0.2: insurers and commission agreements, client mandates, quotes compared
across insurers, policies with covers and insured items, endorsements, premium plans and payments (module 17),
certificates, cancellations with refund, remittance slips, business introducers, claims with documents and
indemnity payments, complaints, renewals. Reference: CIMA Code (art. 12, 13, book V on intermediaries)."""
from __future__ import annotations

from django.db import models
from django.db.models import F, Q
from django.utils.translation import gettext_lazy as _

from omni.vertical import VModel, VReference, money, unique_code

PCT = dict(max_digits=6, decimal_places=3, default=0)


class Branch(VReference):
    """Line of business (CIMA branches: motor, fire, health, life…)."""
    is_life = models.BooleanField(_("life insurance"), default=False)
    tax_rate = models.DecimalField(_("insurance tax %"), **PCT)
    compulsory = models.BooleanField(_("compulsory insurance"), default=False)

    class Meta(VReference.Meta):
        constraints = [unique_code("ib_branch")]


class CoverageType(VReference):
    """Garantie: third-party liability, theft, fire, glass breakage, legal defence…"""
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="coverages")
    compulsory = models.BooleanField(_("compulsory for the branch"), default=False)

    class Meta(VReference.Meta):
        constraints = [unique_code("ib_coverage")]


class ClaimDocumentType(VReference):
    """Document expected in a claim file (accident report, police report, estimate, invoices…)."""
    branch = models.ForeignKey(Branch, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                               help_text=_("Empty: every branch"))
    required = models.BooleanField(_("required before settlement"), default=True)

    class Meta(VReference.Meta):
        constraints = [unique_code("ib_claimdoc")]


class Insurer(VModel):
    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    code = models.CharField(_("code"), max_length=20)
    approval_number = models.CharField(_("CIMA approval no."), max_length=60, blank=True)
    remittance_days = models.PositiveSmallIntegerField(_("premiums remitted within (days)"), default=30)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="ib_insurer_code")]

    def __str__(self) -> str:
        return self.code


class CommissionRate(VModel):
    """Commission agreement (convention de courtage) per insurer and branch."""
    insurer = models.ForeignKey(Insurer, on_delete=models.CASCADE, related_name="rates")
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="+")
    rate = models.DecimalField(_("commission % of net premium"), **PCT)
    renewal_rate = models.DecimalField(_("commission % on renewals"), max_digits=6, decimal_places=3,
                                       null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["insurer", "branch"], name="ib_rate_unique")]


class Introducer(VModel):
    """Apporteur d'affaires: receives a share of the broker's commission on the policies it brings."""
    contact = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    code = models.CharField(_("code"), max_length=20)
    share = models.DecimalField(_("share of the broker's commission %"), max_digits=5, decimal_places=2, default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "code"], name="ib_introducer_code")]

    def __str__(self) -> str:
        return self.code


class Mandate(VModel):
    """Mandat de courtage (lettre de nomination) signed by the client for some branches (RG12)."""
    class Status(models.TextChoices):
        ACTIVE = "active", _("Active")
        REVOKED = "revoked", _("Revoked")

    FINAL = ("revoked",)
    client = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    branches = models.ManyToManyField(Branch, blank=True, related_name="+",
                                      help_text=_("Empty: every branch"))
    signed_on = models.DateField(_("signed on"))
    expires_on = models.DateField(_("expires on"), null=True, blank=True)
    exclusive = models.BooleanField(_("exclusive"), default=True)
    reference = models.CharField(_("reference of the signed letter"), max_length=60, blank=True)
    status = models.CharField(_("status"), max_length=8, choices=Status.choices, default=Status.ACTIVE,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class Quote(VModel):
    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        ACCEPTED = "accepted", _("Accepted")
        LOST = "lost", _("Lost")

    FINAL = ("accepted", "lost")
    number = models.CharField(_("number"), max_length=40, blank=True, editable=False)
    client = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="+")
    risk = models.TextField(_("risk description"))
    sum_insured = money("sum insured")
    start = models.DateField(_("requested start"))
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN, editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class Offer(VModel):
    """One insurer's answer to a quote request."""
    quote = models.ForeignKey(Quote, on_delete=models.CASCADE, related_name="offers")
    insurer = models.ForeignKey(Insurer, on_delete=models.PROTECT, related_name="+")
    net_premium = money("net premium")
    fees = money("policy fees (accessoires)")
    deductible = money("deductible")
    terms = models.TextField(_("cover and exclusions"), blank=True)
    chosen = models.BooleanField(default=False, editable=False)


class Policy(VModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        ISSUED = "issued", _("Issued, premium due")
        ACTIVE = "active", _("In force")
        SUSPENDED = "suspended", _("Suspended (unpaid)")
        EXPIRED = "expired", _("Expired")
        RENEWED = "renewed", _("Renewed")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("expired", "renewed", "cancelled")
    number = models.CharField(_("broker reference"), max_length=40, blank=True, editable=False)
    insurer_number = models.CharField(_("insurer policy number"), max_length=60, blank=True)
    client = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    insurer = models.ForeignKey(Insurer, on_delete=models.PROTECT, related_name="policies")
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="+")
    quote = models.ForeignKey(Quote, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    previous = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                                 editable=False)
    risk = models.TextField(_("insured risk"))
    sum_insured = money("sum insured")
    start = models.DateField(_("start"))
    end = models.DateField(_("end"))
    net_premium = money("net premium")
    fees = money("policy fees")
    tax = money("tax", editable=False)
    total_premium = money("total premium", editable=False)
    commission = money("commission", editable=False)
    invoice_number = models.CharField(max_length=40, blank=True, editable=False)
    paid = money("premium collected", editable=False)
    tacit_renewal = models.BooleanField(_("tacit renewal"), default=True)
    introducer = models.ForeignKey(Introducer, null=True, blank=True, on_delete=models.PROTECT,
                                   related_name="policies", verbose_name=_("introducer"))
    installments = models.PositiveSmallIntegerField(_("number of premium instalments"), default=1)
    refund = money("premium refunded at cancellation", editable=False)
    cancelled_on = models.DateField(_("cancelled on"), null=True, blank=True, editable=False)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT, editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(end__gt=F("start")), name="ib_policy_dates")]


class PolicyCover(VModel):
    """Cover of a policy with its limit, deductible and share of the net premium (RG13)."""
    policy = models.ForeignKey(Policy, on_delete=models.CASCADE, related_name="covers")
    coverage = models.ForeignKey(CoverageType, on_delete=models.PROTECT, related_name="+")
    limit = money("limit")
    deductible = money("deductible")
    premium = money("net premium of the cover")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["policy", "coverage"], name="ib_cover_unique")]


class InsuredItem(VModel):
    """Insured object of a policy: vehicle of a fleet, building, goods, person."""
    policy = models.ForeignKey(Policy, on_delete=models.CASCADE, related_name="items")
    kind = models.CharField(_("kind"), max_length=10, default="vehicle",
                            choices=[("vehicle", _("Vehicle")), ("building", _("Building")), ("goods", _("Goods")),
                                     ("person", _("Person")), ("other", _("Other"))])
    identifier = models.CharField(_("identifier (plate, address, name)"), max_length=100)
    description = models.CharField(_("description"), max_length=255, blank=True)
    value = money("insured value")
    added_on = models.DateField(_("added on"), null=True, blank=True)
    removed_on = models.DateField(_("removed on"), null=True, blank=True)


class PremiumInstallment(VModel):
    """Instalment of the premium plan (RG14)."""
    policy = models.ForeignKey(Policy, on_delete=models.CASCADE, related_name="plan")
    n = models.PositiveSmallIntegerField(_("no."))
    due_on = models.DateField(_("due on"))
    amount = money("amount")
    paid = money("paid", editable=False)

    class Meta:
        ordering = ["policy", "n"]
        constraints = [models.UniqueConstraint(fields=["policy", "n"], name="ib_installment_n")]


class PremiumPayment(VModel):
    """Payment of the client, booked on the module-17 invoice and spread over the instalments (RG15)."""
    policy = models.ForeignKey(Policy, on_delete=models.PROTECT, related_name="payments")
    date = models.DateField(_("date"))
    amount = money("amount")
    method = models.CharField(_("method"), max_length=20, default="cash")
    reference = models.CharField(_("reference"), max_length=60, blank=True)


class Certificate(VModel):
    """Attestation d'assurance (motor certificate, CEDEAO brown card…) issued for an item (RG16)."""
    class Status(models.TextChoices):
        VALID = "valid", _("Valid")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("cancelled",)
    policy = models.ForeignKey(Policy, on_delete=models.PROTECT, related_name="certificates")
    item = models.ForeignKey(InsuredItem, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    number = models.CharField(_("certificate no."), max_length=60)
    issued_on = models.DateField(_("issued on"))
    valid_until = models.DateField(_("valid until"))
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.VALID,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["entity", "number"], name="ib_certificate_number")]


class Endorsement(VModel):
    """Avenant: change of cover with an additional premium or a refund (negative)."""
    policy = models.ForeignKey(Policy, on_delete=models.CASCADE, related_name="endorsements")
    date = models.DateField(_("effective date"))
    description = models.CharField(_("change"), max_length=255)
    premium_delta = money("net premium change (negative = refund)")
    invoice_number = models.CharField(max_length=40, blank=True, editable=False)


class Remittance(VModel):
    """Bordereau de reversement: premiums collected for an insurer, net of the broker's commission."""
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        SENT = "sent", _("Sent")
        SETTLED = "settled", _("Settled")

    FINAL = ("settled",)
    number = models.CharField(max_length=40, blank=True, editable=False)
    insurer = models.ForeignKey(Insurer, on_delete=models.PROTECT, related_name="remittances")
    period_end = models.DateField(_("premiums collected up to"))
    gross = money("premiums collected", editable=False)
    commission = money("commission kept", editable=False)
    net = money("net due to the insurer", editable=False)
    policies = models.ManyToManyField(Policy, blank=True, related_name="+", editable=False)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT, editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class Claim(VModel):
    class Status(models.TextChoices):
        DECLARED = "declared", _("Declared")
        SENT = "sent", _("Sent to insurer")
        EXPERTISE = "expertise", _("Under assessment")
        SETTLED = "settled", _("Settled")
        REJECTED = "rejected", _("Rejected by insurer")
        CLOSED = "closed", _("Closed")

    FINAL = ("closed",)
    number = models.CharField(max_length=40, blank=True, editable=False)
    policy = models.ForeignKey(Policy, on_delete=models.PROTECT, related_name="claims")
    occurred_on = models.DateField(_("date of loss"))
    declared_on = models.DateField(_("declared on"))
    description = models.TextField(_("circumstances"))
    estimated = money("estimated loss")
    settled_amount = money("amount paid by the insurer", editable=False)
    insurer_reference = models.CharField(max_length=60, blank=True)
    late_declaration = models.BooleanField(default=False, editable=False)
    item = models.ForeignKey(InsuredItem, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    third_party = models.CharField(_("third party involved"), max_length=150, blank=True)
    expert = models.CharField(_("loss adjuster"), max_length=150, blank=True)
    expert_report_on = models.DateField(_("adjuster's report on"), null=True, blank=True)
    received = money("received from the insurer", editable=False)
    paid_to_client = money("paid to the client", editable=False)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DECLARED, editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class ClaimDocument(VModel):
    """Document of a claim file, expected or received (RG19)."""
    claim = models.ForeignKey(Claim, on_delete=models.CASCADE, related_name="documents")
    type = models.ForeignKey(ClaimDocumentType, on_delete=models.PROTECT, related_name="+")
    received_on = models.DateField(_("received on"), null=True, blank=True)
    reference = models.CharField(_("reference"), max_length=100, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["claim", "type"], name="ib_claimdoc_unique")]


class ClaimPayment(VModel):
    """Indemnity received from the insurer, then paid to the client (RG20)."""
    claim = models.ForeignKey(Claim, on_delete=models.PROTECT, related_name="payments")
    direction = models.CharField(_("direction"), max_length=8,
                                 choices=[("in", _("Received from the insurer")), ("out", _("Paid to the client"))])
    date = models.DateField(_("date"))
    amount = money("amount")
    reference = models.CharField(_("reference"), max_length=60, blank=True)


class IntroducerCommission(VModel):
    """Share of commission due to an introducer on a policy, payable once the premium is collected (RG18)."""
    class Status(models.TextChoices):
        DUE = "due", _("Due")
        PAID = "paid", _("Paid")
        CANCELLED = "cancelled", _("Cancelled")

    FINAL = ("paid", "cancelled")
    introducer = models.ForeignKey(Introducer, on_delete=models.PROTECT, related_name="commissions")
    policy = models.ForeignKey(Policy, on_delete=models.PROTECT, related_name="+")
    base = money("broker commission")
    amount = money("amount")
    paid_on = models.DateField(_("paid on"), null=True, blank=True, editable=False)
    status = models.CharField(_("status"), max_length=10, choices=Status.choices, default=Status.DUE, editable=False)
    status_reason = models.TextField(blank=True, editable=False)


class Complaint(VModel):
    """Client complaint about a policy or a claim: acknowledged within P15 days, answered within P16 (RG21)."""
    class Status(models.TextChoices):
        RECEIVED = "received", _("Received")
        ACKNOWLEDGED = "acknowledged", _("Acknowledged")
        ANSWERED = "answered", _("Answered")
        CLOSED = "closed", _("Closed")

    FINAL = ("closed",)
    client = models.ForeignKey("omni_contacts.Contact", on_delete=models.PROTECT, related_name="+")
    policy = models.ForeignKey(Policy, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    claim = models.ForeignKey(Claim, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    received_on = models.DateField(_("received on"))
    subject = models.CharField(_("subject"), max_length=200)
    details = models.TextField(_("details"), blank=True)
    acknowledged_on = models.DateField(_("acknowledged on"), null=True, blank=True, editable=False)
    answered_on = models.DateField(_("answered on"), null=True, blank=True, editable=False)
    answer = models.TextField(_("answer"), blank=True)
    status = models.CharField(_("status"), max_length=12, choices=Status.choices, default=Status.RECEIVED,
                              editable=False)
    status_reason = models.TextField(blank=True, editable=False)
