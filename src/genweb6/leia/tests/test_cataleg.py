# -*- coding: utf-8 -*-
"""Tipus Catàleg i la seva vista (llistat de recursos amb filtres)."""
from DateTime import DateTime
from plone.dexterity.interfaces import IDexterityFTI
from zope.component import queryUtility

from genweb6.leia.content.cataleg.cataleg import html_to_text
from genweb6.leia.tests.base import html
from genweb6.leia.tests.base import LeiaIntegrationTestCase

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

    def test_recursos_en_ordre_de_la_carpeta(self):
        self.create_recurs('b', codi=u'2.2', title=u'Segon')
        self.create_recurs('a', codi=u'2.1', title=u'Primer')
        self.assertEqual([r['codi'] for r in self.view().recursos()],
                         [u'2.2', u'2.1'])

    def test_dades_de_la_targeta(self):
        recurs = self.create_recurs(
            tipus='aplicacio', nivell_risc='alt',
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
        for text in (u'2.1', u"Xatbot de l'e-Secretaria", u'Producció',
                     u'Aplicació', u'Alt', u'Correcció de proves', u'SAIP'):
            self.assertIn(text, item['search'])

    def test_recursos_es_calcula_un_cop(self):
        self.create_recurs()
        view = self.view()
        self.assertIs(view.recursos(), view.recursos())

    def test_tags_son_els_tipus(self):
        tags = self.view().tags()
        self.assertEqual(tags[0], {'token': 'xatbot', 'title': u'Xatbot'})
        self.assertIn({'token': 'aplicacio', 'title': u'Aplicació'}, tags)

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
        self.create_recurs(tipus='aplicacio')
        output = self.view()()
        self.assertIn(u'id="leia-cataleg-list"', output)
        self.assertIn(u'data-tipus="aplicacio"', output)
        self.assertIn(u"Xatbot de l'e-Secretaria", output)

    def test_render_buit(self):
        output = self.view()()
        self.assertNotIn(u'id="leia-cataleg-list"', output)
        self.assertNotIn(u'id="leia-search-input"', output)
