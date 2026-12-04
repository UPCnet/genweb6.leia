# LEIA: flujo de publicación de recursos y roles

**Estado:** propuesta para validar. Nada de esto está implementado todavía.
**Fecha:** 2 de diciembre de 2026

## 1. Objetivo

Que el registro de casos de uso de IA lo alimenten varias personas, pero que nada
se haga público sin que antes lo apruebe alguien responsable. Para ello proponemos:

- un **flujo de publicación** para los recursos (borrador → pendiente de aprobación → publicado),
- **uno o dos roles nuevos** para quien redacta y quien aprueba,
- **avisos por correo** en cada paso,
- una **pantalla de aprobación** para revisar y publicar rápido lo pendiente.

Al final del documento (apartado 9) están las **decisiones que necesitamos que nos
confirméis**. Para cada una indicamos qué recomendamos.

## 2. Roles

| Puede…                                         | Product Owner LEIA | Webmaster LEIA |
|------------------------------------------------|:-----------:|:--------------:|
| Crear y editar recursos                        | Sí          | Sí             |
| Enviar un recurso a aprobación                 | Sí          | Sí             |
| Aprobar y publicar recursos                    | No          | Sí             |
| Devolver un recurso a borrador (con motivo)    | No          | Sí             |
| Crear y editar catálogos                       | No ¹         | Sí             |
| Ver la pantalla de pendientes de aprobación    | No          | Sí             |
| Ver catálogos de otros que no están publicados | No          | Sí             |

¹ Pendiente de confirmar (decisión D3).

**Viewer LEIA.** Un tercer rol, sin permisos de gestión: no crea, no edita, no aprueba y
no ve borradores. Lo único que añade es ver los **campos no públicos** de los recursos
publicados (la lista nos la pasaréis). Esos campos solo los ven los tres roles LEIA.

**¿Uno o dos roles?** Planteamos dos porque separa claramente quién redacta de quién
aprueba. La alternativa con un solo rol nuevo (solo *Product Owner LEIA*) es dejar la
aprobación al *WebMaster* de genweb que ya existe en el sitio. Es más simple, pero
mezcla la gestión del portal con la validación de los casos de uso (decisión D1).

Los roles se asignarían a **grupos** (por ejemplo `leia-product-owners` y `leia-webmasters`),
no a personas una a una. Así dar de alta o de baja a alguien es solo cambiar el grupo.

**Dónde se asignan (decidido):** a nivel de **portal** o de **catálogo**, según convenga
en cada caso:

- **A nivel de portal**, la persona o el grupo tiene el rol en todos los catálogos.
- **A nivel de catálogo**, solo en ese catálogo. Sirve para que equipos distintos
  gestionen catálogos distintos.

Se pueden combinar: por ejemplo, unos Webmaster LEIA para todo el portal y Product Owner LEIA
distintos en cada catálogo. Se asignan desde la pestaña *Compartir* del portal o del
catálogo.

## 3. Flujo de publicación de los recursos

```mermaid
stateDiagram-v2
    [*] --> Borrador
    Borrador --> Pendiente: Enviar a aprobación (Product Owner)
    Pendiente --> Publicado: Aprobar como público (Webmaster)
    Pendiente --> Intranet: Aprobar solo para la UPC (Webmaster)
    Pendiente --> Borrador: Devolver con motivo (Webmaster)
    Publicado --> Intranet: Restringir a la UPC (Webmaster)
    Intranet --> Publicado: Hacer público (Webmaster)
    Publicado --> Borrador: Retirar (Webmaster)
    Intranet --> Borrador: Retirar (Webmaster)
```

| Estado                     | Quién lo ve                                          | Quién puede editarlo     |
|----------------------------|------------------------------------------------------|--------------------------|
| **Borrador**               | Su autor y los Webmaster LEIA                        | Su autor y Webmaster     |
| **Pendiente de aprobación** | Su autor y los Webmaster LEIA                        | Solo Webmaster ²          |
| **Publicado**              | Todo el mundo                                        | Webmaster                |
| **Intranet**               | Solo usuarios UPC identificados                      | Webmaster                |

² Mientras está pendiente, el autor no lo puede modificar. Así lo que se aprueba es
exactamente lo que se envió. Si necesita cambiarlo, el Webmaster lo devuelve a borrador.

**Publicado e Intranet (decidido):** son los dos estados posibles después de validar.
Quien aprueba elige uno de los dos al aprobar, y luego puede pasar de uno a otro sin
volver a la aprobación.

genweb ya tiene un flujo muy parecido (`genweb_review`, con estados Esborrany, Pendent,
Intranet y Publicat). Lo usaríamos como base para no inventar uno nuevo.

