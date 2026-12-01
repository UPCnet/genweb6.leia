# -*- coding: utf-8 -*-
from Products.CMFPlone.utils import safe_text
from Products.Five.browser import BrowserView

from plone import api
from plone.dexterity.interfaces import IDexteritySchema
from plone.supermodel import model
from zope.component import getUtility
from zope.i18n import translate
from zope.schema.interfaces import IVocabularyFactory

from genweb6.leia import _

import re


class ICataleg(model.Schema, IDexteritySchema):
    """Catàleg que conté els recursos.

    El títol, la descripció i el text d'introducció venen dels behaviors
    plone.basic i plone.richtext.
    """


MONTHS = {
    'ca': ('gen', 'febr', 'març', 'abr', 'maig', 'juny',
           'jul', 'ag', 'set', 'oct', 'nov', 'des'),
    'es': ('ene', 'feb', 'mar', 'abr', 'may', 'jun',
           'jul', 'ago', 'sept', 'oct', 'nov', 'dic'),
    'en': ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
           'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'),
}

TAGS_RE = re.compile(r'<[^>]+>')
SPACES_RE = re.compile(r'\s+')


def html_to_text(value):
    """Text pla d'un RichTextValue (per a targetes i cerca)."""
    if value is None or not value.raw:
        return u''
    text = TAGS_RE.sub(u' ', safe_text(value.raw))
    text = text.replace(u'&nbsp;', u' ').replace(u'&amp;', u'&')
    return SPACES_RE.sub(u' ', text).strip()


class View(BrowserView):

    # Recursos per pàgina (2 columnes: 5 files). La paginació es fa al
    # navegador sobre els resultats ja filtrats (cataleg.js).
    page_size = 10

    def __init__(self, context, request):
        # Sense super(): la classe registrada per browser:page és una subclasse
        # generada i super() falla quan plone.reload recarrega aquest mòdul.
        BrowserView.__init__(self, context, request)
        self._recursos = None

    def _vocabulary(self, name):
        return getUtility(IVocabularyFactory, name)(self.context)

    def _term_title(self, vocabulary, value):
        if not value:
            return u''
        try:
            return translate(vocabulary.getTerm(value).title, context=self.request)
        except LookupError:
            return value

    def portal_url(self):
        return api.portal.get().absolute_url()

    def intro(self):
        text = getattr(self.context, 'text', None)
        if text is None or not text.raw or not text.raw.strip():
            return None
        return text.output_relative_to(self.context)

    def recursos(self):
        if self._recursos is not None:
            return self._recursos
        estats = self._vocabulary('genweb6.leia.vocabularies.estats')
        tipus = self._vocabulary('genweb6.leia.vocabularies.tipus')
        riscs = self._vocabulary('genweb6.leia.vocabularies.nivells_risc')
        brains = api.content.find(
            context=self.context,
            depth=1,
            portal_type='genweb6.leia.recurs',
            sort_on='getObjPositionInParent',
        )
        result = []
        for brain in brains:
            obj = brain.getObject()
            item = {
                'url': brain.getURL(),
                'codi': obj.codi or u'',
                'title': obj.title,
                'estat': self._term_title(estats, obj.estat),
                'tipus': obj.tipus or u'',
                'tipus_title': self._term_title(tipus, obj.tipus),
                'risc': self._term_title(riscs, obj.nivell_risc),
                'descripcio': html_to_text(obj.descripcio),
                'unitat': html_to_text(obj.unitat_funcional),
                'modified': brain.modified,
            }
            item['search'] = u' '.join([
                item['codi'], item['title'], item['estat'], item['tipus_title'],
                item['risc'], item['descripcio'], item['unitat'],
            ])
            result.append(item)
        self._recursos = result
        return result

    def tags(self):
        """Etiquetes de filtre: els termes del vocabulari de tipus."""
        return [
            {'token': term.token,
             'title': translate(term.title, context=self.request)}
            for term in self._vocabulary('genweb6.leia.vocabularies.tipus')
        ]

    def last_update(self):
        """Data de l'última modificació del catàleg o dels seus recursos."""
        dates = [self.context.modified()] + [r['modified'] for r in self.recursos()]
        last = max(dates)
        lang = api.portal.get_current_language()[:2]
        months = MONTHS.get(lang, MONTHS['ca'])
        return u'{} {} {}'.format(last.day(), months[last.month() - 1], last.year())

    def last_update_iso(self):
        dates = [self.context.modified()] + [r['modified'] for r in self.recursos()]
        return max(dates).ISO8601()

    def messages(self):
        """Textos del comptador i de l'estat buit, per al JS."""
        return {
            'all': translate(_(
                u"leia_cataleg_count_all",
                default=u"Mostrant els ${total} casos d'ús d'intel·ligència "
                        u"artificial registrats actualment a la universitat.",
                mapping={'total': u'{total}'}), context=self.request),
            'filtered': translate(_(
                u"leia_cataleg_count_filtered",
                default=u"Mostrant ${count} de ${total} casos d'ús.",
                mapping={'count': u'{count}', 'total': u'{total}'}),
                context=self.request),
            'page': translate(_(
                u"leia_cataleg_page",
                default=u"Pàgina ${page}",
                mapping={'page': u'{page}'}), context=self.request),
        }

    def count_message(self):
        return self.messages()['all'].replace(
            u'{total}', str(len(self.recursos())))
