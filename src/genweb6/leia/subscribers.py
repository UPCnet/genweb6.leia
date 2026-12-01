# -*- coding: utf-8 -*-
from datetime import datetime

# Últim estat per al qual s'ha registrat data_estat. Atribut intern (no és
# camp del schema) que permet detectar el canvi d'estat sigui quin sigui
# l'origen de la modificació (formulari, restapi, scripts...).
ESTAT_REGISTRAT = '_leia_estat_registrat'


def update_data_estat(obj, event):
    """Actualitza data_estat quan el recurs es crea o canvia d'estat."""
    estat = getattr(obj, 'estat', None)
    if getattr(obj, ESTAT_REGISTRAT, None) == estat and obj.data_estat:
        return
    obj.data_estat = datetime.now()
    setattr(obj, ESTAT_REGISTRAT, estat)
