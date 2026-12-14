# -*- coding: utf-8 -*-
from Acquisition import aq_base
from Products.CMFCore.utils import getToolByName
from Products.PluggableAuthService.interfaces.plugins import IUserEnumerationPlugin
from plone.app.vocabularies.principals import PrincipalsVocabulary
from zope.component.hooks import getSite
from zope.interface import implementer
from zope.schema.interfaces import IVocabularyFactory
from zope.schema.vocabulary import SimpleTerm
from zope.schema.vocabulary import SimpleVocabulary

from genweb6.leia import _

import logging

logger = logging.getLogger(__name__)


# (token, títol). Per afegir valors nous, només cal ampliar aquestes llistes.
ESTATS = [
    ('desenvolupament', _(u'Desenvolupament')),
    ('produccio', _(u'Producció')),
]

TIPUS = [
    ('xatbot', _(u'Xatbot')),
    ('aplicacio', _(u'Aplicació')),
    ('algorisme', _(u'Algorisme')),
    ('ia_generativa', _(u'IA generativa')),
    ('analitica_predictiva', _(u'Analítica predictiva')),
    ('visio_artificial', _(u'Visió artificial')),
    ('veu_llenguatge', _(u'Veu i llenguatge')),
    ('automatitzacio', _(u'Automatització')),
]

# Àmbit d'aplicació (filtre del catàleg)
AMBITS = [
    ('docencia', _(u'Docència')),
    ('recerca', _(u'Recerca')),
    ('gestio', _(u'Gestió / Administració')),
    ('atencio_estudiantat', _(u"Atenció a l'estudiantat")),
]

# Origen del recurs; el proveïdor concret va en un camp de text a part
ORIGENS = [
    ('intern', _(u'Desenvolupament intern (UPC)')),
    ('lliure', _(u'Programari lliure')),
    ('tercer', _(u'Contractat a un tercer')),
]

SI_NO = [
    ('si', _(u'Sí')),
    ('no', _(u'No')),
]

# Nivells de risc del Reglament d'IA (RIA) + pendent de classificar
NIVELLS_RISC = [
    ('per_determinar', _(u'Per determinar')),
    ('minim', _(u'Mínim')),
    ('limitat', _(u'Limitat')),
    ('alt', _(u'Alt')),
    ('inacceptable', _(u'Inacceptable')),
]


def _make_vocabulary(items):
    return SimpleVocabulary([
        SimpleTerm(value=token, token=token, title=title)
        for token, title in items
    ])


@implementer(IVocabularyFactory)
class EstatsVocabulary(object):

    def __call__(self, context):
        return _make_vocabulary(ESTATS)


EstatsVocabularyFactory = EstatsVocabulary()


@implementer(IVocabularyFactory)
class TipusVocabulary(object):

    def __call__(self, context):
        return _make_vocabulary(TIPUS)


TipusVocabularyFactory = TipusVocabulary()


@implementer(IVocabularyFactory)
class NivellsRiscVocabulary(object):

    def __call__(self, context):
        return _make_vocabulary(NIVELLS_RISC)


NivellsRiscVocabularyFactory = NivellsRiscVocabulary()


@implementer(IVocabularyFactory)
class AmbitsVocabulary(object):

    def __call__(self, context):
        return _make_vocabulary(AMBITS)


AmbitsVocabularyFactory = AmbitsVocabulary()


@implementer(IVocabularyFactory)
class OrigensVocabulary(object):

    def __call__(self, context):
        return _make_vocabulary(ORIGENS)


OrigensVocabularyFactory = OrigensVocabulary()


@implementer(IVocabularyFactory)
class SiNoVocabulary(object):

    def __call__(self, context):
        return _make_vocabulary(SI_NO)


SiNoVocabularyFactory = SiNoVocabulary()


USUARIS_VOCABULARY = 'genweb6.leia.vocabularies.usuaris'
USUARIS_MIN_CHARS = 3
USUARIS_MAX_RESULTS = 20


def _first(value):
    """Els atributs LDAP poden arribar com a llista."""
    if isinstance(value, (list, tuple)):
        return value[0] if value else u''
    return value or u''


def _info_fullname(info):
    return _first(info.get('fullname')) or _first(info.get('sn'))


def user_title(name, userid):
    return u'{} ({})'.format(name, userid) if name else userid


