---
name: CASAMBI — Informes de redes
description: Monitor y generador de informes de redes Casambi para el equipo de Impelsa, con el aspecto claro del catálogo de Impelsa.
colors:
  fondo: "#FAF7F2"
  superficie: "#FFFFFF"
  riel: "#FFFFFF"
  elevada: "#F4EFE7"
  linea: "#ECE4D8"
  linea-viva: "#CFC4B3"
  texto: "#002145"
  texto-hover: "#0B3566"
  texto-2: "#4E5D70"
  texto-3: "#6E6759"
  acento: "#29ABE2"
  acento-tinta: "#1170A0"
  acento-fondo: "#E3F4FC"
  actuar: "#C62D2D"
  actuar-fondo: "#FBEDEC"
  actuar-tinta: "#8E1F1F"
  revisar: "#9A6200"
  revisar-fondo: "#FAF1E0"
  revisar-tinta: "#6B4500"
  sin-lectura: "#8C8478"
  neutro-fondo: "rgba(0, 33, 69, .05)"
  cat-luminaria: "#2E75B6"
  cat-sensor: "#3F8F4E"
  cat-pulsador: "#C9662A"
  cat-gateway: "#7A4FD0"
  cat-grupo: "#5468C4"
  cat-escena: "#1F8A9A"
  cob-pared: "#C00000"
  cob-nodo: "#00B0F0"
typography:
  display:
    fontFamily: "'Lexend Deca', -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif"
    fontSize: "32px"
    fontWeight: 600
    lineHeight: 1.2
    letterSpacing: "-0.015em"
  headline:
    fontFamily: "'Lexend Deca', -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif"
    fontSize: "26px"
    fontWeight: 650
    lineHeight: 1.25
    letterSpacing: "-0.015em"
  figure:
    fontFamily: "'Lexend Deca', -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif"
    fontSize: "28px"
    fontWeight: 650
    lineHeight: 1.1
    letterSpacing: "-0.015em"
    fontFeature: "tnum"
  title:
    fontFamily: "'Lexend Deca', -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif"
    fontSize: "18px"
    fontWeight: 600
    lineHeight: 1.25
    letterSpacing: "-0.015em"
  section:
    fontFamily: "'Lexend Deca', -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif"
    fontSize: "15px"
    fontWeight: 600
    lineHeight: 1.45
  body:
    fontFamily: "-apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI', 'Helvetica Neue', Arial, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.45
  table:
    fontFamily: "-apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI', 'Helvetica Neue', Arial, sans-serif"
    fontSize: "13.5px"
    fontWeight: 400
    lineHeight: 1.45
  label:
    fontFamily: "-apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI', 'Helvetica Neue', Arial, sans-serif"
    fontSize: "12px"
    fontWeight: 600
    lineHeight: 1.45
  mono:
    fontFamily: "'SF Mono', ui-monospace, Menlo, Consolas, monospace"
    fontSize: "12px"
    fontWeight: 400
rounded:
  sm: "4px"
  md: "8px"
  chip: "12px"
  ficha: "16px"
  full: "999px"
spacing:
  xs: "8px"
  sm: "12px"
  md: "16px"
  lg: "26px"
  xl: "34px"
