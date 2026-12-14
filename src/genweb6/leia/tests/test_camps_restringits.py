# -*- coding: utf-8 -*-
"""Rol LEIA Viewer i camps no públics del recurs."""
from plone import api
from plone.app.testing import login
from plone.app.testing import logout
from plone.app.testing import TEST_USER_NAME
from plone.app.workflow.interfaces import ISharingPageRole
from plone.autoform.interfaces import READ_PERMISSIONS_KEY
from plone.restapi.interfaces import ISerializeToJson
from zope.component import getMultiAdapter
from zope.component import queryUtility

from genweb6.leia.content.recurs.recurs import camp_visible
from genweb6.leia.content.recurs.recurs import CAMPS_RESTRINGITS
from genweb6.leia.content.recurs.recurs import IRecurs
from genweb6.leia.permissions import ADD_RECURS
from genweb6.leia.permissions import DELEGATE_ROLES
from genweb6.leia.permissions import REVIEW
from genweb6.leia.permissions import VIEW_RESTRICTED_FIELDS
from genweb6.leia.tests.base import html
from genweb6.leia.tests.base import LeiaIntegrationTestCase
from genweb6.leia.tests.test_workflow import LeiaWorkflowTestCase

from datetime import date

RESTRINGITS = (
    'codi', 'estat', 'model_infraestructura', 'unitat_funcional',
    'responsable_funcional', 'responsable_tic', 'acces', 'integracions',
    'avaluacio_riscos', 'origen', 'proveidor', 'data_darrera_auditoria',
    'data_propera_auditoria', 'referencia_rat',
)
PUBLICS = (
    'title', 'data_alta', 'descripcio', 'tipus', 'ambit', 'url_acces',
    'informacio_entrada', 'tractament_dades', 'dades_personals',
    'supervisio_humana', 'nivell_risc',
)
SECRET = u'Text intern de prova'


class TestRolViewer(LeiaIntegrationTestCase):

    def test_rol(self):
        self.assertIn('LEIA Viewer', self.portal.validRoles())

    def test_pestanya_compartir(self):
        utility = queryUtility(ISharingPageRole, name='LEIA Viewer')
        self.assertEqual(utility.title, u'Viewer LEIA')
        self.assertEqual(utility.required_permission, DELEGATE_ROLES)

    def test_permis_de_camps_restringits(self):
        roles = {r['name'] for r in self.portal.rolesOfPermission(VIEW_RESTRICTED_FIELDS)
                 if r['selected']}
        self.assertEqual(roles, {'Manager', 'LEIA Webmaster',
                                 'LEIA Product Owner', 'LEIA Viewer'})

    def test_llista_de_camps_restringits(self):
        self.assertEqual(CAMPS_RESTRINGITS, RESTRINGITS)
        permissions = IRecurs.queryTaggedValue(READ_PERMISSIONS_KEY) or {}
        self.assertEqual(sorted(permissions), sorted(RESTRINGITS))
        for name in PUBLICS:
            self.assertNotIn(name, permissions)


