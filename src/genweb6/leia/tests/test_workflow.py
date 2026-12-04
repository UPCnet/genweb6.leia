# -*- coding: utf-8 -*-
"""Rols LEIA, permisos i fluxos de publicació (pla, apartats 2, 3 i 4)."""
from AccessControl import Unauthorized
from plone import api
from plone.app.testing import login
from plone.app.testing import logout
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.app.testing import TEST_USER_NAME
from plone.app.workflow.interfaces import ISharingPageRole
from zope.component import queryUtility

from genweb6.leia.permissions import ADD_CATALEG
from genweb6.leia.permissions import ADD_RECURS
from genweb6.leia.permissions import DELEGATE_ROLES
from genweb6.leia.permissions import REVIEW
from genweb6.leia.tests.base import LeiaIntegrationTestCase

from datetime import date

VIEW = 'View'
MODIFY = 'Modify portal content'
DELETE = 'Delete objects'


class LeiaWorkflowTestCase(LeiaIntegrationTestCase):
    """Catàleg publicat amb un Product Owner i un Webmaster LEIA donats al catàleg
    (rols locals), un altre editor i un usuari identificat sense rols."""

    def setUp(self):
        super(LeiaWorkflowTestCase, self).setUp()
        for userid in ('editor', 'editor2', 'webmaster', 'usuari'):
            self.create_user(userid, userid.capitalize())
        api.user.grant_roles(username='editor', obj=self.cataleg,
                             roles=['LEIA Product Owner'])
        api.user.grant_roles(username='editor2', obj=self.cataleg,
                             roles=['LEIA Product Owner'])
        api.user.grant_roles(username='webmaster', obj=self.cataleg,
                             roles=['LEIA Webmaster'])
        api.content.transition(obj=self.cataleg, transition='publish')

    def as_user(self, userid):
        if userid is None:
            logout()
        else:
            login(self.portal, userid)

    def can(self, userid, permission, obj):
        self.as_user(userid)
        try:
            return bool(api.user.has_permission(permission, obj=obj))
        finally:
            login(self.portal, TEST_USER_NAME)

    def transitions(self, userid, obj):
        self.as_user(userid)
        try:
            wf_tool = api.portal.get_tool('portal_workflow')
            return sorted(t['id'] for t in wf_tool.getTransitionsFor(obj))
        finally:
            login(self.portal, TEST_USER_NAME)

    def do(self, userid, obj, transition, **kw):
        self.as_user(userid)
        try:
            api.content.transition(obj=obj, transition=transition, **kw)
        finally:
            login(self.portal, TEST_USER_NAME)

    def recurs_de(self, userid, id='recurs'):
        """Recurs creat per `userid` (en serà l'Owner)."""
        self.as_user(userid)
        try:
            return api.content.create(
                container=self.cataleg, type='genweb6.leia.recurs', id=id,
                codi=u'2.1', title=u'Recurs de ' + userid,
                data_alta=date(2026, 7, 9), estat='produccio', tipus='xatbot',
                dades_personals='no', nivell_risc='limitat')
        finally:
            login(self.portal, TEST_USER_NAME)


