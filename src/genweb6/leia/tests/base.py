# -*- coding: utf-8 -*-
"""Utilitats comunes dels tests de genweb6.leia."""
from plone import api
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.app.textfield.value import RichTextValue

from genweb6.leia.testing import GENWEB6_LEIA_INTEGRATION_TESTING

from datetime import date

import unittest


def html(text):
    return RichTextValue(text, 'text/html', 'text/x-html-safe')


class FakeLDAPPlugin(object):
    """Plugin d'enumeració amb la mateixa forma que LDAPMultiPlugin.

    Té _getLDAPUserFolder (el que fa servir el codi per detectar l'LDAP) i
    retorna registres com els de l'LDAP UPC: el nom complet a 'sn', a vegades
    com a llista. Desa els criteris de cada crida a `calls`.
    """

    def __init__(self, users, fail=False):
        self.users = users  # {id: sn}
        self.fail = fail
        self.calls = []

    def _getLDAPUserFolder(self):
        return None

    def enumerateUsers(self, **criteria):
        self.calls.append(criteria)
        if self.fail:
            raise RuntimeError('LDAP caigut')
        term = (criteria.get('login') or criteria.get('id')
                or criteria.get('sn') or u'').lower()
        return tuple(
            {'id': uid, 'login': uid, 'sn': [sn]}
            for uid, sn in sorted(self.users.items())
            if term in uid.lower() or (criteria.get('sn') and term in sn.lower())
        )


class FakePlugins(object):

    def __init__(self, plugins):
        self.plugins = plugins

    def listPlugins(self, interface):
        return list(self.plugins.items())


class FakeAclUsers(object):
    """acl_users mínim per provar la cerca contra plugins concrets."""

    def __init__(self, plugins, users=None):
        self.plugins = FakePlugins(plugins)
        self.users = users or {}

    def getUserById(self, userid, default=None):
        return self.users.get(userid, default)


class LeiaIntegrationTestCase(unittest.TestCase):

    layer = GENWEB6_LEIA_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer['portal']
        self.request = self.layer['request']
        setRoles(self.portal, TEST_USER_ID, ['Manager'])
        self.cataleg = api.content.create(
            container=self.portal, type='genweb6.leia.cataleg',
            id='registre-ia', title=u"Registre: Casos d'ús d'IA")

    def create_user(self, userid, fullname=None):
        properties = {'fullname': fullname} if fullname else {}
        return api.user.create(
            email=userid + '@example.com', username=userid,
            password='secret-' + userid + '-123', properties=properties)

    def create_recurs(self, id='recurs', **fields):
        values = {
            'codi': u'2.1',
            'title': u"Xatbot de l'e-Secretaria",
            'data_alta': date(2026, 7, 9),
            'estat': 'produccio',
            'tipus': 'xatbot',
            'dades_personals': 'no',
            'nivell_risc': 'limitat',
        }
        values.update(fields)
        return api.content.create(
            container=self.cataleg, type='genweb6.leia.recurs', id=id,
            **values)
