# -*- coding: utf-8 -*-
"""Executa els tests de genweb6.leia dins de genweb6.buildout.

El bin/test de la buildout només porta plone.app.portlets, i tornar a passar
buildout per afegir-hi aquest paquet no sempre és possible. Aquest script
combina el sys.path de bin/instance (eggs del lloc + src/) amb el de bin/test
(zope.testrunner, plone.app.testing) i llança zope.testrunner sobre el paquet.

Ús (des de qualsevol directori):

    <venv>/bin/python src/genweb6.leia/runtests.py              # tots
    <venv>/bin/python src/genweb6.leia/runtests.py -t Recurs    # filtre
    <venv>/bin/python src/genweb6.leia/runtests.py -t test_data_alta

On <venv> és el Python de la buildout (el del shebang de bin/instance).
La ruta de la buildout es dedueix (../..) o es pot forçar amb
GENWEB6_BUILDOUT=/ruta/genweb6.buildout.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BUILDOUT = os.environ.get(
    'GENWEB6_BUILDOUT', os.path.dirname(os.path.dirname(HERE)))
PATH_RE = re.compile(r"^\s+'([^']+)',?$", re.M)


def script_paths(name):
    with open(os.path.join(BUILDOUT, 'bin', name)) as script:
        block = script.read().split('sys.path[0:0] = [', 1)[1].split(']', 1)[0]
    return PATH_RE.findall(block)


def main():
    paths = []
    for name in ('test', 'instance'):
        for path in script_paths(name):
            if path not in paths:
                paths.append(path)
    sys.path[0:0] = paths

    import zope.testrunner
    defaults = ['--exit-with-status', '--auto-color', '--auto-progress',
                '--ndiff', '--test-path', os.path.join(HERE, 'src'),
                '-s', 'genweb6.leia']
    return zope.testrunner.run(defaults + sys.argv[1:])


if __name__ == '__main__':
    sys.exit(main())
