# -*- coding: utf-8 -*-
from Products.Five.browser import BrowserView

from plone import api
from plone.dexterity.interfaces import IDexteritySchema
from plone.supermodel import model


class ICataleg(model.Schema, IDexteritySchema):
    """Catàleg que conté els recursos.

    El títol i la descripció venen del behavior plone.basic.
    """


class View(BrowserView):

    def recursos(self):
        return api.content.find(
            context=self.context,
            depth=1,
            portal_type='genweb6.leia.recurs',
            sort_on='getObjPositionInParent',
        )