components:
  button-primary:
    backgroundColor: "{colors.texto}"
    textColor: "{colors.superficie}"
    typography: "{typography.table}"
    rounded: "{rounded.md}"
    padding: "8px 15px"
  button-primary-hover:
    backgroundColor: "{colors.texto-hover}"
  button-outline:
    backgroundColor: "{colors.superficie}"
    textColor: "{colors.texto}"
    rounded: "{rounded.md}"
    padding: "8px 15px"
  button-outline-hover:
    backgroundColor: "{colors.elevada}"
  button-danger:
    backgroundColor: "{colors.superficie}"
    textColor: "{colors.actuar}"
    rounded: "{rounded.md}"
    padding: "8px 15px"
  filtro-estado:
    backgroundColor: "{colors.superficie}"
    textColor: "{colors.texto}"
    rounded: "{rounded.full}"
    padding: "0 15px"
    height: "36px"
  filtro-estado-elegido:
    backgroundColor: "{colors.texto}"
    textColor: "{colors.superficie}"
  ficha:
    backgroundColor: "{colors.superficie}"
    textColor: "{colors.texto}"
    rounded: "{rounded.ficha}"
    padding: "18px 20px 16px"
  input-field:
    backgroundColor: "{colors.superficie}"
    textColor: "{colors.texto}"
    rounded: "{rounded.sm}"
    padding: "5px 8px"
  table-search:
    backgroundColor: "{colors.superficie}"
    textColor: "{colors.texto}"
    rounded: "{rounded.md}"
    padding: "8px 12px"
  portada-busqueda:
    backgroundColor: "{colors.superficie}"
    textColor: "{colors.texto}"
    rounded: "{rounded.full}"
    padding: "8px 12px 8px 16px"
    width: "300px"
  nav-link:
    backgroundColor: "{colors.riel}"
    textColor: "{colors.texto-2}"
    typography: "{typography.table}"
    padding: "7px 18px"
  nav-link-active:
    backgroundColor: "{colors.elevada}"
    textColor: "{colors.texto}"
  tab:
    backgroundColor: "transparent"
    textColor: "{colors.texto-2}"
    padding: "10px 14px 11px"
  tab-active:
    textColor: "{colors.texto}"
  chip-estado:
    backgroundColor: "{colors.neutro-fondo}"
    textColor: "{colors.texto}"
    typography: "{typography.label}"
    rounded: "{rounded.chip}"
    padding: "1px 9px 1px 7px"
  chip-estado-actuar:
    backgroundColor: "{colors.actuar-fondo}"
    textColor: "{colors.actuar}"
  chip-estado-revisar:
    backgroundColor: "{colors.revisar-fondo}"
    textColor: "{colors.revisar}"
  chip-estado-sin-lectura:
    backgroundColor: "transparent"
    textColor: "{colors.texto-2}"
  kpi-cell:
    backgroundColor: "{colors.fondo}"
    textColor: "{colors.texto}"
    typography: "{typography.figure}"
    padding: "14px 16px"
---

# Design System: CASAMBI — Informes de redes

## Overview

**Creative North Star: "Ficha de catálogo"**

Cada red se enseña como Impelsa enseña un producto en su propio catálogo Casambi: una hoja blanca con el estado en su primera línea, el nombre, y la cadena Nube → Gateway → Malla como línea de especificación. El mundo es el de impelsa.com: claro y sin carga, un blanco roto cálido de fondo, paneles blancos con filetes cálidos y esquinas amplias, tinta en el azul marino de Impelsa y el celeste de la marca reservado a lo que es identidad o selección. El único logotipo es el de Impelsa, en azul marino, a la cabeza del riel.

Es una herramienta de técnicos, densa y escaneable en portátil, iPad, teléfono y pantalla de pared. La jerarquía sale del tamaño, el peso y el tono de la tinta, no de cajas de colores. El estado tiene su propia paleta, aparte de la marca, y en ella el color es el tercer canal: cada estado es una marca dibujada y una palabra. «Bien» no lleva color; se lee en azul marino y en silencio. El rojo queda para lo que obliga a moverse, y una pasarela móvil apagada o una red sin gateway se leen en gris.

Rechazos confirmados por el usuario (2026-12-19): el mundo oscuro de Casambi, el logotipo y el degradado de Casambi en la interfaz, y el tablero de tarjetas KPI rellenas de color.

