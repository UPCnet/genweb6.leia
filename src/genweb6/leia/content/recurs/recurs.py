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
from z3c.form import validator
from z3c.form.browser.select import SelectFieldWidget
from zope.component import getUtility
from zope.component import queryUtility
from zope.i18n import translate
from zope.interface import Invalid
from zope.security.interfaces import IPermission
from zope.schema.interfaces import IVocabularyFactory

from AccessControl import getSecurityManager

from genweb6.leia import _
from genweb6.leia.interfaces import IGenweb6LeiaLayer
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


def es_url_web_segura(value):
    return (value or u'').lower().startswith(('http://', 'https://'))


class URLNoValida(schema.ValidationError):
    __doc__ = _(u'Cal una adreça web que comenci per http:// o https://.')


def es_url_web(value):
    """Només http(s): l'enllaç es pinta a la fitxa (res de javascript:)."""
    if value and not es_url_web_segura(value):
        raise URLNoValida(value)
    return True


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

    directives.widget('ambit', SelectFieldWidget, prompt=True,
                      promptMessage=_(u'Trieu una opció'))
    ambit = schema.Choice(
        title=_(u"Àmbit d'aplicació"),
        vocabulary='genweb6.leia.vocabularies.ambits',
        required=False,
    )

    url_acces = schema.URI(
        title=_(u"URL d'accés"),
        description=_(u"Enllaç directe a l'eina o a la pàgina on s'allotja "
                      u"el recurs."),
        required=False,
        constraint=es_url_web,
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

    # Obligatòria si s'inclouen dades personals (ReferenciaRatValidator)
    referencia_rat = schema.TextLine(
        title=_(u'Referència RAT / EIPD'),
        description=_(u"Codi del Registre d'Activitats de Tractament (i de "
                      u"l'Avaluació d'Impacte, si escau). Obligatori si "
                      u"s'inclouen dades personals."),
        required=False,
    )

    model_infraestructura = richtext(_(u'Model i infraestructura'))

    directives.widget('origen', SelectFieldWidget, prompt=True,
                      promptMessage=_(u'Trieu una opció'))
    origen = schema.Choice(
        title=_(u'Origen'),
        vocabulary='genweb6.leia.vocabularies.origens',
        required=False,
    )

    proveidor = schema.TextLine(
        title=_(u'Proveïdor'),
        description=_(u'Empresa o projecte que proporciona la solució, si no '
                      u'és un desenvolupament intern.'),
        required=False,
    )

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

    supervisio_humana = richtext(_(u'Supervisió humana'))

    nivell_risc = schema.Choice(
        title=_(u'Nivell de risc (RIA)'),
        vocabulary='genweb6.leia.vocabularies.nivells_risc',
        default='per_determinar',
        required=True,
    )

    avaluacio_riscos = richtext(_(u'Avaluació de riscos'))

    directives.widget('data_darrera_auditoria', DateFieldWidgetAmbId)
    data_darrera_auditoria = schema.Date(
        title=_(u'Data de darrera auditoria'),
        description=_(u'Última revisió ètica, tècnica o legal.'),
        required=False,
    )

    directives.widget('data_propera_auditoria', DateFieldWidgetAmbId)
    data_propera_auditoria = schema.Date(
        title=_(u'Data prevista de la propera auditoria'),
        required=False,
    )


# Camps no públics: només els veuen els que tenen el permís
# "genweb6.leia: View restricted fields" (Manager i els rols LEIA: Product
# Owner, Webmaster i Viewer).
CAMPS_RESTRINGITS = (
    'codi',
    'estat',
    'model_infraestructura',
    'unitat_funcional',
    'responsable_funcional',
    'responsable_tic',
    'acces',
    'integracions',
    'avaluacio_riscos',
    'origen',
    'proveidor',
    'data_darrera_auditoria',
    'data_propera_auditoria',
    'referencia_rat',
)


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


def rat_obligatoria(dades_personals, referencia_rat):
    """Si falta la referència RAT / EIPD: és obligatòria amb dades personals."""
    return dades_personals == 'si' and not (referencia_rat or u'').strip()


class ReferenciaRatValidator(validator.SimpleFieldValidator):
    """Error al mateix camp "Referència RAT / EIPD" (un invariant el
    mostraria a dalt de tot del formulari)."""

    def validate(self, value, force=False):
        validator.SimpleFieldValidator.validate(self, value, force=force)
        if rat_obligatoria(self._dades_personals(), value):
            raise Invalid(_(u"Cal indicar la referència RAT / EIPD si "
                            u"s'inclouen dades personals."))

    def _dades_personals(self):
        widgets = getattr(self.view, 'widgets', None)
        widget = widgets.get('dades_personals') if widgets is not None else None
        if widget is not None:
            value = widget.value  # llista de tokens del <select>
            return value[0] if value else None
        return getattr(self.context, 'dades_personals', None)


validator.WidgetValidatorDiscriminators(
    ReferenciaRatValidator, request=IGenweb6LeiaLayer,
    field=IRecurs['referencia_rat'])


# Files de la fitxa (després de "Data d'alta / Estat", "Descripció" i "Tipus"),
# en l'ordre del disseny.
FITXA_ROWS = (
    ('ambit', _(u"Àmbit d'aplicació")),
    ('url_acces', _(u"URL d'accés")),
    ('informacio_entrada', _(u"Informació d'entrada")),
    ('tractament_dades', _(u'Tractament de dades')),
    ('dades_personals', _(u"S'inclouen dades personals")),
    ('referencia_rat', _(u'Referència RAT / EIPD')),
    ('model_infraestructura', _(u'Model i infraestructura')),
    # Origen i proveïdor, en una sola fila
    ('origen', _(u'Origen / Proveïdor')),
    ('unitat_funcional', _(u'Unitat funcional')),
    ('responsable_funcional', _(u'Responsable funcional')),
    ('responsable_tic', _(u'Responsable TIC')),
    ('acces', _(u'Accés')),
    ('integracions', _(u"Integracions i ús d'eines (MCP o altres)")),
    ('supervisio_humana', _(u'Supervisió humana')),
    ('nivell_risc', _(u'Nivell de risc (RIA)')),
    ('avaluacio_riscos', _(u'Avaluació de riscos')),
    # Darrera auditoria i propera, en una sola fila
    ('data_darrera_auditoria', _(u'Auditoria')),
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

    def _translate(self, msg):
        return translate(msg, context=self.request)

    def origen(self):
        """«Contractat a un tercer (Microsoft)», o només una de les dues parts."""
        if not self.visible('origen'):
            return None
        origen = self._term_title('genweb6.leia.vocabularies.origens',
                                  self.context.origen)
        origen = self._translate(origen) if origen else None
        proveidor = (self.context.proveidor or u'').strip()
        if proveidor and not self.visible('proveidor'):
            proveidor = u''
        if origen and proveidor:
            return u'{} ({})'.format(origen, proveidor)
        return origen or proveidor or None

    def auditoria(self):
        """«12/03/2026 · Propera: 12/03/2027», o només una de les dues dates."""
        parts = []
        darrera = self.context.data_darrera_auditoria
        if isinstance(darrera, date) and self.visible('data_darrera_auditoria'):
            parts.append(darrera.strftime('%d/%m/%Y'))
        propera = self.context.data_propera_auditoria
        if isinstance(propera, date) and self.visible('data_propera_auditoria'):
            parts.append(self._translate(_(
                u'leia_propera_auditoria', default=u'Propera: ${data}',
                mapping={'data': propera.strftime('%d/%m/%Y')})))
        return u' · '.join(parts) or None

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
            elif name == 'ambit':
                kind, value = 'text', self._term_title(
                    'genweb6.leia.vocabularies.ambits', self.context.ambit)
            elif name == 'url_acces':
                value = self.context.url_acces
                # Dades d'abans de la validació: mai un enllaç no web
                kind = 'url' if value and es_url_web_segura(value) else 'text'
            elif name == 'referencia_rat':
                kind, value = 'text', self.context.referencia_rat
            elif name == 'origen':
                kind, value = 'text', self.origen()
            elif name == 'data_darrera_auditoria':
                kind, value = 'text', self.auditoria()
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
