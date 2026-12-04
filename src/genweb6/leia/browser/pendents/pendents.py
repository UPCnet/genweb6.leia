# -*- coding: utf-8 -*-
"""Pantalla "Pendents d'aprovació" (apartat 6 del pla de publicació).

Llista els recursos pendents que l'usuari pot aprovar i permet canviar-ne
l'estat des de la mateixa pàgina.
"""
from AccessControl import Unauthorized
from Products.CMFCore.utils import getToolByName
from Products.Five.browser import BrowserView
from Products.statusmessages.interfaces import IStatusMessage
from plone import api
from plone.protect import CheckAuthenticator
from zope.i18n import translate

from genweb6.leia import _
from genweb6.leia.permissions import REVIEW
from genweb6.leia.vocabularies import user_fullname

# Transicions que es poden fer des de la pantalla, en aquest ordre.
TRANSITIONS = ('publish', 'publishtointranet', 'reject')
# Transició que exigeix el motiu (es desa com a comentari del flux).
REJECT = 'reject'


class PendentsView(BrowserView):

    def __init__(self, context, request):
        BrowserView.__init__(self, context, request)
        self._pending = None

    def __call__(self):
        if not self.available():
            raise Unauthorized('genweb6.leia: cal ser Webmaster LEIA')
        if self.request.method == 'POST' and self.request.form.get('leia.transition'):
            self.change_state()
            self.request.response.redirect(self.url())
            return u''
        return self.index()

    def url(self):
        return self.context.absolute_url() + '/@@leia-pendents'

    def _find(self, **query):
        return api.content.find(context=self.context, **query)

    def available(self):
        """Si l'usuari pot aprovar en algun catàleg d'aquest portal (el rol
        pot ser de tot el portal o només d'alguns catàlegs)."""
        if api.user.is_anonymous():
            return False
        if api.user.has_permission(REVIEW, obj=self.context):
            return True
        return any(
            api.user.has_permission(REVIEW, obj=brain.getObject())
            for brain in self._find(portal_type='genweb6.leia.cataleg'))

    def _transitions(self, obj):
        wf_tool = getToolByName(self.context, 'portal_workflow')
        available = {t['id']: t for t in wf_tool.getTransitionsFor(obj)}
        return [
            {'id': tid,
             'title': translate(available[tid]['title'], domain='plone',
                                context=self.request)}
            for tid in TRANSITIONS if tid in available
        ]

    def pending(self):
        """Recursos pendents que l'usuari pot aprovar, el més antic primer."""
        if self._pending is not None:
            return self._pending
        acl_users = getToolByName(self.context, 'acl_users')
        names = {}
        items = []
        brains = self._find(portal_type='genweb6.leia.recurs',
                            review_state='pending', sort_on='modified')
        for brain in brains:
            obj = brain.getObject()
            transitions = self._transitions(obj)
            if not transitions:
                continue  # Webmaster d'un altre catàleg
            creator = obj.Creator()
            if creator not in names:
                names[creator] = user_fullname(acl_users, creator) or creator
            cataleg = obj.aq_parent
            item = {
                'uid': brain.UID,
                'url': brain.getURL(),
                'codi': obj.codi or u'',
                'title': obj.title,
                'cataleg': cataleg.Title(),
                'cataleg_url': cataleg.absolute_url(),
                'autor': names[creator],
                'transitions': transitions,
            }
            item['search'] = u' '.join(
                [item['codi'], item['title'], item['cataleg'], item['autor'], creator])
            items.append(item)
        self._pending = items
        return items

    def change_state(self):
        CheckAuthenticator(self.request)
        form = self.request.form
        messages = IStatusMessage(self.request)
        transition = form.get('leia.transition')
        comment = (form.get('leia.comment') or u'').strip()
        try:
            obj = api.content.get(UID=form.get('leia.uid'))
        except Unauthorized:  # recurs d'un catàleg que no pot veure
            obj = None
        if obj is None:
            messages.add(_(u"No s'ha trobat el recurs."), 'error')
            return
        if transition not in [t['id'] for t in self._transitions(obj)]:
            messages.add(_(u"No es pot fer aquest canvi d'estat."), 'error')
            return
        if transition == REJECT and not comment:
            messages.add(_(u'Cal indicar el motiu per retornar el recurs.'), 'error')
            return
        api.content.transition(obj=obj, transition=transition, comment=comment)
        state = api.content.get_state(obj)
        wf_tool = getToolByName(self.context, 'portal_workflow')
        title = wf_tool.getTitleForStateOnType(state, obj.portal_type)
        messages.add(_(u'leia_pendents_canviat',
                       default=u'«${title}»: ara és «${state}».',
                       mapping={'title': obj.title,
                                'state': translate(title, domain='plone',
                                                   context=self.request)}),
                     'info')

    def authenticator(self):
        return self.context.restrictedTraverse('@@authenticator').authenticator()

    def portal_url(self):
        return api.portal.get().absolute_url()
