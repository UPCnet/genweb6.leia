# -*- coding: utf-8 -*-
"""Tipus Recurs: esquema, configuració dels widgets i vista de la fitxa."""
from plone.app.textfield import RichText
from plone.app.z3cform.widget import AjaxSelectFieldWidget
from plone.autoform.interfaces import WIDGETS_KEY
from plone.dexterity.interfaces import IDexterityFTI
from z3c.form.browser.select import SelectFieldWidget
from zope import schema
from zope.component import getUtility
from zope.component import queryUtility
from zope.event import notify
from zope.lifecycleevent import ObjectModifiedEvent
from zope.schema import getFieldNamesInOrder
from zope.schema.interfaces import IVocabularyFactory

from genweb6.leia import vocabularies
from genweb6.leia.content.recurs.recurs import es_url_web
from genweb6.leia.content.recurs.recurs import IRecurs
from genweb6.leia.content.recurs.recurs import rat_obligatoria
from genweb6.leia.content.recurs.recurs import URLNoValida
from genweb6.leia.tests.base import html
from genweb6.leia.tests.base import LeiaIntegrationTestCase

from datetime import date
from unittest import mock

RICHTEXT_FIELDS = (
    'descripcio', 'informacio_entrada', 'tractament_dades',
    'model_infraestructura', 'unitat_funcional', 'acces', 'integracions',
    'supervisio_humana', 'avaluacio_riscos',
)
RESPONSABLES = ('responsable_funcional', 'responsable_tic')


def widget_params(name):
    """Paràmetres de directives.widget() d'un camp de IRecurs."""
    widgets = IRecurs.queryTaggedValue(WIDGETS_KEY) or {}
    return widgets[name]


