# -*- coding: utf-8 -*-
from Products.CMFCore.utils import getToolByName
from Products.Five.browser import BrowserView

from plone.app.dexterity import textindexer
from plone.app.textfield import RichText
from plone.app.z3cform.widget import AjaxSelectFieldWidget
from plone.autoform import directives
from plone.autoform.interfaces import READ_PERMISSIONS_KEY
from plone.dexterity.interfaces import IDexteritySchema
from plone.supermodel import model
from zope import schema
from z3c.form.browser.select import SelectFieldWidget
from zope.component import getUtility
from zope.component import queryUtility
from zope.security.interfaces import IPermission
from zope.schema.interfaces import IVocabularyFactory

from AccessControl import getSecurityManager

from genweb6.leia import _
from genweb6.leia.permissions import VIEW_RESTRICTED_FIELDS_ID
from genweb6.leia.vocabularies import USUARIS_MIN_CHARS
from genweb6.leia.vocabularies import USUARIS_VOCABULARY
from genweb6.leia.vocabularies import user_fullname
from genweb6.leia.widgets import DateFieldWidgetAmbId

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

    directives.widget('data_alta', DateFieldWidgetAmbId)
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
    descripcio = richtext(_(u'Descripció'))

    tipus = schema.Choice(
        title=_(u'Tipus'),
        vocabulary='genweb6.leia.vocabularies.tipus',
        default='xatbot',
        required=True,
    )

    informacio_entrada = richtext(_(u"Informació d'entrada"))

    tractament_dades = richtext(_(u'Tractament de dades'))

    # Sense valor per defecte: cal triar explícitament Sí o No.
    directives.widget('dades_personals', SelectFieldWidget, prompt=True,
                      promptMessage=_(u'Trieu una opció'))
    dades_personals = schema.Choice(
        title=_(u"S'inclouen dades personals"),
        vocabulary='genweb6.leia.vocabularies.si_no',
        required=True,
    )

    model_infraestructura = richtext(_(u'Model i infraestructura'))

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

    acces = richtext(_(u'Accés'))

    integracions = richtext(_(u"Integracions i ús d'eines (MCP o altres)"))

    nivell_risc = schema.Choice(
        title=_(u'Nivell de risc (RIA)'),
        vocabulary='genweb6.leia.vocabularies.nivells_risc',
        default='per_determinar',
        required=True,
    )

    avaluacio_riscos = richtext(_(u'Avaluació de riscos'))


# Camps no públics: només els veuen els que tenen el permís
# "genweb6.leia: View restricted fields" (Manager i els rols LEIA: Product
# Owner, Webmaster i Viewer). Pendent que ens passin la llista.
CAMPS_RESTRINGITS = ()


def restringeix_camps(schema, names, permission=VIEW_RESTRICTED_FIELDS_ID):
    """Posa read_permission als camps: Plone ja els amaga als formularis i a
    la REST API; les vistes pròpies ho comproven amb camp_visible()."""
    permissions = dict(schema.queryTaggedValue(READ_PERMISSIONS_KEY) or {})
    for name in names:
        permissions[name] = permission
    schema.setTaggedValue(READ_PERMISSIONS_KEY, permissions)


restringeix_camps(IRecurs, CAMPS_RESTRINGITS)


def camp_visible(context, name):
    """Si l'usuari actual pot veure el camp `name` del recurs."""
    permission_id = (IRecurs.queryTaggedValue(READ_PERMISSIONS_KEY) or {}).get(name)
    if not permission_id:
        return True
    permission = queryUtility(IPermission, name=permission_id)
    if permission is None:
        return False
    return bool(getSecurityManager().checkPermission(permission.title, context))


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


# Noms complets dels responsables, {userid: nom}. Es desen en crear o
# modificar el recurs perquè la fitxa no hagi de cercar a l'LDAP cada cop.
NOMS_ATTR = 'noms_responsables'


def desa_noms_responsables(recurs, event=None):
    """Guarda el nom complet dels responsables del recurs. Només es cerquen
    a l'LDAP els usuaris nous: els que ja tenen nom el conserven. Si no es
    troba el nom, no es guarda (la fitxa mostrarà l'id) i es tornarà a
    cercar en el pròxim desat. Retorna True si ha canviat res."""
    actuals = getattr(recurs, NOMS_ATTR, None) or {}
    acl_users = getToolByName(recurs, 'acl_users')
    noms = {}
    for name in LABELS_PLURAL:
        for userid in getattr(recurs, name, None) or []:
            if userid in noms:
                continue
            nom = actuals.get(userid) or user_fullname(acl_users, userid)
            if nom:
                noms[userid] = nom
    if noms == dict(actuals):
        return False
    setattr(recurs, NOMS_ATTR, noms)
    return True


class View(BrowserView):

    def visible(self, name):
        return camp_visible(self.context, name)

    def _term_title(self, vocabulary_name, value):
        if not value:
            return None
        vocabulary = getUtility(IVocabularyFactory, vocabulary_name)(self.context)
        try:
            return vocabulary.getTerm(value).title
        except LookupError:
            return value

    def _richtext(self, name):
        if not self.visible(name):
            return None
        value = getattr(self.context, name, None)
        if value is None or not value.raw or not value.raw.strip():
            return None
        return value.output_relative_to(self.context)

    def heading(self):
        codi = self.context.codi if self.visible('codi') else None
        title = self.context.title
        return u'{}. {}'.format(codi, title) if codi else title

    def parent_url(self):
        return self.context.aq_parent.absolute_url()

    def data_alta(self):
        data = self.context.data_alta if self.visible('data_alta') else None
        return data.strftime('%d/%m/%Y') if isinstance(data, date) else None

    def data_alta_iso(self):
        data = self.context.data_alta if self.visible('data_alta') else None
        return data.isoformat() if isinstance(data, date) else None

    def _persones(self, name):
        """Noms dels usuaris desats al camp, llegits dels noms guardats en
        desar el recurs (sense consultar l'LDAP). Si no se'n té el nom (p. ex.
        baixa a l'LDAP), es mostra l'id."""
        noms = getattr(self.context, NOMS_ATTR, None) or {}
        return [noms.get(userid) or userid
                for userid in getattr(self.context, name, None) or []]

    def estat(self):
        if not self.visible('estat'):
            return None
        return self._term_title('genweb6.leia.vocabularies.estats', self.context.estat)

    def tipus(self):
        if not self.visible('tipus'):
            return None
        return self._term_title('genweb6.leia.vocabularies.tipus', self.context.tipus)

    def nivell_risc(self):
        if not self.visible('nivell_risc'):
            return None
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
            if not self.visible(name):
                continue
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
