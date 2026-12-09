import re

from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError

MANAGER_GROUP = "bsw_instance_request.group_instance_manager"
SUBDOMAIN_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,38}[a-z0-9]$")  # 3 a 40 car.
RESERVED_SUBDOMAINS = {"www", "mail", "admin", "odoo", "api"}


def normalize_subdomain(value):
    # RG-REQ-01 : minuscules + espaces remplaces par des tirets
    value = (value or "").strip().lower()
    return value.replace(" ", "-")


class InstanceRequest(models.Model):
    _name = "instance.request"
    _description = "Instance Request"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "id desc"

    reference = fields.Char(
        string="Reference", readonly=True, copy=False, default="New"
    )
    name = fields.Char(string="Title", required=True, tracking=True)
    requester_id = fields.Many2one(
        "res.users",
        string="Requested by",
        default=lambda self: self.env.user,
        required=True,
    )
    partner_id = fields.Many2one("res.partner", string="Customer")
    environment = fields.Selection(
        [
            ("development", "Development"),
            ("staging", "Staging"),
            ("demo", "Demo"),
            ("training", "Training"),
            ("production", "Production"),
        ],
        string="Environment",
        required=True,
    )
    version_id = fields.Many2one(
        "instance.odoo.version",
        string="Odoo version",
        required=True,
        domain=[("active", "=", True)],
    )
    edition = fields.Selection(
        [("community", "Community"), ("enterprise", "Enterprise")],
        string="Edition",
        required=True,
        default="enterprise",
    )
    subdomain = fields.Char(string="Subdomain", required=True)
    url = fields.Char(string="URL", compute="_compute_url", store=True)
    module_list = fields.Text(string="Modules to install")  # un nom technique par ligne
    with_demo = fields.Boolean(string="Demo data")
    admin_email = fields.Char(string="Administrator e-mail", required=True)
    duration_days = fields.Integer(string="Duration (days)")
    date_needed = fields.Date(string="Needed by")
    purpose = fields.Text(string="Purpose", required=True)
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("submitted", "Submitted"),
            ("approved", "Approved"),
            ("done", "Done"),
            ("refused", "Refused"),
            ("cancelled", "Cancelled"),
        ],
        string="Status",
        default="draft",
        tracking=True,
        copy=False,
    )
    approver_id = fields.Many2one("res.users", string="Approved by", copy=False)
    refuse_reason = fields.Text(string="Refusal reason", copy=False)
    instance_id = fields.Many2one(
        "instance.instance", string="Instance", readonly=True, copy=False
    )

    # # --- calculs
    # @api.depends("subdomain")
    # def _compute_url(self):
    #     suffix = (
    #         self.env["ir.config_parameter"]
    #         .sudo()
    #         .get_param("bsw_instance_request.domain_suffix", ".blackswan.ma")
    #     )
    #     for rec in self:
    #         rec.url = (
    #             "https://%s%s" % (rec.subdomain, suffix) if rec.subdomain else False
    #         )

    # --- calculs
    @api.depends("subdomain")
    def _compute_url(self):
        suffix = (
            self.env["ir.config_parameter"]
            .sudo()
            .get_str("bsw_instance_request.domain_suffix", ".blackswan.ma")
        )

        for rec in self:
            rec.url = (
                "https://%s%s" % (rec.subdomain, suffix) if rec.subdomain else False
            )

    # --parti concernant les contraintes
    @api.constrains("subdomain")
    def _check_subdomain(self):
        for rec in self:
            # RG-REQ-01 : format du sous-domaine
            if not SUBDOMAIN_RE.match(rec.subdomain):
                raise ValidationError(
                    self.env._(
                        "Invalid subdomain: 3 to 40 characters, lowercase letters, "
                        "digits and hyphens, not starting or ending with a hyphen."
                    )
                )
            # RG-REQ-02 : mot reserve
            if rec.subdomain in RESERVED_SUBDOMAINS:
                raise ValidationError(self.env._("This subdomain is reserved."))
            # RG-REQ-02 : unicite (demande non refusee/annulee)
            other = self.search(
                [
                    ("subdomain", "=", rec.subdomain),
                    ("id", "!=", rec.id),
                    ("state", "not in", ["refused", "cancelled"]),
                ],
                limit=1,
            )
            if other:
                raise ValidationError(
                    self.env._(
                        "This subdomain is already used by request %s.", other.reference
                    )
                )
            # RG-REQ-02 : unicite (instance non supprimee, les supprimees sont archivees)
            instance = (
                self.env["instance.instance"]
                .sudo()
                .search([("subdomain", "=", rec.subdomain)], limit=1)
            )
            if instance:
                raise ValidationError(
                    self.env._(
                        "This subdomain is already used by instance %s.", instance.name
                    )
                )

    def _get_max_duration(self):
        return int(
            self.env["ir.config_parameter"]
            .sudo()
            .get_str("bsw_instance_request.max_duration", 30)
        )

    @api.onchange("duration_days", "environment")
    def _onchange_duration_days(self):
        # avertissement immediat a la saisie (la contrainte reste le garde-fou)
        max_days = self._get_max_duration()
        if self.environment != "production" and self.duration_days > max_days:
            return {
                "warning": {
                    "title": self.env._("Duration too long"),
                    "message": self.env._(
                        "The duration cannot exceed %s days. Please enter a "
                        "value between 1 and %s.",
                        max_days,
                        max_days,
                    ),
                }
            }

    @api.constrains("duration_days", "environment")
    def _check_duration(self):
        max_days = self._get_max_duration()
        for rec in self:
            # RG-REQ-03 : duree obligatoire hors production et <= duree maximale
            if rec.environment != "production":
                if rec.duration_days <= 0:
                    raise ValidationError(self.env._("The duration is required."))
                if rec.duration_days > max_days:
                    raise ValidationError(
                        self.env._("The duration cannot exceed %s days.", max_days)
                    )

    # --- ORM
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("subdomain"):
                vals["subdomain"] = normalize_subdomain(vals["subdomain"])  # RG-REQ-01
            if vals.get("reference", "New") == "New":
                vals["reference"] = self.env["ir.sequence"].next_by_code(
                    "instance.request"
                )
        return super().create(vals_list)

    def write(self, vals):
        # RG-SEC-02 : un demandeur ne modifie sa demande qu'en Brouillon (cote serveur)
        if not self.env.su and not self.env.user.has_group(MANAGER_GROUP):
            for rec in self:
                if rec.state != "draft":
                    raise AccessError(
                        self.env._("You can only modify a request in Draft.")
                    )
        if vals.get("subdomain"):
            vals["subdomain"] = normalize_subdomain(vals["subdomain"])  # RG-REQ-01
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _unlink_except_submitted(self):
        # RG-REQ-09 : pas de suppression d'une demande soumise
        for rec in self:
            if rec.state not in ["draft", "cancelled"]:
                raise ValidationError(
                    self.env._("A submitted request cannot be deleted.")
                )

    # ------------------------------------------------------------ workflow
    def _check_state(self, allowed_states):
        # RG-REQ-10 : transition interdite
        for rec in self:
            if rec.state not in allowed_states:
                raise ValidationError(
                    self.env._("This action is not allowed in this state.")
                )

    def _check_manager(self):
        # RG-SEC-03 : seulement un Responsable
        if not self.env.user.has_group(MANAGER_GROUP):
            raise AccessError(self.env._("Only a Manager can do this."))

    def action_submit(self):
        # RG-REQ-04
        self._check_state(["draft"])
        # on cherche les Responsables une seule fois (hors boucle)
        users = self.env["res.users"].sudo().search([("share", "=", False)])
        managers = users.filtered(lambda u: u.has_group(MANAGER_GROUP))
        for rec in self:
            if rec.date_needed and rec.date_needed < fields.Date.today():
                raise ValidationError(self.env._("'Needed by' cannot be in the past."))
            rec.sudo().state = "submitted"
            for manager in managers:
                rec.sudo().activity_schedule(
                    "mail.mail_activity_data_todo",
                    user_id=manager.id,
                    summary=self.env._("Approve instance request"),
                )

    def action_approve(self):
        # RG-REQ-05
        self._check_manager()
        self._check_state(["submitted"])
        for rec in self:
            rec = rec.sudo()
            rec.write({"state": "approved", "approver_id": self.env.user.id})
            rec.activity_ids.action_feedback()  # marque l'activite comme faite
            rec.message_post(
                body=self.env._("Your request has been approved."),
                partner_ids=rec.requester_id.partner_id.ids,
            )

    def action_refuse(self):
        # RG-REQ-06
        self._check_manager()
        self._check_state(["submitted"])
        for rec in self:
            if not rec.refuse_reason:
                raise ValidationError(self.env._("Please fill in the refusal reason."))
            rec = rec.sudo()
            rec.state = "refused"
            rec.activity_ids.unlink()
            rec.message_post(
                body=self.env._("Request refused: %s", rec.refuse_reason),
                partner_ids=rec.requester_id.partner_id.ids,
            )

    def action_cancel(self):
        # RG-REQ-08
        self._check_state(["draft", "submitted"])
        for rec in self:
            rec = rec.sudo()
            rec.state = "cancelled"
            rec.activity_ids.unlink()

    def action_draft(self):
        # retour en Brouillon depuis Soumise (le demandeur peut re-modifier)
        self._check_state(["submitted"])
        for rec in self:
            rec = rec.sudo()
            rec.state = "draft"
            rec.activity_ids.unlink()  # retire les taches d'approbation

    def action_deliver(self):
        # RG-REQ-07
        self._check_manager()
        self._check_state(["approved"])
        template = self.env.ref("bsw_instance_request.mail_template_instance_ready")
        for rec in self:
            rec = rec.sudo()
            date_end = False  # production : pas d'expiration
            if rec.environment != "production":
                date_end = fields.Date.add(fields.Date.today(), days=rec.duration_days)
            instance = self.env["instance.instance"].create(
                {
                    "name": rec.subdomain.replace("-", "_"),
                    "subdomain": rec.subdomain,
                    "url": rec.url,
                    "partner_id": rec.partner_id.id,
                    "responsible_id": rec.requester_id.id,
                    "environment": rec.environment,
                    "version_id": rec.version_id.id,
                    "edition": rec.edition,
                    "request_id": rec.id,
                    "date_end": date_end,
                }
            )
            rec.write({"state": "done", "instance_id": instance.id})
            template.send_mail(rec.id)
