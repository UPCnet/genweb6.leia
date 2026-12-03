# -*- coding: utf-8 -*-
from Products.CMFCore.utils import getToolByName
from Products.Five.browser import BrowserView

from plone.app.dexterity import textindexer
from plone.app.textfield import RichText
from plone.app.z3cform.widget import AjaxSelectFieldWidget
from plone.autoform import directives
from plone.dexterity.interfaces import IDexteritySchema
from plone.supermodel import model
from zope import schema
from z3c.form.browser.select import SelectFieldWidget
from zope.component import getUtility
from zope.schema.interfaces import IVocabularyFactory

from genweb6.leia import _
from genweb6.leia.vocabularies import USUARIS_MIN_CHARS
from genweb6.leia.vocabularies import USUARIS_VOCABULARY
from genweb6.leia.vocabularies import user_fullname

from datetime import date


def richtext(title):
    """Camp de text enriquit només HTML: sense el selector de format
    (text/html, textile...) que Plone mostra si n'hi ha més d'un."""
    return RichText(
        title=title,
        required=False,
        default_mime_type='text/html',
        output_mime_type='text/x-html-safe',
        allowed_mime_types=('text/html',),
    )


# Alçada de l'editor (px). La del registre (400) és massa per a un formulari
# amb deu camps de text enriquit.
TINY_OPTIONS = {'tiny': {'height': 300}}


def responsables(title):
    return schema.List(
        title=title,
        description=_(u"Cerqueu per nom o per nom d'usuari UPC "
                      u"(mínim ${min} caràcters).",
                      mapping={'min': USUARIS_MIN_CHARS}),
        value_type=schema.Choice(vocabulary=USUARIS_VOCABULARY),
        required=False,
        default=[],
        missing_value=[],
    )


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

    data_alta = schema.Date(
        title=_(u"Data d'alta"),
        required=True,
    )

    estat = schema.Choice(
        title=_(u'Estat'),
        vocabulary='genweb6.leia.vocabularies.estats',
        default='desenvolupament',
        required=True,
    )

    textindexer.searchable('descripcio')
    directives.widget('descripcio', pattern_options=TINY_OPTIONS)
    descripcio = richtext(_(u'Descripció'))

    tipus = schema.Choice(
        title=_(u'Tipus'),
        vocabulary='genweb6.leia.vocabularies.tipus',
        default='xatbot',
        required=True,
    )

    directives.widget('informacio_entrada', pattern_options=TINY_OPTIONS)
    informacio_entrada = richtext(_(u"Informació d'entrada"))

    directives.widget('tractament_dades', pattern_options=TINY_OPTIONS)
    tractament_dades = richtext(_(u'Tractament de dades'))

    # Sense valor per defecte: cal triar explícitament Sí o No.
    directives.widget('dades_personals', SelectFieldWidget, prompt=True,
                      promptMessage=_(u'Trieu una opció'))
    dades_personals = schema.Choice(
        title=_(u"S'inclouen dades personals"),
        vocabulary='genweb6.leia.vocabularies.si_no',
        required=True,
    )

    directives.widget('model_infraestructura', pattern_options=TINY_OPTIONS)
    model_infraestructura = richtext(_(u'Model i infraestructura'))

    directives.widget('unitat_funcional', pattern_options=TINY_OPTIONS)
    unitat_funcional = richtext(_(u'Unitat funcional'))

    directives.widget(
        'responsable_funcional',
        AjaxSelectFieldWidget,
        vocabulary=USUARIS_VOCABULARY,
        pattern_options={'minimumInputLength': USUARIS_MIN_CHARS},
    )
    responsable_funcional = responsables(_(u'Responsable funcional'))

    directives.widget(
        'responsable_tic',
        AjaxSelectFieldWidget,
        vocabulary=USUARIS_VOCABULARY,
        pattern_options={'minimumInputLength': USUARIS_MIN_CHARS},
    )
    responsable_tic = responsables(_(u'Responsable TIC'))

    directives.widget('acces', pattern_options=TINY_OPTIONS)
    acces = richtext(_(u'Accés'))

    directives.widget('integracions', pattern_options=TINY_OPTIONS)
    integracions = richtext(_(u"Integracions i ús d'eines (MCP o altres)"))

    nivell_risc = schema.Choice(
        title=_(u'Nivell de risc (RIA)'),
        vocabulary='genweb6.leia.vocabularies.nivells_risc',
        default='per_determinar',
        required=True,
    )

    directives.widget('avaluacio_riscos', pattern_options=TINY_OPTIONS)
    avaluacio_riscos = richtext(_(u'Avaluació de riscos'))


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

# Etiqueta de la fitxa quan hi ha més d'una persona.
LABELS_PLURAL = {
    'responsable_funcional': _(u'Responsables funcionals'),
    'responsable_tic': _(u'Responsables TIC'),
}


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

    def data_alta(self):
        data = self.context.data_alta
        return data.strftime('%d/%m/%Y') if isinstance(data, date) else None

    def data_alta_iso(self):
        data = self.context.data_alta
        return data.isoformat() if isinstance(data, date) else None

    def _persones(self, name):
        """Noms dels usuaris desats al camp. Si un usuari ja no existeix
        (p. ex. baixa a l'LDAP), es mostra el seu id."""
        acl_users = getToolByName(self.context, 'acl_users')
        return [user_fullname(acl_users, userid) or userid
                for userid in getattr(self.context, name, None) or []]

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
        """Files de la fitxa amb valor. Els camps buits no es mostren.

        kind: 'html' (text enriquit), 'text' o 'persones' (llista de noms).
        """
        rows = []
        for name, label in FITXA_ROWS:
            if name == 'dades_personals':
                kind, value = 'text', self._term_title(
                    'genweb6.leia.vocabularies.si_no', self.context.dades_personals)
            elif name == 'nivell_risc':
                kind, value = 'text', self.nivell_risc()
            elif name in LABELS_PLURAL:
                kind, value = 'persones', self._persones(name)
                if len(value) > 1:
                    label = LABELS_PLURAL[name]
            else:
                kind, value = 'html', self._richtext(name)
            if value:
                rows.append({'name': name, 'label': label,
                             'kind': kind, 'value': value})
        return rows
