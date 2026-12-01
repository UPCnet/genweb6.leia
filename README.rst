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


License
-------

The project is licensed under the GPLv2.
