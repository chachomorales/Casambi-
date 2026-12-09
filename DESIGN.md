---
name: CASAMBI — Informes de redes
description: Monitor y generador de informes de redes Casambi para el equipo de Impelsa, en el mundo oscuro de Casambi.
colors:
  fondo: "#0C0C0D"
  riel: "#131315"
  superficie: "#18181B"
  elevada: "#1F1F23"
  linea: "#2A2A2F"
  linea-viva: "#3D3D44"
  texto: "#F2F2F0"
  texto-2: "#A9ACB3"
  texto-3: "#8A8E96"
  marca-amarillo: "#D6DE23"
  marca-naranja: "#E58225"
  marca-rojo: "#EE3D23"
  actuar: "#FF6262"
  actuar-tinta: "#FFB3B3"
  revisar: "#F2B33D"
  revisar-tinta: "#F8D58C"
  sin-lectura: "#8A8E96"
  cambio: "#6CC4F0"
  flota-movil: "#7A7E86"
  flota-sin: "#4A4D54"
  cat-luminaria: "#5B9BE0"
  cat-sensor: "#6BBF7A"
  cat-pulsador: "#D9915A"
  cat-gateway: "#A47BD6"
  cat-grupo: "#7F8FD6"
  cat-escena: "#4FB8C9"
  cob-pared: "#C00000"
  cob-nodo: "#00B0F0"
typography:
  display:
    fontFamily: "'Lexend Exa', -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif"
    fontSize: "22px"
    fontWeight: 600
    lineHeight: 1.25
    letterSpacing: "-0.03em"
  headline:
    fontFamily: "'Lexend Exa', -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif"
    fontSize: "26px"
    fontWeight: 650
    lineHeight: 1.45
    letterSpacing: "-0.03em"
  figure:
    fontFamily: "'Lexend Exa', -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif"
    fontSize: "28px"
    fontWeight: 650
    lineHeight: 1.1
    letterSpacing: "-0.03em"
    fontFeature: "tnum"
  title:
    fontFamily: "-apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI', 'Helvetica Neue', Arial, sans-serif"
    fontSize: "15px"
    fontWeight: 650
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
  md: "6px"
  lg: "8px"
  pill: "12px"
  full: "999px"
spacing:
  xs: "6px"
  sm: "10px"
  md: "14px"
  lg: "18px"
  xl: "26px"
  2xl: "34px"
components:
  button-primary:
    backgroundColor: "{colors.texto}"
    textColor: "{colors.fondo}"
    typography: "{typography.label}"
    rounded: "{rounded.md}"
    padding: "8px 15px"
  button-outline:
    backgroundColor: "transparent"
    textColor: "{colors.texto}"
    rounded: "{rounded.md}"
    padding: "8px 15px"
  button-outline-hover:
    backgroundColor: "{colors.elevada}"
  button-danger:
    backgroundColor: "transparent"
    textColor: "{colors.actuar}"
    rounded: "{rounded.md}"
    padding: "8px 15px"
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
  nav-link:
    backgroundColor: "transparent"
    textColor: "{colors.texto-2}"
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
    backgroundColor: "rgba(255, 255, 255, .06)"
    textColor: "{colors.texto}"
    rounded: "{rounded.pill}"
    padding: "1px 9px 1px 7px"
  chip-estado-actuar:
    backgroundColor: "rgba(255, 98, 98, .13)"
    textColor: "{colors.actuar}"
  chip-estado-revisar:
    backgroundColor: "rgba(242, 179, 61, .13)"
    textColor: "{colors.revisar}"
  chip-estado-sin-lectura:
    backgroundColor: "transparent"
    textColor: "{colors.texto-2}"
  kpi-cell:
    backgroundColor: "{colors.fondo}"
    textColor: "{colors.texto}"
    typography: "{typography.figure}"
    padding: "14px 16px"
  panel:
    backgroundColor: "{colors.superficie}"
    rounded: "{rounded.lg}"
    padding: "14px"
---

# Design System: CASAMBI — Informes de redes

## Overview

**Creative North Star: "La cadena, no el semáforo"**

Cada red es su cadena, Nube → Gateway → Malla, y la interfaz enseña dónde se rompe. El mundo es el de Casambi: lienzo casi negro, un riel lateral apenas más claro, letra blanca, grises para lo secundario y filetes de 1 px. El degradado amarillo → naranja → rojo de la marca existe, pero solo en lo que es identidad. El estado de los equipos tiene su propia paleta, aparte, y en ella el color es lo último que se lee: cada estado lleva una marca dibujada y una palabra.