**Key Characteristics:**
- Fondo blanco roto cálido con paneles y fichas blancas, filetes cálidos de 1 px y esquinas de 16 px en las fichas.
- Tinta azul marino de Impelsa; secundarios en gris azulado y gris cálido.
- Celeste solo en identidad y selección: la red elegida del riel, la barra de progreso, la selección de texto.
- Estados con marca dibujada + palabra: lleno = actuar, medio = revisar, aro = en línea, raya = nada que vigilar, aro discontinuo = no se pudo leer.
- Lexend Deca en titulares y cifras; la pila del sistema en texto y tablas.
- La cadena Nube · Gateway · Malla como firma, dibujada en SVG en cada ficha y cada fila.

## Colors

Un fondo cálido casi blanco con tinta azul marino, un celeste de marca muy escaso y una paleta de estado separada en la que solo el rojo exige actuar.

### Primary
- **Azul marino Impelsa** (`texto`): la tinta de todo: texto principal, titulares, cifras, la marca «en línea», los enlaces de la cadena. Como relleno es el botón primario y la pastilla de filtro elegida; al pasar sobre el botón, `texto-hover`.
- **Celeste Impelsa** (`acento`): identidad, nunca texto. El trazo de 2 px bajo el nombre de la red elegida en el riel, el relleno de la barra de progreso de la pantalla de carga y, al 28 %, la selección de texto. `acento-fondo` es el tinte de la fila cambiada en la portada y de la fila resaltada desde un plano.
- **Celeste para leer** (`acento-tinta`): el celeste oscurecido cuando tiene que leerse o verse como contorno: el foco (2 px, separado 2 px), el cursor de texto y todo lo que marca «cambió desde la lectura anterior» (etiqueta con borde, línea de cambio, borde de la ficha cambiada).

### Secondary
- **Rojo Actuar** (`actuar`): la marca llena, la palabra «Actuar», «redes para actuar» en el titular, el gateway fijo caído, cifras sobre umbral grave, el botón de borrar y el borde de un campo que no se pudo guardar. Sobre fondo, `actuar-fondo`; en bandas y veredictos de fallo, el texto en `actuar-tinta`.
- **Ámbar Revisar** (`revisar`): la marca medio llena, «Revisar», caídas parciales, la edad de una lectura caducada, «la última no respondió». Oscurecido para leerse como texto. `revisar-fondo` y `revisar-tinta` para bandas de aviso.

### Tertiary
- **Tonos de categoría** (`cat-luminaria`, `cat-sensor`, `cat-pulsador`, `cat-gateway`, `cat-grupo`, `cat-escena`): azul, verde, cobre, violeta, añil y turquesa de tono medio. Son etiquetas, no juicios: la muestra cuadrada de 8 px de cada celda KPI y la de 7 px de la píldora de categoría.
- **Cobertura** (`cob-pared`, `cob-nodo`): paredes y nodos propuestos del Simulador de Cobertura, solo sobre el plano; reproducen `COLOR_COB_*` del Excel.

### Neutral
- **Blanco roto** (`fondo`): fondo de la página, de las celdas KPI, del filtro del riel y de las cabeceras de tabla fijas.
- **Blanco** (`superficie`, `riel`): riel lateral, barra superior plegada, fichas, paneles, tablas y campos.
- **Crema** (`elevada`): hover del riel, de botones, pastillas y filas; red elegida; globo de la gráfica.
- **Filete cálido** (`linea`): divisorias de 1 px de filas, fichas, paneles y riel.
- **Filete vivo** (`linea-viva`): bordes de campos, botones y pastillas, y el pie de las cabeceras de tabla.
- **Gris azulado** (`texto-2`) y **gris cálido** (`texto-3`): meta, rótulos, cabeceras de columna, pistas; el cálido es el más callado y también el texto de «sin lectura».
- **Gris sin lectura** (`sin-lectura`): marcas y trazos de lo que no hay que vigilar o no se pudo leer. Solo para trazos; el texto de ese estado va en `texto-3`.
- **Tinte neutro** (`neutro-fondo`): azul marino al 5 %, fondo de chips de estado, píldoras y bandas neutras.

