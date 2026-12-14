# -*- coding: utf-8 -*-
"""Vocabularis de genweb6.leia."""
from zope.component import getUtility
from zope.schema.interfaces import IVocabularyFactory

from genweb6.leia import vocabularies
from genweb6.leia.tests.base import FakeAclUsers
from genweb6.leia.tests.base import FakeLDAPPlugin
from genweb6.leia.tests.base import LeiaIntegrationTestCase

from unittest import mock

import unittest


def tokens(vocabulary):
    return [term.token for term in vocabulary]


class TestVocabularisFixos(LeiaIntegrationTestCase):

    def vocabulary(self, name):
        return getUtility(IVocabularyFactory, name)(self.portal)

    def test_estats(self):
        self.assertEqual(
            tokens(self.vocabulary('genweb6.leia.vocabularies.estats')),
            ['desenvolupament', 'produccio'])

    def test_tipus_inclou_aplicacio(self):
        # UPCExams (registre de casos d'ús) és de tipus "Aplicació"
        vocabulary = self.vocabulary('genweb6.leia.vocabularies.tipus')
        self.assertEqual(tokens(vocabulary)[:2], ['xatbot', 'aplicacio'])
        self.assertEqual(vocabulary.getTerm('aplicacio').title, u'Aplicació')

    def test_nivells_risc(self):
        self.assertEqual(
            tokens(self.vocabulary('genweb6.leia.vocabularies.nivells_risc')),
            ['per_determinar', 'minim', 'limitat', 'alt', 'inacceptable'])

    def test_ambits(self):
        vocabulary = self.vocabulary('genweb6.leia.vocabularies.ambits')
        self.assertEqual(tokens(vocabulary),
                         ['docencia', 'recerca', 'gestio', 'atencio_estudiantat'])
        self.assertEqual(vocabulary.getTerm('gestio').title,
                         u'Gestió / Administració')

    def test_origens(self):
        vocabulary = self.vocabulary('genweb6.leia.vocabularies.origens')
        self.assertEqual(tokens(vocabulary), ['intern', 'lliure', 'tercer'])
        self.assertEqual(vocabulary.getTerm('tercer').title,
                         u'Contractat a un tercer')

    def test_si_no(self):
        vocabulary = self.vocabulary('genweb6.leia.vocabularies.si_no')
        self.assertEqual(tokens(vocabulary), ['si', 'no'])
        self.assertEqual(vocabulary.getTerm('si').title, u'Sí')


class TestVocabulariUsuaris(LeiaIntegrationTestCase):
    """Cerca d'usuaris amb els plugins reals del lloc de test (sense LDAP)."""

    def setUp(self):
        super(TestVocabulariUsuaris, self).setUp()
        self.create_user('carles.espadas', u'Carles Espadas Ors')
        self.create_user('espadas', u'Espadas Exacte')
        self.create_user('nuria.cuesta', u'Nuria Cuesta')
        self.factory = getUtility(
            IVocabularyFactory, vocabularies.USUARIS_VOCABULARY)

    def test_sense_text_o_massa_curt_no_cerca(self):
        self.assertEqual(len(self.factory(self.portal)), 0)
        self.assertEqual(len(self.factory(self.portal, query=u'es')), 0)
        self.assertEqual(len(self.factory(self.portal, query=u'  es  ')), 0)

    def test_cerca_per_login(self):
        vocabulary = self.factory(self.portal, query=u'cuesta')
        self.assertEqual(tokens(vocabulary), ['nuria.cuesta'])

    def test_cerca_per_nom(self):
        vocabulary = self.factory(self.portal, query=u'Ors')
        self.assertIn('carles.espadas', tokens(vocabulary))

    def test_ordre_exacte_primer(self):
        vocabulary = self.factory(self.portal, query=u'espadas')
        self.assertEqual(tokens(vocabulary), ['espadas', 'carles.espadas'])

    def test_maxim_de_resultats(self):
        with mock.patch.object(vocabularies, 'USUARIS_MAX_RESULTS', 1):
            vocabulary = self.factory(self.portal, query=u'espadas')
        self.assertEqual(tokens(vocabulary), ['espadas'])

    def test_valor_desat_es_resol_amb_el_nom(self):
        # Un valor que no surt a la cerca actual (p. ex. en editar) es resol
        # igualment, amb el nom complet al títol.
        vocabulary = self.factory(self.portal)
        term = vocabulary.getTerm('nuria.cuesta')
        self.assertEqual(term.title, u'Nuria Cuesta (nuria.cuesta)')
        self.assertIn('nuria.cuesta', vocabulary)

    def test_valor_inexistent(self):
        vocabulary = self.factory(self.portal)
        self.assertRaises(LookupError, vocabulary.getTerm, 'no.existeix')
        self.assertNotIn('no.existeix', vocabulary)

    def test_user_fullname_usuari_local(self):
        self.assertEqual(
            vocabularies.user_fullname(self.portal.acl_users, 'nuria.cuesta'),
            u'Nuria Cuesta')
        self.assertIsNone(
            vocabularies.user_fullname(self.portal.acl_users, 'no.existeix'))