Es una herramienta de técnicos, densa y escaneable en portátil, iPad, teléfono y pantalla de pared. Las cifras van grandes y tabulares sobre rótulos pequeños; la jerarquía sale del tamaño, el peso y el gris, no de cajas de colores. La página rechaza el tablero de tarjetas KPI rellenas cuyo rojo y naranja acusan todos los días a equipos que apagarse es lo suyo. Una pasarela móvil apagada o una red sin gateway se leen en gris, en silencio; el rojo queda para lo que obliga a moverse.

El plano de una instalación es lo único claro del mundo: una hoja blanca sobre la mesa oscura, con sus marcadores de borde blanco y la paleta saturada del Excel.

**Key Characteristics:**
- Lienzo casi negro con capas tonales (fondo, riel, superficie, elevada) y filetes de 1 px en lugar de sombras.
- Degradado de Casambi solo en logotipo, red activa del riel, barra de carga y, en naranja liso, el foco.
- Estados con marca dibujada + palabra: lleno = actuar, medio = revisar, aro = en línea, raya = nada que vigilar, aro discontinuo = no se pudo leer.
- «Bien» no lleva color: blanco y callado.
- Cifras tabulares grandes sobre rótulos pequeños y grises; sin rellenos de color.
- La cadena Nube · Gateway · Malla como firma propia, dibujada en SVG por fila.

## Colors

Una escala de casi negros con texto blanco cálido, una marca de tres tonos reservada a la identidad, y una paleta de estado separada en la que solo el rojo exige actuar.

### Primary
- **Amarillo Casambi** (`marca-amarillo`), **Naranja Casambi** (`marca-naranja`) y **Rojo Casambi** (`marca-rojo`): las tres paradas del degradado de marca (90°, 0 % · 55 % · 100 %). Va en el trazo de 2 px bajo el nombre de la red activa del riel y en el relleno de la barra de progreso de la pantalla de carga; el logotipo lo trae dibujado. El naranja central, liso, es el contorno de foco, el cursor de texto y el tinte de selección (al 38 %), porque un contorno no admite degradado.

### Secondary
- **Rojo Actuar** (`actuar`): la marca llena, la palabra «Actuar», «No responde», cortes de toda la red, el gateway fijo caído y el borde de un campo que no se pudo guardar. También el botón de borrar. Su fondo es el mismo rojo al 13 %; su tinta clara (`actuar-tinta`) es el texto de bandas y veredictos de fallo.
- **Ámbar Revisar** (`revisar`): la marca medio llena, «Revisar», caídas parciales, gateway sin responder en la cabecera de red, lectura caducada. Fondo al 13 %; tinta clara (`revisar-tinta`) para bandas de aviso.

### Tertiary
- **Cian Cambio** (`cambio`): solo «cambió desde la lectura anterior» en la portada: la etiqueta con borde, la línea de cambio y un tinte del 7 % en la fila. No es estado ni marca.
- **Tonos de categoría** (`cat-luminaria`, `cat-sensor`, `cat-pulsador`, `cat-gateway`, `cat-grupo`, `cat-escena`): azul, verde, cobre, violeta, añil y turquesa apagados. Son etiquetas, no juicios: la muestra cuadrada de 8 px de cada celda KPI y la píldora de categoría. Sobre el plano blanco los marcadores usan sus versiones saturadas del Excel.
- **Cobertura** (`cob-pared`, `cob-nodo`): paredes y nodos propuestos del Simulador de Cobertura, solo sobre la hoja blanca del plano; reproducen `COLOR_COB_*` del Excel.

### Neutral
- **Lienzo** (`fondo`): fondo de la página, de las celdas KPI y de las cabeceras de tabla fijas.
- **Riel** (`riel`): barra lateral y barra superior plegada.
- **Superficie** (`superficie`): paneles, campos, bloques de plano, fichas de tabla en teléfono, hover de fila.
- **Elevada** (`elevada`): hover del riel y de botones, red activa, globo de la gráfica.
- **Filete** (`linea`): divisorias de 1 px de filas, paneles y riel.
- **Filete vivo** (`linea-viva`): bordes de campos, botones y del pie de las cabeceras de tabla.
- **Blanco cálido** (`texto`): texto principal y, como relleno, todo lo que está «bien» (marca en aro, enlace de la cadena, tramo «visibles» de la barra de flota).
- **Gris secundario** (`texto-2`, ≥7:1 sobre el lienzo) y **gris terciario** (`texto-3`, ≥4,5:1 también sobre superficie): meta, rótulos, cabeceras de columna, pistas.
- **Gris sin lectura** (`sin-lectura`): estados de nada que vigilar o desconocidos. Comparte valor con el gris terciario a propósito.
- **Grises de flota** (`flota-movil`, `flota-sin`): pasarela móvil apagada y sin gateway en la barra de flota, separados por un salto visible.