### Named Rules
**La regla del celeste que no juzga.** El celeste es identidad y selección: red elegida, barra de progreso, selección y, oscurecido, foco y «cambió». Nunca un estado, una cifra ni una serie de datos que se compare con un estado.

**La regla del rojo que obliga.** El rojo de estado significa «actuar ahora» (o borrar, o un guardado que falló). Una lectura que no se pudo hacer (un 429) es un aro gris discontinuo, nunca rojo.

**La regla del gris que tranquiliza.** Gris es «nada que vigilar» o «no sabemos». Pasarela móvil apagada, red sin gateway y red vacía son grises; solo un gateway fijo caído es rojo.

**La regla de «bien» en azul marino.** Lo sano no lleva color de estado: se lee en la tinta y en silencio. El verde no es un estado en este mundo.

**La regla del Excel aparte.** El informe Excel conserva su paleta en `report.py` (`COLOR_*`); la interfaz no la hereda salvo en los marcadores del plano y la cobertura, que reproducen el informe.

## Typography

**Display Font:** Lexend Deca (variable, autoalojada en `static/fonts/`, SIL OFL 1.1), con la pila del sistema de respaldo
**Body Font:** pila del sistema (-apple-system / SF Pro Text, con Segoe UI, Helvetica Neue y Arial)
**Label/Mono Font:** SF Mono (con ui-monospace, Menlo, Consolas), solo en celdas de identificadores

**Character:** Dos voces. Lexend Deca, la letra de impelsa.com, geométrica y abierta, en titulares, nombres de ficha y cifras, con tracking de −0,015 em. Todo lo demás —tablas, rótulos, texto corrido— va en la pila del sistema, que lee mejor a 13 px en tablas densas. Las cifras van siempre en `tabular-nums`, en las dos.

### Hierarchy
- **Display** (600, 32 px, 1.2, `text-wrap: balance`, máx. 1100 px): el titular de la portada, «N redes para actuar · N para revisar» en sus colores de estado, con una segunda línea a 0,78 em, 400, en gris azulado («N de M equipos se ven desde la nube»). Baja a 26 px bajo 900 y a 23 px bajo 600.
- **Headline** (650, 26 px): el h1 de cada página (22 px en teléfono). Error y carga usan 28 y 24 px con el mismo peso.
- **Figure** (650, 28 px, 1.1, cifras tabulares): la cifra de cada celda KPI de la red (24 px en teléfono). Las cifras de pastillas, pie de ficha, línea de flota y columnas numéricas de la portada también van en Lexend Deca, a su tamaño de texto.
- **Title** (600, 18 px, 1.25): el nombre de la red en su ficha.
- **Section** (600, 15 px, Lexend Deca): los títulos de bloque de la portada, con su cuenta en gris cálido a 400.
- **Body** (400, 14 px, 1.45): texto corrido, «qué pasa» en la ficha, bandas y veredictos.
- **Table** (400, 13–13,5 px): celdas de tabla, enlaces del riel, botones, pastillas y pestañas (estos tres en 600 o con la cifra en 600).
- **Label** (600, 12 px, sin mayúsculas forzadas): cabeceras de columna, títulos de sección del riel, chips. La línea de estado de una ficha va a 12,5 px/700 en el color de su estado, siempre con la marca delante.

### Named Rules
**La regla de la cifra en columna.** Todo número que se compara lleva cifras tabulares: celdas KPI, columnas numéricas, ejes, conteos, horas.

**La regla de un solo titular.** En la portada solo el titular va a tamaño display; nada compite con él.

## Layout

Riel fijo de 248 px a la izquierda, blanco con filete a la derecha: el logotipo de Impelsa en azul marino (126 px) a la cabeza, el botón pequeño «Releer lista», el filtro de redes, la entrada a la portada y la lista de redes con su marca de estado, y un pie con filete. El contenido ocupa el resto con relleno de 30 / 40 / 48 px; los bloques de lectura se limitan a 1100 px. Ritmo vertical de 26–34 px entre bloques y 8–16 px dentro de ellos.