class TestCampsRestringits(LeiaWorkflowTestCase):

    def setUp(self):
        super(TestCampsRestringits, self).setUp()
        self.create_user('viewer', u'Viewer')
        api.user.grant_roles(username='viewer', obj=self.cataleg,
                             roles=['LEIA Viewer'])
        self.recurs = self.recurs_de('editor')
        self.recurs.codi = u'2.9'
        self.recurs.estat = 'produccio'
        self.recurs.descripcio = html(u'<p>Descripció pública</p>')
        self.recurs.unitat_funcional = html(u'<p>Unitat ' + SECRET + u'</p>')
        self.recurs.acces = html(u'<p>' + SECRET + u'</p>')
        self.recurs.informacio_entrada = html(u'<p>Informació pública</p>')
        self.recurs.ambit = 'docencia'
        self.recurs.supervisio_humana = html(u'<p>Revisió humana pública</p>')
        self.recurs.origen = 'tercer'
        self.recurs.proveidor = u'Proveïdor ' + SECRET
        self.recurs.referencia_rat = u'RAT ' + SECRET
        self.recurs.data_darrera_auditoria = date(2026, 3, 12)
        self.do('editor', self.recurs, 'submit')
        self.do('webmaster', self.recurs, 'publish')

    def tearDown(self):
        login(self.portal, TEST_USER_NAME)

    def visible(self, userid, name='acces'):
        self.as_user(userid)
        try:
            return camp_visible(self.recurs, name)
        finally:
            login(self.portal, TEST_USER_NAME)

    def fitxa(self, userid):
        self.as_user(userid)
        return self.recurs.restrictedTraverse('@@view')

    def test_qui_els_veu(self):
        for userid in ('viewer', 'editor', 'editor2', 'webmaster'):
            self.assertTrue(self.visible(userid), userid)
        for userid in ('usuari', None):
            for name in RESTRINGITS:
                self.assertFalse(self.visible(userid, name), (userid, name))
            # Els camps no restringits els veu tothom
            for name in PUBLICS:
                self.assertTrue(self.visible(userid, name), (userid, name))

    def test_el_viewer_no_te_res_mes(self):
        self.assertFalse(self.can('viewer', ADD_RECURS, self.cataleg))
        self.assertFalse(self.can('viewer', REVIEW, self.cataleg))
        self.assertFalse(self.can('viewer', 'Modify portal content', self.recurs))
        esborrany = self.recurs_de('editor', 'esborrany')
        self.assertFalse(self.can('viewer', 'View', esborrany))

    def test_fitxa_publica(self):
        view = self.fitxa(None)
        names = [row['name'] for row in view.rows()]
        self.assertNotIn('acces', names)
        self.assertNotIn('unitat_funcional', names)
        self.assertIn('informacio_entrada', names)
        self.assertIn('ambit', names)
        self.assertIn('supervisio_humana', names)
        for name in ('origen', 'referencia_rat', 'data_darrera_auditoria'):
            self.assertNotIn(name, names)
        self.assertIsNone(view.origen())
        self.assertIsNone(view.auditoria())
        self.assertIsNone(view.estat())
        self.assertIn(u'Descripció pública', view.descripcio())
        self.assertEqual(view.heading(), u'Recurs de editor')  # sense el codi
        self.assertNotIn(SECRET, view())

    def label_data_alta(self, userid):
        import re
        output = self.fitxa(userid)()
        match = re.search(r'<dt class="leia-fitxa__label">\s*(.*?)\s*</dt>', output, re.S)
        return match.group(1)

    def test_etiqueta_data_alta_publica_sense_estat(self):
        self.assertEqual(self.label_data_alta(None), u"Data d'alta")
        self.assertNotIn(u'Producció', self.fitxa(None)())

    def test_etiqueta_data_alta_i_estat_per_al_viewer(self):
        self.assertEqual(self.label_data_alta('viewer'), u"Data d'alta / Estat")

    def test_fitxa_viewer(self):
        view = self.fitxa('viewer')
        names = [row['name'] for row in view.rows()]
        self.assertIn('acces', names)
        self.assertIn('unitat_funcional', names)
        for name in ('origen', 'referencia_rat', 'data_darrera_auditoria'):
            self.assertIn(name, names)
        self.assertEqual(view.origen(), u'Contractat a un tercer (Proveïdor %s)' % SECRET)
        self.assertEqual(view.auditoria(), u'12/03/2026')
        self.assertTrue(view.estat())
        self.assertEqual(view.heading(), u'2.9. Recurs de editor')
        self.assertIn(SECRET, view())

    def test_cataleg_public(self):
        logout()
        item = self.cataleg.restrictedTraverse('@@view').recursos()[0]
        self.assertIn(u'Descripció pública', item['descripcio'])
        self.assertEqual(item['unitat'], u'')
        self.assertEqual(item['codi'], u'')
        self.assertEqual(item['estat'], u'')
        self.assertNotIn(SECRET, item['search'])
        self.assertNotIn(SECRET, self.cataleg.restrictedTraverse('@@view')())

    def test_cataleg_viewer(self):
        self.as_user('viewer')
        item = self.cataleg.restrictedTraverse('@@view').recursos()[0]
        self.assertIn(SECRET, item['unitat'])
        self.assertEqual(item['codi'], u'2.9')
        self.assertTrue(item['estat'])
        self.assertIn(SECRET, item['search'])

    def test_rest_api(self):
        def serialize(userid):
            self.as_user(userid)
            try:
                return getMultiAdapter((self.recurs, self.request), ISerializeToJson)()
            finally:
                login(self.portal, TEST_USER_NAME)
        public = serialize(None)
        for name in RESTRINGITS:
            self.assertNotIn(name, public)
        self.assertIn('descripcio', public)
        self.assertIn('informacio_entrada', public)
        viewer = serialize('viewer')
        for name in RESTRINGITS:
            self.assertIn(name, viewer)
