# -*- coding: utf-8 -*-
"""Rols LEIA a la pestanya Compartir.

Es poden donar a tot el portal (a l'arrel de l'idioma) o a un catàleg concret,
i combinar-se (decisió D8 del pla de publicació).
"""
from plone.app.workflow.interfaces import ISharingPageRole
from zope.interface import implementer

from genweb6.leia import _
from genweb6.leia.permissions import DELEGATE_ROLES


@implementer(ISharingPageRole)
class ProductOwnerRole(object):
    title = _(u'Product Owner LEIA')
    required_permission = DELEGATE_ROLES
    required_interface = None


@implementer(ISharingPageRole)
class WebmasterRole(object):
    title = _(u'Webmaster LEIA')
    required_permission = DELEGATE_ROLES
    required_interface = None


@implementer(ISharingPageRole)
class ViewerRole(object):
    """Només afegeix veure els camps no públics del recurs."""
    title = _(u'Viewer LEIA')
    required_permission = DELEGATE_ROLES
    required_interface = None
