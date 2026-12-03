# -*- coding: utf-8 -*-
from plone.app.testing import FunctionalTesting
from plone.app.testing import IntegrationTesting
from plone.app.testing import PLONE_FIXTURE
from plone.app.testing import PloneSandboxLayer
from plone.testing import z2

import genweb6.leia


class Genweb6LeiaLayer(PloneSandboxLayer):

    defaultBases = (PLONE_FIXTURE,)

    def setUpZope(self, app, configurationContext):
        # Load any other ZCML that is required for your tests.
        # The z3c.autoinclude feature is disabled in the Plone fixture base
        # layer.
        import plone.app.dexterity
        self.loadZCML(package=plone.app.dexterity)
        import plone.restapi
        self.loadZCML(package=plone.restapi)
        self.loadZCML(package=genweb6.leia)

    def setUpPloneSite(self, portal):
        # Només el perfil del paquet: les dependències (genweb6.core, theme,
        # upc) munten LDAP, temes, etc. i el codi de genweb6.leia no les
        # necessita per funcionar.
        portal.portal_setup.runAllImportStepsFromProfile(
            'profile-genweb6.leia:default', ignore_dependencies=True)
        # Com als llocs LEIA: català per defecte (els textos i vocabularis
        # es tradueixen segons l'idioma).
        portal.portal_registry['plone.default_language'] = 'ca'
        portal.portal_registry['plone.available_languages'] = ['ca']


GENWEB6_LEIA_FIXTURE = Genweb6LeiaLayer()


GENWEB6_LEIA_INTEGRATION_TESTING = IntegrationTesting(
    bases=(GENWEB6_LEIA_FIXTURE,),
    name='Genweb6LeiaLayer:IntegrationTesting',
)


GENWEB6_LEIA_FUNCTIONAL_TESTING = FunctionalTesting(
    bases=(GENWEB6_LEIA_FIXTURE,),
    name='Genweb6LeiaLayer:FunctionalTesting',
)


try:
    from plone.app.robotframework.testing import REMOTE_LIBRARY_BUNDLE_FIXTURE
except ImportError:  # plone.app.robotframework no és a la buildout
    REMOTE_LIBRARY_BUNDLE_FIXTURE = None

if REMOTE_LIBRARY_BUNDLE_FIXTURE is not None:
    GENWEB6_LEIA_ACCEPTANCE_TESTING = FunctionalTesting(
        bases=(
            GENWEB6_LEIA_FIXTURE,
            REMOTE_LIBRARY_BUNDLE_FIXTURE,
            z2.ZSERVER_FIXTURE,
        ),
        name='Genweb6LeiaLayer:AcceptanceTesting',
    )
