# -*- coding: utf-8 -*-
from Products.CMFPlone.utils import get_installer
from plone import api

import logging

logger = logging.getLogger(__name__)

PROFILE = 'profile-genweb6.leia:default'


def upgrade_by_reinstall(context):
    qi = get_installer(context)
    qi.uninstall_product("genweb6.leia")
    qi.install_product("genweb6.leia")


def to_1001(context):
    """Rols, permisos i fluxos de publicació LEIA.

    Els catàlegs i recursos que ja existeixen passen a "Publicat" i es
    desen els noms dels seus responsables.
    """
    from genweb6.leia.workflow import publish_existing
    setup = api.portal.get_tool('portal_setup')
    for step in ('rolemap', 'workflow', 'typeinfo', 'actions'):
        setup.runImportStepFromProfile(PROFILE, step)
    portal = api.portal.get()
    publish_existing(portal)
    desa_noms_existents(portal)


def desa_noms_existents(portal):
    """Noms dels responsables dels recursos creats abans que es desessin.
    Retorna el nombre de recursos canviats."""
    from genweb6.leia.content.recurs.recurs import desa_noms_responsables
    catalog = api.portal.get_tool('portal_catalog')
    changed = 0
    for brain in catalog.unrestrictedSearchResults(portal_type='genweb6.leia.recurs'):
        if desa_noms_responsables(brain._unrestrictedGetObject()):
            changed += 1
    logger.info('genweb6.leia: noms de responsables desats a %s recursos', changed)
    return changed