class TestEsquema(LeiaIntegrationTestCase):

    def test_fti(self):
        fti = queryUtility(IDexterityFTI, name='genweb6.leia.recurs')
        self.assertIsNotNone(fti)
        self.assertEqual(fti.schema, 'genweb6.leia.content.recurs.recurs.IRecurs')

    def test_data_alta_abans_de_l_estat(self):
        names = getFieldNamesInOrder(IRecurs)
        self.assertEqual(names.index('data_alta') + 1, names.index('estat'))

    def test_data_alta_es_data_sense_hora_i_obligatoria(self):
        field = IRecurs['data_alta']
        self.assertIs(type(field), schema.Date)
        self.assertTrue(field.required)
        self.assertIsNone(field.default)

    def test_ja_no_hi_ha_data_estat(self):
        self.assertNotIn('data_estat', IRecurs)

    def test_dades_personals_si_no_obligatori_sense_defecte(self):
        field = IRecurs['dades_personals']
        self.assertIsInstance(field, schema.Choice)
        self.assertEqual(field.vocabularyName, 'genweb6.leia.vocabularies.si_no')
        self.assertTrue(field.required)
        self.assertIsNone(field.default)

    def test_dades_personals_amb_prompt(self):
        params = widget_params('dades_personals')
        self.assertIs(params.widget_factory, SelectFieldWidget)
        self.assertTrue(params.params['prompt'])
        self.assertEqual(params.params['promptMessage'], u'Trieu una opció')

    def test_camps_nous_opcionals(self):
        for name in ('ambit', 'url_acces', 'referencia_rat', 'origen',
                     'proveidor', 'supervisio_humana', 'data_darrera_auditoria',
                     'data_propera_auditoria'):
            self.assertFalse(IRecurs[name].required, name)

    def test_ambit_i_origen_amb_vocabulari_i_prompt(self):
        for name, vocabulary in (('ambit', 'genweb6.leia.vocabularies.ambits'),
                                 ('origen', 'genweb6.leia.vocabularies.origens')):
            field = IRecurs[name]
            self.assertIsInstance(field, schema.Choice, name)
            self.assertEqual(field.vocabularyName, vocabulary, name)
            self.assertIsNone(field.default, name)
            params = widget_params(name)
            self.assertIs(params.widget_factory, SelectFieldWidget, name)
            self.assertTrue(params.params['prompt'], name)

    def test_dates_d_auditoria(self):
        for name in ('data_darrera_auditoria', 'data_propera_auditoria'):
            self.assertIs(type(IRecurs[name]), schema.Date, name)

    def test_ordre_dels_camps_nous(self):
        names = getFieldNamesInOrder(IRecurs)
        self.assertEqual(names[names.index('tipus'):names.index('tipus') + 3],
                         ['tipus', 'ambit', 'url_acces'])
        self.assertEqual(names.index('dades_personals') + 1,
                         names.index('referencia_rat'))
        self.assertEqual(names.index('model_infraestructura') + 1,
                         names.index('origen'))
        self.assertEqual(names.index('origen') + 1, names.index('proveidor'))
        self.assertEqual(names.index('integracions') + 1,
                         names.index('supervisio_humana'))
        self.assertEqual(names[-2:], ['data_darrera_auditoria',
                                      'data_propera_auditoria'])

    def test_url_acces_nomes_web(self):
        field = IRecurs['url_acces']
        field.validate('https://upcexams.upc.edu')
        field.validate('http://example.upc.edu/eina')
        self.assertTrue(es_url_web(None))
        for value in ('javascript:alert(1)', 'JavaScript:alert(1)',
                      'ftp://fitxers.upc.edu', 'mailto:a@upc.edu'):
            with self.assertRaises(URLNoValida):
                field.validate(value)

    def test_rat_obligatoria_amb_dades_personals(self):
        self.assertTrue(rat_obligatoria('si', None))
        self.assertTrue(rat_obligatoria('si', u'   '))
        self.assertFalse(rat_obligatoria('si', u'RAT-2026-014'))
        self.assertFalse(rat_obligatoria('no', None))
        self.assertFalse(rat_obligatoria(None, None))

    def test_responsables_son_llistes_d_usuaris(self):
        for name in RESPONSABLES:
            field = IRecurs[name]
            self.assertIsInstance(field, schema.List, name)
            self.assertEqual(field.value_type.vocabularyName,
                             vocabularies.USUARIS_VOCABULARY, name)
            self.assertFalse(field.required, name)
            self.assertEqual(field.missing_value, [], name)

    def test_responsables_amb_widget_de_cerca(self):
        for name in RESPONSABLES:
            params = widget_params(name)
            self.assertIs(params.widget_factory, AjaxSelectFieldWidget, name)
            self.assertEqual(params.params['vocabulary'],
                             vocabularies.USUARIS_VOCABULARY, name)
            self.assertEqual(
                params.params['pattern_options']['minimumInputLength'],
                vocabularies.USUARIS_MIN_CHARS, name)

    def test_text_enriquit_nomes_html(self):
        # Amb un sol format, Plone no mostra el selector "text/html".
        for name in RICHTEXT_FIELDS:
            field = IRecurs[name]
            self.assertIsInstance(field, RichText, name)
            self.assertEqual(field.allowed_mime_types, ('text/html',), name)
            self.assertEqual(field.default_mime_type, 'text/html', name)
            self.assertEqual(field.output_mime_type, 'text/x-html-safe', name)

    def test_alcada_de_l_editor_la_del_registre(self):
        # Sense opcions pròpies: l'alçada és la de TinyMCE al registre
        widgets = IRecurs.queryTaggedValue(WIDGETS_KEY) or {}
        for name in RICHTEXT_FIELDS:
            self.assertNotIn(name, widgets, name)


