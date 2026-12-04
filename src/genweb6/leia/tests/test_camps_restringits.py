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

from genweb6.leia.content.recurs import recurs as recurs_module
from genweb6.leia.content.recurs.recurs import camp_visible
from genweb6.leia.content.recurs.recurs import IRecurs
from genweb6.leia.content.recurs.recurs import restringeix_camps
from genweb6.leia.permissions import ADD_RECURS
from genweb6.leia.permissions import DELEGATE_ROLES
from genweb6.leia.permissions import REVIEW
from genweb6.leia.permissions import VIEW_RESTRICTED_FIELDS
from genweb6.leia.tests.base import html
from genweb6.leia.tests.base import LeiaIntegrationTestCase
from genweb6.leia.tests.test_workflow import LeiaWorkflowTestCase

# Camps de prova: la llista real (CAMPS_RESTRINGITS) encara és buida
RESTRINGITS = ('codi', 'descripcio', 'unitat_funcional', 'acces')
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

    def test_llista_encara_buida(self):
        self.assertEqual(recurs_module.CAMPS_RESTRINGITS, ())
        self.assertEqual(IRecurs.queryTaggedValue(READ_PERMISSIONS_KEY) or {}, {})


class TestCampsRestringits(LeiaWorkflowTestCase):

    def setUp(self):
        super(TestCampsRestringits, self).setUp()
        self._read_permissions = IRecurs.queryTaggedValue(READ_PERMISSIONS_KEY)
        restringeix_camps(IRecurs, RESTRINGITS)
        self.create_user('viewer', u'Viewer')
        api.user.grant_roles(username='viewer', obj=self.cataleg,
                             roles=['LEIA Viewer'])
        self.recurs = self.recurs_de('editor')
        self.recurs.codi = u'2.9'
        self.recurs.descripcio = html(u'<p>Descripció pública? No: ' + SECRET + u'</p>')
        self.recurs.unitat_funcional = html(u'<p>Unitat ' + SECRET + u'</p>')
        self.recurs.acces = html(u'<p>' + SECRET + u'</p>')
        self.recurs.informacio_entrada = html(u'<p>Informació pública</p>')
        self.do('editor', self.recurs, 'submit')
        self.do('webmaster', self.recurs, 'publish')

    def tearDown(self):
        if self._read_permissions is None:
            IRecurs.setTaggedValue(READ_PERMISSIONS_KEY, {})
        else:
            IRecurs.setTaggedValue(READ_PERMISSIONS_KEY, self._read_permissions)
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
            self.assertFalse(self.visible(userid), userid)
        # Els camps no restringits els veu tothom
        self.assertTrue(self.visible(None, 'informacio_entrada'))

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
        self.assertIsNone(view.descripcio())
        self.assertEqual(view.heading(), u'Recurs de editor')  # sense el codi
        self.assertNotIn(SECRET, view())

    def test_fitxa_viewer(self):
        view = self.fitxa('viewer')
        names = [row['name'] for row in view.rows()]
        self.assertIn('acces', names)
        self.assertIn('unitat_funcional', names)
        self.assertIn(SECRET, view.descripcio())
        self.assertEqual(view.heading(), u'2.9. Recurs de editor')
        self.assertIn(SECRET, view())

    def test_cataleg_public(self):
        logout()
        item = self.cataleg.restrictedTraverse('@@view').recursos()[0]
        self.assertEqual(item['descripcio'], u'')
        self.assertEqual(item['unitat'], u'')
        self.assertEqual(item['codi'], u'')
        self.assertNotIn(SECRET, item['search'])
        self.assertNotIn(SECRET, self.cataleg.restrictedTraverse('@@view')())

    def test_cataleg_viewer(self):
        self.as_user('viewer')
        item = self.cataleg.restrictedTraverse('@@view').recursos()[0]
        self.assertIn(SECRET, item['descripcio'])
        self.assertIn(SECRET, item['search'])

    def test_rest_api(self):
        def serialize(userid):
            self.as_user(userid)
            try:
                return getMultiAdapter((self.recurs, self.request), ISerializeToJson)()
            finally:
                login(self.portal, TEST_USER_NAME)
        public = serialize(None)
        self.assertNotIn('acces', public)
        self.assertNotIn('descripcio', public)
        self.assertIn('informacio_entrada', public)
        self.assertIn('acces', serialize('viewer'))
