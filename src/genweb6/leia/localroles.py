# -*- coding: utf-8 -*-
"""Rols LEIA a la pestanya Compartir.

Es poden donar a tot el portal (a l'arrel de l'idioma) o a un catàleg concret,
i combinar-se (decisió D8 del pla de publicació).

Les utilitats són globals (ZCML), així que sense res més sortirien a la
pestanya Compartir de qualsevol lloc de la instància, tingui o no LEIA
instal·lat. Per amagar-les on el paquet no està instal·lat, el
``required_interface`` depèn de la browserlayer de la petició.
"""
from plone.app.workflow.interfaces import ISharingPageRole
from zope.globalrequest import getRequest
from zope.interface import implementer
from zope.interface import Interface

from genweb6.leia import _
from genweb6.leia.interfaces import IGenweb6LeiaLayer
from genweb6.leia.permissions import DELEGATE_ROLES


class ILeiaNotInstalled(Interface):
    """Interfície que no proveeix cap contingut.

    La vista de Compartir descarta un rol si el context no proveeix el seu
    ``required_interface``: la fem servir per amagar els rols LEIA.
    """


class LeiaSharingRole(object):
    required_permission = DELEGATE_ROLES

    @property
    def required_interface(self):
        request = getRequest()
        if request is not None and IGenweb6LeiaLayer.providedBy(request):
            return None
        return ILeiaNotInstalled


@implementer(ISharingPageRole)
class ProductOwnerRole(LeiaSharingRole):
    title = _(u'Product Owner LEIA')


@implementer(ISharingPageRole)
class WebmasterRole(LeiaSharingRole):
    title = _(u'Webmaster LEIA')


@implementer(ISharingPageRole)
class ViewerRole(LeiaSharingRole):
    """Només afegeix veure els camps no públics del recurs."""
    title = _(u'Viewer LEIA')