La portada va en este orden: cabecera con el titular y, debajo, la edad de la lectura; a su derecha la búsqueda redonda de 300 px y Actualizar en azul marino; una línea de texto con cómo se ve la flota desde la nube; la fila de pastillas de estado con su cuenta; «Necesitan atención» como rejilla de fichas (`minmax(250px, 1fr)`, hueco de 16 px; cuatro por fila a 1440); y el resto de redes en una tabla dentro de un panel blanco de 16 px de esquina, con cabecera fija y las redes sin nada que vigilar plegadas en una línea con su cuenta.

Dos cortes. **900 px** (incluido): el riel se pliega tras un botón «Redes» de 44 px con hamburguesa que se cruza en aspa, en una barra superior blanca fija con el logotipo a 104 px; ocurre también en el `.app` de escritorio a su anchura mínima. La búsqueda de la portada ocupa el ancho; las pestañas pasan a una fila que rueda con máscara de desvanecimiento en el lado que queda. **600 px**: cada tabla se apila en fichas de 8 px de esquina (rótulo de columna a la izquierda, al 37 %), se ocultan los filtros por columna, los campos suben a 16 px para que iOS no amplíe, todo lo pulsable llega a 44 px, las fichas de la portada van en una columna y la lista pierde su panel porque ya son fichas.

Pendiente, no hecho: el modo pared (`?pantalla=1`) y la compactación de la portada en teléfono.

## Elevation & Depth

Plano por omisión. La profundidad la dan el blanco de los paneles sobre el blanco roto del fondo y el filete cálido de 1 px. Las celdas KPI se separan con un hueco de 1 px que deja ver el filete debajo. Una sombra solo aparece en respuesta a un estado (la ficha al pasar) o en lo que flota sobre otra cosa. Todas las sombras están teñidas del azul marino, nunca negras, salvo las de los marcadores sobre el plano.

### Shadow Vocabulary
- **Ficha al pasar** (`box-shadow: 0 1px 2px rgba(0, 33, 69, .04), 0 6px 18px rgba(0, 33, 69, .06)`, `--sombra`): la ficha sube 2 px y gana esta sombra y el filete vivo; sin movimiento con movimiento reducido.
- **Hoja del plano** (`box-shadow: 0 8px 28px rgba(0, 33, 69, .16)`): el visor del plano.
- **Globo** (`box-shadow: 0 8px 24px rgba(0, 33, 69, .14)`): el globo de lectura de las gráficas.
- **Marcador** (`box-shadow: 0 1px 5px rgba(0, 0, 0, .45)`): marcadores y nodos sobre la imagen del plano, que puede ser de cualquier color.
- **Aro de guardado** (`box-shadow: 0 0 0 3px rgba(41, 171, 226, .22)` con borde azul marino; en rojo al 16 % con borde rojo si falla): el anillo breve de un campo anotado al guardarse.
- **Latido** (aro azul marino al 22 % que crece a 5 px, 2,4 s): la luz de una red en línea en su cabecera; se apaga con movimiento reducido.

### Named Rules
**La regla del filete antes que la sombra.** En reposo nada lleva sombra; el tono y el filete separan. La sombra es respuesta (hover de ficha, guardado) o flotación de verdad (plano, globo, marcador).

## Shapes

Dos radios mandan: 16 px (`--radio-ficha`) para las fichas de la portada, el panel de la lista, el aviso de «nada que atender» y el vacío discontinuo; 8 px (`--radio`) para botones, búsqueda de tabla, bandas, el botón de menú, gráficas, tarjetas de ocupación y fichas de tabla en teléfono. 4 px para campos, filtros por columna y el visor del plano; 12 px para chips de estado y píldoras de categoría; redondo completo para las pastillas de filtro, la búsqueda de la portada y la barra de progreso. Las muestras de categoría son cuadradas con 2 px de esquina. Las marcas de estado son círculos de 10 px con trazo de 1,5 px, o una raya cuando no hay nada que vigilar. La cadena se dibuja con nodos circulares y tramos de 1,4 px (1,6 px en la ficha) cuyo patrón de trazo codifica el tipo de corte.

