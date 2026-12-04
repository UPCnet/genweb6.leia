# -*- coding: utf-8 -*-
"""Pantalla "Pendents d'aprovació" (@@leia-pendents)."""
from AccessControl import Unauthorized
from plone import api
from plone.app.testing import login
from plone.app.testing import logout
from plone.app.testing import SITE_OWNER_NAME
from plone.app.testing import SITE_OWNER_PASSWORD
from plone.app.testing import TEST_USER_NAME
from plone.protect.authenticator import createToken
from plone.testing.zope import Browser
from zExceptions import Forbidden

from genweb6.leia.testing import GENWEB6_LEIA_FUNCTIONAL_TESTING
from genweb6.leia.tests.test_workflow import LeiaWorkflowTestCase

from datetime import date

import transaction
import unittest


class TestPendents(LeiaWorkflowTestCase):

    def setUp(self):
        super(TestPendents, self).setUp()
        self.pendent = self.recurs_de('editor', 'pendent')
        self.pendent.codi = u'2.3'
        self.do('editor', self.pendent, 'submit')
        self.esborrany = self.recurs_de('editor', 'esborrany')
        # Un altre catàleg amb el seu Webmaster i un pendent
        self.altre = api.content.create(container=self.portal,
                                        type='genweb6.leia.cataleg', id='altre',
                                        title=u'Altre catàleg')
        self.create_user('wm.altre', u'Webmaster Altre')
        api.user.grant_roles(username='wm.altre', obj=self.altre,
                             roles=['LEIA Webmaster'])
        api.user.grant_roles(username='editor', obj=self.altre,
                             roles=['LEIA Product Owner'])
        self.as_user('editor')
        self.pendent_altre = api.content.create(
            container=self.altre, type='genweb6.leia.recurs', id='pendent-altre',
            codi=u'9.1', title=u'Pendent altre', data_alta=date(2026, 1, 1),
            estat='produccio', tipus='xatbot', dades_personals='no',
            nivell_risc='limitat')
        api.content.transition(obj=self.pendent_altre, transition='submit')
        login(self.portal, TEST_USER_NAME)

    def view(self, userid=None):
        if userid:
            login(self.portal, userid)
        return self.portal.restrictedTraverse('@@leia-pendents')

    def tearDown(self):
        login(self.portal, TEST_USER_NAME)

    def post(self, view, token=None, **form):
        request = view.request
        request.method = 'POST'
        request.form.update(form)
        # Token de l'usuari actual (cada usuari té el seu)
        request.form['_authenticator'] = token or createToken()
        return view.change_state()

    def test_disponible_nomes_per_a_qui_aprova(self):
        self.assertTrue(self.view('webmaster').available())
        self.assertTrue(self.view('wm.altre').available())
        self.assertFalse(self.view('editor').available())
        self.assertFalse(self.view('usuari').available())
        logout()
        self.assertFalse(self.portal.restrictedTraverse('@@leia-pendents').available())

    def test_sense_permis_unauthorized(self):
        self.assertRaises(Unauthorized, self.view('editor'))

    def test_llista_els_pendents_que_pot_aprovar(self):
        items = self.view('webmaster').pending()
        self.assertEqual([i['title'] for i in items], [u'Recurs de editor'])
        item = items[0]
        self.assertEqual(item['codi'], u'2.3')
        self.assertEqual(item['autor'], u'Editor')
        self.assertEqual(item['cataleg'], u"Registre: Casos d'ús d'IA")
        self.assertEqual(item['url'], self.pendent.absolute_url())
        self.assertEqual([t['id'] for t in item['transitions']],
                         ['publish', 'publishtointranet', 'reject'])
        self.assertEqual([t['title'] for t in item['transitions']],
                         [u'Publica', u'Publica a la intranet',
                          u'Retorna a esborrany'])
        for text in (u'2.3', u'Recurs de editor', u'Editor', u'Registre', u'editor'):
            self.assertIn(text, item['search'])

    def test_webmaster_de_catalog_nomes_veu_els_seus(self):
        self.assertEqual([i['codi'] for i in self.view('wm.altre').pending()],
                         [u'9.1'])

    def test_webmaster_de_portal_els_veu_tots(self):
        self.create_user('global', u'Global')
        api.user.grant_roles(username='global', roles=['LEIA Webmaster'])
        self.assertEqual(
            sorted(i['codi'] for i in self.view('global').pending()),
            [u'2.3', u'9.1'])

    def test_aprova(self):
        view = self.view('webmaster')
        self.post(view, **{'leia.uid': self.pendent.UID(),
                           'leia.transition': 'publishtointranet'})
        self.assertEqual(api.content.get_state(self.pendent), 'intranet')

    def test_retornar_demana_motiu(self):
        view = self.view('webmaster')
        self.post(view, **{'leia.uid': self.pendent.UID(),
                           'leia.transition': 'reject', 'leia.comment': u'  '})
        self.assertEqual(api.content.get_state(self.pendent), 'pending')

    def test_retornar_amb_motiu(self):
        view = self.view('webmaster')
        self.post(view, **{'leia.uid': self.pendent.UID(),
                           'leia.transition': 'reject',
                           'leia.comment': u'Falta el responsable TIC'})
        self.assertEqual(api.content.get_state(self.pendent), 'esborrany')
        history = self.pendent.workflow_history['leia_recurs_workflow']
        self.assertEqual(history[-1]['comments'], u'Falta el responsable TIC')

    def test_transicio_no_permesa(self):
        view = self.view('wm.altre')
        self.post(view, **{'leia.uid': self.pendent.UID(),
                           'leia.transition': 'publish'})
        self.assertEqual(api.content.get_state(self.pendent), 'pending')
        view = self.view('webmaster')
        self.post(view, **{'leia.uid': self.pendent.UID(),
                           'leia.transition': 'retract'})
        self.assertEqual(api.content.get_state(self.pendent), 'pending')

    def test_sense_token_csrf(self):
        view = self.view('webmaster')
        self.assertRaises(Forbidden, self.post, view, token='dolent', **{
            'leia.uid': self.pendent.UID(), 'leia.transition': 'publish'})
        self.assertEqual(api.content.get_state(self.pendent), 'pending')

    def test_accio_del_menu_d_usuari(self):
        def accio(userid):
            login(self.portal, userid)
            actions = api.portal.get_tool('portal_actions').listFilteredActionsFor(
                self.portal)
            return [a for a in actions.get('user', []) if a['id'] == 'leia-pendents']
        self.assertEqual(len(accio('webmaster')), 1)
        self.assertTrue(accio('webmaster')[0]['url'].endswith('/@@leia-pendents'))
        self.assertEqual(accio('editor'), [])


