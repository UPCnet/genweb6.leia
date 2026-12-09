# -*- coding: utf-8 -*-
"""Els rols LEIA només surten a Compartir si el paquet està instal·lat."""
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from zope.component import getMultiAdapter
from zope.event import notify
from zope.globalrequest import setRequest
from zope.interface import noLongerProvides
from zope.traversing.interfaces import BeforeTraverseEvent

from genweb6.leia.interfaces import IGenweb6LeiaLayer
from genweb6.leia.permissions import PRODUCT_OWNER_ROLE
from genweb6.leia.permissions import VIEWER_ROLE
from genweb6.leia.permissions import WEBMASTER_ROLE
from genweb6.leia.testing import GENWEB6_LEIA_INTEGRATION_TESTING

import unittest

try:
    from Products.CMFPlone.utils import get_installer
except ImportError:  # pragma: no cover
    get_installer = None

LEIA_ROLES = {PRODUCT_OWNER_ROLE, WEBMASTER_ROLE, VIEWER_ROLE}


class TestSharingRoles(unittest.TestCase):

    layer = GENWEB6_LEIA_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer['portal']
        self.request = self.layer['request']
        setRequest(self.request)
        setRoles(self.portal, TEST_USER_ID, ['Manager'])

    def _traverse(self):
        """Com una petició real: plone.browserlayer marca les capes actives."""
        noLongerProvides(self.request, IGenweb6LeiaLayer)
        self.request._plonebrowserlayer_ = False
        notify(BeforeTraverseEvent(self.portal, self.request))

    def _sharing_roles(self):
        view = getMultiAdapter((self.portal, self.request), name='sharing')
        return {r['id'] for r in view.roles()}

    def test_roles_visibles_amb_el_paquet_instal_lat(self):
        self._traverse()
        self.assertTrue(IGenweb6LeiaLayer.providedBy(self.request))
        self.assertTrue(LEIA_ROLES <= self._sharing_roles())

    def test_roles_amagats_sense_la_capa(self):
        noLongerProvides(self.request, IGenweb6LeiaLayer)
        self.assertFalse(LEIA_ROLES & self._sharing_roles())
        # Els rols estàndard continuen sortint
        self.assertIn('Editor', self._sharing_roles())

    def test_roles_amagats_despres_de_desinstal_lar(self):
        get_installer(self.portal, self.request).uninstall_product(
            'genweb6.leia')
        self._traverse()
        self.assertFalse(IGenweb6LeiaLayer.providedBy(self.request))
        self.assertFalse(LEIA_ROLES & self._sharing_roles())