### Named Rules
**La regla del degradado que no juzga.** El degradado de Casambi solo va en identidad: logotipo, red activa, barra de carga y foco (en naranja liso). Nunca en un estado, una cifra o una gráfica: compartiría tonos con el ámbar y el rojo y acabaría acusando a equipos sanos.

**La regla del rojo que obliga.** El rojo de estado significa «actuar ahora» (o borrar, o un guardado que falló). Una lectura que no se pudo hacer (un 429) es gris discontinuo, nunca rojo.

**La regla del gris que tranquiliza.** Gris es «nada que vigilar» o «no sabemos». Pasarela móvil apagada, red sin gateway y red vacía son grises; solo un gateway fijo caído es rojo.

**La regla de «bien» en blanco.** Lo sano no lleva color: se lee en blanco y en silencio. El verde no es un estado en este mundo.

Divergencias conocidas, no canonizadas: la paleta de series de las gráficas del registro empieza en el rojo de actuar, y el mapa de Ocupación escala del gris al mismo rojo; los dos usan el rojo de estado para algo que no es estado.

## Typography

**Display Font:** Lexend Exa (variable, autoalojada en `static/fonts/`, SIL OFL 1.1), con la pila del sistema de respaldo
**Body Font:** pila del sistema (-apple-system / SF Pro Text, con Segoe UI, Helvetica Neue y Arial)
**Label/Mono Font:** SF Mono (con ui-monospace, Menlo, Consolas), solo en celdas de identificadores

**Character:** Dos voces. Lexend Exa, el corte ancho de Lexend, geométrica y de trazo uniforme como las mayúsculas del logotipo de Casambi, solo en titulares de página, la frase de la portada y las cifras de las tarjetas, a 600–650 y con tracking de −0,03em (Lexend Exa viene muy abierta). La frase de la portada va a 22 px —20 bajo 900, 19 bajo 600— para caber en una línea a 1440. Todo lo demás —tablas, rótulos, texto corrido— va en la pila del sistema, que lee mejor a 13 px en tablas densas. Las cifras van siempre en `tabular-nums`, en las dos.

### Hierarchy
- **Display** (600, 26 px, 1.25, −0,015 em, `text-wrap: balance`, máx. 1100 px): la frase de la portada, lo único a tamaño de titular, con «N redes para actuar» y «N para revisar» en sus colores de estado. Baja a 22 px bajo 900 y a 20 px bajo 600.
- **Headline** (650, 26 px, −0,015 em): el h1 de cada página (22 px en teléfono). Las pantallas de error y carga usan 28 y 24 px con el mismo peso.
- **Figure** (650, 28 px, 1.1, −0,01 em, cifras tabulares): la cifra de cada celda KPI de la red (24 px en teléfono).
- **Title** (650, 15 px): el nombre de la red en «Necesita atención»; 16 px en cabeceras de cuenta.
- **Body** (400, 14 px, 1.45): texto corrido, bandas y veredictos.
- **Table** (400, 13–13,5 px): celdas de tabla, enlaces del riel, botones y pestañas (estos dos en 600).
- **Label** (600, 12 px, sin mayúsculas forzadas): cabeceras de columna, títulos de sección del riel, rótulos de chips. Los títulos de bloque de la portada van a 13 px/600 en gris secundario con su cuenta en gris terciario.

### Named Rules
**La regla de la cifra en columna.** Todo número que se compara lleva cifras tabulares (`font-variant-numeric: tabular-nums`): celdas KPI, columnas numéricas, ejes, conteos, horas.

**La regla de una sola frase grande.** En la portada solo la frase de resumen va a tamaño de titular; nada compite con ella.

## Layout

Riel fijo de 248 px a la izquierda (logotipo, filtro, lista de redes con su marca de estado, pie con «Cuentas y ajustes» y la firma de Impelsa en blanco al 72 %). El contenido ocupa el resto con relleno de 30 / 40 / 48 px; los bloques de lectura (frase, avisos, cambios) se limitan a 1100 px y la barra de flota a 900 px. Ritmo vertical de 26–34 px entre bloques y 10–18 px dentro de ellos.

La portada va en este orden: cabecera con edad de la lectura y Actualizar discreto; frase y barra de flota; «Necesita atención» como lista de filas con filete, en rejilla de 92 px · 160–240 px · resto; tabla de redes con cabecera fija (el contenedor no recorta en horizontal sobre 900 px para que `sticky` funcione) y las redes sin nada que vigilar plegadas en una línea con su cuenta.

