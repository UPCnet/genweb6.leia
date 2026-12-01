# -*- coding: utf-8 -*-
from zope.interface import implementer
from zope.schema.interfaces import IVocabularyFactory
from zope.schema.vocabulary import SimpleTerm
from zope.schema.vocabulary import SimpleVocabulary

from genweb6.leia import _


# (token, títol). Per afegir valors nous, només cal ampliar aquestes llistes.
ESTATS = [
    ('desenvolupament', _(u'Desenvolupament')),
    ('produccio', _(u'Producció')),
]

TIPUS = [
    ('xatbot', _(u'Xatbot')),
    ('algorisme', _(u'Algorisme')),
    ('ia_generativa', _(u'IA generativa')),
    ('analitica_predictiva', _(u'Analítica predictiva')),
    ('visio_artificial', _(u'Visió artificial')),
    ('veu_llenguatge', _(u'Veu i llenguatge')),
    ('automatitzacio', _(u'Automatització')),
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
