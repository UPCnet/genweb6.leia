Changelog
=========


1.2 (unreleased)
----------------

- Nothing changed yet.


1.1 (2026-12-14)
----------------

* [ADD] Recurs: campos nuevos, campos restringidos a los roles LEIA y filtro por ámbito [Iago López]
  - Campos nuevos: àmbit d'aplicació, URL d'accés y supervisió humana
  (públicos); origen + proveïdor, data de darrera / propera auditoria y
  referència RAT / EIPD (restringidos). La referencia RAT es obligatoria
  si s'inclouen dades personals (error en el propio campo). La URL solo
  admite http/https.
  - CAMPS_RESTRINGITS: codi, estat, model_infraestructura, unitat_funcional,
  responsables, acces, integracions y avaluacio_riscos solo los ven
  Product Owner, Webmaster y Viewer LEIA (y Manager).
  - Ficha pública: la etiqueta es "Data d'alta" cuando el estado no se ve.
  - Catálogo: segunda fila de etiquetas para filtrar por ámbito; se quitan
  los filtros "Només els meus" y "Estat de publicació".
  - Regenerados cataleg.min.js y theme-leia.min.css; traducciones ca/es/en
  y tests.
* [FIX] Roles LEIA en Compartir solo visibles con el paquete instalado [Iago López]
  Las utilidades ISharingPageRole son globales (ZCML) y salían en la pestaña
  Compartir de cualquier site. required_interface depende ahora de la
  browserlayer IGenweb6LeiaLayer. Tests en test_sharing.py.

1.0 (2026-12-04)
----------------

- Initial release.
  [Iago López]
- [ADD] Tipus de contingut Catàleg (genweb6.leia.cataleg) i Recurs
  (genweb6.leia.recurs), amb la fitxa del recurs segons el Figma.
  [Iago López]
- [ADD] Vista del Catàleg segons el Figma: capçalera, introducció, cercador i
  filtre per tipus instantanis i paginació (10 per pàgina) al navegador.
  [Iago López]
- [ADD] Vocabularis: estat Producció, tipus del Figma i nivell de risc (RIA)
  com a selector.
  [Iago López]
- [ADD] El Catàleg apareix als menús de navegació i al mapa del lloc.
  [Iago López]
- [UPD] Accessibilitat (contrast AA, focus visible, regions aria-live) i
  adaptació a tauleta i mòbil de les vistes.
  [Iago López]
