# -*- coding: utf-8 -*-
"""Tipus Catàleg i la seva vista (llistat de recursos amb filtres)."""
from DateTime import DateTime
from plone.dexterity.interfaces import IDexterityFTI
from zope.component import queryUtility

from plone.app.testing import login
from plone.app.testing import logout
from plone.app.testing import TEST_USER_NAME

from genweb6.leia.content.cataleg.cataleg import html_to_text
from genweb6.leia.tests.base import html
from genweb6.leia.tests.base import LeiaIntegrationTestCase
from genweb6.leia.tests.test_workflow import LeiaWorkflowTestCase

from unittest import mock

import unittest


class TestHtmlToText(unittest.TestCase):

    def test_buit(self):
        self.assertEqual(html_to_text(None), u'')
        self.assertEqual(html_to_text(html(u'')), u'')

    def test_treu_etiquetes_i_espais(self):
        value = html(u'<p>Xatbot&nbsp;de\n <b>R&amp;D</b></p><ul><li>a</li></ul>')
        self.assertEqual(html_to_text(value), u'Xatbot de R&D a')


class TestCataleg(LeiaIntegrationTestCase):

    def view(self):
        return self.cataleg.restrictedTraverse('@@view')

    def test_fti(self):
        fti = queryUtility(IDexterityFTI, name='genweb6.leia.cataleg')
        self.assertEqual(fti.allowed_content_types, ('genweb6.leia.recurs',))
        recurs_fti = queryUtility(IDexterityFTI, name='genweb6.leia.recurs')
        self.assertFalse(recurs_fti.global_allow)

    def test_noms_visibles_dels_tipus(self):
        types = self.portal.portal_types
        self.assertEqual(types['genweb6.leia.cataleg'].title, u'Catàleg IA')
        self.assertEqual(types['genweb6.leia.recurs'].title, u'Recurs IA')

    def test_recursos_en_ordre_de_la_carpeta(self):
        self.create_recurs('b', codi=u'2.2', title=u'Segon')
        self.create_recurs('a', codi=u'2.1', title=u'Primer')
        self.assertEqual([r['codi'] for r in self.view().recursos()],
                         [u'2.2', u'2.1'])

    def test_dades_de_la_targeta(self):
        recurs = self.create_recurs(
            tipus='aplicacio', nivell_risc='alt', ambit='docencia',
            descripcio=html(u'<p>Correcció de <b>proves</b></p>'),
            unitat_funcional=html(u'<p>SAIP</p>'))
        item = self.view().recursos()[0]
        self.assertEqual(item['url'], recurs.absolute_url())
        self.assertEqual(item['estat'], u'Producció')
        self.assertEqual(item['tipus'], 'aplicacio')
        self.assertEqual(item['tipus_title'], u'Aplicació')
        self.assertEqual(item['risc'], u'Alt')
        self.assertEqual(item['descripcio'], u'Correcció de proves')
        self.assertEqual(item['unitat'], u'SAIP')
        self.assertEqual(item['ambit'], 'docencia')
        self.assertEqual(item['ambit_title'], u'Docència')
        for text in (u'2.1', u"Xatbot de l'e-Secretaria", u'Producció',
                     u'Aplicació', u'Alt', u'Docència', u'Correcció de proves',
                     u'SAIP'):
            self.assertIn(text, item['search'])

    def test_recursos_es_calcula_un_cop(self):
        self.create_recurs()
        view = self.view()
        self.assertIs(view.recursos(), view.recursos())

    def test_tags_son_els_tipus(self):
        tags = self.view().tags()
        self.assertEqual(tags[0], {'token': 'xatbot', 'title': u'Xatbot'})
        self.assertIn({'token': 'aplicacio', 'title': u'Aplicació'}, tags)

    def test_ambit_tags(self):
        self.assertEqual(
            [tag['token'] for tag in self.view().ambit_tags()],
            ['docencia', 'recerca', 'gestio', 'atencio_estudiantat'])

    def test_recurs_sense_ambit(self):
        self.create_recurs()
        item = self.view().recursos()[0]
        self.assertEqual((item['ambit'], item['ambit_title']), (u'', u''))

    def test_comptador(self):
        self.create_recurs('a')
        self.create_recurs('b')
        view = self.view()
        self.assertEqual(
            view.count_message(),
            u"Mostrant els 2 casos d'ús d'intel·ligència artificial "
            u"registrats actualment a la universitat.")
        messages = view.messages()
        self.assertIn(u'{count}', messages['filtered'])
        self.assertIn(u'{total}', messages['filtered'])
        self.assertIn(u'{page}', messages['page'])

    def test_last_update(self):
        target = 'genweb6.leia.content.cataleg.cataleg.api.portal.get_current_language'
        self.cataleg.setModificationDate(DateTime('2026/07/10 10:00'))
        with mock.patch(target, return_value='ca'):
            self.assertEqual(self.view().last_update(), u'10 jul 2026')
        with mock.patch(target, return_value='en-gb'):
            self.assertEqual(self.view().last_update(), u'10 Jul 2026')
        with mock.patch(target, return_value='fr'):  # sense mesos: català
            self.assertEqual(self.view().last_update(), u'10 jul 2026')

    def test_last_update_agafa_el_recurs_mes_recent(self):
        recurs = self.create_recurs()
        # Després de crear el recurs: afegir-lo també modifica el catàleg.
        self.cataleg.setModificationDate(DateTime('2026/07/10 10:00'))
        recurs.setModificationDate(DateTime('2026/11/23 10:00'))
        # idxs: sense, reindexObject() tornaria a posar la data d'ara
        recurs.reindexObject(idxs=['modified'])
        target = 'genweb6.leia.content.cataleg.cataleg.api.portal.get_current_language'
        with mock.patch(target, return_value='ca'):
            self.assertEqual(self.view().last_update(), u'23 nov 2026')
        self.assertTrue(self.view().last_update_iso().startswith('2026-11-23'))

    def test_intro(self):
        self.assertIsNone(self.view().intro())
        self.cataleg.text = html(u'<p>Aquest registre centralitza...</p>')
        self.assertIn(u'Aquest registre centralitza', self.view().intro())

    def test_render(self):
        self.create_recurs(tipus='aplicacio', ambit='recerca')
        output = self.view()()
        self.assertIn(u'id="leia-cataleg-list"', output)
        self.assertIn(u'data-tipus="aplicacio"', output)
        self.assertIn(u'data-ambit="recerca"', output)
        # Etiquetes de filtre dels dos grups
        self.assertIn(u'data-filter="tipus" data-value="aplicacio"', output)
        self.assertIn(u'data-filter="ambit" data-value="recerca"', output)
        self.assertIn(u"Filtrar per àmbit d'aplicació", output)
        self.assertIn(u"Xatbot de l'e-Secretaria", output)

    def test_render_buit(self):
        output = self.view()()
        self.assertNotIn(u'id="leia-cataleg-list"', output)
        self.assertNotIn(u'id="leia-search-input"', output)