Dos cortes. **900 px** (incluido): el riel se pliega tras un botón «Redes» con aspa en una barra superior fija con el logotipo; ocurre también en el `.app` de escritorio a su anchura mínima. Las pestañas pasan a una fila que rueda con máscara de desvanecimiento en el lado que queda. **600 px**: cada tabla se apila en fichas (rótulo de columna a la izquierda, al 37 %), se ocultan los filtros por columna, los campos suben a 16 px para que iOS no amplíe y todo lo pulsable llega a 44 px.

Pendiente, no hecho: el modo pared (`?pantalla=1`) y la compactación de la portada en teléfono, donde el primer aviso todavía cae por debajo del pliegue. Son un paso de adaptación posterior.

## Elevation & Depth

Plano por omisión, con capas tonales: lienzo → riel → superficie → elevada, separadas por filetes de 1 px. La tabla y la lista de avisos no son tarjetas: son filas con divisoria. Las celdas KPI se separan con un hueco de 1 px que deja ver el filete debajo. Las sombras solo aparecen en lo que flota sobre otra cosa.

### Shadow Vocabulary
- **Hoja** (`box-shadow: 0 8px 28px rgba(0, 0, 0, .45)`): la hoja blanca del plano sobre la mesa oscura.
- **Globo** (`box-shadow: 0 8px 24px rgba(0, 0, 0, .5)`): el globo de lectura de las gráficas.
- **Marcador** (`box-shadow: 0 1px 5px rgba(0, 0, 0, .45)`): marcadores y nodos sobre el plano.
- **Aro de guardado** (`box-shadow: 0 0 0 2px rgba(242, 242, 240, .18)`, en rojo al 22 % si falla): el anillo breve de un campo anotado al guardarse.
- **Latido** (aro que crece de 0 a 5 px al 25 % de blanco, 2,4 s): la luz de una red en línea en su cabecera; se apaga con movimiento reducido.

### Named Rules
**La regla del filete antes que la sombra.** La profundidad la dan el tono y el filete de 1 px; una sombra solo si el elemento flota de verdad sobre otro (plano, globo, marcador).

## Shapes

Esquinas contenidas: 4 px para campos y filtros, 6 px (`--radio`) para botones, búsqueda, bandas y grupos de celdas KPI, 8 px para bloques de plano, gráficas, tarjetas de ocupación y fichas de tabla en teléfono, 12 px para chips y píldoras, y redondo completo solo en la barra de progreso. Las muestras de categoría y de leyenda son cuadradas con 2 px de esquina; las marcas de estado son círculos de 10 px con trazo de 1,5 px, o una raya cuando no hay nada que vigilar. La cadena se dibuja con nodos circulares y tramos de 1,4 px cuyo patrón de trazo (continuo, raya larga, raya corta, punto) codifica el tipo de corte.

## Components

### Buttons
Discretos y rectos; ningún botón lleva color de marca.
- **Shape:** esquina suave (6 px), 1 px de borde.
- **Primary:** relleno blanco cálido, texto en lienzo, 13,5 px/600, 8 × 15 px; al pasar, blanco puro.
- **Outline:** transparente con filete vivo; al pasar, fondo elevado y borde gris terciario. Es el de Actualizar en la portada.
- **Danger:** texto rojo con borde rojo al 40 %; al pasar, fondo rojo al 13 %.
- **Hover / Focus:** transición de 0,15 s en fondo, borde y color; foco en contorno naranja de 2 px separado 2 px.
- **Segmentados de rango (gráficas):** contorno con texto gris; el activo, relleno blanco con texto en lienzo.

### Chips
- **Estado:** píldora de 12 px de esquina, 12 px/600, con la marca dibujada antes de la palabra. Neutro al 6 % de blanco con aro; actuar en rojo al 13 % con marca llena; revisar en ámbar al 13 % con marca medio llena; en reposo y sin lectura, transparentes en gris secundario con una raya.
- **Recuento (Conectividad):** la cifra a 14 px en blanco seguida del rótulo; en rojo o ámbar solo si cuenta fallos o avisos.
- **Categoría:** píldora neutra al 6 % con una muestra cuadrada de 7 px del tono de categoría.
- **Cambio:** contorno cian de 1 px, 11 px/700.

### Cards / Containers
- **Celdas KPI:** cuadrícula sin rellenos de color; cada celda en lienzo, cifra grande, rótulo gris con la muestra de su categoría. Solo la cifra de fallos pasa a rojo.
- **Paneles:** superficie, filete, 8 px de esquina, 14 px de relleno.
- **Bandas y veredictos:** 6 px de esquina, 12 × 16 px; neutro al 6 %, ámbar o rojo al 13 % con borde al 35 % y tinta clara; sin gateway o vacía, transparente con texto gris.
- **Sombra:** ninguna (ver Elevation & Depth).