## Components

### Buttons
Rectos y discretos; el único relleno es el azul marino.
- **Shape:** esquina de 8 px, 1 px de borde.
- **Primary:** azul marino con texto blanco, 13,5 px/600, 8 × 15 px; al pasar, `texto-hover`. Es Actualizar en la portada.
- **Outline:** blanco con filete vivo; al pasar, crema y borde gris cálido.
- **Danger:** texto rojo sobre blanco con borde rojo claro; al pasar, `actuar-fondo`.
- **Hover / Focus:** transición de 0,15 s en fondo, borde y color; foco en contorno celeste oscuro de 2 px separado 2 px.
- **Segmentados de rango (gráficas):** contorno con texto gris; el activo, relleno azul marino.
- **Releer lista (riel):** pequeño, 4 px de esquina, 11,5 px, gris azulado; parece botón para no leerse como una red más.

### Chips
- **Pastilla de filtro de estado:** redonda, 36 px de alto (44 en teléfono), blanca con filete vivo; marca, palabra y cuenta en Lexend Deca 600. La elegida: relleno azul marino, texto blanco, y la marca se dibuja en blanco porque la palabra ya dice el estado. Una sola a la vez, con `aria-pressed`.
- **Estado:** píldora de 12 px de esquina, 12 px/600, con la marca dibujada antes de la palabra. Neutra en tinte azul marino con aro; actuar en `actuar-fondo` con marca llena; revisar en `revisar-fondo` con marca medio llena; en reposo y sin lectura, transparentes en gris azulado con una raya.
- **Recuento (Conectividad):** la cifra a 14 px en tinta seguida del rótulo; en rojo o ámbar solo si cuenta fallos o avisos.
- **Categoría:** píldora en tinte neutro con una muestra cuadrada de 7 px del tono de categoría.
- **Cambio:** contorno celeste oscuro de 1 px, 11 px/700.

### Cards / Containers
- **Ficha de red (portada):** blanca, filete cálido, 16 px de esquina, 18 × 20 px de relleno. Primera línea: marca y palabra del estado en su color. Luego el nombre (Title), el sitio en gris cálido, la cadena a todo el ancho (máx. 260 px) con «Nube · Gateway · Malla» debajo a 11 px, qué pasa (Body) y el detalle en gris azulado. Pie con filete: equipos y los cortes de siete días, cifras en Lexend Deca, coloreadas solo si pasan el umbral. Toda la ficha es el enlace a la red.
- **Celdas KPI (página de red):** cuadrícula sin rellenos de color; cada celda en blanco roto, cifra grande, rótulo gris con la muestra de su categoría. Solo la cifra de fallos pasa a rojo.
- **Paneles:** blancos, filete, 8 px de esquina (16 px el de la lista de la portada).
- **Bandas y veredictos:** 8 px de esquina, 12 × 16 px; neutro en tinte azul marino, ámbar o rojo en su fondo claro con borde y tinta oscura; sin gateway o vacía, transparente con texto gris.

### Inputs / Fields
- **Style:** blancos, filete vivo, 4 px de esquina, 12,5 px; la búsqueda de tabla a 14 px con 8 px de esquina; la de la portada, redonda; el filtro del riel sobre el blanco roto con filete cálido.
- **Focus:** el borde pasa a gris cálido, más el contorno de foco.
- **Guardado / Error:** al guardar una anotación, borde azul marino con aro celeste breve; al fallar, borde rojo con aro rojo.