class TestInstallacio(LeiaIntegrationTestCase):

    def test_rols(self):
        roles = self.portal.validRoles()
        self.assertIn('LEIA Product Owner', roles)
        self.assertIn('LEIA Webmaster', roles)

    def test_rols_a_la_pestanya_compartir(self):
        for role, title in (('LEIA Product Owner', u'Product Owner LEIA'),
                            ('LEIA Webmaster', u'Webmaster LEIA')):
            utility = queryUtility(ISharingPageRole, name=role)
            self.assertIsNotNone(utility, role)
            self.assertEqual(utility.title, title)
            self.assertEqual(utility.required_permission, DELEGATE_ROLES)

    def test_fluxos(self):
        wf_tool = api.portal.get_tool('portal_workflow')
        self.assertEqual(wf_tool.getChainForPortalType('genweb6.leia.recurs'),
                         ('leia_recurs_workflow',))
        self.assertEqual(wf_tool.getChainForPortalType('genweb6.leia.cataleg'),
                         ('leia_cataleg_workflow',))

    def test_permisos_d_alta_propis(self):
        types = api.portal.get_tool('portal_types')
        self.assertEqual(types['genweb6.leia.recurs'].add_permission,
                         'genweb6.leia.AddRecurs')
        self.assertEqual(types['genweb6.leia.cataleg'].add_permission,
                         'genweb6.leia.AddCataleg')

    def test_rolemap(self):
        def roles(permission):
            return {r['name'] for r in self.portal.rolesOfPermission(permission)
                    if r['selected']}
        self.assertIn('LEIA Product Owner', roles(ADD_RECURS))
        self.assertIn('LEIA Webmaster', roles(ADD_RECURS))
        self.assertNotIn('LEIA Product Owner', roles(ADD_CATALEG))  # D3
        self.assertIn('LEIA Webmaster', roles(ADD_CATALEG))
        self.assertNotIn('LEIA Product Owner', roles(REVIEW))
        self.assertIn('LEIA Webmaster', roles(REVIEW))
        # Els permisos LEIA només són per a Manager i els rols LEIA
        for permission in (ADD_CATALEG, ADD_RECURS, REVIEW, DELEGATE_ROLES):
            self.assertIn('Manager', roles(permission), permission)
            for role in ('Site Administrator', 'WebMaster'):
                self.assertNotIn(role, roles(permission), permission)


class TestPermisosDAlta(LeiaWorkflowTestCase):

    def test_editor_crea_recursos_pero_no_catalegs(self):
        self.assertTrue(self.can('editor', ADD_RECURS, self.cataleg))
        self.assertFalse(self.can('editor', ADD_CATALEG, self.cataleg))
        self.as_user('editor')
        types = api.portal.get_tool('portal_types')
        self.assertTrue(types['genweb6.leia.recurs'].isConstructionAllowed(self.cataleg))
        login(self.portal, TEST_USER_NAME)

    def test_sense_rol_no_crea(self):
        self.assertFalse(self.can('usuari', ADD_RECURS, self.cataleg))

    def test_editor_d_un_cataleg_no_crea_en_un_altre(self):
        altre = api.content.create(container=self.portal,
                                   type='genweb6.leia.cataleg', id='altre',
                                   title=u'Altre')
        api.content.transition(obj=altre, transition='publish')
        self.assertFalse(self.can('editor', ADD_RECURS, altre))

    def test_webmaster_crea_catalegs(self):
        self.assertTrue(self.can('webmaster', ADD_CATALEG, self.cataleg))


