# -*- coding: utf-8 -*-
"""Formulari d'alta del Recurs amb navegador (z3c.form real)."""
from plone import api
from plone.app.testing import setRoles
from plone.app.testing import SITE_OWNER_NAME
from plone.app.testing import SITE_OWNER_PASSWORD
from plone.app.testing import TEST_USER_ID
from plone.testing.zope import Browser

from genweb6.leia.testing import GENWEB6_LEIA_FUNCTIONAL_TESTING

from datetime import date

import transaction
import unittest


class TestFormulariAlta(unittest.TestCase):

    layer = GENWEB6_LEIA_FUNCTIONAL_TESTING

    def setUp(self):
        self.portal = self.layer['portal']
        setRoles(self.portal, TEST_USER_ID, ['Manager'])
        self.cataleg = api.content.create(
            container=self.portal, type='genweb6.leia.cataleg',
            id='registre-ia', title=u'Registre')
        api.user.create(email='nuria@example.com', username='nuria.cuesta',
                        password='secret-nuria-123',
                        properties={'fullname': u'Nuria Cuesta'})
        transaction.commit()

        self.browser = Browser(self.layer['app'])
        self.browser.handleErrors = False
        self.browser.addHeader(
            'Authorization',
            'Basic {}:{}'.format(SITE_OWNER_NAME, SITE_OWNER_PASSWORD))
        self.browser.open(
            self.cataleg.absolute_url() + '/++add++genweb6.leia.recurs')

    def fill_required(self):
        form = self.browser.getForm(id='form')
        form.getControl(name='form.widgets.codi').value = u'2.1'
        form.getControl(name='form.widgets.title').value = u'Xatbot de prova'
        form.getControl(name='form.widgets.data_alta').value = '2026-07-09'
        return form

    def test_sense_selector_de_format(self):
        contents = self.browser.contents
        self.assertNotIn('textareamimetypeselector', contents)
        self.assertIn('pat-tinymce', contents)

    def test_ordre_data_alta_i_estat(self):
        contents = self.browser.contents
        self.assertLess(contents.index('id="formfield-form-widgets-data_alta"'),
                        contents.index('id="formfield-form-widgets-estat"'))

    def test_data_alta_amb_etiqueta_associada(self):
        # El <label for> ha d'apuntar a l'<input> (accessibilitat)
        contents = self.browser.contents
        self.assertIn('for="form-widgets-data_alta"', contents)
        control = self.browser.getControl(name='form.widgets.data_alta')
        self.assertEqual(control._elem.attrs.get('id'), 'form-widgets-data_alta')
        self.assertEqual(self.browser.getControl(u"Data d'alta").name,
                         'form.widgets.data_alta')

    def test_dades_personals_buit_per_defecte(self):
        control = self.browser.getControl(name='form.widgets.dades_personals:list')
        self.assertEqual(control.value, ['--NOVALUE--'])
        self.assertIn(u'Trieu una opció', self.browser.contents)

    def test_dades_personals_obligatori(self):
        form = self.fill_required()
        form.getControl(name='form.buttons.save').click()
        self.assertIn('fieldname-form.widgets.dades_personals widget-mode-input error',
                      self.browser.contents)
        self.assertEqual(self.cataleg.objectIds(), [])

    def test_data_alta_obligatoria(self):
        form = self.fill_required()
        form.getControl(name='form.widgets.data_alta').value = ''
        form.getControl(name='form.widgets.dades_personals:list').value = ['no']
        form.getControl(name='form.buttons.save').click()
        self.assertIn('fieldname-form.widgets.data_alta widget-mode-input error',
                      self.browser.contents)
        self.assertEqual(self.cataleg.objectIds(), [])

    def test_desa(self):
        form = self.fill_required()
        form.getControl(name='form.widgets.dades_personals:list').value = ['si']
        form.getControl(name='form.widgets.referencia_rat').value = 'RAT-2026-014'
        form.getControl(name='form.widgets.responsable_tic').value = 'nuria.cuesta'
        form.getControl(name='form.buttons.save').click()

        transaction.begin()
        recurs = self.cataleg['xatbot-de-prova']
        self.assertEqual(recurs.data_alta, date(2026, 7, 9))
        self.assertEqual(recurs.dades_personals, 'si')
        self.assertEqual(recurs.responsable_tic, ['nuria.cuesta'])
        self.assertEqual(recurs.responsable_funcional, [])
        self.assertEqual(recurs.referencia_rat, u'RAT-2026-014')
        self.assertIn('<li>Nuria Cuesta</li>', self.browser.contents)

    def test_rat_obligatoria_amb_dades_personals(self):
        form = self.fill_required()
        form.getControl(name='form.widgets.dades_personals:list').value = ['si']
        form.getControl(name='form.buttons.save').click()
        # L'error surt al mateix camp, no a dalt del formulari
        self.assertIn('fieldname-form.widgets.referencia_rat widget-mode-input error',
                      self.browser.contents)
        self.assertIn(u"Cal indicar la referència RAT / EIPD",
                      self.browser.contents)
        self.assertEqual(self.cataleg.objectIds(), [])

    def test_rat_no_cal_sense_dades_personals(self):
        form = self.fill_required()
        form.getControl(name='form.widgets.dades_personals:list').value = ['no']
        form.getControl(name='form.buttons.save').click()
        transaction.begin()
        self.assertEqual(self.cataleg.objectIds(), ['xatbot-de-prova'])

    def test_camps_nous(self):
        form = self.fill_required()
        form.getControl(name='form.widgets.dades_personals:list').value = ['no']
        form.getControl(name='form.widgets.ambit:list').value = ['docencia']
        form.getControl(name='form.widgets.url_acces').value = 'https://eina.upc.edu'
        form.getControl(name='form.widgets.origen:list').value = ['tercer']
        form.getControl(name='form.widgets.proveidor').value = 'Microsoft'
        form.getControl(name='form.widgets.data_darrera_auditoria').value = '2026-03-12'
        form.getControl(name='form.widgets.data_propera_auditoria').value = '2027-03-12'
        form.getControl(name='form.buttons.save').click()
        transaction.begin()
        recurs = self.cataleg['xatbot-de-prova']
        self.assertEqual(recurs.ambit, 'docencia')
        self.assertEqual(recurs.url_acces, 'https://eina.upc.edu')
        self.assertEqual(recurs.origen, 'tercer')
        self.assertEqual(recurs.proveidor, u'Microsoft')
        self.assertEqual(recurs.data_darrera_auditoria, date(2026, 3, 12))
        self.assertEqual(recurs.data_propera_auditoria, date(2027, 3, 12))
        contents = self.browser.contents
        self.assertIn(u'Contractat a un tercer (Microsoft)', contents)
        self.assertIn(u'12/03/2026 · Propera: 12/03/2027', contents)

    def test_url_acces_no_web(self):
        form = self.fill_required()
        form.getControl(name='form.widgets.dades_personals:list').value = ['no']
        form.getControl(name='form.widgets.url_acces').value = 'javascript:alert(1)'
        form.getControl(name='form.buttons.save').click()
        self.assertIn('fieldname-form.widgets.url_acces widget-mode-input error',
                      self.browser.contents)
        self.assertEqual(self.cataleg.objectIds(), [])

    def test_ambit_i_origen_buits_per_defecte(self):
        for name in ('ambit', 'origen'):
            control = self.browser.getControl(name='form.widgets.%s:list' % name)
            self.assertEqual(control.value, ['--NOVALUE--'], name)

    def test_responsable_inexistent_no_es_desa(self):
        form = self.fill_required()
        form.getControl(name='form.widgets.dades_personals:list').value = ['no']
        form.getControl(name='form.widgets.responsable_tic').value = 'no.existeix'
        form.getControl(name='form.buttons.save').click()
        self.assertIn('fieldname-form.widgets.responsable_tic widget-mode-input error',
                      self.browser.contents)