**Ojo con el nombre "Estat"**: la ficha ya tiene un campo *Estat* (Desenvolupament /
Producció) que describe el ciclo de vida de la solución, no su publicación. Para no
confundirlos, en pantalla llamaríamos al nuevo **"Estat de publicació"**.

## 4. Catálogos

- Los catálogos los crean y gestionan los Webmaster LEIA.
- Un catálogo **no publicado** solo lo ven los Webmaster LEIA y su autor. Un Product Owner LEIA
  no ve los catálogos de otros hasta que están publicados.
- Para los catálogos basta un flujo sencillo: **Borrador → Publicado o Intranet**, sin
  aprobación. Quien los gestiona ya es quien aprueba.
- Un catálogo en Intranet solo lo ven los usuarios UPC identificados, aunque contenga
  recursos publicados. Lo que no se ve es el catálogo entero.
- Cada catálogo tendría un campo nuevo: **"Correu de notificació"**. Es la dirección o
  lista de correo que recibe los avisos de los recursos de ese catálogo (ver apartado 5).

## 5. Avisos por correo

| Cuándo                                  | A quién                                                     | Contenido                                        |
|-----------------------------------------|-------------------------------------------------------------|--------------------------------------------------|
| Un recurso se envía a aprobación        | Los Webmaster LEIA **de ese catálogo** ³ y/o el correo del catálogo (D4) | Título, catálogo, autor y enlace a la ficha      |
| Un recurso se aprueba (Publicado o Intranet) | Su autor (D5)                                          | Que ya está publicado y con qué visibilidad, con el enlace |
| Un recurso se devuelve a borrador       | Su autor                                                    | El motivo indicado por el Webmaster y el enlace  |

³ Los que tienen el rol en ese catálogo, asignado en el propio catálogo o heredado del
portal (D8). Un Webmaster de otro catálogo no recibe el aviso.

Los textos de los correos irían en catalán (y en castellano o inglés según el idioma
del usuario, si se quiere).

## 6. Pantalla "Pendents d'aprovació"

Página solo para Webmaster LEIA, accesible desde el menú de usuario. Lista **todos los
recursos pendientes de todos los catálogos** con:

- código, nombre, catálogo, autor y fecha de envío;
- enlace a la ficha para revisarla;
- **Aprobar como público**, **Aprobar para la intranet** y **Devolver** (con un campo
  para el motivo) en cada fila;
- **aprobar varios a la vez** marcando casillas;
- un contador en el menú ("3 pendents") para saber de un vistazo si hay trabajo.

## 7. Cambios en la vista del catálogo

Ahora el catálogo muestra a cada persona los recursos que tiene permiso para ver. Con
el flujo nuevo, un Product Owner vería también sus borradores, y un Webmaster todos los
pendientes. Proponemos (decisión D6):

- Para el público: sin cambios, solo los publicados.
- Para Product Owner y Webmaster LEIA: en las tarjetas que **no sean públicas**, una etiqueta
  visible con su estado ("Esborrany", "Pendent d'aprovació", "Intranet").
- Para Product Owner y Webmaster LEIA: un filtro extra **"Només els meus"** y otro por estado de
  publicación, junto a los filtros por tipo que ya existen.

## 8. "Els meus continguts" (opcional)

Si los Product Owner van a trabajar en varios catálogos, puede ser útil una página
**"Els meus recursos i catàlegs"** en su menú de usuario. Listaría lo que han creado,
con su estado y con acceso directo a editar. Es opcional: con el filtro "Només els meus"
del apartado 7 puede ser suficiente (decisión D7).

## 9. Decisiones

### Ya decididas

| #  | Pregunta                                                         | Decisión                                                                                       |
|----|------------------------------------------------------------------|------------------------------------------------------------------------------------------------|
| D2 | "Publicado / Intranet": ¿un estado o dos?                        | **Dos estados** posibles tras la validación: Publicado (público) e Intranet (usuarios UPC).    |
| D8 | ¿Los roles se dan para todo el portal o por catálogo?            | **Ambas opciones**: se pueden asignar a nivel de portal o de catálogo, y combinarse.           |

### Pendientes