class TestFluxRecurs(LeiaWorkflowTestCase):

    def test_estat_inicial(self):
        recurs = self.recurs_de('editor')
        self.assertEqual(api.content.get_state(recurs), 'esborrany')
        self.assertIn('Owner', api.user.get_roles(username='editor', obj=recurs))

    def test_esborrany(self):
        recurs = self.recurs_de('editor')
        for userid in ('editor', 'webmaster'):
            self.assertTrue(self.can(userid, VIEW, recurs), userid)
            self.assertTrue(self.can(userid, MODIFY, recurs), userid)
            self.assertTrue(self.can(userid, DELETE, recurs), userid)
        for userid in ('editor2', 'usuari', None):
            self.assertFalse(self.can(userid, VIEW, recurs), userid)

    def test_l_editor_envia_a_aprovacio(self):
        recurs = self.recurs_de('editor')
        self.assertEqual(self.transitions('editor', recurs), ['submit'])
        self.assertEqual(self.transitions('editor2', recurs), [])
        self.do('editor', recurs, 'submit')
        self.assertEqual(api.content.get_state(recurs), 'pending')

    def test_pendent_l_autor_no_el_modifica(self):
        recurs = self.recurs_de('editor')
        self.do('editor', recurs, 'submit')
        self.assertTrue(self.can('editor', VIEW, recurs))
        self.assertFalse(self.can('editor', MODIFY, recurs))
        self.assertFalse(self.can('editor', DELETE, recurs))
        self.assertTrue(self.can('webmaster', MODIFY, recurs))
        self.assertFalse(self.can('editor2', VIEW, recurs))
        self.assertFalse(self.can(None, VIEW, recurs))
        self.assertEqual(self.transitions('editor', recurs), [])
        self.assertEqual(self.transitions('webmaster', recurs),
                         ['publish', 'publishtointranet', 'reject'])

    def test_aprovar_com_a_public(self):
        recurs = self.recurs_de('editor')
        self.do('editor', recurs, 'submit')
        self.do('webmaster', recurs, 'publish')
        self.assertEqual(api.content.get_state(recurs), 'published')
        for userid in (None, 'usuari', 'editor2', 'editor'):
            self.assertTrue(self.can(userid, VIEW, recurs), userid)
        self.assertFalse(self.can('editor', MODIFY, recurs))
        self.assertTrue(self.can('webmaster', MODIFY, recurs))

    def test_aprovar_per_a_la_intranet(self):
        recurs = self.recurs_de('editor')
        self.do('editor', recurs, 'submit')
        self.do('webmaster', recurs, 'publishtointranet')
        self.assertEqual(api.content.get_state(recurs), 'intranet')
        self.assertFalse(self.can(None, VIEW, recurs))
        self.assertTrue(self.can('usuari', VIEW, recurs))
        self.assertFalse(self.can('editor', MODIFY, recurs))

    def test_public_i_intranet_sense_tornar_a_aprovar(self):
        recurs = self.recurs_de('editor')
        self.do('editor', recurs, 'submit')
        self.do('webmaster', recurs, 'publish')
        self.assertEqual(self.transitions('webmaster', recurs),
                         ['publishtointranet', 'retract'])
        self.do('webmaster', recurs, 'publishtointranet')
        self.assertEqual(self.transitions('webmaster', recurs),
                         ['publish', 'retract'])
        self.do('webmaster', recurs, 'publish')
        self.assertEqual(api.content.get_state(recurs), 'published')

    def test_retornar_amb_motiu(self):
        recurs = self.recurs_de('editor')
        self.do('editor', recurs, 'submit')
        self.do('webmaster', recurs, 'reject', comment=u'Falta la descripció')
        self.assertEqual(api.content.get_state(recurs), 'esborrany')
        history = api.portal.get_tool('portal_workflow').getInfoFor(
            recurs, 'review_history')
        self.assertEqual(history[-1]['action'], 'reject')
        self.assertEqual(history[-1]['comments'], u'Falta la descripció')
        self.assertTrue(self.can('editor', MODIFY, recurs))

    def test_retirar(self):
        recurs = self.recurs_de('editor')
        self.do('editor', recurs, 'submit')
        self.do('webmaster', recurs, 'publish')
        self.do('webmaster', recurs, 'retract')
        self.assertEqual(api.content.get_state(recurs), 'esborrany')
        self.assertFalse(self.can(None, VIEW, recurs))

    def test_l_editor_no_aprova(self):
        recurs = self.recurs_de('editor')
        self.do('editor', recurs, 'submit')
        self.as_user('editor')
        self.assertRaises(Exception, api.content.transition,
                          obj=recurs, transition='publish')
        login(self.portal, TEST_USER_NAME)
        self.assertEqual(api.content.get_state(recurs), 'pending')

    def test_webmaster_de_portal(self):
        # Rol global (p. ex. donat a un grup) en lloc de rol al catàleg
        self.create_user('global', u'Global')
        api.user.grant_roles(username='global', roles=['LEIA Webmaster'])
        recurs = self.recurs_de('editor')
        self.do('editor', recurs, 'submit')
        self.assertIn('publish', self.transitions('global', recurs))

    def test_webmaster_d_un_altre_cataleg_no_aprova(self):
        altre = api.content.create(container=self.portal,
                                   type='genweb6.leia.cataleg', id='altre',
                                   title=u'Altre')
        self.create_user('wm.altre', u'Wm Altre')
        api.user.grant_roles(username='wm.altre', obj=altre,
                             roles=['LEIA Webmaster'])
        recurs = self.recurs_de('editor')
        self.do('editor', recurs, 'submit')
        self.assertEqual(self.transitions('wm.altre', recurs), [])
        self.assertFalse(self.can('wm.altre', VIEW, recurs))
        self.assertFalse(self.can('wm.altre', REVIEW, recurs))

    def test_webmaster_de_genweb_tambe_aprova(self):
        self.create_user('genweb.wm', u'Genweb WebMaster')
        api.user.grant_roles(username='genweb.wm', roles=['WebMaster'])
        recurs = self.recurs_de('editor')
        self.do('editor', recurs, 'submit')
        self.assertIn('publish', self.transitions('genweb.wm', recurs))


