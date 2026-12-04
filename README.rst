============
genweb6.leia
============

Genweb 6 LEIA package


Installation
------------

Install genweb6.leia by adding it to your buildout::

    [buildout]

    ...

    eggs =
        genweb6.leia


and then running ``bin/buildout``


Theme (Grunt)
-------------

Static resources live in ``src/genweb6/leia/theme`` and are published as
``++theme++genweb6.leia/...``:

- ``scss/``: SCSS sources (``theme.scss`` imports the partials).
- ``stylesheets/``: compiled CSS (``theme-leia.min.css`` is the bundle file).
- ``js/``: minified JS (``*.min.js``) generated from the sources mapped in
  ``Gruntfile.js`` (``uglify``).
- ``img/``: images, served as ``++theme++genweb6.leia/img/<name>``.

Usage::

    $ npm install
    $ npx grunt watch     # compass + concat + cssmin when a .scss changes
    $ npx grunt minify    # uglify of the JS sources
    $ npx grunt css       # one-shot CSS build


Tests
-----

The buildout ``bin/test`` only covers ``plone.app.portlets``, so the package
ships its own runner, ``runtests.py``. It reuses the ``sys.path`` of
``bin/instance`` and ``bin/test`` (no buildout run needed). Use the buildout's
Python (the shebang of ``bin/instance``)::

    $ cd genweb6.buildout
    $ <venv>/bin/python src/genweb6.leia/runtests.py              # all
    $ <venv>/bin/python src/genweb6.leia/runtests.py -t Recurs    # filter
    $ PYTHONWARNINGS=ignore <venv>/bin/python src/genweb6.leia/runtests.py

The test site only installs the ``genweb6.leia`` profile (without the
genweb6.core/theme/upc dependencies) and uses Catalan as default language.
LDAP is not available: ``tests/base.py`` has ``FakeLDAPPlugin`` to test the
user search against LDAP-shaped records.

- ``test_setup.py``: install/uninstall.
- ``test_vocabularies.py``: fixed vocabularies and the user search.
- ``test_recurs.py``: Recurs schema, widgets and view.
- ``test_cataleg.py``: Catàleg view.
- ``test_formulari.py``: add form with a browser (z3c.form).
- ``test_workflow.py``: LEIA roles, permissions and publication workflows.
- ``test_pendents.py``: "Pendents d'aprovació" screen (``@@leia-pendents``).
- ``test_upgrades.py``: migration of existing content to the workflows.
- ``test_camps_restringits.py``: LEIA Viewer role and non-public fields.

Every change to the package comes with its tests.


License
-------

The project is licensed under the GPLv2.