class TestCercaLDAP(unittest.TestCase):
    """Cerca i resolució de noms contra un plugin amb forma d'LDAP."""

    def setUp(self):
        self.ldap = FakeLDAPPlugin({
            'carlos.espadas': u'Carles Espadas Ors',
            'barbara.espadas': u'Barbara Espadas Lopez',
            'nuria.cuesta': u'Nuria Cuesta',
        })
        self.acl_users = FakeAclUsers({'ldapUPC': self.ldap})

    def test_criteris_ldap(self):
        vocabularies.UsuarisVocabulary().search(self.acl_users, u'carles espadas')
        self.assertEqual(self.ldap.calls, [
            {'login': u'carles espadas'},
            {'sn': u'carles espadas'},
            {'login': u'carles.espadas'},
        ])

    def test_sense_espais_no_cerca_amb_punts(self):
        vocabularies.UsuarisVocabulary().search(self.acl_users, u'espadas')
        self.assertEqual(self.ldap.calls, [{'login': u'espadas'},
                                           {'sn': u'espadas'}])

    def test_cerca_per_cognom(self):
        found = vocabularies.UsuarisVocabulary().search(self.acl_users, u'Lopez')
        self.assertEqual(list(found), ['barbara.espadas'])

    def test_titol_amb_sn_en_llista(self):
        with mock.patch.object(vocabularies, 'getSite'), \
                mock.patch.object(vocabularies, 'getToolByName',
                                  return_value=self.acl_users):
            vocabulary = vocabularies.UsuarisVocabulary()(None, query=u'cuesta')
        self.assertEqual(vocabulary.getTerm('nuria.cuesta').title,
                         u'Nuria Cuesta (nuria.cuesta)')

    def test_error_d_un_plugin_no_trenca_la_cerca(self):
        acl_users = FakeAclUsers({
            'caigut': FakeLDAPPlugin({}, fail=True),
            'ldapUPC': self.ldap,
        })
        found = vocabularies.UsuarisVocabulary().search(acl_users, u'cuesta')
        self.assertEqual(list(found), ['nuria.cuesta'])

    def test_user_fullname_des_de_l_ldap(self):
        self.assertEqual(
            vocabularies.user_fullname(self.acl_users, 'carlos.espadas'),
            u'Carles Espadas Ors')
        # La cerca per id és parcial (cn=*id*): només val el mateix id
        self.assertIsNone(vocabularies.user_fullname(self.acl_users, 'espadas'))

    def test_user_fullname_amb_plugin_caigut(self):
        acl_users = FakeAclUsers({'caigut': FakeLDAPPlugin({}, fail=True)})
        self.assertIsNone(vocabularies.user_fullname(acl_users, 'carlos.espadas'))


class TestHelpers(unittest.TestCase):

    def test_user_title(self):
        self.assertEqual(vocabularies.user_title(u'Nom', 'id'), u'Nom (id)')
        self.assertEqual(vocabularies.user_title(u'', 'id'), 'id')
        self.assertEqual(vocabularies.user_title(None, 'id'), 'id')

    def test_first(self):
        self.assertEqual(vocabularies._first([u'a', u'b']), u'a')
        self.assertEqual(vocabularies._first([]), u'')
        self.assertEqual(vocabularies._first(None), u'')
        self.assertEqual(vocabularies._first(u'a'), u'a')
