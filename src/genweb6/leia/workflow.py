# -*- coding: utf-8 -*-
"""Utilitats dels fluxos de publicació LEIA."""
from DateTime import DateTime
from plone import api

import logging

logger = logging.getLogger(__name__)

WORKFLOWS = {
    'genweb6.leia.cataleg': 'leia_cataleg_workflow',
    'genweb6.leia.recurs': 'leia_recurs_workflow',
}


def publish_existing(portal, state='published'):
    """Posa a `state` els catàlegs i recursos que encara no tenen estat als
    fluxos LEIA (creats abans que existissin).

    Sense això, en canviar de flux passarien a "Esborrany" i deixarien de
    veure's. Els que ja tenen historial al flux nou no es toquen, de manera
    que es pot tornar a executar (reinstal·lació) sense perdre res.
    Retorna el nombre d'objectes canviats.
    """
    wf_tool = api.portal.get_tool('portal_workflow')
    catalog = api.portal.get_tool('portal_catalog')
    changed = 0
    for portal_type, wf_id in WORKFLOWS.items():
        workflow = wf_tool.getWorkflowById(wf_id)
        for brain in catalog.unrestrictedSearchResults(portal_type=portal_type):
            obj = brain._unrestrictedGetObject()
            if wf_tool.getHistoryOf(wf_id, obj):
                continue
            wf_tool.setStatusOf(wf_id, obj, {
                'action': None,
                'actor': 'genweb6.leia',
                'comments': u'Migració al flux de publicació LEIA',
                'review_state': state,
                'time': DateTime(),
            })
            workflow.updateRoleMappingsFor(obj)
            obj.reindexObject(idxs=['review_state', 'allowedRolesAndUsers'])
            changed += 1
    logger.info('genweb6.leia: %s continguts passats a %s', changed, state)
    return changed