class TestPendentsNavegador(unittest.TestCase):

    layer = GENWEB6_LEIA_FUNCTIONAL_TESTING

    def setUp(self):
        portal = self.layer['portal']
        login(portal, TEST_USER_NAME)
        from plone.app.testing import setRoles, TEST_USER_ID
        setRoles(portal, TEST_USER_ID, ['Manager'])
        cataleg = api.content.create(container=portal,
                                     type='genweb6.leia.cataleg', id='registre',
                                     title=u'Registre')
        self.recurs = api.content.create(
            container=cataleg, type='genweb6.leia.recurs', id='pendent',
            codi=u'2.3', title=u'Xatbot pendent', data_alta=date(2026, 1, 1),
            estat='produccio', tipus='xatbot', dades_personals='no',
            nivell_risc='limitat')
        api.content.transition(obj=self.recurs, transition='submit')
        transaction.commit()
        self.portal = portal
        self.browser = Browser(self.layer['app'])
        self.browser.handleErrors = False
        self.browser.addHeader(
            'Authorization',
            'Basic {}:{}'.format(SITE_OWNER_NAME, SITE_OWNER_PASSWORD))
        self.browser.open(portal.absolute_url() + '/@@leia-pendents')

    def test_taula(self):
        contents = self.browser.contents
        self.assertIn(u'id="leia-pendents-search"', contents)
        self.assertIn(u'Xatbot pendent', contents)
        self.assertIn(u'target="_blank"', contents)
        self.assertIn(u'pendents.min.js', contents)
        select = self.browser.getControl(name='leia.transition')
        self.assertEqual(select.options, ['publish', 'publishtointranet', 'reject'])

    def test_controls_identifiquen_el_recurs(self):
        # Cada fila repeteix els mateixos controls: el nom accessible ha de
        # dir de quin recurs és (WCAG 2.4.4 i 2.4.6).
        contents = self.browser.contents
        self.assertIn(u"Canviar l'estat de «Xatbot pendent»", contents)
        self.assertIn(u'Motiu per retornar «Xatbot pendent»', contents)
        self.assertIn(u"«Xatbot pendent» (s'obre en una pestanya nova)", contents)
        self.assertEqual(
            self.browser.getControl(u"Canviar l'estat de «Xatbot pendent»").name,
            'leia.transition')
        self.assertEqual(
            self.browser.getControl(u'Motiu per retornar «Xatbot pendent»').name,
            'leia.comment')

    def test_canvia_l_estat(self):
        self.browser.getControl(name='leia.transition').value = ['publish']
        self.browser.getControl(u"Canvia l'estat de «Xatbot pendent»").click()
        transaction.begin()
        self.assertEqual(api.content.get_state(self.recurs), 'published')
        self.assertIn(u'No hi ha cap recurs pendent', self.browser.contents)
        self.assertIn(u'ara és', self.browser.contents)
