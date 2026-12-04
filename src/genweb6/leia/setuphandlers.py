# -*- coding: utf-8 -*-
from Products.CMFPlone.interfaces import INonInstallable
from plone import api
from zope.interface import implementer

NAV_TYPES = ('genweb6.leia.cataleg',)


@implementer(INonInstallable)
class HiddenProfiles(object):

    def getNonInstallableProfiles(self):
        """Hide uninstall profile from site-creation and quickinstaller."""
        return [
            "genweb6.leia:uninstall",
        ]

    def getNonInstallableProducts(self):
        """Hide the upgrades package from site-creation and quickinstaller."""
        return ["genweb6.leia.upgrades"]


def post_install(context):
    """Post install script"""
    # Catàlegs i recursos creats abans dels fluxos LEIA: es publiquen.
    from genweb6.leia.workflow import publish_existing
    publish_existing(api.portal.get())


def uninstall(context):
    """Uninstall script"""
    # Treu només els nostres tipus de la navegació (la resta de la llista és
    # d'altres paquets i no s'ha de tocar).
    displayed = api.portal.get_registry_record('plone.displayed_types')
    api.portal.set_registry_record(
        'plone.displayed_types',
        tuple(t for t in displayed if t not in NAV_TYPES))
