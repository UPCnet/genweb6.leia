# -*- coding: utf-8 -*-
"""Widgets propis de genweb6.leia."""
from plone.app.z3cform.widgets.datetime import DateWidget
from z3c.form.interfaces import IFieldWidget
from z3c.form.widget import FieldWidget
from zope.interface import implementer


class DateWidgetAmbId(DateWidget):
    """DateWidget de Plone amb `id` a l'<input>.

    El de plone.app.z3cform 4.x no el posa i el <label for="..."> del camp
    queda sense control associat: els lectors de pantalla no anuncien
    l'etiqueta i fer clic a l'etiqueta no porta al camp (WCAG 1.3.1, 4.1.2).
    """

    def _base(self, **kw):
        widget = super(DateWidgetAmbId, self)._base(**kw)
        widget.el.attrib['id'] = self.id
        if self.required:
            widget.el.attrib['required'] = 'required'
        return widget


@implementer(IFieldWidget)
def DateFieldWidgetAmbId(field, request):
    return FieldWidget(field, DateWidgetAmbId(request))