| #  | Pregunta                                                                                         | Nuestra recomendación                                                                                   |
|----|--------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------|
| D1 | ¿Dos roles nuevos (Product Owner y Webmaster LEIA) o uno solo, con la aprobación a cargo del WebMaster de genweb? | **Dos roles.** Separa redactar de aprobar sin dar permisos de gestión de todo el portal.                |
| D3 | ¿Puede un Product Owner LEIA crear catálogos, o solo los Webmaster?                                     | **Solo Webmaster.** El Product Owner trabaja dentro de catálogos ya creados.                                   |
| D4 | El aviso de "pendiente de aprobación": ¿a todos los Webmaster LEIA, al correo del catálogo, o a ambos? | **Al correo del catálogo si está informado; si no, a los Webmaster LEIA de ese catálogo.** Evita avisos duplicados. |
| D5 | ¿Avisamos al autor cuando se publica su recurso?                                                 | **Sí.** Es un correo breve y cierra el circuito; si no, el autor tiene que ir a mirarlo.                |
| D6 | En el catálogo, ¿marcamos el estado de publicación solo a Product Owner y Webmaster LEIA?                | **Sí**, y el público no ve nada distinto.                                                               |
| D7 | ¿Hace falta la página "Els meus continguts", o basta con el filtro "Només els meus"?              | Empezar con **el filtro** y añadir la página solo si se echa en falta.                                  |
| D9 | La ficha muestra "Data d'alta". ¿Debe ser la fecha de **aprobación** (p. ej. "Aprovat 15/07/2026" en el Figma)? | **Duda abierta.** Posiblemente sí, porque encaja con el Figma y con el nuevo flujo. Hoy se muestra la fecha del último cambio del campo *Estat* (Desenvolupament / Producció). |

## 10. Fases propuestas

1. **Roles y flujo de publicación** de recursos y catálogos (apartados 2, 3 y 4).
2. **Avisos por correo** (apartado 5).
3. **Pantalla de pendientes** (apartado 6).
4. **Cambios en la vista del catálogo** y, si se decide, "Els meus continguts" (apartados 7 y 8).

Cada fase se puede validar por separado en el entorno de pruebas.

---

## Anexo técnico (para el equipo de desarrollo)

- **Roles:** `LEIA Product Owner` y `LEIA Webmaster`, declarados en `rolemap.xml` como en
  genweb6.tfemarket. Se registran en la pestaña *Compartir* (`plone.app.workflow`,
  utilidad `ILocalRole`) para darlos por catálogo (D8). A nivel de portal se dan como
  rol global del grupo o como rol local en la raíz de navegación del idioma.
  Asignación a los grupos `leia-product-owners` y `leia-webmasters`.
- **LEIA Viewer:** permiso `genweb6.leia: View restricted fields` (Manager y los tres
  roles LEIA). Los campos van en `CAMPS_RESTRINGITS` de `recurs.py`: `read_permission`
  los oculta en formularios y REST API, y la ficha y el catálogo los filtran.
- **Destinatarios con roles locales (D8):** "los Webmaster LEIA" de un recurso son los
  que tienen el rol en su catálogo, sea local o heredado del portal. Se calculan con
  `api.user.get_users` + `api.user.get_roles(user=…, obj=catalogo)`, no solo con los
  roles globales.
- **Permisos de alta:** permisos propios `genweb6.leia: Add Cataleg` / `Add Recurs` en
  los `add_permission` de las FTI (hoy usan `cmf.AddPortalContent`).
- **Flujos:** `leia_recurs_workflow` a partir de `genweb_review`, con los estados
  `esborrany`, `pending`, `published` e `intranet` (D2). Las transiciones de aprobación
  son dos, `publish` e `publishtointranet`, y entre `published` e `intranet` hay paso
  directo en los dos sentidos. Las guardas se ponen sobre los roles LEIA en lugar de
  Reviewer/Editor. `intranet` da *View* a `Authenticated` y no a `Anonymous`.
  `leia_cataleg_workflow` va de `esborrany` a `published` o a `intranet`. En `pending`,
  el Owner pierde *Modify portal content*.
- **Correo:** subscriber de `IAfterTransitionEvent` sobre `IRecurs`, que envía con
  `api.portal.send_email`. Los destinatarios salen del campo nuevo
  `correu_notificacio` del catálogo y/o de los usuarios con rol `LEIA Webmaster`. El
  motivo de "Devolver" se toma del comentario de la transición.
- **Pantalla de pendientes:** vista `@@leia-pendents` en la raíz de navegación,
  protegida con un permiso `genweb6.leia: Review`. Consulta el catálogo con
  `portal_type='genweb6.leia.recurs'` y `review_state='pending'`. Como el rol puede
  ser solo de algunos catálogos (D8), se filtran los resultados a los que el usuario
  puede aprobar (`checkPermission` sobre cada recurso). Así un Webmaster de un catálogo
  no ve los pendientes de otros. Las acciones
  masivas usan `api.content.transition`, con token CSRF. El contador del menú es una
  acción de usuario con `available_expr`.
- **Vista del catálogo:** añadir `review_state` a cada tarjeta y a `data-search` /
  atributos de filtro. Los filtros nuevos funcionan en el navegador, igual que los de
  tipo. Solo se pintan si el usuario tiene el rol.
- **Data d'alta (D9):** guardar la fecha de la transición `publish`, o leerla del
  historial del workflow, en lugar de `data_estat`.
- **Migración:** los recursos existentes pasan a `published` (o al estado que se
  acuerde) con un upgrade step. El catálogo de pruebas actual se puede recrear.
