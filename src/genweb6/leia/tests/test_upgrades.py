# -*- coding: utf-8 -*-
"""Migració al flux de publicació (upgrade 1000 -> 1001)."""
from plone import api

from genweb6.leia import upgrades
from genweb6.leia.tests.base import LeiaIntegrationTestCase
from genweb6.leia.workflow import publish_existing


class TestMigracio(LeiaIntegrationTestCase):

    def sense_historial(self, obj):
        """Com un objecte creat abans dels fluxos LEIA."""
        obj.workflow_history = {}

    def test_publica_els_existents(self):
        recurs = self.create_recurs()
        self.sense_historial(self.cataleg)
        self.sense_historial(recurs)
        self.assertEqual(publish_existing(self.portal), 2)
        self.assertEqual(api.content.get_state(self.cataleg), 'published')
        self.assertEqual(api.content.get_state(recurs), 'published')
        # Permisos i índexs al dia: el veu un anònim i el catàleg ho sap
        self.assertIn('Anonymous', [r['name'] for r in recurs.rolesOfPermission('View')
                                    if r['selected']])
        brains = api.content.find(UID=recurs.UID(), review_state='published')
        self.assertEqual(len(brains), 1)

    def test_no_toca_els_que_ja_tenen_estat(self):
        recurs = self.create_recurs()
        api.content.transition(obj=recurs, transition='submit')
        self.assertEqual(publish_existing(self.portal), 0)
        self.assertEqual(api.content.get_state(recurs), 'pending')
        self.assertEqual(api.content.get_state(self.cataleg), 'esborrany')

    def test_es_pot_repetir(self):
        self.sense_historial(self.cataleg)
        self.assertEqual(publish_existing(self.portal), 1)
        self.assertEqual(publish_existing(self.portal), 0)

    def test_upgrade_step(self):
        self.sense_historial(self.cataleg)
        upgrades.to_1001(None)
        self.assertEqual(api.content.get_state(self.cataleg), 'published')

    def test_desa_els_noms_dels_existents(self):
        # Recurs anterior a desar els noms: sense noms_responsables
        recurs = self.create_recurs(responsable_tic=['nuria.cuesta'])
        self.assertFalse(hasattr(recurs, 'noms_responsables'))
        self.create_user('nuria.cuesta', u'Nuria Cuesta')
        self.sense_historial(self.cataleg)
        upgrades.to_1001(None)
        self.assertEqual(recurs.noms_responsables, {'nuria.cuesta': u'Nuria Cuesta'})
        self.assertEqual(upgrades.desa_noms_existents(self.portal), 0)

    def test_versio_del_perfil(self):
        setup = api.portal.get_tool('portal_setup')
        self.assertEqual(
            setup.getVersionForProfile('genweb6.leia:default'), '1001')
