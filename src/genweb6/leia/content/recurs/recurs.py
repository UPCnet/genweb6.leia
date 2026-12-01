# -*- coding: utf-8 -*-
from Products.Five.browser import BrowserView

from plone.app.dexterity import textindexer
from plone.app.textfield import RichText
from plone.autoform import directives
from plone.dexterity.interfaces import IDexteritySchema
from plone.supermodel import model
from zope import schema
from zope.component import getUtility
from zope.schema.interfaces import IVocabularyFactory

from genweb6.leia import _

from datetime import datetime


class IRecurs(model.Schema, IDexteritySchema):
    """Recurs (cas d'ús d'IA) del catàleg."""

    codi = schema.TextLine(
        title=_(u'Codi'),
        required=True,
    )

    textindexer.searchable('title')
    title = schema.TextLine(
        title=_(u'Nom'),
        required=True,
    )

    # Data de l'últim canvi d'estat: interna, la manté el subscriber
    # genweb6.leia.subscribers.update_data_estat.
    directives.omitted('data_estat')
    data_estat = schema.Datetime(
        title=_(u"Data del canvi d'estat"),
        required=False,
    )

    estat = schema.Choice(
        title=_(u'Estat'),
        vocabulary='genweb6.leia.vocabularies.estats',
        default='desenvolupament',
        required=True,
    )

    textindexer.searchable('descripcio')
    descripcio = RichText(
        title=_(u'Descripció'),
        required=False,
    )

    tipus = schema.Choice(
        title=_(u'Tipus'),
        vocabulary='genweb6.leia.vocabularies.tipus',
        default='xatbot',
        required=True,
    )

    informacio_entrada = RichText(
        title=_(u"Informació d'entrada"),
        required=False,
    )

    tractament_dades = RichText(
        title=_(u'Tractament de dades'),
        required=False,
    )

    dades_personals = schema.Bool(
        title=_(u"S'inclouen dades personals"),
        required=False,
        default=False,
    )

    model_infraestructura = RichText(
        title=_(u'Model i infraestructura'),
        required=False,
    )

    unitat_funcional = RichText(
        title=_(u'Unitat funcional'),
        required=False,
    )

    responsable_funcional = RichText(
        title=_(u'Responsable funcional'),
        required=False,
    )

    responsable_tic = RichText(
        title=_(u'Responsable TIC'),
        required=False,
    )

    acces = RichText(
        title=_(u'Accés'),
        required=False,
    )

    integracions = RichText(
        title=_(u"Integracions i ús d'eines (MCP o altres)"),
        required=False,
    )

    nivell_risc = schema.Choice(
        title=_(u'Nivell de risc (RIA)'),
        vocabulary='genweb6.leia.vocabularies.nivells_risc',
        default='per_determinar',
        required=True,
    )

    avaluacio_riscos = RichText(
        title=_(u'Avaluació de riscos'),
        required=False,
    )


# Files de la fitxa (després de "Data d'alta / Estat", "Descripció" i "Tipus"),
# en l'ordre del disseny.
FITXA_ROWS = (
    ('informacio_entrada', _(u"Informació d'entrada")),
    ('tractament_dades', _(u'Tractament de dades')),
    ('dades_personals', _(u"S'inclouen dades personals")),
    ('model_infraestructura', _(u'Model i infraestructura')),
    ('unitat_funcional', _(u'Unitat funcional')),
    ('responsable_funcional', _(u'Responsable funcional')),
    ('responsable_tic', _(u'Responsable TIC')),
    ('acces', _(u'Accés')),
    ('integracions', _(u"Integracions i ús d'eines (MCP o altres)")),
    ('nivell_risc', _(u'Nivell de risc (RIA)')),
    ('avaluacio_riscos', _(u'Avaluació de riscos')),
)


class View(BrowserView):

    def _term_title(self, vocabulary_name, value):
        if not value:
            return None
        vocabulary = getUtility(IVocabularyFactory, vocabulary_name)(self.context)
        try:
            return vocabulary.getTerm(value).title
        except LookupError:
            return value

    def _richtext(self, name):
        value = getattr(self.context, name, None)
        if value is None or not value.raw or not value.raw.strip():
            return None
        return value.output_relative_to(self.context)

    def heading(self):
        codi = self.context.codi
        title = self.context.title
        return u'{}. {}'.format(codi, title) if codi else title

    def parent_url(self):
        return self.context.aq_parent.absolute_url()

    def data_estat(self):
        data = self.context.data_estat
        return data.strftime('%d/%m/%Y') if isinstance(data, datetime) else None

    def data_estat_iso(self):
        data = self.context.data_estat
        return data.date().isoformat() if isinstance(data, datetime) else None

    def estat(self):
        return self._term_title('genweb6.leia.vocabularies.estats', self.context.estat)

    def tipus(self):
        return self._term_title('genweb6.leia.vocabularies.tipus', self.context.tipus)

    def nivell_risc(self):
        return self._term_title('genweb6.leia.vocabularies.nivells_risc',
                                self.context.nivell_risc)

    def descripcio(self):
        return self._richtext('descripcio')

    def rows(self):
        """Files de la fitxa amb valor. Els camps buits no es mostren."""
        rows = []
        for name, label in FITXA_ROWS:
            if name == 'dades_personals':
                value = _(u'Sí') if self.context.dades_personals else _(u'No')
                rows.append({'name': name, 'label': label,
                             'value': value, 'html': False})
                continue
            if name == 'nivell_risc':
                value = self.nivell_risc()
                if value:
                    rows.append({'name': name, 'label': label,
                                 'value': value, 'html': False})
                continue
            html = self._richtext(name)
            if html:
                rows.append({'name': name, 'label': label,
                             'value': html, 'html': True})
        return rows
