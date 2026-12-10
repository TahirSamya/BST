"""Cahier de recette (spec section 12). T21 (traduction) se verifie a la main."""
from datetime import timedelta

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import TransactionCase, new_test_user, tagged

G = 'bsw_instance_request.group_instance_'


@tagged('post_install', '-at_install')
class TestRecipe(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.karim = new_test_user(cls.env, 'karim', groups=G + 'user')
        cls.nadia = new_test_user(cls.env, 'nadia', groups=G + 'user')
        cls.sara = new_test_user(cls.env, 'sara', groups=G + 'manager')
        cls.client_x = cls.env['res.partner'].create({'name': 'Client X', 'is_company': True})
        cls.version = cls.env.ref('bsw_instance_request.version_20')
        cls.today = fields.Date.context_today(cls.env.user)

    def _request(self, user=None, **vals):
        values = {
            'name': 'Recette', 'environment': 'test', 'version_id': self.version.id,
            'subdomain': 'client-x-test', 'admin_email': 'admin@clientx.ma',
            'duration_days': 30, 'purpose': 'Test', 'partner_id': self.client_x.id,
        }
        values.update(vals)
        return self.env['instance.request'].with_user(user or self.karim).create(values)

    def _deliver(self, **vals):
        request = self._request(**vals)
        request.action_submit()
        request.with_user(self.sara).action_approve()
        request.with_user(self.sara).action_deliver()
        return request.sudo().instance_id.with_user(self.sara)

    def test_t01_t02_subdomain_format(self):
        for bad in ('Client X Test', 'admin', '-test'):
            with self.assertRaises(ValidationError):
                self._request(subdomain=bad)
        self.assertEqual(self._request(subdomain=' Client-X-Test ').subdomain, 'client-x-test')

    def test_t03_duplicate_across_users(self):
        first = self._request()
        with self.assertRaisesRegex(ValidationError, first.reference):
            self._request(user=self.nadia)

    def test_t04_t05_duration(self):
        with self.assertRaises(ValidationError):
            self._request(duration_days=45)
        self._request(environment='production', duration_days=0)

    def test_email_format(self):
        with self.assertRaises(ValidationError):
            self._request(admin_email='pas-un-email')

    def test_t06_to_t09_security(self):
        request = self._request()
        for vals in ({'state': 'approved'}, {'approver_id': self.karim.id}):
            with self.assertRaises(AccessError):
                request.write(vals)
        with self.assertRaises(AccessError):
            self._request(subdomain='triche', state='approved')
        request.action_submit()
        self.assertEqual(request.state, 'submitted')
        self.assertIn(self.sara, request.sudo().activity_ids.user_id)
        with self.assertRaises(AccessError):
            request.write({'name': 'x'})
        self._request(user=self.nadia, subdomain='autre')
        self.assertEqual(self.env['instance.request'].with_user(self.karim).search([]), request)
        with self.assertRaises(AccessError):
            request.action_approve()

    def test_t10_refuse(self):
        request = self._request()
        request.action_submit()
        as_sara = request.with_user(self.sara)
        with self.assertRaises(ValidationError):
            as_sara.action_refuse()
        as_sara.refuse_reason = 'Doublon'
        as_sara.action_refuse()
        self.assertEqual(request.state, 'refused')
        self.assertTrue(any('Doublon' in (m.body or '') for m in as_sara.message_ids))

    def test_t11_t13_deliver(self):
        mails = self.env['mail.mail'].sudo().search_count([])
        instance = self._deliver()
        request = instance.request_id
        self.assertEqual(request.state, 'done')
        self.assertEqual(instance.date_end, self.today + timedelta(days=30))
        self.assertEqual(instance.url, 'https://client-x-test.blackswan.ma')
        self.assertEqual(instance.name, 'client_x_test')
        self.assertGreater(self.env['mail.mail'].sudo().search_count([]), mails)

    def test_t12_forbidden_transition(self):
        with self.assertRaises(ValidationError):
            self._request().with_user(self.sara).action_approve()

    def test_t14_reminder_once(self):
        instance = self._deliver()
        instance.date_end = self.today + timedelta(days=7)
        self.env['instance.instance']._cron_check_expiry()
        self.env['instance.instance']._cron_check_expiry()
        self.assertEqual(len(instance.activity_ids), 1)

    def test_t15_t16_expire_and_extend(self):
        instance = self._deliver()
        instance.write({'date_start': self.today - timedelta(days=10),
                        'date_end': self.today - timedelta(days=1)})
        self.env['instance.instance']._cron_check_expiry()
        self.assertEqual(instance.state, 'expired')
        wizard = self.env['instance.extend.wizard'].with_user(self.sara).with_context(
            active_id=instance.id).create({'extension_days': 15, 'reason': 'Recette prolongee'})
        wizard.action_confirm()
        self.assertEqual(instance.state, 'active')
        self.assertEqual(instance.date_end, self.today + timedelta(days=15))
        self.assertEqual(instance.extension_count, 1)
        with self.assertRaises(ValidationError):
            self.env['instance.extend.wizard'].with_user(self.sara).create(
                {'instance_id': instance.id, 'extension_days': 31, 'reason': 'x'})

    def test_t17_delete_then_reuse(self):
        instance = self._deliver()
        instance.action_mark_deleted()
        self.assertFalse(instance.active)
        again = self._deliver(user=self.nadia)
        self.assertEqual(again.name, 'client_x_test')

    def test_t18_technical_note(self):
        instance = self._deliver()
        instance.technical_note = '<p>secret</p>'
        as_karim = instance.with_user(self.karim)
        with self.assertRaises(AccessError):
            as_karim.read(['technical_note'])
        with self.assertRaises((AccessError, UserError, ValueError)):
            as_karim.export_data(['technical_note'])

    def test_t19_partner_count(self):
        for name in ('a-test', 'b-test', 'c-test'):
            self._deliver(subdomain=name)
        self.assertEqual(self.client_x.instance_count, 3)

    def test_t20_report(self):
        instance = self._deliver(module_list='sale\ncrm')
        html = self.env['ir.actions.report']._render_qweb_html(
            'bsw_instance_request.report_instance_delivery', instance.ids)[0].decode()
        self.assertIn('client-x-test.blackswan.ma', html)
        self.assertIn('set your password', html)

    def test_settings(self):
        self.env['res.config.settings'].create({
            'instance_max_duration': 60, 'instance_domain_suffix': '.example.ma'}).execute()
        request = self._request(duration_days=45)
        self.assertEqual(request.url, 'https://client-x-test.example.ma')