def user_fullname(acl_users, userid):
    """Nom complet d'un usuari, o None si no se'n troba.

    Les propietats de l'usuari (getProperty('fullname')) venen buides amb el
    mapatge LDAP de genweb, així que el nom es llegeix del registre que
    retorna enumerateUsers (atribut sn a l'LDAP UPC). La cerca per id no és
    exacta (cn=*id*): es filtra pel mateix id. Els plugins LDAP la desen a
    la seva cache (ZCacheable).
    """
    plugins = acl_users.plugins.listPlugins(IUserEnumerationPlugin)
    for plugin_id, plugin in plugins:
        try:
            results = plugin.enumerateUsers(id=userid) or ()
        except Exception:
            logger.exception('LEIA: error cercant l\'usuari %s a %s',
                             userid, plugin_id)
            continue
        for info in results:
            if (info.get('id') or u'').lower() == userid.lower():
                name = _info_fullname(info)
                if name:
                    return name
    user = acl_users.getUserById(userid)
    return (user and user.getProperty('fullname', None)) or None


class UsuarisPrincipalsVocabulary(PrincipalsVocabulary):
    """Els valors ja desats (fora dels resultats de la cerca) es mostren igual
    que a la cerca, "Nom (id)". El nom es llegeix de l'LDAP si l'usuari no
    en té a les propietats, perquè el widget no els mostri en blanc."""

    def _get_term_from_source(self, value=None, token=None):
        term = super(UsuarisPrincipalsVocabulary, self)._get_term_from_source(
            value=value, token=token)
        name = term.title if term.title != term.value else None
        name = name or user_fullname(self._acl_users, term.value)
        return self.createTerm(
            term.value, term.token, user_title(name, term.value))


@implementer(IVocabularyFactory)
class UsuarisVocabulary(object):
    """Usuaris (LDAP i locals) per als camps de responsables.

    Mateix plantejament que el vocabulari de grups de Coloq.ia
    (genweb6.core.controlpanels.coloqia):
    - Als plugins LDAP es cerca pel login (cn=*text*) i pel nom (sn=*text*).
      Si el text porta espais, també pel login amb punts (nom.cognom).
    - A la resta de plugins (usuaris locals de Plone), per login i fullname.
    - No es limita la cerca: s'ordena (exacte, comença per, conté) i després
      es talla a USUARIS_MAX_RESULTS.
    Sense text o amb menys de USUARIS_MIN_CHARS no es cerca res (evitem
    cn=* -> SIZELIMIT).

    Els valors ja desats es resolen amb getUserById (via PrincipalsVocabulary),
    de manera que la validació del Choice només accepta usuaris existents.
    """

    def search(self, acl_users, query):
        found = {}
        plugins = acl_users.plugins.listPlugins(IUserEnumerationPlugin)
        for plugin_id, plugin in plugins:
            if getattr(aq_base(plugin), '_getLDAPUserFolder', None) is not None:
                searches = [{'login': query}, {'sn': query}]
                if ' ' in query:
                    searches.append({'login': '.'.join(query.split())})
            else:
                searches = [{'login': query}, {'fullname': query}]
            for criteria in searches:
                try:
                    results = plugin.enumerateUsers(**criteria) or ()
                except Exception:
                    logger.exception(
                        'LEIA: error cercant usuaris a %s', plugin_id)
                    continue
                for info in results:
                    if info.get('id'):
                        found.setdefault(info['id'], info)
        return found

    def __call__(self, context, query=''):
        query = str(query or '').strip()
        terms = []
        if len(query) >= USUARIS_MIN_CHARS:
            acl_users = getToolByName(getSite(), 'acl_users')
            found = self.search(acl_users, query)
            q = query.lower()

            def rank(user_id):
                uid = user_id.lower()
                return (uid != q, not uid.startswith(q), uid)

            for user_id in sorted(found, key=rank)[:USUARIS_MAX_RESULTS]:
                title = user_title(_info_fullname(found[user_id]), user_id)
                terms.append(SimpleTerm(user_id, user_id, title))
        vocabulary = UsuarisPrincipalsVocabulary(terms)
        vocabulary.principal_source = 'user'
        return vocabulary


UsuarisVocabularyFactory = UsuarisVocabulary()