### Inputs / Fields
- **Style:** superficie, filete vivo, 4 px de esquina, 12,5 px; la búsqueda de tabla va a 14 px con 6 px de esquina; el filtro del riel, sobre el lienzo.
- **Focus:** el borde pasa a gris terciario, más el contorno naranja de foco.
- **Guardado / Error:** al guardar una anotación, borde blanco con aro breve; al fallar, borde rojo con aro rojo. Deshabilitado: lienzo con texto gris terciario.

### Navigation
- **Riel:** enlaces de 13,5 px en gris secundario con la marca de estado de cada red en un hueco de 10 px (vacío si no hay lectura). Al pasar, fondo elevado y texto blanco. La red activa: fondo elevado, 600, y el trazo de 2 px del degradado bajo el nombre.
- **Pestañas de red:** 13,5 px/600 en gris; la activa en blanco con un subrayado blanco de 2 px (no de marca). Recuentos en insignia redonda; la de Conectividad, roja solo si hay equipos sin señal.
- **Móvil:** bajo 900 px, botón «Redes» de 44 px con hamburguesa que se cruza en aspa; los enlaces suben a 12 px de relleno vertical.

### Cadena Nube · Gateway · Malla
La firma del mundo: un diagrama unifilar de 138 × 18 px por red, generado en el servidor como SVG con su `aria-label`. Tres nodos (dos si no hay gateway) en aro blanco sobre lienzo. Tramo continuo blanco = enlace bien; raya larga ámbar o roja = cortes de toda la red (2–4 o 5+); raya corta ámbar = equipos que entran y salen; tramo rojo con doble barra de corte = gateway fijo caído; raya gris = pasarela móvil apagada; puntos grises = sin gateway; nodos discontinuos = no se pudo leer. El nodo de la malla se rellena en proporción a los equipos con señal y su aro pasa a ámbar o rojo según cuántos faltan. La leyenda usa las mismas clases que la tabla, nunca un dibujo aparte.

### Marcas de estado
Cinco formas CSS de 10 px, siempre junto a su palabra: círculo lleno rojo (actuar), medio lleno ámbar (revisar), aro blanco (en línea), raya gris (nada que vigilar), aro gris discontinuo (no se pudo leer). Se repiten idénticas en riel, avisos, tabla y leyenda.

### Barra de flota
Un SVG de 10 px de alto con las redes en proporción por estado: visibles en blanco, gateway fijo caído en rojo, pasarela móvil en `flota-movil`, sin gateway en `flota-sin`, vacías en contorno y sin leer en contorno discontinuo. Geometría en atributos, por la CSP. Leyenda con muestra, palabra y cifra tabular en blanco.

### Hoja del plano
Plano blanco en un visor de 4 px de esquina con sombra de hoja; marcadores con borde blanco de 2 px y los tonos saturados del Excel; el seleccionado lleva el contorno naranja de foco. Los nodos de cobertura sin asociar van en cian.

## Do's and Don'ts

### Do:
- **Do** dibujar cada estado con su marca y su palabra; el color es el tercer canal, no el único.
- **Do** dejar en gris las pasarelas móviles apagadas, las redes sin gateway y las vacías; el rojo solo para un gateway fijo caído, equipos sin señal en redes que responden o cortes sobre umbral.
- **Do** pintar una lectura fallida (429) en gris discontinuo y conservar la anterior con su hora.
- **Do** usar cifras tabulares grandes sobre rótulos de 12–12,5 px en gris.
- **Do** separar con filetes de 1 px y capas tonales; sombra solo para lo que flota.
- **Do** dibujar la geometría en atributos SVG y aplicar posiciones o colores por `data-*` y JS: la CSP no admite `style` ni scripts en línea.
- **Do** comprobar los dos cortes (900 px, que también alcanza al `.app`, y 600 px, donde las tablas son fichas).

### Don't:
- **Don't** poner el degradado de Casambi en un estado, una cifra o una serie.
- **Don't** volver a las tarjetas KPI rellenas de color: sus tonos acusaban a equipos sanos todos los días.
- **Don't** usar el rojo de actuar para un error de lectura, una categoría o una serie de datos.
- **Don't** usar verde para «bien»: lo sano va en blanco.
- **Don't** marcar un estado solo con color, ni un punto igual en todas las redes que parezca una luz de «en línea».
- **Don't** usar el subrayado de marca en las pestañas de red: la marca del menú es solo la red activa del riel.