class TestFluxCataleg(LeiaWorkflowTestCase):

    def nou_cataleg(self):
        cataleg = api.content.create(container=self.portal,
                                     type='genweb6.leia.cataleg', id='nou',
                                     title=u'Nou')
        api.user.grant_roles(username='webmaster', obj=cataleg,
                             roles=['LEIA Webmaster'])
        api.user.grant_roles(username='editor', obj=cataleg,
                             roles=['LEIA Product Owner'])
        return cataleg

    def test_esborrany_nomes_webmaster(self):
        cataleg = self.nou_cataleg()
        self.assertEqual(api.content.get_state(cataleg), 'esborrany')
        self.assertTrue(self.can('webmaster', VIEW, cataleg))
        for userid in ('editor', 'usuari', None):
            self.assertFalse(self.can(userid, VIEW, cataleg), userid)

    def test_publicacio_directa(self):
        cataleg = self.nou_cataleg()
        self.assertEqual(self.transitions('webmaster', cataleg),
                         ['publish', 'publishtointranet'])
        self.assertEqual(self.transitions('editor', cataleg), [])
        self.do('webmaster', cataleg, 'publish')
        self.assertTrue(self.can(None, VIEW, cataleg))
        self.assertFalse(self.can('editor', MODIFY, cataleg))

    def test_intranet(self):
        cataleg = self.nou_cataleg()
        self.do('webmaster', cataleg, 'publishtointranet')
        self.assertFalse(self.can(None, VIEW, cataleg))
        self.assertTrue(self.can('usuari', VIEW, cataleg))
        self.do('webmaster', cataleg, 'retract')
        self.assertEqual(api.content.get_state(cataleg), 'esborrany')

    def test_l_editor_pot_esborrar_els_seus_esborranys(self):
        # Per esborrar un recurs, Plone també demana "Delete objects" al
        # contenidor: el catàleg el dona a LEIA Product Owner.
        recurs = self.recurs_de('editor')
        self.assertTrue(self.can('editor', DELETE, self.cataleg))
        self.as_user('editor')
        api.content.delete(obj=recurs)
        login(self.portal, TEST_USER_NAME)
        self.assertNotIn('recurs', self.cataleg)


class TestRecursPublicDinsCatalegIntranet(LeiaWorkflowTestCase):

    def test_no_es_veu_sense_identificar(self):
        recurs = self.recurs_de('editor')
        self.do('editor', recurs, 'submit')
        self.do('webmaster', recurs, 'publish')
        self.do('webmaster', self.cataleg, 'publishtointranet')
        logout()
        self.assertRaises(Unauthorized, self.portal.restrictedTraverse,
                          'registre-ia/recurs')
        login(self.portal, TEST_USER_NAME)


class TestTestUser(LeiaIntegrationTestCase):

    def test_usuari_de_test_es_manager(self):
        # Els altres tests creen contingut com a Manager (sense rols LEIA)
        self.assertIn('Manager', api.user.get_roles(user=api.user.get(TEST_USER_ID)))
        setRoles(self.portal, TEST_USER_ID, ['Member'])
        self.assertFalse(api.user.has_permission(ADD_RECURS, obj=self.cataleg))
