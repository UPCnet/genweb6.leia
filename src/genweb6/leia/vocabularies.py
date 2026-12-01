# -*- coding: utf-8 -*-
from zope.interface import implementer
from zope.schema.interfaces import IVocabularyFactory
from zope.schema.vocabulary import SimpleTerm
from zope.schema.vocabulary import SimpleVocabulary

from genweb6.leia import _


# (token, títol). Per afegir valors nous, només cal ampliar aquestes llistes.
ESTATS = [
    ('desenvolupament', _(u'Desenvolupament')),
]

TIPUS = [
    ('xatbot', _(u'Xatbot')),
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