### Navigation
- **Riel:** enlaces de 13,5 px en gris azulado con la marca de estado de cada red en un hueco de 10 px (vacío si no hay lectura). Al pasar, crema y tinta. La red elegida: crema, 600, y el trazo celeste de 2 px bajo el nombre, lo único del riel con color de marca.
- **Pestañas de red:** 13,5 px/600 en gris azulado; la activa en tinta con subrayado azul marino de 2 px (no celeste). Recuentos en insignia redonda crema; la de Conectividad, roja solo si hay equipos sin señal.
- **Móvil:** bajo 900 px, botón «Redes» de 44 px con borde y hamburguesa que se cruza en aspa; los enlaces suben a 12 px de relleno vertical.

### Cadena Nube · Gateway · Malla
La firma del mundo y la línea de especificación de cada ficha: un diagrama unifilar de 138 × 18 (viewBox) por red, generado en el servidor como SVG con su `aria-label` y `<title>`. Tres nodos (dos si no hay gateway) en aro azul marino sobre el blanco roto. Tramo continuo = enlace bien; raya larga ámbar o roja = cortes de toda la red (2–4 o 5+); raya corta ámbar = equipos que entran y salen; tramo rojo con doble barra de corte = gateway fijo caído; raya gris = pasarela móvil apagada; puntos grises = sin gateway; nodos discontinuos = no se pudo leer. El nodo de la malla se rellena en proporción a los equipos con señal y su aro pasa a ámbar o rojo según cuántos faltan. La leyenda plegada usa las mismas clases que la tabla, nunca un dibujo aparte.

### Marcas de estado
Cinco formas CSS de 10 px, siempre junto a su palabra («Actuar», «Revisar», «En línea», «Nada que vigilar», «No se pudo leer»): círculo lleno rojo, medio lleno ámbar, aro azul marino, raya gris, aro gris discontinuo. Se repiten idénticas en riel, fichas, pastillas, tabla y leyenda.

### Barra de progreso
4 px, redonda, filete cálido de fondo y relleno celeste: la herramienta trabajando, no un estado. Sin total conocido, un tramo del 35 % la recorre; con movimiento reducido, barra llena al 50 %.

## Do's and Don'ts

### Do:
- **Do** dibujar cada estado con su marca y su palabra; el color es el tercer canal, no el único.
- **Do** dejar en gris las pasarelas móviles apagadas, las redes sin gateway y las vacías; el rojo solo para un gateway fijo caído, equipos sin señal en redes que responden o cortes sobre umbral.
- **Do** pintar una lectura fallida (429) como aro gris discontinuo y conservar la anterior con su hora.
- **Do** usar la cadena Nube → Gateway → Malla como línea de especificación de cada ficha y cada fila, con las mismas clases en la leyenda.
- **Do** mantener el celeste en identidad y selección, y usar `acento-tinta` cuando tenga que leerse o verse como contorno.
- **Do** separar con filetes cálidos de 1 px y blanco sobre blanco roto; sombra solo como respuesta o para lo que flota.
- **Do** dibujar la geometría en atributos SVG y aplicar posiciones o colores por `data-*` y JS: la CSP no admite `style` ni scripts en línea.
- **Do** comprobar los dos cortes (900 px, que también alcanza al `.app`, y 600 px, donde las tablas son fichas).

### Don't:
- **Don't** poner el logotipo ni el degradado de Casambi en la interfaz: el único logotipo es el de Impelsa en azul marino.
- **Don't** volver al mundo oscuro ni a las tarjetas KPI rellenas de color.
- **Don't** usar el rojo de actuar para un error de lectura, una categoría o una serie de datos.
- **Don't** usar verde para «bien»: lo sano va en azul marino.
- **Don't** usar el celeste `acento` como color de texto: no llega al contraste.
- **Don't** marcar un estado solo con color, ni un punto igual en todas las redes que parezca una luz de «en línea».
- **Don't** usar el celeste en las pestañas de red: la marca del menú es solo la red elegida del riel.