class TestVista(LeiaIntegrationTestCase):

    def setUp(self):
        super(TestVista, self).setUp()
        self.create_user('carles.espadas', u'Carles Espadas Ors')
        self.create_user('nuria.cuesta', u'Nuria Cuesta')

    def view(self, recurs):
        return recurs.restrictedTraverse('@@view')

    def rows(self, recurs):
        return {row['name']: row for row in self.view(recurs).rows()}

    def test_heading(self):
        recurs = self.create_recurs()
        self.assertEqual(self.view(recurs).heading(),
                         u"2.1. Xatbot de l'e-Secretaria")
        recurs.codi = u''
        self.assertEqual(self.view(recurs).heading(),
                         u"Xatbot de l'e-Secretaria")

    def test_data_alta(self):
        recurs = self.create_recurs(data_alta=date(2026, 7, 9))
        view = self.view(recurs)
        self.assertEqual(view.data_alta(), '09/07/2026')
        self.assertEqual(view.data_alta_iso(), '2026-07-09')

    def test_sense_data_alta(self):
        # Recursos creats abans que fos obligatòria
        recurs = self.create_recurs()
        recurs.data_alta = None
        view = self.view(recurs)
        self.assertIsNone(view.data_alta())
        self.assertIsNone(view.data_alta_iso())

    def test_termes(self):
        view = self.view(self.create_recurs(tipus='aplicacio'))
        self.assertEqual(view.estat(), u'Producció')
        self.assertEqual(view.tipus(), u'Aplicació')
        self.assertEqual(view.nivell_risc(), u'Limitat')

    def test_terme_desconegut_retorna_el_valor(self):
        view = self.view(self.create_recurs(tipus='antic'))
        self.assertEqual(view.tipus(), 'antic')

    def test_dades_personals(self):
        self.assertEqual(
            self.rows(self.create_recurs('a', dades_personals='si'))
            ['dades_personals']['value'], u'Sí')
        self.assertEqual(
            self.rows(self.create_recurs('b', dades_personals='no'))
            ['dades_personals'], {'name': 'dades_personals',
                                  'label': u"S'inclouen dades personals",
                                  'kind': 'text', 'value': u'No'})

    def test_dades_personals_sense_valor_no_es_mostra(self):
        # Recursos creats abans del canvi (o per API) poden no tenir-ne.
        recurs = self.create_recurs()
        recurs.dades_personals = None
        self.assertNotIn('dades_personals', self.rows(recurs))

    def test_responsables_amb_nom(self):
        recurs = self.create_recurs(
            responsable_funcional=['nuria.cuesta'],
            responsable_tic=['carles.espadas', 'nuria.cuesta'])
        rows = self.rows(recurs)
        self.assertEqual(rows['responsable_funcional']['kind'], 'persones')
        self.assertEqual(rows['responsable_funcional']['value'],
                         [u'Nuria Cuesta'])
        self.assertEqual(rows['responsable_tic']['value'],
                         [u'Carles Espadas Ors', u'Nuria Cuesta'])

    def test_etiqueta_responsables_singular_i_plural(self):
        recurs = self.create_recurs(
            responsable_funcional=['nuria.cuesta'],
            responsable_tic=['carles.espadas', 'nuria.cuesta'])
        rows = self.rows(recurs)
        self.assertEqual(rows['responsable_funcional']['label'],
                         u'Responsable funcional')
        self.assertEqual(rows['responsable_tic']['label'], u'Responsables TIC')

        recurs.responsable_funcional = ['nuria.cuesta', 'carles.espadas']
        recurs.responsable_tic = ['carles.espadas']
        rows = self.rows(recurs)
        self.assertEqual(rows['responsable_funcional']['label'],
                         u'Responsables funcionals')
        self.assertEqual(rows['responsable_tic']['label'], u'Responsable TIC')

    def test_etiqueta_plural_a_la_fitxa(self):
        recurs = self.create_recurs(
            responsable_funcional=['nuria.cuesta', 'carles.espadas'])
        output = self.view(recurs)()
        self.assertIn(u'Responsables funcionals', output)
        self.assertNotIn(u'Responsable funcional<', output)

    def test_responsable_inexistent_mostra_l_id(self):
        recurs = self.create_recurs(responsable_tic=['baixa.ldap'])
        self.assertEqual(self.rows(recurs)['responsable_tic']['value'],
                         ['baixa.ldap'])

    def test_nom_resolt_en_desar_no_en_mostrar(self):
        target = 'genweb6.leia.content.recurs.recurs.user_fullname'
        with mock.patch(target, return_value=u'Carles Espadas Ors') as fullname:
            recurs = self.create_recurs(responsable_tic=['carlos.espadas'])
        self.assertEqual(fullname.call_args[0][1], 'carlos.espadas')
        self.assertEqual(recurs.noms_responsables,
                         {'carlos.espadas': u'Carles Espadas Ors'})
        # La fitxa no torna a cercar l'usuari
        with mock.patch(target) as fullname:
            value = self.rows(recurs)['responsable_tic']['value']
            self.view(recurs)()
        self.assertEqual(value, [u'Carles Espadas Ors'])
        fullname.assert_not_called()

    def test_en_modificar_nomes_es_cerquen_els_nous(self):
        target = 'genweb6.leia.content.recurs.recurs.user_fullname'
        with mock.patch(target, return_value=u'Carles Espadas Ors'):
            recurs = self.create_recurs(responsable_tic=['carlos.espadas'])
        recurs.responsable_funcional = ['nou.usuari']
        with mock.patch(target, return_value=u'Usuari Nou') as fullname:
            notify(ObjectModifiedEvent(recurs))
        self.assertEqual([c[0][1] for c in fullname.call_args_list], ['nou.usuari'])
        self.assertEqual(recurs.noms_responsables,
                         {'carlos.espadas': u'Carles Espadas Ors',
                          'nou.usuari': u'Usuari Nou'})
        # Els que es treuen del camp també surten dels noms
        recurs.responsable_tic = []
        with mock.patch(target) as fullname:
            notify(ObjectModifiedEvent(recurs))
        fullname.assert_not_called()
        self.assertEqual(recurs.noms_responsables, {'nou.usuari': u'Usuari Nou'})

    def test_sense_noms_desats_mostra_l_id(self):
        recurs = self.create_recurs(responsable_tic=['nuria.cuesta'])
        del recurs.noms_responsables  # recurs anterior a desar els noms
        self.assertEqual(self.rows(recurs)['responsable_tic']['value'],
                         ['nuria.cuesta'])

    def test_camps_buits_no_es_mostren(self):
        recurs = self.create_recurs(acces=html(u'  '))
        rows = self.rows(recurs)
        for name in RICHTEXT_FIELDS + RESPONSABLES:
            self.assertNotIn(name, rows)
        self.assertEqual(sorted(rows), ['dades_personals', 'nivell_risc'])

    def test_text_enriquit(self):
        recurs = self.create_recurs(
            informacio_entrada=html(u'<p>URLs de documents <b>públics</b></p>'))
        row = self.rows(recurs)['informacio_entrada']
        self.assertEqual(row['kind'], 'html')
        self.assertIn(u'<b>públics</b>', row['value'])

    def test_ambit(self):
        row = self.rows(self.create_recurs(ambit='gestio'))['ambit']
        self.assertEqual((row['kind'], row['value']),
                         ('text', u'Gestió / Administració'))

    def test_url_acces_es_un_enllac(self):
        recurs = self.create_recurs(url_acces='https://upcexams.upc.edu')
        row = self.rows(recurs)['url_acces']
        self.assertEqual((row['kind'], row['value']),
                         ('url', 'https://upcexams.upc.edu'))
        output = self.view(recurs)()
        self.assertIn(u'href="https://upcexams.upc.edu"', output)

    def test_url_no_web_antiga_no_es_enllac(self):
        # Desada abans de la validació (o per codi): es mostra com a text
        recurs = self.create_recurs()
        recurs.url_acces = 'javascript:alert(1)'
        self.assertEqual(self.rows(recurs)['url_acces']['kind'], 'text')
        self.assertNotIn(u'href="javascript:', self.view(recurs)())

    def test_origen_i_proveidor(self):
        recurs = self.create_recurs(origen='tercer', proveidor=u'Microsoft')
        view = self.view(recurs)
        self.assertEqual(view.origen(), u'Contractat a un tercer (Microsoft)')
        self.assertEqual(self.rows(recurs)['origen']['label'],
                         u'Origen / Proveïdor')
        recurs.proveidor = u'  '
        self.assertEqual(view.origen(), u'Contractat a un tercer')
        recurs.origen = None
        recurs.proveidor = u'Whisper (OpenAI)'
        self.assertEqual(view.origen(), u'Whisper (OpenAI)')
        recurs.proveidor = None
        self.assertIsNone(view.origen())
        self.assertNotIn('origen', self.rows(recurs))

    def test_auditoria(self):
        recurs = self.create_recurs(data_darrera_auditoria=date(2026, 3, 12),
                                    data_propera_auditoria=date(2027, 3, 12))
        view = self.view(recurs)
        self.assertEqual(view.auditoria(), u'12/03/2026 · Propera: 12/03/2027')
        recurs.data_propera_auditoria = None
        self.assertEqual(view.auditoria(), u'12/03/2026')
        recurs.data_darrera_auditoria = None
        recurs.data_propera_auditoria = date(2027, 3, 12)
        self.assertEqual(view.auditoria(), u'Propera: 12/03/2027')
        recurs.data_propera_auditoria = None
        self.assertIsNone(view.auditoria())

    def test_referencia_rat(self):
        recurs = self.create_recurs(dades_personals='si',
                                    referencia_rat=u'RAT-2026-014')
        self.assertEqual(self.rows(recurs)['referencia_rat']['value'],
                         u'RAT-2026-014')

    def test_recurs_antic_sense_camps_nous(self):
        # Recursos creats abans d'afegir els camps: no peta ni els mostra
        recurs = self.create_recurs()
        for name in ('ambit', 'url_acces', 'referencia_rat', 'origen',
                     'proveidor', 'supervisio_humana', 'data_darrera_auditoria',
                     'data_propera_auditoria'):
            recurs.__dict__.pop(name, None)
        self.assertEqual(sorted(self.rows(recurs)), ['dades_personals', 'nivell_risc'])
        self.view(recurs)()

    def test_ordre_de_les_files_noves(self):
        recurs = self.create_recurs(
            ambit='recerca', url_acces='https://eina.upc.edu',
            dades_personals='si', referencia_rat=u'RAT-1',
            model_infraestructura=html(u'<p>m</p>'), origen='intern',
            integracions=html(u'<p>i</p>'), supervisio_humana=html(u'<p>s</p>'),
            avaluacio_riscos=html(u'<p>a</p>'),
            data_darrera_auditoria=date(2026, 1, 1))
        self.assertEqual(
            [row['name'] for row in self.view(recurs).rows()],
            ['ambit', 'url_acces', 'dades_personals', 'referencia_rat',
             'model_infraestructura', 'origen', 'integracions',
             'supervisio_humana', 'nivell_risc', 'avaluacio_riscos',
             'data_darrera_auditoria'])

    def test_ordre_de_les_files(self):
        recurs = self.create_recurs(
            informacio_entrada=html(u'<p>a</p>'),
            responsable_funcional=['nuria.cuesta'],
            avaluacio_riscos=html(u'<p>b</p>'))
        self.assertEqual(
            [row['name'] for row in self.view(recurs).rows()],
            ['informacio_entrada', 'dades_personals', 'responsable_funcional',
             'nivell_risc', 'avaluacio_riscos'])

    def test_render(self):
        recurs = self.create_recurs(
            data_alta=date(2026, 7, 9),
            descripcio=html(u'<p>Assistent per resoldre consultes</p>'),
            responsable_tic=['carles.espadas', 'nuria.cuesta'])
        output = self.view(recurs)()
        self.assertIn(u'<time datetime="2026-07-09">09/07/2026</time>', output)
        self.assertIn(u'Producció', output)
        self.assertIn(u'Assistent per resoldre consultes', output)
        self.assertIn(u'class="leia-fitxa__persones"', output)
        self.assertIn(u'<li>Carles Espadas Ors</li>', output)
        self.assertIn(u'<li>Nuria Cuesta</li>', output)
        self.assertIn(self.cataleg.absolute_url(), output)

    def test_fitxa_nomes_nom_editor_nom_i_id(self):
        # A la fitxa només el nom complet; al widget de l'editor, "Nom (id)".
        recurs = self.create_recurs(responsable_tic=['nuria.cuesta'])
        output = self.view(recurs)()
        self.assertIn(u'<li>Nuria Cuesta</li>', output)
        self.assertNotIn(u'(nuria.cuesta)', output)

        vocabulary = getUtility(
            IVocabularyFactory, vocabularies.USUARIS_VOCABULARY)(recurs)
        self.assertEqual(vocabulary.getTerm('nuria.cuesta').title,
                         u'Nuria Cuesta (nuria.cuesta)')