class TestCatalegGestio(LeiaWorkflowTestCase):
    """Estat de publicació i filtres per a Product Owner i Webmaster LEIA (D6)."""

    def setUp(self):
        super(TestCatalegGestio, self).setUp()
        self.meu = self.recurs_de('editor', 'meu')
        self.do('editor', self.meu, 'submit')
        self.public = self.recurs_de('editor2', 'public')
        self.do('editor2', self.public, 'submit')
        self.do('webmaster', self.public, 'publish')

    def view(self, userid):
        self.as_user(userid)
        return self.cataleg.restrictedTraverse('@@view')

    def tearDown(self):
        login(self.portal, TEST_USER_NAME)

    def test_qui_gestiona(self):
        self.assertTrue(self.view('editor').can_manage())
        self.assertTrue(self.view('webmaster').can_manage())
        self.assertFalse(self.view('usuari').can_manage())
        logout()
        self.assertFalse(self.cataleg.restrictedTraverse('@@view').can_manage())

    def test_el_public_nomes_veu_els_publicats(self):
        logout()
        recursos = self.cataleg.restrictedTraverse('@@view').recursos()
        self.assertEqual([r['title'] for r in recursos], [u'Recurs de editor2'])

    def test_l_editor_veu_els_seus_esborranys(self):
        recursos = {r['title']: r for r in self.view('editor').recursos()}
        self.assertEqual(sorted(recursos), [u'Recurs de editor', u'Recurs de editor2'])
        meu = recursos[u'Recurs de editor']
        self.assertEqual(meu['review_state'], 'pending')
        self.assertEqual(meu['review_state_title'], u"Pendent d'aprovació")
        public = recursos[u'Recurs de editor2']
        self.assertEqual(public['review_state_title'], u'')  # públic: sense etiqueta

    def test_render_per_a_l_editor(self):
        output = self.view('editor')()
        self.assertNotIn(u'leia-filter-mine', output)
        self.assertNotIn(u'leia-filter-state', output)
        self.assertIn(u'leia-badge--pending', output)
        self.assertNotIn(u'leia-cataleg__pendents', output)  # no aprova

    def test_render_public_sense_res_de_gestio(self):
        logout()
        output = self.cataleg.restrictedTraverse('@@view')()
        self.assertNotIn(u'leia-filter-mine', output)
        self.assertNotIn(u'leia-badge--publicacio', output)
        self.assertNotIn(u'leia-cataleg__pendents', output)

    def test_enllac_a_pendents_per_a_qui_aprova(self):
        view = self.view('webmaster')
        self.assertEqual(view.pending_count(), 1)
        self.assertEqual(view.pendents_url(),
                         self.portal.absolute_url() + '/@@leia-pendents')
        self.assertIn(u'leia-cataleg__pendents', view())
        self.assertEqual(self.view('editor').pending_count(), 0)
