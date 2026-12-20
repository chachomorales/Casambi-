"""
Casambi Network Report — servidor interno de la app nativa.

Este módulo NO se ejecuta por sí solo: `desktop.py` lo importa y arranca el
servidor Flask en un hilo, en un puerto local aleatorio, para servir la
interfaz dentro de la ventana de macOS (WKWebView). Para correr la app:

    .venv/bin/python desktop.py

Las credenciales de Casambi se guardan en el Llavero de macOS y se editan
desde la pantalla de Ajustes de la propia app (ver credentials.py).
"""

from __future__ import annotations

import functools
import io
import json
import math
import os
import re
import secrets
import threading
import time
import uuid
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from pathlib import Path

from markupsafe import Markup, escape
from PIL import Image, ImageOps
from flask import (
    Flask,
    abort,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    send_from_directory,
    url_for,
)
from flask_wtf.csrf import CSRFProtect

import auth
import cobertura
import config
import credentials
import registro
from casambi_api import DIAS_DATAPOINTS, CasambiAPIError, CasambiClient
from report import (
    _classify_unit,
    _controls_summary,
    _fixture_controls_summary,
    NOTA_SIN_LECTURA,
    capacidad_de_unidad,
    celdas_lectura,
    columnas_lectura,
    diagnostico_conectividad,
    EST_SIN_LECTURA,
    historial_conexion,
    avisos_portada,
    resumen_red,
    DIAS_RESUMEN,
    MIN_CAIDAS_PARCIALES,
    MIN_CORTES_RED_AVISO,
    MIN_CORTES_RED_FALLO,
    MIN_SIN_SENAL_FALLO,
    PROPORCION_SIN_SENAL_FALLO,
    TEXTO_SIN_HISTORIAL,
    lectura_sensor,
    medida_electrica,
    temperatura_unidad,
    texto_medida,
    texto_temperatura,
    generate_report,
)

# Pillow solo avisa a partir de ~89 Mpx, no aborta: un PNG de pocos kilobytes
# puede descomprimirse en gigabytes y tumbar el proceso, y con él la sesión de
# todo el equipo. Se fija aquí porque report.py comparte el módulo.
Image.MAX_IMAGE_PIXELS = config.MAX_IMAGE_PIXELS

# Como app de escritorio empaquetada, los datos escribibles viven fuera del
# bundle (CASAMBI_HOME → ~/Library/Application Support/CASAMBI); sin la
# variable, todo queda junto al código como siempre.
_HOME = Path(os.environ["CASAMBI_HOME"]) if os.environ.get("CASAMBI_HOME") else Path(__file__).parent

app = Flask(__name__)

# Clave de sesión, límites de subida y flags de cookie salen de config, que los
# decide según CASAMBI_MODE: en el servidor la clave tiene que ser estable
# (cada reinicio invalidaría los tokens CSRF), en el escritorio da igual.
config.aplicar(app)

# Cloudflare Access va delante, pero la app verifica su JWT igualmente: sin
# esto, alcanzar el contenedor por detrás del túnel daría acceso total. En modo
# escritorio no hace nada.
auth.proteger(app)

# CSRF en todo POST. Hasta ahora ningún formulario llevaba token, así que una
# página cualquiera podía hacer que el navegador de un técnico creara o borrara
# cuentas de Casambi, o subiera planos, sin que él se enterase.
_csrf = CSRFProtect(app)

# ── Estáticos con huella ──────────────────────────────────────────────────────
# La URL lleva la fecha del fichero, así que cambia cada vez que se toca la
# hoja de estilos. No es una optimización: el 2026-09-20, tras desplegar la
# interfaz para móvil, Safari sirvió la plantilla nueva con el CSS viejo de su
# caché —Chrome sí revalidó— y salía un segundo logotipo, que es la barra
# superior sin sus estilos. Con la URL versionada el navegador no puede
# emparejar una plantilla con una hoja que no le corresponde.
@app.template_global("estatico")
def estatico(filename: str) -> str:
    try:
        marca = int((Path(app.static_folder) / filename).stat().st_mtime)
    except OSError:
        return url_for("static", filename=filename)
    return url_for("static", filename=filename, v=marca)


# Un nonce por respuesta para los <script> embebidos: la CSP solo ejecuta los
# que lo llevan, así que un script inyectado en un nombre de unidad o de escena
# no corre aunque se colara en el HTML. Se crea al primer uso, no en un
# before_request, porque las páginas de error pueden salir antes de que corra.
@app.template_global("csp_nonce")
def csp_nonce() -> str:
    if "csp_nonce" not in g:
        g.csp_nonce = secrets.token_urlsafe(16)
    return g.csp_nonce


@app.template_filter("hace")
def hace(momento: datetime | None) -> str:
    """Antigüedad de una lectura en palabras: «hace 2 h».

    La temperatura que da la nube puede tener horas; en pantalla importa más
    cuánto hace que la fecha exacta, que va en el `title`. Un reloj del equipo
    un poco adelantado da edades negativas: se cuentan como «ahora».
    """
    if momento is None:
        return ""
    minutos = int((config.ahora() - momento).total_seconds() // 60)
    if minutos < 1:
        return "ahora"
    if minutos < 60:
        return f"hace {minutos} min"
    if minutos < 48 * 60:
        return f"hace {minutos // 60} h"
    return f"hace {minutos // (24 * 60)} días"


app.add_template_global(texto_temperatura, "texto_temperatura")
app.add_template_global(texto_medida, "texto_medida")


@app.template_global("columnas_lectura")
def _columnas_lectura_de(filas: list) -> dict:
    return columnas_lectura([f["lectura"] for f in filas])


LOGOS_DIR = Path(__file__).parent / "logos"
REPORTS_DIR = _HOME / "reportes"
DATA_DIR = _HOME / "data"

# ── Estado en memoria ─────────────────────────────────────────────────────────
# Con credenciales de empresa, compartir sesiones y caché entre todo el equipo
# es lo deseado: una sola autenticación contra Casambi Cloud y una sola descarga
# por red. Lo que hay que garantizar es que varios hilos no se pisen, de ahí el
# lock. Por eso también el servidor corre con un único worker.
_state: dict = {
    "clients": {},         # account_id → CasambiClient autenticado
    "networks": None,      # redes de todas las cuentas (None = sin cargar aún)
    "cache": {},           # network_id → {network, state, fixtures, fetched_at}
    "error": None,         # errores de autenticación, por cuenta
    "resumen": None,       # portada: {redes, leido_en, momento} (None = sin leer)
}
_state_lock = threading.RLock()

# Locks por red, para serializar lo que lee-modifica-escribe un mismo fichero de
# anotaciones y las activaciones de escena sobre una misma instalación.
_net_locks: dict[str, threading.RLock] = {}
_net_locks_guard = threading.Lock()


def _net_lock(network_id: str) -> threading.RLock:
    clave = str(network_id)
    with _net_locks_guard:
        lock = _net_locks.get(clave)
        if lock is None:
            lock = _net_locks[clave] = threading.RLock()
        return lock


# ── Tareas de carga ───────────────────────────────────────────────────────────
# Antes había una sola barra de progreso para todo el proceso: si alguien estaba
# cargando una red, la petición de otro se descartaba en silencio y se quedaba
# mirando el progreso —y el nombre— de una red ajena. Ahora cada carga es una
# tarea con su identificador, y dos personas que piden la misma red comparten
# una sola descarga en lugar de lanzar dos.
_tasks: dict[str, dict] = {}
_task_por_clave: dict[str, str] = {}   # "auth" | "net:<id>" → tarea activa
_tasks_lock = threading.Lock()

# Una tarea terminada se conserva un rato: la pantalla de carga todavía tiene que
# poder preguntar por ella para enterarse de que acabó, o de que falló.
_VIDA_TAREA_TERMINADA = 600


def _purgar_tareas() -> None:
    """Quita las tareas acabadas hace rato. Se llama con _tasks_lock tomado."""
    ahora = time.monotonic()
    caducadas = [
        tid for tid, t in _tasks.items()
        if not t["active"] and t["fin"] and ahora - t["fin"] > _VIDA_TAREA_TERMINADA
    ]
    for tid in caducadas:
        if _task_por_clave.get(_tasks[tid]["clave"]) == tid:
            del _task_por_clave[_tasks[tid]["clave"]]
        del _tasks[tid]


def _start_loading(clave: str, work) -> str:
    """
    Lanza `work(progress)` en segundo plano y devuelve el id de la tarea.

    Si ya hay una tarea activa con esa misma clave, devuelve la suya: así dos
    personas abriendo la misma red ven avanzar la misma barra en vez de disparar
    dos descargas. Claves distintas corren en paralelo.
    """
    with _tasks_lock:
        _purgar_tareas()
        en_curso = _task_por_clave.get(clave)
        if en_curso and _tasks.get(en_curso, {}).get("active"):
            return en_curso

        task_id = uuid.uuid4().hex[:12]
        _tasks[task_id] = {"active": True, "label": "Preparando…", "done": 0,
                           "total": 0, "error": None, "clave": clave, "fin": None}
        _task_por_clave[clave] = task_id

    def progreso(label: str, done: int = 0, total: int = 0) -> None:
        with _tasks_lock:
            tarea = _tasks.get(task_id)
            if tarea is not None:
                tarea.update(label=label, done=done, total=total)

    def run() -> None:
        error = None
        try:
            work(progreso)
        except CasambiAPIError as e:
            error = str(e)
        except Exception as e:  # que un fallo inesperado no deje la barra colgada
            error = f"Error inesperado: {e}"
            app.logger.exception("Fallo en la tarea %s (%s)", task_id, clave)
        finally:
            with _tasks_lock:
                tarea = _tasks.get(task_id)
                if tarea is not None:
                    tarea.update(active=False, error=error, fin=time.monotonic())

    threading.Thread(target=run, daemon=True).start()
    return task_id


def _estado_tarea(task_id: str | None) -> dict:
    """
    Progreso de una tarea, para la pantalla de carga.

    Una tarea desconocida —purgada, o de antes de un reinicio— se responde como
    terminada: así la pantalla redirige en vez de quedarse girando para siempre.
    """
    with _tasks_lock:
        tarea = _tasks.get(task_id) if task_id else None
        if tarea is None and not task_id:
            # Sin identificador se devuelve la más reciente, por compatibilidad
            # con pestañas abiertas antes de este cambio.
            activas = [t for t in _tasks.values() if t["active"]]
            tarea = activas[-1] if activas else None
        if tarea is None:
            return {"active": False, "label": "", "done": 0, "total": 0,
                    "error": None}
        return {k: tarea[k] for k in ("active", "label", "done", "total", "error")}


# ── Ficheros de anotaciones ───────────────────────────────────────────────────

def _read_json(path: Path, vacio):
    """
    Lee un JSON de anotaciones, preservando el fichero si está corrupto.

    Antes se devolvía vacío en silencio, así que una escritura interrumpida
    hacía desaparecer todas las anotaciones de una red sin que nadie se
    enterase, y el siguiente guardado remataba la pérdida. Ahora el fichero malo
    se aparta con su fecha y queda recuperable a mano.
    """
    if not path.is_file():
        return vacio
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        respaldo = path.with_name(
            f"{path.name}.corrupto-{config.ahora():%Y%m%d-%H%M%S}"
        )
        try:
            path.rename(respaldo)
        except OSError:
            respaldo = None
        app.logger.error(
            "%s no es JSON válido (%s); apartado como %s",
            path.name, e, respaldo.name if respaldo else "no se pudo apartar",
        )
        return vacio
    except OSError as e:
        app.logger.error("No se pudo leer %s: %s", path.name, e)
        return vacio


def _write_json(path: Path, datos) -> None:
    """
    Escribe un JSON de anotaciones de forma atómica.

    Con write_text directo, un corte a media escritura dejaba el fichero
    truncado, y el lector lo interpretaba como «no hay anotaciones». Con
    os.replace, o está el contenido viejo o está el nuevo.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    try:
        tmp.write_text(json.dumps(datos, indent=2, ensure_ascii=False),
                       encoding="utf-8")
        os.replace(tmp, path)
    except OSError:
        tmp.unlink(missing_ok=True)
        raise


# ── Cuentas y autenticación ───────────────────────────────────────────────────

def _authenticate(progress=None) -> None:
    """Autentica todas las cuentas del Llavero y reúne sus redes."""
    accounts = credentials.load_all(_HOME)
    clients: dict[str, CasambiClient] = {}
    networks: list[dict] = []
    errors: list[str] = []

    for i, acc in enumerate(accounts):
        if progress:
            progress(f"Conectando con {acc['label']}…", i, len(accounts))

        client = CasambiClient(acc["api_key"])
        try:
            user_session = client.create_user_session(acc["email"], acc["password"])
            networks_session = client.create_networks_session(
                acc["email"], acc["password"]
            )
        except CasambiAPIError as e:
            errors.append(f"{acc['label']}: {e}")
            continue

        clients[acc["id"]] = client
        for net in client.list_networks(user_session, networks_session):
            net["account_id"] = acc["id"]
            net["account_label"] = acc["label"]
            networks.append(net)

    networks.sort(key=lambda n: (n.get("name") or "").lower())
    if progress:
        progress("Listo", len(accounts), len(accounts))

    # Una sola escritura bajo el lock: con tres asignaciones sueltas, un hilo
    # podía ver los clientes nuevos junto a la lista de redes vieja.
    with _state_lock:
        _state.update({
            "clients": clients,
            "networks": networks,
            "error": " · ".join(errors) if errors else None,
        })


def _networks_loaded() -> bool:
    with _state_lock:
        return _state["networks"] is not None


def _get_networks() -> list[dict]:
    with _state_lock:
        return _state["networks"] or []


def _error_autenticacion() -> str | None:
    with _state_lock:
        return _state["error"]


def _find_network_meta(network_id: str) -> dict | None:
    for net in _get_networks():
        if str(net.get("id")) == str(network_id):
            return net
    return None


def _client_for(network_id: str) -> CasambiClient | None:
    """Cliente de la cuenta a la que pertenece esa red."""
    meta = _find_network_meta(network_id)
    if meta is None:
        return None
    with _state_lock:
        return _state["clients"].get(meta.get("account_id"))


def _fetch_network_data(network_id: str, progress=None) -> dict:
    """Descarga red, estado y modelos, informando del progreso."""
    client = _client_for(network_id)
    if client is None:
        raise CasambiAPIError(
            _error_autenticacion()
            or "Esa red no pertenece a ninguna cuenta configurada."
        )

    meta = _find_network_meta(network_id) or {}

    if progress:
        progress("Descargando la configuración de la red…", 0, 4)
    network = client.get_network(network_id)
    network["site_name"] = meta.get("site_name", "")

    if progress:
        progress("Leyendo el estado de los dispositivos…", 1, 4)
    state = client.get_network_state(network_id)

    # El historial es un añadido: sin él la red se sigue viendo entera.
    if progress:
        progress("Leyendo el historial de conexión…", 2, 4)
    try:
        registro = client.get_datapoints(network_id, keys="online")
    except Exception:
        registro = None

    units = network.get("units", [])
    if progress:
        progress("Obteniendo los modelos de los dispositivos…", 3, 4)

    def fixture_progress(done: int, total: int) -> None:
        if progress:
            progress(f"Obteniendo los modelos ({done} de {total})…", done, total)

    try:
        fixtures = client.get_fixtures_for_units(units, progress=fixture_progress)
    except Exception:
        fixtures = {}

    data = {
        "network": network,
        "state": state,
        "fixtures": fixtures,
        "registro_conexion": registro,
        "fetched_at": config.ahora(),
    }
    with _state_lock:
        _state["cache"][str(network_id)] = data
    _actualizar_fila_resumen(network_id, network, state, registro)
    return data


def _get_network_data(network_id: str, force: bool = False) -> dict:
    """Datos de la red desde la caché, descargándolos si hace falta."""
    key = str(network_id)
    if not force:
        # Comprobar y leer en el mismo paso: entre el `in` y el acceso, un
        # refresh de otra persona podía vaciar la entrada.
        with _state_lock:
            cacheado = _state["cache"].get(key)
        if cacheado is not None:
            return cacheado
    return _fetch_network_data(network_id)


# ── Portada: resumen de todas las redes ──────────────────────────────────────
# Se lee aparte de la caché de cada red porque no descarga modelos, que es lo
# lento: configuración, estado y una semana de log de las 46 redes tardan unos
# 15 s con ocho consultas a la vez. Caduca a la media hora para que nadie tome
# por actual el estado de la mañana.

HILOS_RESUMEN = 8
VIDA_RESUMEN = 30 * 60

# Orden de la tabla: primero lo que se ve desde la nube, que es lo atendible.
_ORDEN_NIVEL = {"online": 0, "gateway-offline": 1, "sin-gateway": 2,
                "sin-dispositivos": 3, "error": 4}


def _clave_fila_resumen(fila: dict) -> tuple:
    return (_ORDEN_NIVEL.get(fila["nivel"], 9),
            -(fila["no_responden"] + fila["cortes_red"]),
            _clave_natural(fila["nombre"]))


def _resumir_red(meta: dict) -> dict:
    """Una fila de la portada. Un fallo de esa red no tumba las demás."""
    red = str(meta.get("id"))
    fila = {"id": red, "nombre": meta.get("name") or "Sin nombre",
            "sitio": meta.get("site_name") or ""}
    with _state_lock:
        client = _state["clients"].get(meta.get("account_id"))
    fila["leida"] = config.ahora()
    try:
        if client is None:
            raise CasambiAPIError("La red no pertenece a ninguna cuenta configurada.")
        network = client.get_network(red)
        state = client.get_network_state(red)
    except Exception as e:
        return {**fila, **resumen_red({}, {}, None), "nivel": "error",
                "error": str(e), "causa": _causa_lectura(e)}
    # Como en la red: sin historial la fila sigue valiendo.
    try:
        registro = client.get_datapoints(red, keys="online", dias=DIAS_RESUMEN)
    except Exception:
        registro = None
    return {**fila, **resumen_red(network, state, registro)}


def _cargar_resumen(progress=None) -> None:
    redes = _get_networks()
    filas = []
    # Con el total desde el principio, la barra no pasa de «indeterminada» a
    # llena y luego retrocede al llegar la primera red.
    if progress:
        progress("Leyendo las redes…", 0, len(redes))
    with ThreadPoolExecutor(max_workers=HILOS_RESUMEN) as pool:
        pendientes = [pool.submit(_resumir_red, meta) for meta in redes]
        for hechas, futuro in enumerate(as_completed(pendientes), 1):
            fila = futuro.result()
            filas.append(fila)
            if progress:
                progress(f"Leída {fila['nombre']} ({hechas} de {len(redes)})…",
                         hechas, len(redes))
    # Una red que esta vez no se pudo leer conserva su fila anterior, con su
    # hora: si no, un 429 pasajero pintaba la portada entera de «No se pudo
    # leer» y la pantalla de monitoreo lo daba como 46 cambios. Si no se pudo
    # leer ninguna, se queda la lectura anterior completa.
    with _state_lock:
        previo = _state["resumen"]
    anteriores = {f["id"]: f for f in (previo["redes"] if previo else [])
                  if f["nivel"] != "error"}
    if filas and previo and all(f["nivel"] == "error" for f in filas):
        raise CasambiAPIError(f"No se pudo leer ninguna red: {filas[0]['error']}")
    filas = [{**anteriores[f["id"]], "anterior": True, "error": f["error"]}
             if f["nivel"] == "error" and f["id"] in anteriores else f
             for f in filas]
    filas.sort(key=_clave_fila_resumen)
    with _state_lock:
        _state["resumen"] = {"redes": filas, "leido_en": config.ahora(),
                             "momento": time.monotonic()}
    # La línea que dice en `docker compose logs` que el monitoreo sigue vivo.
    app.logger.info("Resumen: %d redes leídas, %d conservan la lectura anterior, "
                    "%d sin leer", len(filas),
                    sum(1 for f in filas if f.get("anterior")),
                    sum(1 for f in filas if f["nivel"] == "error"))


def _bucle_monitor() -> None:
    """
    Relee el resumen de todas las redes cada MONITOR_MINUTOS.

    Pasa por `_start_loading` con la misma clave que la portada: si alguien
    pulsa Actualizar justo entonces, las dos peticiones comparten una lectura.
    El resumen viejo se sigue enseñando mientras se lee el nuevo, así que una
    pantalla de monitoreo nunca cae en la de carga por culpa de esta pasada.
    """
    time.sleep(60)
    while True:
        try:
            if not _networks_loaded():
                _authenticate()
            _start_loading("resumen", _cargar_resumen)
        except Exception:
            app.logger.exception("Fallo al releer el resumen de redes")
        time.sleep(config.MONITOR_MINUTOS * 60)


_monitor_hilo: list = []


def arrancar_monitor() -> bool:
    """Lo llama wsgi.py. Devuelve si ha arrancado (no lo hace dos veces)."""
    if not config.MONITOR_ACTIVO or _monitor_hilo:
        return False
    hilo = threading.Thread(target=_bucle_monitor, name="monitor", daemon=True)
    _monitor_hilo.append(hilo)
    hilo.start()
    return True


def _version_resumen() -> str | None:
    """Lo que cambia con cada lectura nueva: la hora a la que se hizo."""
    with _state_lock:
        resumen = _state["resumen"]
    return resumen["leido_en"].isoformat() if resumen else None


def _resumen_vigente() -> dict | None:
    with _state_lock:
        resumen = _state["resumen"]
    if resumen is None or time.monotonic() - resumen["momento"] > VIDA_RESUMEN:
        return None
    return resumen


def _actualizar_fila_resumen(network_id: str, network: dict, state: dict,
                             registro: dict | None) -> None:
    """
    Al descargar una red entera, su fila de la portada se pone al día.

    Así quien vuelve a la portada tras revisar una red no la ve con el estado
    de antes. No cambia la hora de lectura del resumen: las demás filas siguen
    siendo de entonces.
    """
    with _state_lock:
        resumen = _state["resumen"]
        if resumen is None:
            return
        for i, fila in enumerate(resumen["redes"]):
            if fila["id"] == str(network_id):
                resumen["redes"][i] = {
                    "id": fila["id"], "nombre": fila["nombre"],
                    "sitio": fila["sitio"],
                    "leida": config.ahora(),
                    **resumen_red(network, state, registro),
                }
                resumen["redes"].sort(key=_clave_fila_resumen)
                return


def _cifras_portada(redes: list[dict]) -> dict:
    visibles = [r for r in redes if r["nivel"] == "online"]
    caidos = [r for r in redes if r["nivel"] == "gateway-offline"]
    return {
        "redes":          len(redes),
        "equipos":        sum(r["total"] for r in redes),
        "visibles":       len(visibles),
        "con_lectura":    sum(r["total"] for r in visibles),
        "gateway_caido":  len(caidos),
        # Los dos casos de «gateway sin responder» no pesan igual: un CGW-1 es
        # una avería; un móvil o una tableta apagados, lo normal.
        "fijo_caido":     sum(1 for r in caidos if r["gateway_fijo"]),
        "movil_apagado":  sum(1 for r in caidos if not r["gateway_fijo"]),
        "sin_gateway":    sum(1 for r in redes if r["nivel"] == "sin-gateway"),
        "vacias":         sum(1 for r in redes if r["nivel"] == "sin-dispositivos"),
        "sin_senal":      sum(r["no_responden"] for r in visibles),
        "cortes_red":     sum(r["cortes_red"] for r in redes),
        "con_error":      sum(1 for r in redes if r["nivel"] == "error"),
    }


def _causa_lectura(e: Exception) -> str:
    """
    Por qué no se pudo leer una red, en palabras de quien mira la portada.
    El texto de la excepción («GET /v1/networks/…/state → 429:») enseñaba una
    ruta de la API y no decía qué hacer; queda en el `title` de la celda.
    """
    texto = str(e).lower()
    if "429" in texto:
        return "La nube pidió esperar (demasiadas consultas) · se reintenta en la próxima lectura"
    if any(p in texto for p in ("timeout", "timed out", "connection", "conexión")):
        return "Casambi no respondió · se reintenta en la próxima lectura"
    if "ninguna cuenta" in texto:
        return str(e)
    return "Error de la nube de Casambi · se reintenta en la próxima lectura"


def _marcas_red(redes: list[dict], avisos: list[dict] | None = None) -> dict:
    """
    La marca de estado de cada red: actuar, revisar, bien, nada o error.

    Sale de avisos_portada(), así que la barra lateral, la tabla y la lista
    «Necesita atención» no pueden contar cosas distintas. «nada» es la red sin
    nada que vigilar —sin gateway, vacía o con un móvil apagado de pasarela—:
    se dibuja en gris, nunca como avería.
    """
    if avisos is None:
        avisos = avisos_portada(redes)
    por_aviso = {a["id"]: ("actuar" if a["grave"] else "revisar") for a in avisos}
    marcas = {}
    for r in redes:
        if r["id"] in por_aviso:
            marcas[r["id"]] = por_aviso[r["id"]]
        elif r["nivel"] == "error":
            marcas[r["id"]] = "error"
        elif r["nivel"] == "online":
            marcas[r["id"]] = "bien"
        else:
            marcas[r["id"]] = "nada"
    return marcas


# ── La cadena Nube → Gateway → Malla ─────────────────────────────────────────
# Cada red de la portada se dibuja como su cadena, porque el diagnóstico entero
# depende de dónde se corta: si el gateway no responde, la malla parece apagada
# aunque esté sana. Los umbrales son los de avisos_portada(): la cadena, la
# tabla y la lista «Necesita atención» no pueden contar cosas distintas.

UMBRALES_PORTADA = {
    "cortes_aviso": MIN_CORTES_RED_AVISO,
    "cortes_fallo": MIN_CORTES_RED_FALLO,
    "caidas": MIN_CAIDAS_PARCIALES,
}

_NUBE, _GATEWAY, _MALLA, _Y, _R = 7, 69, 131, 9, 5


def _sin_senal_grave(r: dict) -> bool:
    leidos = r["responden"] + r["no_responden"]
    return bool(leidos and r["no_responden"] >= MIN_SIN_SENAL_FALLO and
                r["no_responden"] / leidos >= PROPORCION_SIN_SENAL_FALLO)


def _nodo(x: int, clase: str = "", discontinuo: bool = False) -> str:
    extra = ' stroke-dasharray="2 2"' if discontinuo else ""
    return f'<circle class="nodo {clase}" cx="{x}" cy="{_Y}" r="{_R}"{extra}/>'


def _linea(x1: int, x2: int, clase: str = "") -> str:
    return f'<line class="tramo {clase}" x1="{x1}" y1="{_Y}" x2="{x2}" y2="{_Y}"/>'


def _relleno_malla(fraccion: float) -> str:
    """Los equipos con señal, como porción del nodo de la malla."""
    r = _R - 1.6
    if fraccion >= 0.995:
        return f'<circle class="relleno" cx="{_MALLA}" cy="{_Y}" r="{r:.2f}"/>'
    if fraccion <= 0.005:
        return ""
    angulo = 2 * math.pi * fraccion
    x = _MALLA + r * math.sin(angulo)
    y = _Y - r * math.cos(angulo)
    grande = 1 if fraccion > 0.5 else 0
    return (f'<path class="relleno" d="M{_MALLA} {_Y} L{_MALLA} {_Y - r:.2f} '
            f'A{r:.2f} {r:.2f} 0 {grande} 1 {x:.2f} {y:.2f} Z"/>')


@app.template_global("cadena")
def cadena(r: dict) -> Markup:
    """El SVG de la cadena de una fila del resumen, con su descripción."""
    nivel = r["nivel"]
    partes: list[str] = []
    if nivel == "online":
        if r["cortes_red"] >= MIN_CORTES_RED_AVISO:
            grave = r["cortes_red"] >= MIN_CORTES_RED_FALLO
            partes.append(_linea(_NUBE + _R, _GATEWAY - _R,
                                 "tramo-corta " + ("tramo-mal" if grave else "tramo-ojo")))
            dice = [f"{r['cortes_red']} cortes de toda la red"]
        else:
            partes.append(_linea(_NUBE + _R, _GATEWAY - _R))
            dice = ["nube y gateway enlazados"]
        if r["caidas_parciales"] >= MIN_CAIDAS_PARCIALES:
            partes.append(_linea(_GATEWAY + _R, _MALLA - _R, "tramo-entra tramo-ojo"))
            dice.append("equipos que entran y salen")
        else:
            partes.append(_linea(_GATEWAY + _R, _MALLA - _R))
        leidos = r["responden"] + r["no_responden"]
        if _sin_senal_grave(r):
            anillo = "nodo-mal"
        elif r["no_responden"]:
            anillo = "nodo-ojo"
        else:
            anillo = ""
        partes += [_nodo(_NUBE), _nodo(_GATEWAY), _nodo(_MALLA, anillo),
                   _relleno_malla(r["responden"] / leidos if leidos else 1)]
        dice.append(f"{r['responden']} de {leidos} equipos con señal" if leidos
                    else "sin equipos que respondan")
    elif nivel == "gateway-offline" and r.get("gateway_fijo"):
        # El enlace roto entre la nube y un gateway que debería estar encendido
        medio = (_NUBE + _GATEWAY) // 2
        partes += [_linea(_NUBE + _R, medio - 4, "tramo-mal"),
                   _linea(medio + 4, _GATEWAY - _R, "tramo-mal"),
                   f'<line class="corte" x1="{medio - 3}" y1="{_Y + 5}" x2="{medio - 1}" y2="{_Y - 5}"/>',
                   f'<line class="corte" x1="{medio + 1}" y1="{_Y + 5}" x2="{medio + 3}" y2="{_Y - 5}"/>',
                   _linea(_GATEWAY + _R, _MALLA - _R, "tramo-gris"),
                   _nodo(_NUBE), _nodo(_GATEWAY, "nodo-mal"), _nodo(_MALLA, "nodo-gris")]
        dice = [f"el gateway {r['gateway']} no responde", "la malla queda sin lectura"]
    elif nivel == "gateway-offline":
        partes += [_linea(_NUBE + _R, _GATEWAY - _R, "tramo-gris"),
                   _linea(_GATEWAY + _R, _MALLA - _R, "tramo-gris"),
                   _nodo(_NUBE, "nodo-gris"), _nodo(_GATEWAY, "nodo-gris"),
                   _nodo(_MALLA, "nodo-gris")]
        dice = ["pasarela móvil apagada", "sin lectura desde la nube"]
    elif nivel == "sin-gateway":
        partes += [_linea(_NUBE + _R, _MALLA - _R, "tramo-ausente"),
                   _nodo(_NUBE, "nodo-gris"), _nodo(_MALLA, "nodo-gris")]
        dice = ["sin gateway: la nube no ve la malla"]
    elif nivel == "sin-dispositivos":
        partes += [_linea(_NUBE + _R, _MALLA - _R, "tramo-ausente"),
                   _nodo(_NUBE, "nodo-gris"), _nodo(_MALLA, "nodo-gris", discontinuo=True)]
        dice = ["red sin equipos"]
    else:
        partes += [_linea(_NUBE + _R, _MALLA - _R, "tramo-ausente"),
                   _nodo(_NUBE, "nodo-gris", True), _nodo(_GATEWAY, "nodo-gris", True),
                   _nodo(_MALLA, "nodo-gris", True)]
        dice = ["no se pudo leer"]
    etiqueta = escape("Cadena nube, gateway, malla: " + "; ".join(dice))
    return Markup(f'<svg class="cadena" viewBox="0 0 138 18" role="img" '
                  f'aria-label="{etiqueta}"><title>{etiqueta}</title>'
                  + "".join(partes) + "</svg>")


# Cuánto tiene que tener una lectura para que Actualizar la rehaga. Dos
# pasadas por las 46 redes en un minuto bastaron para que la nube respondiera
# 429 (2026-11-24); un doble clic no debe repetir la lectura.
ESPERA_ACTUALIZAR = 2 * 60


def _resumen_actualizandose() -> bool:
    with _tasks_lock:
        tarea = _task_por_clave.get("resumen")
        return bool(tarea and _tasks.get(tarea, {}).get("active"))


@app.context_processor
def _marcas_para_la_barra():
    """
    La barra lateral pinta cada red con su estado si hay un resumen leído,
    aunque haya caducado: una marca de hace una hora es mejor pista que
    ninguna, y la portada ya dice de cuándo es la lectura.
    """
    with _state_lock:
        resumen = _state.get("resumen")
    if not resumen:
        return {"marcas_red": {}}
    try:
        return {"marcas_red": _marcas_red(resumen["redes"])}
    except Exception:
        return {"marcas_red": {}}


# ── Registro de temperatura y medidas eléctricas ─────────────────────────────
# Un hilo del propio proceso: con un solo worker no hace falta otro servicio, y
# comparte las sesiones de Casambi en vez de abrir otras (la nube responde 429
# si se inician muchas seguidas). Solo se consulta cada pocos minutos el estado
# de las redes que tienen algo que medir; la lista se rehace cada 6 h por si
# aparece una unidad nueva o una red que estaba sin gateway vuelve a subir datos.

REGISTRO_DB = DATA_DIR / "registro.db"
REGISTRO_REBUSCAR = 6 * 3600
HILOS_REGISTRO = 4

_registro_estado = {"redes": None, "buscado": 0.0, "purgado": 0.0,
                    "presencia": None, "hilo": None}


def _leer_lecturas(meta: dict) -> tuple[str, list | None, bool]:
    """(red, lecturas o None si falló, si tiene sensores de presencia)."""
    red = str(meta.get("id"))
    with _state_lock:
        client = _state["clients"].get(meta.get("account_id"))
    if client is None:
        return red, None, False
    try:
        state = client.get_network_state(red)
    except Exception:
        return red, None, False
    return red, registro.extraer(state), registro.tiene_presencia(state)


# Historial que la nube ya tiene y el registro propio no: hoy, los lux de
# LANCO, cuyo gateway los sube cada pocos segundos y la nube los guarda 60
# días. Se trae una vez por red y medida, la primera vez que el registro ve
# esa medida en la red. Por tramos de 12 h (unos 9.000 puntos, por debajo del
# límite de 20.000) y con pausa entre peticiones, porque la nube responde 429.
HISTORIAL_NUBE = {registro.LUZ: "lux"}
TRAMO_HISTORIAL = timedelta(hours=12)


def _cliente_de(red: str) -> CasambiClient:
    meta = _find_network_meta(red) or {}
    with _state_lock:
        client = _state["clients"].get(meta.get("account_id"))
    if client is None:
        raise CasambiAPIError("La red no pertenece a ninguna cuenta configurada.")
    return client


def _puntos_nube(client, red: str, clave: str, desde: datetime, hasta: datetime):
    """Los datapoints de `clave` entre dos horas UTC, a trozos."""
    # Una consulta de tanteo: la mayoría de redes no suben nada, y recorrer
    # 120 tramos vacíos sería perder minutos.
    tanteo = client.get_datapoints_tramo(red, clave, desde, hasta)
    if not tanteo["hay_mas"]:
        yield tanteo["puntos"]
        return
    pendientes, inicio = [], desde
    while inicio < hasta:
        pendientes.append((inicio, min(inicio + TRAMO_HISTORIAL, hasta)))
        inicio += TRAMO_HISTORIAL
    while pendientes:
        ini, fin = pendientes.pop(0)
        tramo = client.get_datapoints_tramo(red, clave, ini, fin)
        # Si no cupo, se parte en dos: así no se pierde ningún trozo.
        if tramo["hay_mas"] and fin - ini > timedelta(minutes=30):
            mitad = ini + (fin - ini) / 2
            pendientes[:0] = [(ini, mitad), (mitad, fin)]
            continue
        yield tramo["puntos"]
        time.sleep(1)


def _importar_historial(red: str, magnitud: str, conn) -> int:
    client = _cliente_de(red)
    hasta = datetime.now(timezone.utc)
    guardadas = 0
    for puntos in _puntos_nube(client, red, HISTORIAL_NUBE[magnitud],
                               hasta - timedelta(days=DIAS_DATAPOINTS), hasta):
        guardadas += registro.guardar(
            conn, red, registro.promediar_datapoints(puntos, magnitud))
    registro.marcar_importado(conn, red, magnitud, guardadas)
    if guardadas:
        app.logger.info("Registro: importadas %d medias de %s de la red %s desde "
                        "la nube", guardadas, magnitud,
                        (_find_network_meta(red) or {}).get("name") or red)
    return guardadas


# La ocupación sale del registro de presencia de la nube, no de la consulta
# propia: cada 15 min solo se vería si hay alguien en ese instante, y la nube
# guarda los tramos enteros. Se trae una vez al día, repitiendo el último día
# porque sus últimas horas llegan incompletas (ver registro.guardar_ocupacion).
IMPORTAR_PRESENCIA_CADA = 24 * 3600 * 1000
SOLAPE_PRESENCIA = timedelta(hours=24)
# Un tramo que empezó antes de la ventana no llega; con este margen solo se
# pierde uno que dure más de 12 h.
MARGEN_PRESENCIA = timedelta(hours=12)


def _importar_presencia(red: str, conn, dias: int = DIAS_DATAPOINTS) -> int:
    client = _cliente_de(red)
    hasta = datetime.now(timezone.utc)
    limite = int((hasta - timedelta(days=dias)).timestamp() * 1000)
    ultima = registro.ultima_hora_ocupacion(conn, red)
    desde_ms = limite if ultima is None else max(
        limite, ultima - int(SOLAPE_PRESENCIA.total_seconds() * 1000))
    desde_ms = desde_ms // registro.HORA * registro.HORA
    desde = datetime.fromtimestamp(desde_ms / 1000, timezone.utc)
    horas: dict = {}
    for puntos in _puntos_nube(client, red, "presence", desde - MARGEN_PRESENCIA, hasta):
        registro.sumar_ocupacion(puntos, horas)
    escritas = registro.guardar_ocupacion(conn, red, horas, desde_ms)
    registro.marcar_importado(conn, red, registro.PRESENCIA, escritas)
    if escritas:
        app.logger.info("Registro: %d horas de ocupación de la red %s desde la nube",
                        escritas, (_find_network_meta(red) or {}).get("name") or red)
    return escritas


def _ciclo_registro(ahora: float | None = None) -> dict:
    """Una pasada: lee, guarda lo nuevo y devuelve cifras para el log."""
    ahora = time.monotonic() if ahora is None else ahora
    if not _networks_loaded():
        _authenticate()
    redes = _get_networks()
    conocidas = _registro_estado["redes"]
    rebuscar = conocidas is None or ahora - _registro_estado["buscado"] > REGISTRO_REBUSCAR
    objetivo = redes if rebuscar else [m for m in redes if str(m.get("id")) in conocidas]

    with ThreadPoolExecutor(max_workers=HILOS_REGISTRO) as pool:
        leidas = list(pool.map(_leer_lecturas, objetivo))

    errores = sum(1 for _, filas, _ in leidas if filas is None)
    nuevas = 0
    conn = registro.abrir(REGISTRO_DB)
    try:
        for red, filas, _ in leidas:
            if filas:
                nuevas += registro.guardar(conn, red, filas)
        for red, filas, _ in leidas:
            for magnitud in {f[1] for f in filas or ()} & set(HISTORIAL_NUBE):
                if registro.importado(conn, red, magnitud):
                    continue
                try:
                    _importar_historial(red, magnitud, conn)
                except Exception:
                    # Se reintenta en la próxima búsqueda; no tumba la pasada.
                    app.logger.exception("No se pudo importar el historial de %s "
                                         "de la red %s", magnitud, red)
        if rebuscar:
            _registro_estado["presencia"] = {red for red, _, p in leidas if p}
        hoy = int(time.time() * 1000)
        for red in _registro_estado["presencia"] or ():
            hecha = registro.importado_en(conn, red, registro.PRESENCIA)
            if hecha is not None and hoy - hecha < IMPORTAR_PRESENCIA_CADA:
                continue
            try:
                _importar_presencia(red, conn)
            except Exception:
                app.logger.exception("No se pudo importar la presencia de la red %s",
                                     red)
        if ahora - _registro_estado["purgado"] > 86400:
            registro.purgar(conn, config.REGISTRO_DIAS)
            _registro_estado["purgado"] = ahora
    finally:
        conn.close()

    if rebuscar:
        _registro_estado["redes"] = {red for red, filas, _ in leidas if filas}
        _registro_estado["buscado"] = ahora
    # Si falla todo, lo probable es que la sesión haya caducado: se rehace
    # para la próxima pasada, igual que con el ↻ de la lista de redes.
    if objetivo and errores == len(objetivo):
        with _state_lock:
            _state["networks"] = None
    return {"consultadas": len(objetivo), "errores": errores, "nuevas": nuevas,
            "con_lecturas": len(_registro_estado["redes"] or ())}


def _bucle_registro() -> None:
    # Cinco minutos de margen: que no coincida con la primera visita ni con
    # la primera lectura del monitoreo, que es al minuto. Juntas, las dos
    # pasadas por las 46 redes llevan a la nube a responder 429.
    time.sleep(5 * 60)
    while True:
        try:
            cifras = _ciclo_registro()
            app.logger.info("Registro: %(nuevas)d lecturas nuevas de "
                            "%(consultadas)d redes (%(errores)d con error, "
                            "%(con_lecturas)d con algo que medir)", cifras)
        except Exception:
            app.logger.exception("Fallo en el registro de lecturas")
        time.sleep(config.REGISTRO_MINUTOS * 60)


def arrancar_registro() -> bool:
    """Lo llama wsgi.py. Devuelve si ha arrancado (no lo hace dos veces)."""
    if not config.REGISTRO_ACTIVO or _registro_estado["hilo"] is not None:
        return False
    hilo = threading.Thread(target=_bucle_registro, name="registro", daemon=True)
    _registro_estado["hilo"] = hilo
    hilo.start()
    return True


# ── Gráficas del registro: temperatura y potencia ────────────────────────────
# Leen del registro propio (ver más arriba): la nube no guarda ninguna de las dos.

# Las medidas con pestaña de gráfica, en el orden en que salen las pestañas. La
# clave va en la URL; la magnitud es el nombre que trae `sensors` en el estado.
SERIES = {
    "temperatura": {"magnitud": "Temperature", "titulo": "Temperatura", "unidad": "°C"},
    "potencia":    {"magnitud": "Power",       "titulo": "Potencia",    "unidad": "W"},
    "luz":         {"magnitud": registro.LUZ,  "titulo": "Luz",         "unidad": "lx"},
}
RANGOS_SERIE = {"24h": 1, "7d": 7, "30d": 30, "todo": None}
PUNTOS_GRAFICA = 200          # por unidad: más que eso no cabe en el ancho
TRAMO_MINIMO = 15 * 60 * 1000  # la cadencia del registro; menos no aporta


def _series_disponibles(network_id: str) -> list[dict]:
    """Las medidas con lecturas guardadas de la red, y desde cuándo."""
    if not REGISTRO_DB.is_file():
        return []
    conn = registro.abrir(REGISTRO_DB)
    try:
        primeras = {clave: registro.primera_lectura(conn, network_id, s["magnitud"])
                    for clave, s in SERIES.items()}
    finally:
        conn.close()
    return [
        {"clave": clave, **SERIES[clave],
         "desde": datetime.fromtimestamp(momento / 1000, config.zona_horaria())
                  .replace(tzinfo=None)}
        for clave, momento in primeras.items() if momento is not None
    ]


DIAS_OCUPACION = (7, 30, 60)
# Menos de 10 minutos observados en una casilla (un día de la semana a una
# hora, sumando todas las semanas) no dan para un porcentaje: queda en blanco.
OBSERVADO_MINIMO = 600


def _ocupacion_desde(network_id: str) -> datetime | None:
    """Desde cuándo hay ocupación guardada de la red, o None si no hay."""
    if not REGISTRO_DB.is_file():
        return None
    conn = registro.abrir(REGISTRO_DB)
    try:
        (hora,) = conn.execute("SELECT MIN(hora) FROM ocupacion WHERE red = ?",
                               (str(network_id),)).fetchone()
    finally:
        conn.close()
    if hora is None:
        return None
    return datetime.fromtimestamp(hora / 1000, config.zona_horaria()).replace(
        tzinfo=None)


def _desfase_minutos() -> int:
    # Guatemala no cambia de hora, así que un desfase fijo basta.
    return int(datetime.now(config.zona_horaria()).utcoffset().total_seconds() // 60)


def _tramo(desde: int, hasta: int) -> int:
    """Ancho del promedio para que la gráfica no pase de PUNTOS_GRAFICA."""
    bruto = -(-(hasta - desde) // PUNTOS_GRAFICA)
    return max(1, -(-bruto // TRAMO_MINIMO)) * TRAMO_MINIMO


# ── Imágenes de la red (galería y fotos de elementos) ────────────────────────
# La galería de Casambi (network['photos']) trae las posiciones de los
# elementos colocados sobre cada foto; las imágenes se descargan una sola vez
# y se cachean en data/images/<image_id>.png (los IDs son inmutables).

IMAGES_DIR = DATA_DIR / "images"


def _download_network_images(network_id: str, network: dict) -> Path:
    """Descarga las fotos de la galería y los iconos de las unidades colocadas."""
    client = _client_for(network_id)
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    if client is None:
        return IMAGES_DIR

    photos = network.get("photos") or []
    unit_image_map = {
        u.get("id"): u.get("image")
        for u in network.get("units", []) if u.get("image")
    }

    image_ids: set[str] = set()
    for photo in photos:
        if photo.get("image"):
            image_ids.add(photo["image"])
        for ctrl in photo.get("controls") or []:
            icon = unit_image_map.get(ctrl.get("unit"))
            if icon:
                image_ids.add(icon)

    # Iconos de los elementos colocados en planos manuales (subidos en la web) y
    # de las unidades que el usuario haya asociado a un nodo de cobertura.
    for plano in _load_planos(network_id):
        uids = list(plano.get("markers", {}))
        uids += [n.get("unit_id")
                 for n in (plano.get("cobertura") or {}).get("nodos", [])]
        for uid in uids:
            try:
                icon = unit_image_map.get(int(uid))
            except (TypeError, ValueError):
                continue
            if icon:
                image_ids.add(icon)

    for img_id in image_ids:
        path = IMAGES_DIR / f"{img_id}.png"
        if path.exists():
            continue
        try:
            path.write_bytes(client.get_image(network_id, img_id))
        except (CasambiAPIError, OSError):
            pass  # la foto simplemente no aparecerá en el reporte
    return IMAGES_DIR


# ── Planos manuales (subidos por el usuario en PDF/JPG/PNG) ──────────────────
# Para redes sin galería (o con planos arquitectónicos formales) el usuario
# sube un plano y coloca los elementos haciendo clic. Se persiste en
# data/planos_<red>.json como [{"id", "name", "image", "markers"}], donde
# markers = {unit_id: {"x": 0-1, "y": 0-1}} (coordenadas relativas, igual que
# la galería de Casambi). Las imágenes viven en data/planos/ como PNG.
#
# Un plano importado del Simulador de Cobertura (.casambi) añade dos claves:
# "origen": "cobertura" y un bloque "cobertura" con los nodos y las paredes ya
# en relativas (ver cobertura.py). Sus nodos NO son `markers`: los coloca el
# simulador, no el usuario, así que ese plano no admite el flujo de clic para
# situar elementos — solo asociar cada nodo con una unidad real de la red.

PLANOS_DIR = DATA_DIR / "planos"
PLANO_ALLOWED_EXT = {".pdf", ".jpg", ".jpeg", ".png"}
PLANO_MAX_PX = 2200  # lado máximo de la imagen guardada


def _planos_path(network_id: str) -> Path:
    return DATA_DIR / f"planos_{network_id}.json"


def _load_planos(network_id: str) -> list:
    return _read_json(_planos_path(network_id), [])


def _save_planos(network_id: str, items: list) -> None:
    with _net_lock(network_id):
        _write_json(_planos_path(network_id), items)


def _pdf_to_image(data: bytes, page_num: int) -> Image.Image:
    """Convierte una página de un PDF a imagen (PyMuPDF, sin binarios externos)."""
    import pymupdf  # import diferido: el resto de la app funciona sin PyMuPDF

    doc = pymupdf.open(stream=data, filetype="pdf")
    if doc.page_count > config.MAX_PLANO_PAGINAS_PDF:
        raise ValueError(
            f"El PDF tiene {doc.page_count} páginas; el máximo es "
            f"{config.MAX_PLANO_PAGINAS_PDF}."
        )
    if not 1 <= page_num <= doc.page_count:
        raise ValueError(f"El PDF tiene {doc.page_count} página(s); pediste la {page_num}")

    # El dpi fijo era un riesgo: una página de plano muy grande genera un pixmap
    # enorme antes de que el thumbnail lo reduzca. Se baja el dpi lo necesario
    # para no pasar del tope de píxeles.
    pagina = doc[page_num - 1]
    dpi = 150
    ancho_pt, alto_pt = pagina.rect.width, pagina.rect.height
    pixeles = (ancho_pt / 72 * dpi) * (alto_pt / 72 * dpi)
    if pixeles > config.MAX_IMAGE_PIXELS:
        dpi = max(36, int(dpi * (config.MAX_IMAGE_PIXELS / pixeles) ** 0.5))

    pix = pagina.get_pixmap(dpi=dpi)
    return Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")


# ── Intensidades de escena (editadas por el usuario) ─────────────────────────
# El API de Casambi no expone el nivel de dimming programado en cada escena,
# así que se permite anotarlo manualmente y se persiste en data/<red>.json
# con la forma {scene_id: {unit_id: nivel}}.

def _levels_path(network_id: str) -> Path:
    return DATA_DIR / f"scene_levels_{network_id}.json"


def _load_scene_levels(network_id: str) -> dict:
    return _read_json(_levels_path(network_id), {})


def _save_scene_level(network_id: str, scene_id: str, unit_id: str, level: str) -> None:
    # Lee, modifica y escribe el fichero entero, así que sin el lock dos
    # anotaciones simultáneas sobre la misma red perderían una.
    with _net_lock(network_id):
        levels = _load_scene_levels(network_id)
        scene_levels = levels.setdefault(str(scene_id), {})
        if level == "":
            scene_levels.pop(str(unit_id), None)
        else:
            scene_levels[str(unit_id)] = level
        _write_json(_levels_path(network_id), levels)


# ── Color de escena (capturado de la red real) ───────────────────────────────
# Como la intensidad, la API no guarda el color de cada luminaria en la escena:
# solo se obtiene activándola y leyendo el estado. A diferencia de la
# intensidad no se edita a mano, así que va en su propio fichero,
# data/scene_colors_<red>.json, con la forma
# {scene_id: {unit_id: {"rgb": "#B700FF", "blanco": 100}}}.

# Controles del perfil (/v1/fixtures/{id}) que significan que la luminaria
# tiene color. Si el perfil no trae ninguno, lo guardado no se muestra.
_CONTROLES_DE_COLOR = {"rgb", "white"}


def _colors_path(network_id: str) -> Path:
    return DATA_DIR / f"scene_colors_{network_id}.json"


def _load_scene_colors(network_id: str) -> dict:
    return _read_json(_colors_path(network_id), {})


def _save_scene_colors(network_id: str, scene_id: str, colores: dict) -> None:
    """Guarda lo capturado de una escena; un `None` borra el color de esa unidad.

    Borrar importa: si una luminaria deja de reportar color porque le
    cambiaron el perfil, el color de la captura anterior ya no es verdad.
    """
    with _net_lock(network_id):
        todos = _load_scene_colors(network_id)
        escena = todos.setdefault(str(scene_id), {})
        for unit_id, color in colores.items():
            if color:
                escena[str(unit_id)] = color
            else:
                escena.pop(str(unit_id), None)
        if not escena:
            todos.pop(str(scene_id), None)
        _write_json(_colors_path(network_id), todos)


def _color_de_estado(unidad: dict) -> dict | None:
    """Color y blanco que reporta una unidad en el estado en vivo.

    En el estado, `controls` viene anidado (`[[{...}]]`). El color llega como
    `"rgb(183,  0, 255)"`, con espacios irregulares; se guarda en hexadecimal,
    que es lo que entienden a la vez el navegador y openpyxl.
    """
    controles = [c for grupo in (unidad.get("controls") or [])
                 for c in (grupo if isinstance(grupo, list) else [grupo])
                 if isinstance(c, dict)]
    color: dict = {}
    for c in controles:
        if c.get("type") == "Color":
            m = re.fullmatch(r"\s*rgb\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)\s*",
                             str(c.get("rgb") or ""))
            if m:
                color["rgb"] = "#{:02X}{:02X}{:02X}".format(
                    *(min(255, int(v)) for v in m.groups()))
        elif c.get("type") == "White" and isinstance(c.get("value"), (int, float)):
            color["blanco"] = round(c["value"] * 100)
    return color or None


def _admite_color(fixture: dict | None) -> bool:
    """Si el perfil actual de la luminaria tiene color.

    Sin perfil (la descarga de modelos falló) no se sabe; se da por bueno
    para no esconder lo capturado por un fallo de red.
    """
    if not fixture or not fixture.get("controls"):
        return True
    controles = fixture["controls"]
    if isinstance(controles, dict):
        controles = list(controles.values())
    return any(isinstance(c, dict) and (c.get("type") or "").lower() in _CONTROLES_DE_COLOR
               for c in controles)


def _colores_vigentes(network_id: str, data: dict) -> dict:
    """Colores capturados, sin los de luminarias cuyo perfil ya no tiene color.

    Una CBU-PWM4 puede pasar de RGBW a un canal regulable desde la app de
    Casambi y, en principio, conservar su ID. Lo capturado entonces sigue en el fichero hasta
    la próxima captura, pero no debe verse: se filtra aquí, con el perfil que
    trae la descarga actual, y lo usan igual la interfaz y el Excel.
    """
    fixtures = data.get("fixtures") or {}
    perfil = {u.get("id"): fixtures.get(u.get("fixtureId"))
              for u in data["network"].get("units", [])}
    vigentes = {}
    for scene_id, unidades in _load_scene_colors(str(network_id)).items():
        filtrado = {uid: c for uid, c in unidades.items()
                    if _admite_color(perfil.get(int(uid)) if uid.isdigit() else None)}
        if filtrado:
            vigentes[scene_id] = filtrado
    return vigentes


# ── Configuración de botones de pulsadores (anotada por el usuario) ──────────
# El API no expone cuántos botones físicos tiene un pulsador ni qué hace cada
# uno, así que se anota manualmente y se persiste en data/buttons_<red>.json
# con la forma {unit_id: {"count": n, "buttons": {n: {"usa": ..., "programado": ...}}}}.

BUTTON_USA_OPTIONS = ["Luminaria", "Elemento", "Grupo", "Escena"]


def _buttons_path(network_id: str) -> Path:
    return DATA_DIR / f"buttons_{network_id}.json"


def _load_buttons(network_id: str) -> dict:
    return _read_json(_buttons_path(network_id), {})


def _save_buttons(network_id: str, cfg: dict) -> None:
    with _net_lock(network_id):
        _write_json(_buttons_path(network_id), cfg)


# ── Configuración de sensores (anotada por el usuario) ───────────────────────
# El API no expone el modo de operación de un sensor (presencia/ausencia) ni
# qué escena activa; se anota manualmente y se persiste en data/sensors_<red>.json
# con la forma {unit_id: {"modo", "escena_presencia", "escena_ausencia"}}.
# Los sensores solo activan escenas: en modo "Presencia + Ausencia" llevan una
# escena para cada evento; en los otros modos solo una.

SENSOR_MODO_OPTIONS = ["Presencia", "Ausencia", "Presencia + Ausencia"]


def _sensors_path(network_id: str) -> Path:
    return DATA_DIR / f"sensors_{network_id}.json"


def _load_sensors(network_id: str) -> dict:
    return _read_json(_sensors_path(network_id), {})


def _save_sensors(network_id: str, cfg: dict) -> None:
    with _net_lock(network_id):
        _write_json(_sensors_path(network_id), cfg)


# ── Horarios (anotados por el usuario) ────────────────────────────────────────
# El API de Casambi no expone los timers/horarios de la red; se documentan
# manualmente y se persisten en data/schedules_<red>.json como una lista de
# {"id", "nombre", "dias", "encendido", "apagado", "escena", "habilitado"}.

def _schedules_path(network_id: str) -> Path:
    return DATA_DIR / f"schedules_{network_id}.json"


def _load_schedules(network_id: str) -> list:
    return _read_json(_schedules_path(network_id), [])


def _save_schedules(network_id: str, items: list) -> None:
    with _net_lock(network_id):
        _write_json(_schedules_path(network_id), items)


# ── Bitácora de la red (anotada por el usuario y por la propia app) ──────────
# Las demás anotaciones describen cómo está la red *ahora*. Esta describe cómo
# llegó a estarlo: quién tocó qué, cuándo y a petición de quién. Es lo que
# permite sostener una versión de los hechos cuando un cliente pide un cambio
# sobre otro anterior, o discute uno que no recuerda haber pedido.
#
# Se persiste en data/bitacora_<red>.json, del más reciente al más antiguo.

BITACORA_TIPOS = [
    "Instalación",
    "Cambio de configuración",
    "Avería / reparación",
    "Mantenimiento",
    "Visita de diagnóstico",
    "Ampliación",
    "Otro",
]

# Ventana dentro de la cual varias entradas automáticas iguales se funden en
# una. Sin esto, anotar diez niveles de escena seguidos dejaría diez líneas
# idénticas y la bitácora sería ilegible justo cuando más falta hace.
BITACORA_FUSION_MINUTOS = 30

_BITACORA_FMT = "%Y-%m-%dT%H:%M"


def _bitacora_path(network_id: str) -> Path:
    return DATA_DIR / f"bitacora_{network_id}.json"


def _load_bitacora(network_id: str) -> list:
    return _read_json(_bitacora_path(network_id), [])


def _save_bitacora(network_id: str, items: list) -> None:
    with _net_lock(network_id):
        _write_json(_bitacora_path(network_id), items)


def _tecnico() -> str:
    """
    Quién está haciendo el cambio.

    En la web sale del JWT de Cloudflare Access, así que no hay que teclearlo ni
    se puede falsear. En el escritorio vale "escritorio", lo que de paso marca
    solas las entradas hechas desde el laboratorio.
    """
    return getattr(g, "user_email", "") or "desconocido"


def _ahora() -> str:
    # La hora de Guatemala, no la del servidor: ver config.ahora().
    return config.ahora().strftime(_BITACORA_FMT)


def _bitacora_anotar(network_id: str, tipo: str, descripcion: str) -> None:
    """
    Añade una entrada automática al guardar una anotación.

    Una bitácora que dependa de que alguien se acuerde de escribirla se abandona
    a los dos meses. Estas se generan solas, así que siempre queda rastro de qué
    se tocó y cuándo, aunque nadie documente el porqué.
    """
    with _net_lock(network_id):
        items = _load_bitacora(network_id)
        tecnico, ahora = _tecnico(), _ahora()

        # Diez ajustes seguidos son un trabajo, no diez trabajos: si la entrada
        # más reciente es automática, del mismo técnico y la misma descripción,
        # se actualiza en vez de apilar otra.
        if items:
            ultima = items[0]
            if (ultima.get("origen") == "automatica"
                    and ultima.get("tecnico") == tecnico
                    and ultima.get("descripcion") == descripcion):
                try:
                    creada = datetime.strptime(ultima.get("creado", ""), _BITACORA_FMT)
                except ValueError:
                    creada = None
                if creada is not None and (
                        config.ahora() - creada).total_seconds() <= BITACORA_FUSION_MINUTOS * 60:
                    ultima["veces"] = int(ultima.get("veces", 1)) + 1
                    ultima["fecha"] = ahora
                    _write_json(_bitacora_path(network_id), items)
                    return

        items.insert(0, {
            "id": max((int(i.get("id", 0)) for i in items), default=0) + 1,
            "fecha": ahora,
            "tecnico": tecnico,
            "tipo": tipo,
            "solicitado_por": "",
            "descripcion": descripcion,
            "pendiente": "",
            "origen": "automatica",
            "veces": 1,
            "creado": ahora,
            "editado": None,
        })
        _write_json(_bitacora_path(network_id), items)


# ── Clasificación y preparación de datos para las vistas ─────────────────────

SENSOR_TYPES = {"sensor", "occupancysensor", "lightsensor", "motionsensor", "multisensor"}
SENSOR_CONTROLS = {"Presence", "Lux", "Motion", "Temperature", "Humidity", "PIR",
                   "OccupancySensor", "LightSensor"}
SWITCH_TYPES = {"batteryswitch", "switch", "pushbutton"}


def _is_luminaria(u: dict) -> bool:
    return u.get("type") == "Luminaire" or (
        u.get("type") not in ("BatterySwitch", "Switch", "Sensor", "Gateway")
        and any(c.get("type", "") in ("Dimmer", "OnOff", "ColorTemperature", "RGB")
                for c in u.get("controls", []))
    )


def _is_sensor(u: dict) -> bool:
    return (u.get("type") or "").lower() in SENSOR_TYPES or any(
        c.get("type", "") in SENSOR_CONTROLS for c in u.get("controls", [])
    )


def _is_pulsador(u: dict) -> bool:
    return (u.get("type") or "").lower() in SWITCH_TYPES or "PushButton" in [
        c.get("type", "") for c in u.get("controls", [])
    ]


def _clave_natural(texto) -> list:
    """
    Clave de orden que lee los números como números: «Luz 2» antes que «Luz 10».

    Casi todos los nombres de una instalación acaban en un número correlativo, y
    el orden alfabético los baraja justo donde más estorba: el desplegable con
    el que se colocan los elementos sobre el plano, que en una red grande pasa
    de cien entradas y se recorre a ojo.
    """
    return [(0, int(t)) if t.isdigit() else (1, t.casefold())
            for t in re.split(r"(\d+)", str(texto)) if t]


# ── Globo de estado sobre los marcadores del plano ───────────────────────────
# Lo que se ve al pasar el ratón por un marcador: si la luminaria está
# encendida, apagada o regulada, su color si es RGBW y lo demás que mande el
# estado. Se arma aquí y no en el JS para que las reglas (qué cuenta como
# apagada, cuándo no hay lectura) sean las mismas que en Conectividad.

# Controles del estado que ya tienen su propia línea en el globo. Cualquier
# otro se enseña tal cual, con su nombre: así un tipo nuevo no desaparece.
_CONTROLES_CONOCIDOS = {"Dimmer", "OnOff", "Color", "White", "Presence", "Lux",
                        "BatteryLevel", "Overheat", "PushButton"}


def _controles_vivos(live: dict) -> list[dict]:
    return [c for grupo in (live.get("controls") or [])
            for c in (grupo if isinstance(grupo, list) else [grupo])
            if isinstance(c, dict)]


def _texto_luz(live: dict) -> str:
    """«Apagada», «Encendida» o «Regulada al 40 %», según on y dimLevel."""
    nivel = live.get("dimLevel")
    if not live.get("on") or nivel == 0:
        return "Apagada"
    if nivel is None or nivel >= 0.995:
        return "Encendida"
    return f"Regulada al {round(nivel * 100)} %"


def _estado_para_plano(elementos: list, state_units: dict, dispositivos: list,
                       grupos_por_id: dict) -> dict:
    """{unit_id: {titulo, estado, clase, color, filas}} para el globo del plano."""
    por_id = {str(d["id"]): d for d in dispositivos}
    globos = {}
    for e in elementos:
        uid = str(e["id"])
        live = state_units.get(e["id"]) or state_units.get(uid) or {}
        diag = por_id.get(uid, {})
        estado = diag.get("estado") or EST_SIN_LECTURA
        responde = estado == "Responde"
        filas: list[list[str]] = []
        color = None

        if responde:
            controles = _controles_vivos(live)
            if e.get("category") == "Luminaria" or live.get("dimLevel") is not None:
                filas.append(["Luz", _texto_luz(live)])
            dimmers = [c for c in controles if c.get("type") == "Dimmer"
                       and isinstance(c.get("value"), (int, float))]
            # Con un solo canal ya lo dice «Luz»; con varios, cada uno.
            if len(dimmers) > 1:
                for c in dimmers:
                    filas.append([c.get("name") or "Canal", f"{round(c['value'] * 100)} %"])
            vivo_color = _color_de_estado(live)
            if vivo_color and vivo_color.get("rgb"):
                color = vivo_color["rgb"]
                filas.append(["Color", color])
            if vivo_color and vivo_color.get("blanco") is not None:
                filas.append(["Blanco", f"{vivo_color['blanco']} %"])
            for c in controles:
                tipo, valor = c.get("type"), c.get("value")
                if tipo == "OnOff" and isinstance(valor, (int, float)):
                    filas.append([c.get("name") or "Relé",
                                  "Encendido" if valor else "Apagado"])
                elif tipo == "Presence" and c.get("status") in ("present", "absent"):
                    filas.append(["Presencia", "Hay alguien" if c["status"] == "present"
                                  else "Nadie"])
                elif tipo == "Lux" and isinstance(valor, (int, float)):
                    filas.append(["Luz natural", f"{round(valor)} lx"])
                elif tipo == "BatteryLevel" and isinstance(valor, (int, float)):
                    filas.append(["Batería", f"{round(valor * 100)} %"])
                elif tipo == "Overheat" and c.get("status"):
                    filas.append(["Sobrecalentamiento", "No" if c["status"] == "ok"
                                  else str(c["status"])])
                elif tipo not in _CONTROLES_CONOCIDOS and tipo:
                    dato = valor if valor is not None else c.get("status")
                    if dato is not None:
                        filas.append([c.get("name") or tipo, str(dato)])
            if diag.get("escena") and diag["escena"] != "-":
                filas.append(["Escena activa", diag["escena"]])

        temperatura = temperatura_unidad(live)
        if temperatura:
            filas.append(["Temperatura", texto_temperatura(temperatura)])
        medida = medida_electrica(live)
        if medida:
            filas.append(["Medición", texto_medida(medida)])
        if diag.get("aviso"):
            filas.append(["Aviso", diag["aviso"]])
        modelo = " ".join(x for x in (e.get("vendor"), e.get("model")) if x and x != "-")
        if modelo:
            filas.append(["Modelo", modelo])
        grupo = grupos_por_id.get(live.get("groupId") or e.get("groupId"))
        if grupo:
            filas.append(["Grupo", grupo])

        globos[uid] = {
            "titulo": f"{e.get('name') or 'ID ' + uid} · ID {uid}",
            "estado": estado,
            "clase": estado.lower().replace(" ", "-"),
            "color": color,
            "filas": filas,
        }
    return globos


def _build_report_context(network_id: str, data: dict) -> dict:
    network = data["network"]
    fixtures = data["fixtures"]

    units = network.get("units", [])
    groups = network.get("groups", [])
    scenes = network.get("scenes", [])

    group_map = {g["id"]: g.get("name", "-") for g in groups}
    unit_map = {u.get("id"): u.get("name", str(u.get("id"))) for u in units}

    type_counts = Counter(_classify_unit(u) for u in units)
    state_units = {u.get("id"): u for u in data["state"].get("units", [])}

    def enrich(u: dict) -> dict:
        fid = u.get("fixtureId")
        fixture = fixtures.get(fid, {}) if fid else {}
        gid = u.get("groupId", 0)
        return {
            "id": u.get("id", "-"),
            "name": u.get("name", "-"),
            "category": _classify_unit(u),
            "type": u.get("type", "-"),
            "vendor": fixture.get("vendor") or fixture.get("manufacturer") or "-",
            "model": fixture.get("model") or fixture.get("name") or "-",
            "address": u.get("address", "-"),
            "firmware": u.get("firmwareVersion", "-"),
            "fixture_id": u.get("fixtureId", "-"),
            "group": group_map.get(gid, "-") if gid else "-",
            "controls": _fixture_controls_summary(fixture) or _controls_summary(u) or "-",
            "temperatura": temperatura_unidad(state_units.get(u.get("id"), {})),
            "medida": medida_electrica(state_units.get(u.get("id"), {})),
            # Presencia y luz: de los sensores y de las luminarias que los llevan
            # integrados (las McWong PSC-BL de los MM)
            "lectura": celdas_lectura(lectura_sensor(state_units.get(u.get("id"), {})),
                                      capacidad_de_unidad(u, fixture)),
        }

    elementos = sorted((enrich(u) for u in units),
                       key=lambda e: (e["category"], _clave_natural(e["name"])))
    luminarias = sorted(
        (enrich(u) for u in units if _is_luminaria(u)),
        key=lambda e: (_clave_natural(e["group"]), _clave_natural(e["name"])),
    )
    sensores = sorted((enrich(u) for u in units if _is_sensor(u)),
                      key=lambda e: _clave_natural(e["name"]))
    pulsadores = sorted((enrich(u) for u in units if _is_pulsador(u)),
                        key=lambda e: _clave_natural(e["name"]))

    # Configuración anotada de cada sensor
    sensor_cfg = _load_sensors(str(network_id))
    for s in sensores:
        cfg = sensor_cfg.get(str(s["id"]), {})
        s["modo"] = cfg.get("modo", "")
        s["escena_presencia"] = cfg.get("escena_presencia", "")
        s["escena_ausencia"] = cfg.get("escena_ausencia", "")

    # Botones anotados de cada pulsador
    button_cfg = _load_buttons(str(network_id))
    for p in pulsadores:
        cfg = button_cfg.get(str(p["id"]), {})
        count = int(cfg.get("count") or 0)
        saved = cfg.get("buttons", {})
        p["btn_count"] = count
        p["buttons"] = [
            {
                "n": n,
                "usa": saved.get(str(n), {}).get("usa", ""),
                "programado": saved.get(str(n), {}).get("programado", ""),
            }
            for n in range(1, count + 1)
        ]

    # Grupos con sus dispositivos (id + nombre, para enlazar a Elementos)
    group_units: dict[int, list[dict]] = {}
    for u in units:
        gid = u.get("groupId")
        if gid:
            group_units.setdefault(gid, []).append({
                "id": u.get("id"),
                "name": u.get("name", str(u.get("id"))),
            })

    grupos = [
        {
            "id": g.get("id"),
            "name": g.get("name", "-"),
            "count": len(group_units.get(g.get("id"), [])),
            "devices": sorted(group_units.get(g.get("id"), []),
                              key=lambda d: _clave_natural(d["name"])),
        }
        for g in sorted(groups, key=lambda g: _clave_natural(g.get("name", "")))
    ]

    # Escenas con sus dispositivos e intensidades anotadas
    saved_levels = _load_scene_levels(str(network_id))
    saved_colors = _colores_vigentes(str(network_id), data)
    # Solo las de perfil conocido con color: la columna Color sale en las
    # escenas que tienen alguna, antes incluso de la primera captura.
    con_color = {u.get("id") for u in units
                 if fixtures.get(u.get("fixtureId"), {}).get("controls")
                 and _admite_color(fixtures.get(u.get("fixtureId")))}
    escenas = []
    for s in sorted(scenes, key=lambda s: s.get("position", 0)):
        raw = s.get("units", {})
        ids = [v.get("id") for v in (raw.values() if isinstance(raw, dict) else raw)]
        scene_levels = saved_levels.get(str(s.get("id")), {})
        scene_colors = saved_colors.get(str(s.get("id")), {})
        devices = sorted(
            (
                {
                    "id": i,
                    "name": unit_map.get(i, str(i)),
                    "level": scene_levels.get(str(i), ""),
                    "color": scene_colors.get(str(i)),
                }
                for i in ids if i is not None
            ),
            key=lambda d: _clave_natural(d["name"]),
        )
        escenas.append({
            "id": s.get("id", "-"),
            "name": s.get("name", "-"),
            "type": s.get("type", "-"),
            "count": len(devices),
            "devices": devices,
            "hay_color": any(d["color"] or d["id"] in con_color for d in devices),
        })

    # Catálogo de nombres por tipo, para el desplegable "Programado" de los
    # botones. Si un nombre se repite, se le añade el ID para distinguirlo.
    def _catalog_names(items: list[dict]) -> list[str]:
        counts = Counter(i["name"] for i in items)
        return [
            f'{i["name"]} (ID {i["id"]})' if counts[i["name"]] > 1 else i["name"]
            for i in items
        ]

    catalogo_botones = {
        "Luminaria": _catalog_names(luminarias),
        "Elemento": _catalog_names(elementos),
        "Grupo": _catalog_names(grupos),
        "Escena": _catalog_names(escenas),
    }

    return {
        "network_id": network_id,
        "network": network,
        "fetched_at": data["fetched_at"],
        "nota_sin_lectura": NOTA_SIN_LECTURA,
        "catalogo_botones": catalogo_botones,
        "conexion": diagnostico_conectividad(network, data["state"]),
        "historial": historial_conexion(network, data["state"],
                                        data.get("registro_conexion")),
        "texto_sin_historial": TEXTO_SIN_HISTORIAL,
        "summary": {
            "total": len(units),
            "luminarias": type_counts.get("Luminaria", 0),
            "sensores": type_counts.get("Sensor", 0),
            "pulsadores": type_counts.get("Pulsador / Botonera", 0),
            "gateways": type_counts.get("Gateway", 0),
            "grupos": len(groups),
            "escenas": len(scenes),
        },
        "elementos": elementos,
        # El desplegable para colocar sobre el plano va por ID y sin agrupar: el
        # número que se lee en el marcador es el que se busca en la lista, así
        # que cualquier otro orden obliga a traducir de un nombre a un número.
        "elementos_por_id": sorted(elementos, key=lambda e: _clave_natural(e["id"])),
        "luminarias": luminarias,
        "sensores": sensores,
        "pulsadores": pulsadores,
        "grupos": grupos,
        "escenas": escenas,
        "horarios": _load_schedules(str(network_id)),
        "bitacora": _load_bitacora(str(network_id)),
        "bitacora_tipos": BITACORA_TIPOS,
        "planos": _load_planos(str(network_id)),
        # Mapa unit_id → nombre/categoría para el editor de planos (JS)
        "elementos_map": {
            str(e["id"]): {
                "name": e["name"],
                "cat": e["category"].lower().replace(" ", "").replace("/", ""),
            }
            for e in elementos
        },
        "estado_plano": _estado_para_plano(
            elementos, state_units,
            diagnostico_conectividad(network, data["state"])["dispositivos"],
            {g.get("id"): g.get("name") for g in groups}),
    }


# ── Autorización por red ──────────────────────────────────────────────────────

# El network_id llega en la URL y se interpola en nombres de fichero
# (planos_<id>.json, plano_<id>_<n>.png), así que restringirlo a este alfabeto
# es lo que impide que una ruta inventada escriba donde no debe. Flask ya
# descarta las barras, pero no los puntos.
_RE_NETWORK_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def require_network(vista):
    """
    Comprueba que el network_id es plausible y que la red es de una cuenta
    nuestra, antes de que la vista toque disco o la nube.

    Solo `network_view` lo comprobaba, así que cualquier otra ruta atendía un id
    inventado. Cuando las redes aún no están cargadas no se puede verificar la
    pertenencia; se deja pasar, porque sin cliente autenticado ninguna vista
    llega a servir datos, y cada una ya resuelve ese caso a su manera (pantalla
    de carga o error).
    """
    @functools.wraps(vista)
    def envoltorio(network_id, *args, **kwargs):
        if not _RE_NETWORK_ID.match(str(network_id)):
            abort(404)
        if _networks_loaded() and _find_network_meta(network_id) is None:
            abort(404)
        return vista(network_id, *args, **kwargs)

    return envoltorio


def con_lock_de_red(vista):
    """
    Serializa la vista por red.

    Las anotaciones se guardan leyendo el fichero entero, modificándolo y
    reescribiéndolo, así que dos peticiones simultáneas sobre la misma red
    perdían una de las dos. En `scene_capture` hay además una razón física: dos
    activaciones a la vez sobre la misma instalación se estorban.

    Va siempre **después** de require_network: si se tomara el lock antes de
    validar, cada id inventado dejaría una entrada en _net_locks y la memoria
    crecería sin tope.
    """
    @functools.wraps(vista)
    def envoltorio(network_id, *args, **kwargs):
        with _net_lock(network_id):
            return vista(network_id, *args, **kwargs)

    return envoltorio


# ── Errores ───────────────────────────────────────────────────────────────────

@app.errorhandler(credentials.CredentialsError)
def _error_credenciales(e):
    """
    Un fallo del almacén de credenciales, explicado en pantalla.

    Cubre de una vez los sitios que llaman a `credentials` sin capturar
    (`index`, `ajustes`, `_pantalla_carga`, `network_view`). El caso típico en
    el servidor es arrancar con una CASAMBI_SECRET_KEY distinta de la que cifró
    el fichero: sin esto, la respuesta era un 500 sin pista alguna.
    """
    app.logger.error("Fallo de credenciales: %s", e)
    return render_template(
        "error.html",
        titulo="No se pudo acceder a las credenciales",
        mensaje=str(e),
        ayuda="Revisa la configuración del servidor. Si el mensaje habla de "
              "descifrado, la clave del servidor no es la misma con la que se "
              "guardaron las cuentas.",
        enlace_ajustes=True,
    ), 500


@app.errorhandler(413)
def _error_demasiado_grande(e):
    """Subida por encima de MAX_CONTENT_LENGTH, explicada en vez de cortada."""
    limite = config.MAX_CONTENT_LENGTH // (1024 * 1024)
    mensaje = f"El archivo supera el límite de {limite} MB."
    if request.is_json or request.accept_mimetypes.best == "application/json":
        return jsonify({"ok": False, "error": mensaje}), 413
    flash(mensaje, "error")
    destino = request.referrer or url_for("index")
    return redirect(destino), 302


@app.after_request
def _cabeceras_de_seguridad(resp):
    """
    Cabeceras que no cuestan nada y cierran clases enteras de problema.

    Sin 'unsafe-inline': los <script> embebidos llevan el nonce de
    `csp_nonce()` y no hay manejadores en atributos (`onclick`) ni atributos
    `style`; lo que antes iba en `style` va en `data-*` y lo aplica el JS, que
    sí puede tocar `.style`. Al añadir un script o un estilo, respétalo o la
    página se rompe en silencio. HSTS solo en modo web: en el escritorio se
    sirve por http en 127.0.0.1 y forzaría al navegador a rechazar la propia app.
    """
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "DENY")
    resp.headers.setdefault("Referrer-Policy", "same-origin")
    resp.headers.setdefault("Content-Security-Policy", (
        "default-src 'self'; "
        f"script-src 'self' 'nonce-{csp_nonce()}'; "
        "style-src 'self'; "
        "img-src 'self' data:; "
        "frame-ancestors 'none'; "
        "base-uri 'self'; "
        "form-action 'self'"
    ))
    if not config.ES_ESCRITORIO:
        resp.headers.setdefault(
            "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
        )
    return resp


# ── Rutas ─────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    if not credentials.is_configured(_HOME):
        return redirect(url_for("ajustes"))

    if not _networks_loaded():
        tarea = _start_loading("auth", lambda p: _authenticate(p))
        return _pantalla_carga("Conectando con Casambi Cloud", url_for("index"),
                               tarea)

    resumen = _resumen_vigente()
    if resumen is None:
        tarea = _start_loading("resumen", _cargar_resumen)
        return _pantalla_carga("Leyendo el estado de las redes",
                               url_for("index"), tarea)

    avisos = avisos_portada(resumen["redes"])
    return render_template(
        "index.html",
        networks=_get_networks(),
        error=_error_autenticacion(),
        current_id=None,
        cuentas=credentials.list_accounts(_HOME),
        resumen=resumen,
        cifras=_cifras_portada(resumen["redes"]),
        avisos=avisos,
        marcas=_marcas_red(resumen["redes"], avisos),
        dias_resumen=DIAS_RESUMEN,
        version_resumen=_version_resumen(),
        actualizando=_resumen_actualizandose(),
        umbral=UMBRALES_PORTADA,
        caduca_min=VIDA_RESUMEN // 60,
        monitor_minutos=config.MONITOR_MINUTOS if config.MONITOR_ACTIVO else None,
    )


@app.route("/resumen/version")
def resumen_version():
    """La portada abierta pregunta esto cada minuto para saber si recargarse."""
    return jsonify({"version": _version_resumen()})


@app.route("/resumen/refresh", methods=["POST"])
def resumen_refresh():
    """
    Vuelve a leer todas las redes. POST por lo mismo que networks_refresh.

    No olvida el resumen que hay: lo relee en segundo plano y la portada lo
    sigue enseñando mientras tanto. Antes lo borraba, y entonces una red que
    respondía 429 justo en ese momento ya no tenía fila anterior que conservar
    y salía «No se pudo leer»: la portada en rojo que el resto del código evita.
    """
    with _state_lock:
        resumen = _state["resumen"]
    if resumen is None:
        return redirect(url_for("index"))
    if time.monotonic() - resumen["momento"] < ESPERA_ACTUALIZAR:
        flash("La lectura es de hace menos de dos minutos. Espera un poco antes "
              "de repetirla: Casambi limita las lecturas seguidas.", "aviso")
    elif _networks_loaded():
        _start_loading("resumen", _cargar_resumen)
    return redirect(url_for("index"))


@app.route("/redes/refresh", methods=["POST"])
def networks_refresh():
    """
    Olvida la lista de redes; index() vuelve a autenticar con barra de progreso.

    Solo la lista: las descargas de cada red (`cache`) son lo caro, y para eso
    está el Actualizar de la red. Este botón responde a otra pregunta —«¿hay
    una red nueva?»—, y hasta ahora solo se podía contestar reiniciando.

    POST por lo mismo que `network_refresh`: como GET, una imagen remota en un
    correo obligaría a toda la oficina a autenticarse de nuevo.
    """
    with _state_lock:
        _state["networks"] = None
        # El resumen no se tira: se da por caducado, para que index() lo relea
        # y `_cargar_resumen` tenga la lectura anterior a la que agarrarse si
        # la nube responde 429. Tirarlo dejaba la portada en «No se pudo leer».
        if _state["resumen"] is not None:
            _state["resumen"] = {**_state["resumen"], "momento": float("-inf")}
    return redirect(url_for("index"))


def _pantalla_carga(titulo: str, destino: str, task_id: str):
    """
    Página con barra de progreso mientras la carga corre en segundo plano.

    Cada pantalla vuelve a su propio destino: si el usuario pulsa otra red
    mientras algo se está cargando, al terminar aterriza donde pidió, y si esos
    datos aún no están, esta misma pantalla arranca la carga que falte. El
    `task_id` es lo que hace que cada pestaña siga su propia carga y no la de
    otra persona.
    """
    return render_template(
        "cargando.html",
        networks=_get_networks(),
        error=None,
        current_id=None,
        titulo=titulo,
        destino=destino,
        task_id=task_id,
        cuentas=credentials.list_accounts(_HOME),
    )


@app.route("/carga/estado")
def carga_estado():
    """Progreso de una tarea de carga, que consulta la pantalla de carga."""
    return jsonify(_estado_tarea(request.args.get("task")))


def _reset_session() -> None:
    """Olvida las sesiones y la caché tras cambiar de cuentas."""
    with _state_lock:
        _state.update({"clients": {}, "networks": None, "cache": {},
                       "error": None, "resumen": None})


# ── Ajustes: cuentas de Casambi ───────────────────────────────────────────────

def _enmascarar(valor: str, visibles: int = 4) -> str:
    """«abcd…wxyz»: lo justo para reconocer la clave sin revelarla."""
    if not valor:
        return ""
    if len(valor) <= visibles * 2:
        return "•" * len(valor)
    return f"{valor[:visibles]}…{valor[-visibles:]}"

@app.route("/ajustes")
def ajustes():
    """Cuentas de Casambi configuradas."""
    # Ni la contraseña ni la API key se envían a la interfaz: se muestra una
    # máscara que basta para reconocer cuál está puesta. Antes la clave viajaba
    # en claro en el HTML, y queda en la caché del navegador y en el historial.
    cuentas = []
    for entry in credentials.list_accounts(_HOME):
        full = credentials.get_account(entry["id"]) or {}
        cuentas.append({
            "id": entry["id"],
            "label": entry.get("label", ""),
            "email": entry.get("email", ""),
            "api_key_mask": _enmascarar(full.get("api_key", "")),
        })

    return render_template(
        "ajustes.html",
        networks=_get_networks(),
        error=None,
        current_id=None,
        cuentas=cuentas,
        redes_por_cuenta=Counter(
            n.get("account_id") for n in _get_networks()
        ),
        legacy_env=credentials.legacy_env_path(_HOME),
    )


@app.route("/ajustes/cuentas", methods=["POST"])
def cuenta_crear():
    """Añade una cuenta nueva."""
    try:
        credentials.add_account(
            (request.form.get("label") or "").strip(),
            (request.form.get("api_key") or "").strip(),
            (request.form.get("email") or "").strip(),
            request.form.get("password") or "",
        )
    except credentials.CredentialsError as e:
        flash(str(e), "error")
        return redirect(url_for("ajustes"))

    _reset_session()
    flash("Cuenta añadida. Sus redes aparecerán al cargar.", "ok")
    return redirect(url_for("index"))


@app.route("/ajustes/cuentas/<account_id>", methods=["POST"])
def cuenta_editar(account_id):
    """Actualiza o borra una cuenta."""
    if (request.form.get("accion") or "") == "borrar":
        credentials.delete_account(account_id)
        _reset_session()
        flash("Cuenta eliminada del Llavero.", "ok")
        return redirect(url_for("ajustes"))

    # La API key ya no se envía a la interfaz, así que vacío significa
    # «déjala como está», igual que la contraseña. Si no, guardar sin tocarla la
    # borraría.
    api_key = (request.form.get("api_key") or "").strip()
    if not api_key:
        actual = credentials.get_account(account_id) or {}
        api_key = actual.get("api_key", "")

    try:
        credentials.update_account(
            account_id,
            (request.form.get("label") or "").strip(),
            api_key,
            (request.form.get("email") or "").strip(),
            request.form.get("password") or "",
        )
    except credentials.CredentialsError as e:
        flash(str(e), "error")
        return redirect(url_for("ajustes"))

    _reset_session()
    flash("Cuenta actualizada.", "ok")
    return redirect(url_for("index"))


@app.route("/network/<network_id>")
@require_network
def network_view(network_id):
    destino = url_for("network_view", network_id=network_id)

    if not _networks_loaded():
        tarea = _start_loading("auth", lambda p: _authenticate(p))
        return _pantalla_carga("Conectando con Casambi Cloud", destino, tarea)

    if str(network_id) not in _state["cache"]:
        # La clave es la red, así que dos personas abriéndola a la vez comparten
        # una sola descarga, y quien abra otra red no espera a esta.
        tarea = _start_loading(f"net:{network_id}",
                               lambda p: _fetch_network_data(network_id, p))
        meta = _find_network_meta(network_id) or {}
        return _pantalla_carga(f"Cargando {meta.get('name') or 'la red'}", destino,
                               tarea)

    try:
        data = _get_network_data(network_id)
    except CasambiAPIError as e:
        flash(str(e), "error")
        return redirect(url_for("index"))

    ctx = _build_report_context(network_id, data)
    return render_template(
        "network.html",
        networks=_get_networks(),
        error=_error_autenticacion(),
        current_id=str(network_id),
        cuentas=credentials.list_accounts(_HOME),
        series=_series_disponibles(network_id),
        ocupacion_desde=_ocupacion_desde(network_id),
        **ctx,
    )


@app.route("/network/<network_id>/serie/<clave>")
@require_network
def serie_registro(network_id, clave):
    """Las lecturas de una medida de la red para su gráfica, en JSON."""
    if clave not in SERIES:
        abort(404)
    magnitud = SERIES[clave]["magnitud"]
    rango = request.args.get("rango", "7d")
    if rango not in RANGOS_SERIE:
        abort(400)
    hasta = int(time.time() * 1000)
    # Con el desfase, el navegador rotula en hora de Guatemala aunque quien
    # mira esté en otro país.
    desfase = _desfase_minutos()
    vacio = {"unidades": [], "desde": None, "hasta": hasta, "tramo": TRAMO_MINIMO,
             "desfase_min": desfase}
    if not REGISTRO_DB.is_file():
        return jsonify(vacio)

    conn = registro.abrir(REGISTRO_DB)
    try:
        primera = registro.primera_lectura(conn, network_id, magnitud)
        if primera is None:
            return jsonify(vacio)
        dias = RANGOS_SERIE[rango]
        desde = primera if dias is None else max(primera, hasta - dias * 86_400_000)
        tramo = _tramo(desde, hasta)
        datos = registro.serie(conn, network_id, magnitud, desde, tramo)
    finally:
        conn.close()

    with _state_lock:
        cacheado = _state["cache"].get(str(network_id))
    nombres = {u.get("id"): u.get("name") for u in
               (cacheado["network"].get("units", []) if cacheado else [])}
    unidades = [{"id": u, "nombre": nombres.get(u) or f"ID {u}", **d}
                for u, d in datos.items()]
    unidades.sort(key=lambda u: -u["max"])
    return jsonify({**vacio, "unidades": unidades, "desde": desde, "tramo": tramo})


@app.route("/network/<network_id>/ocupacion")
@require_network
def ocupacion_red(network_id):
    """
    Ocupación de cada sensor por día de la semana y hora, en JSON.

    Cada casilla suma todas las semanas del periodo: el porcentaje es el tiempo
    con presencia sobre el tiempo observado en ese día y hora.
    """
    try:
        dias = int(request.args.get("dias", 30))
    except ValueError:
        abort(400)
    if dias not in DIAS_OCUPACION:
        abort(400)
    hasta = int(time.time() * 1000)
    desfase = _desfase_minutos()
    respuesta = {"sensores": [], "dias": dias, "hasta": hasta, "desfase_min": desfase}
    if not REGISTRO_DB.is_file():
        return jsonify(respuesta)
    conn = registro.abrir(REGISTRO_DB)
    try:
        filas = registro.ocupacion(conn, network_id, hasta - dias * 86_400_000)
    finally:
        conn.close()

    por_unidad: dict[int, list] = {}
    for unidad, hora, ocupado, observado in filas:
        local = datetime.fromtimestamp((hora + desfase * 60_000) / 1000, timezone.utc)
        celdas = por_unidad.setdefault(unidad, [[[0.0, 0.0] for _ in range(24)]
                                                for _ in range(7)])
        celda = celdas[local.weekday()][local.hour]
        celda[0] += ocupado
        celda[1] += observado

    with _state_lock:
        cacheado = _state["cache"].get(str(network_id))
    nombres = {u.get("id"): u.get("name") for u in
               (cacheado["network"].get("units", []) if cacheado else [])}
    for unidad, celdas in por_unidad.items():
        ocupado = sum(c[0] for fila in celdas for c in fila)
        observado = sum(c[1] for fila in celdas for c in fila)
        porcentajes = [[round(100 * o / v) if v >= OBSERVADO_MINIMO else None
                        for o, v in fila] for fila in celdas]
        pico = max(((p, d, h) for d, fila in enumerate(porcentajes)
                    for h, p in enumerate(fila) if p is not None), default=None)
        respuesta["sensores"].append({
            "id": unidad, "nombre": nombres.get(unidad) or f"ID {unidad}",
            "celdas": porcentajes,
            "ocupado": round(100 * ocupado / observado) if observado else None,
            "horas": round(observado / 3600),
            "pico": {"dia": pico[1], "hora": pico[2], "pct": pico[0]} if pico else None,
        })
    respuesta["sensores"].sort(key=lambda x: _clave_natural(x["nombre"]))
    return jsonify(respuesta)


@app.route("/network/<network_id>/refresh", methods=["POST"])
@require_network
def network_refresh(network_id):
    """
    Descarta la caché; network_view volverá a descargar con barra de progreso.

    Es POST porque muta estado: como GET, bastaba una <img src> en un correo
    para invalidar la caché de toda la oficina.
    """
    with _state_lock:
        _state["cache"].pop(str(network_id), None)
    return redirect(url_for("network_view", network_id=network_id))


@app.route("/network/<network_id>/excel")
@require_network
def network_excel(network_id):
    try:
        data = _get_network_data(network_id)
    except CasambiAPIError as e:
        flash(str(e), "error")
        return redirect(url_for("index"))

    images_dir = _download_network_images(str(network_id), data["network"])

    # Planos con algo que mostrar: elementos colocados a mano, o nodos y paredes
    # importados del simulador de cobertura.
    manual_planos = [
        {"name": p.get("name", "-"), "path": PLANOS_DIR / p["image"],
         "markers": p.get("markers", {}), "cobertura": p.get("cobertura")}
        for p in _load_planos(str(network_id))
        if p.get("image") and (PLANOS_DIR / p["image"]).exists()
        and (p.get("markers") or p.get("cobertura"))
    ]

    REPORTS_DIR.mkdir(exist_ok=True)
    filepath = generate_report(
        data["network"], data["state"],
        fixtures=data["fixtures"],
        scene_levels=_load_scene_levels(str(network_id)),
        scene_colors=_colores_vigentes(str(network_id), data),
        button_config=_load_buttons(str(network_id)),
        sensor_config=_load_sensors(str(network_id)),
        schedules=_load_schedules(str(network_id)),
        bitacora=_load_bitacora(str(network_id)),
        images_dir=images_dir,
        manual_planos=manual_planos,
        leido_en=data.get("fetched_at"),
        historial=historial_conexion(data["network"], data["state"],
                                     data.get("registro_conexion")),
        output_dir=str(REPORTS_DIR),
    )
    return send_file(filepath.resolve(), as_attachment=True, download_name=filepath.name)


@app.route("/network/<network_id>/planos/upload", methods=["POST"])
@require_network
@con_lock_de_red
def plano_upload(network_id):
    """
    Sube un plano en PDF/JPG/PNG (los PDF se convierten a imagen) o importa un
    proyecto del Simulador de Cobertura (.casambi), del que se extraen el plano,
    los nodos y las paredes.
    """
    back = redirect(url_for("network_view", network_id=network_id) + "#planos")

    file = request.files.get("file")
    if file is None or not file.filename:
        flash("Selecciona un archivo PDF, JPG, PNG o .casambi.", "error")
        return back

    es_cobertura = cobertura.es_proyecto_cobertura(file.filename)
    ext = Path(file.filename).suffix.lower()
    if not es_cobertura and ext not in PLANO_ALLOWED_EXT:
        flash(f"Formato no soportado ({ext}). Usa PDF, JPG, PNG o .casambi.", "error")
        return back

    raw_page = (request.form.get("page") or "1").strip()
    page = int(raw_page) if raw_page.isdigit() and int(raw_page) >= 1 else 1
    # La red del simulador que corresponde a esta red de la nube. Vacío importa
    # todas, como antes de que el simulador separara redes por equipo.
    raw_red = (request.form.get("red") or "").strip()
    if raw_red and not raw_red.isdigit():
        flash("Red del simulador inválida.", "error")
        return back
    red_simulador = int(raw_red) if raw_red else None

    # (imagen, bloque de cobertura o None). Un proyecto del simulador con varios
    # niveles da una entrada por nivel: cada uno tiene su plano y sus coordenadas.
    nuevos: list[tuple[Image.Image, dict | None]] = []
    avisos_cobertura: list[str] = []
    try:
        data = file.read()
        if es_cobertura:
            niveles, avisos_cobertura = cobertura.parse_proyecto(data, red=red_simulador)
            if len(niveles) > config.MAX_NIVELES_COBERTURA:
                raise ValueError(
                    f"El proyecto trae {len(niveles)} niveles; el máximo es "
                    f"{config.MAX_NIVELES_COBERTURA}."
                )
            nuevos = [(img, datos) for img, datos in niveles]
        elif ext == ".pdf":
            nuevos = [(_pdf_to_image(data, page), None)]
        else:
            img = Image.open(io.BytesIO(data))
            # La extensión la elige quien sube; el formato real lo dice Pillow.
            if img.format not in ("PNG", "JPEG"):
                raise ValueError(
                    f"El archivo dice ser {ext} pero su contenido es "
                    f"{img.format or 'desconocido'}."
                )
            nuevos = [(ImageOps.exif_transpose(img).convert("RGB"), None)]
        # Las relativas del proyecto son fracciones del plano, así que el
        # reescalado no las invalida.
        for img, _ in nuevos:
            img.thumbnail((PLANO_MAX_PX, PLANO_MAX_PX), Image.LANCZOS)
    except cobertura.CoberturaError as e:
        flash(str(e), "error")
        return back
    except Exception as e:
        flash(f"No se pudo procesar el archivo: {e}", "error")
        return back

    PLANOS_DIR.mkdir(parents=True, exist_ok=True)
    nombre_base = (request.form.get("name") or "").strip()
    nombres = []
    # Leer el índice, numerar y guardar, todo bajo el mismo lock: el id sale de
    # un max() sobre lo leído, así que dos subidas simultáneas calculaban el
    # mismo número y una pisaba el PNG de la otra.
    with _net_lock(network_id):
        items = _load_planos(str(network_id))
        for img, datos in nuevos:
            new_id = max((int(p.get("id", 0)) for p in items), default=0) + 1
            # El sufijo aleatorio hace imposible por diseño que dos planos
            # compartan fichero, incluso si el lock fallara algún día.
            filename = f"plano_{network_id}_{new_id}_{uuid.uuid4().hex[:8]}.png"
            img.save(PLANOS_DIR / filename)

            name = nombre_base
            if not name and datos:
                name = datos["proyecto"] or "Cobertura"
            if not name:
                name = Path(file.filename).stem
            # El nombre del nivel es lo que distingue los planos de un mismo
            # proyecto, en la pestaña y en la hoja Planos del Excel.
            if datos and datos.get("nivel"):
                name = f"{name} · {datos['nivel']}"
            # Y la red, lo que distingue la importación de este archivo en una
            # red de la nube de la que se hizo en otra.
            if datos and datos.get("red_titulo"):
                name = f"{name} · {datos['red_titulo']}"

            plano = {"id": new_id, "name": name, "image": filename, "markers": {}}
            if datos:
                plano["origen"] = "cobertura"
                plano["cobertura"] = datos
            items.append(plano)
            nombres.append(name)
        _save_planos(str(network_id), items)
        _bitacora_anotar(str(network_id), "Cambio de configuración",
                         "Se actualizaron los planos")

    if es_cobertura:
        total_nodos = sum(len(d["nodos"]) for _, d in nuevos)
        total_paredes = sum(len(d["paredes"]) for _, d in nuevos)
        if len(nuevos) == 1:
            flash(f'Cobertura "{nombres[0]}" importada: {total_nodos} nodo(s) y '
                  f'{total_paredes} pared(es). Asocia cada nodo con su unidad de la red.', "ok")
        else:
            flash(f'Cobertura importada en {len(nuevos)} planos, uno por nivel '
                  f'({", ".join(nombres)}): {total_nodos} nodo(s) y {total_paredes} '
                  f'pared(es) en total. Asocia cada nodo con su unidad de la red.', "ok")
        if avisos_cobertura:
            flash("Niveles sin importar: " + " ".join(avisos_cobertura), "error")
    else:
        flash(f'Plano "{nombres[0]}" subido. Elige un elemento y haz clic sobre el plano para colocarlo.', "ok")
    return back


@app.route("/network/<network_id>/planos", methods=["POST"])
@require_network
@con_lock_de_red
def plano_config(network_id):
    """
    Coloca/quita marcadores, renombra o elimina un plano manual, y asocia los
    nodos de un plano de cobertura con las unidades reales de la red.
    """
    payload = request.get_json(silent=True) or {}
    action = str(payload.get("action", "")).strip()

    items = _load_planos(str(network_id))
    try:
        pid = int(payload.get("plano_id"))
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "Falta plano_id"}), 400
    plano = next((p for p in items if int(p.get("id", 0)) == pid), None)
    if plano is None:
        return jsonify({"ok": False, "error": "Plano no encontrado"}), 404

    if action == "marker_set":
        unit_id = str(payload.get("unit_id", "")).strip()
        try:
            x, y = float(payload.get("x")), float(payload.get("y"))
        except (TypeError, ValueError):
            return jsonify({"ok": False, "error": "Coordenadas inválidas"}), 400
        if not unit_id or not (0 <= x <= 1 and 0 <= y <= 1):
            return jsonify({"ok": False, "error": "Datos de marcador inválidos"}), 400
        plano.setdefault("markers", {})[unit_id] = {"x": round(x, 5), "y": round(y, 5)}

    elif action == "marker_remove":
        unit_id = str(payload.get("unit_id", "")).strip()
        plano.get("markers", {}).pop(unit_id, None)

    elif action == "nodo_unit":
        # Asociación nodo simulado → unidad instalada. El simulador etiqueta los
        # nodos N1, N2…, nombres que no se parecen a los de la red, así que este
        # emparejamiento solo puede hacerlo el usuario. Cadena vacía = desasociar.
        nodo_id = str(payload.get("nodo_id", "")).strip()
        unit_id = str(payload.get("unit_id", "")).strip()
        nodos = (plano.get("cobertura") or {}).get("nodos", [])
        nodo = next((n for n in nodos if str(n.get("id")) == nodo_id), None)
        if nodo is None:
            return jsonify({"ok": False, "error": "Nodo no encontrado"}), 404
        if unit_id:
            try:
                nodo["unit_id"] = int(unit_id)
            except ValueError:
                return jsonify({"ok": False, "error": "Unidad inválida"}), 400
        else:
            nodo["unit_id"] = None

    elif action == "rename":
        plano["name"] = str(payload.get("name", "")).strip() or plano.get("name", "")

    elif action == "delete":
        items.remove(plano)
        try:
            (PLANOS_DIR / plano.get("image", "")).unlink(missing_ok=True)
        except OSError:
            pass

    else:
        return jsonify({"ok": False, "error": "Acción inválida"}), 400

    _save_planos(str(network_id), items)
    _bitacora_anotar(str(network_id), "Cambio de configuración",
                     "Se actualizaron los planos")
    return jsonify({"ok": True})


@app.route("/network/<network_id>/planos/img/<int:plano_id>")
@require_network
def plano_image(network_id, plano_id):
    plano = next(
        (p for p in _load_planos(str(network_id)) if int(p.get("id", 0)) == plano_id),
        None,
    )
    if plano is None or not (PLANOS_DIR / plano.get("image", "")).exists():
        abort(404)
    return send_from_directory(PLANOS_DIR, plano["image"])


@app.route("/network/<network_id>/scene_levels", methods=["POST"])
@require_network
@con_lock_de_red
def scene_levels(network_id):
    payload = request.get_json(silent=True) or {}
    scene_id = str(payload.get("scene_id", "")).strip()
    unit_id = str(payload.get("unit_id", "")).strip()
    level = str(payload.get("level", "")).strip()

    if not scene_id or not unit_id:
        return jsonify({"ok": False, "error": "Faltan scene_id o unit_id"}), 400
    if level and not (level.isdigit() and 0 <= int(level) <= 100):
        return jsonify({"ok": False, "error": "La intensidad debe ser un número de 0 a 100"}), 400

    _save_scene_level(str(network_id), scene_id, unit_id, level)
    _bitacora_anotar(str(network_id), "Cambio de configuración",
                     "Se anotaron intensidades de escena")
    return jsonify({"ok": True})


@app.route("/network/<network_id>/buttons", methods=["POST"])
@require_network
@con_lock_de_red
def button_config(network_id):
    """Guarda el nº de botones de un pulsador o la anotación de un botón."""
    payload = request.get_json(silent=True) or {}
    unit_id = str(payload.get("unit_id", "")).strip()
    if not unit_id:
        return jsonify({"ok": False, "error": "Falta unit_id"}), 400

    cfg = _load_buttons(str(network_id))
    entry = cfg.setdefault(unit_id, {})

    if "count" in payload:
        raw = str(payload["count"]).strip() or "0"
        if not raw.isdigit() or int(raw) > 20:
            return jsonify({"ok": False, "error": "El número de botones debe ser 0 a 20"}), 400
        entry["count"] = int(raw)

    if "button" in payload:
        button = str(payload["button"]).strip()
        usa = str(payload.get("usa", "")).strip()
        programado = str(payload.get("programado", "")).strip()
        if usa and usa not in BUTTON_USA_OPTIONS:
            return jsonify({"ok": False, "error": "Tipo de uso inválido"}), 400
        btn = entry.setdefault("buttons", {}).setdefault(button, {})
        btn["usa"] = usa
        btn["programado"] = programado

    _save_buttons(str(network_id), cfg)
    _bitacora_anotar(str(network_id), "Cambio de configuración",
                     "Se anotó la programación de pulsadores")
    return jsonify({"ok": True})


@app.route("/network/<network_id>/sensors", methods=["POST"])
@require_network
@con_lock_de_red
def sensor_config(network_id):
    """Guarda el modo y las escenas que activa un sensor (anotación manual)."""
    payload = request.get_json(silent=True) or {}
    unit_id = str(payload.get("unit_id", "")).strip()
    if not unit_id:
        return jsonify({"ok": False, "error": "Falta unit_id"}), 400

    modo = str(payload.get("modo", "")).strip()
    esc_pres = str(payload.get("escena_presencia", "")).strip()
    esc_aus = str(payload.get("escena_ausencia", "")).strip()

    if modo and modo not in SENSOR_MODO_OPTIONS:
        return jsonify({"ok": False, "error": "Modo inválido"}), 400

    # Cada modo solo admite su(s) escena(s) correspondiente(s)
    if modo == "Presencia":
        esc_aus = ""
    elif modo == "Ausencia":
        esc_pres = ""
    elif not modo:
        esc_pres = esc_aus = ""

    cfg = _load_sensors(str(network_id))
    cfg[unit_id] = {
        "modo": modo,
        "escena_presencia": esc_pres,
        "escena_ausencia": esc_aus,
    }
    _save_sensors(str(network_id), cfg)
    _bitacora_anotar(str(network_id), "Cambio de configuración",
                     "Se anotó la configuración de sensores")
    return jsonify({"ok": True})


@app.route("/network/<network_id>/schedules", methods=["POST"])
@require_network
@con_lock_de_red
def schedule_config(network_id):
    """Crea, actualiza o elimina horarios documentados de la red."""
    payload = request.get_json(silent=True) or {}
    action = str(payload.get("action", "")).strip()
    items = _load_schedules(str(network_id))

    if action == "create":
        new_id = max((int(s.get("id", 0)) for s in items), default=0) + 1
        items.append({
            "id": new_id, "nombre": "", "dias": "", "encendido": "",
            "apagado": "", "escena": "", "habilitado": True,
        })
        _save_schedules(str(network_id), items)
        _bitacora_anotar(str(network_id), "Cambio de configuración",
                         "Se modificaron los horarios")
        return jsonify({"ok": True, "id": new_id})

    try:
        sid = int(payload.get("id"))
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "Falta el id del horario"}), 400

    sched = next((s for s in items if int(s.get("id", 0)) == sid), None)
    if sched is None:
        return jsonify({"ok": False, "error": "Horario no encontrado"}), 404

    if action == "delete":
        items.remove(sched)
        _save_schedules(str(network_id), items)
        _bitacora_anotar(str(network_id), "Cambio de configuración",
                         "Se modificaron los horarios")
        return jsonify({"ok": True})

    if action == "update":
        for field in ("nombre", "dias", "encendido", "apagado", "escena"):
            if field in payload:
                sched[field] = str(payload[field]).strip()
        if "habilitado" in payload:
            sched["habilitado"] = bool(payload["habilitado"])
        _save_schedules(str(network_id), items)
        _bitacora_anotar(str(network_id), "Cambio de configuración",
                         "Se modificaron los horarios")
        return jsonify({"ok": True})

    return jsonify({"ok": False, "error": "Acción inválida"}), 400


@app.route("/network/<network_id>/bitacora", methods=["POST"])
@require_network
@con_lock_de_red
def bitacora_config(network_id):
    """Crea, actualiza o elimina entradas de la bitácora de la red."""
    payload = request.get_json(silent=True) or {}
    action = str(payload.get("action", "")).strip()
    items = _load_bitacora(str(network_id))

    if action == "create":
        ahora = _ahora()
        new_id = max((int(i.get("id", 0)) for i in items), default=0) + 1
        items.insert(0, {
            "id": new_id, "fecha": ahora, "tecnico": _tecnico(),
            "tipo": "Cambio de configuración", "solicitado_por": "",
            "descripcion": "", "pendiente": "", "origen": "manual",
            "veces": 1, "creado": ahora, "editado": None,
        })
        _save_bitacora(str(network_id), items)
        return jsonify({"ok": True, "id": new_id})

    try:
        eid = int(payload.get("id"))
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "Falta el id de la entrada"}), 400

    entrada = next((i for i in items if int(i.get("id", 0)) == eid), None)
    if entrada is None:
        return jsonify({"ok": False, "error": "Entrada no encontrada"}), 404

    if action == "delete":
        items.remove(entrada)
        _save_bitacora(str(network_id), items)
        return jsonify({"ok": True})

    if action == "update":
        if "tipo" in payload and str(payload["tipo"]).strip() not in BITACORA_TIPOS:
            return jsonify({"ok": False, "error": "Tipo de intervención inválido"}), 400
        for campo in ("fecha", "tipo", "solicitado_por", "descripcion", "pendiente"):
            if campo in payload:
                entrada[campo] = str(payload[campo]).strip()
        # `tecnico` y `creado` no se tocan nunca. Una bitácora que se pueda
        # reescribir sin dejar rastro no sostiene nada frente a un cliente, así
        # que el sello de quién y cuándo queda fuera de lo editable, y cualquier
        # cambio posterior deja su marca en `editado`.
        entrada["editado"] = _ahora()
        _save_bitacora(str(network_id), items)
        return jsonify({"ok": True})

    return jsonify({"ok": False, "error": "Acción inválida"}), 400


@app.route("/network/<network_id>/scenes/<scene_id>/capture", methods=["POST"])
@require_network
@con_lock_de_red
def scene_capture(network_id, scene_id):
    """
    Activa la escena en la red real (vía WebSocket) y captura el dimLevel
    que reportan las luminarias, guardándolo como intensidad de la escena.
    De las que tienen color (RGBW) captura también el color y el blanco.
    Requiere un gateway online (celular o hardware) en la red.
    """
    client = _client_for(network_id)
    if client is None:
        return jsonify({
            "ok": False,
            "error": _error_autenticacion()
                     or "Esa red no pertenece a ninguna cuenta configurada.",
        }), 503

    try:
        data = _get_network_data(network_id)
    except CasambiAPIError as e:
        return jsonify({"ok": False, "error": str(e)}), 502

    scene = next(
        (s for s in data["network"].get("scenes", []) if str(s.get("id")) == str(scene_id)),
        None,
    )
    if scene is None:
        return jsonify({"ok": False, "error": "Escena no encontrada"}), 404

    raw = scene.get("units", {})
    scene_unit_ids = {
        v.get("id") for v in (raw.values() if isinstance(raw, dict) else raw)
        if v.get("id") is not None
    }
    if not scene_unit_ids:
        return jsonify({"ok": False, "error": "La escena no tiene dispositivos"}), 400

    try:
        client.activate_scene(network_id, scene_id)
    except CasambiAPIError as e:
        return jsonify({"ok": False, "error": str(e)}), 502

    # Esperar a que las luminarias apliquen la escena y reporten su nivel.
    # Reintenta hasta que alguna unidad confirme la escena activa.
    captured: dict[str, str] = {}
    colores: dict[str, dict | None] = {}
    skipped: list[str] = []
    for wait in (3, 3, 4):
        time.sleep(wait)
        try:
            state = client.get_network_state(network_id)
        except CasambiAPIError as e:
            return jsonify({"ok": False, "error": str(e)}), 502

        captured, colores, skipped = {}, {}, []
        confirmed = False
        for u in state.get("units", []):
            if u.get("id") not in scene_unit_ids:
                continue
            if u.get("online") and u.get("dimLevel") is not None:
                captured[str(u["id"])] = str(round(u["dimLevel"] * 100))
                colores[str(u["id"])] = _color_de_estado(u)
                if str(u.get("activeSceneId")) == str(scene_id):
                    confirmed = True
            else:
                skipped.append(u.get("name", str(u.get("id"))))
        if confirmed:
            break

    for uid, level in captured.items():
        _save_scene_level(str(network_id), str(scene_id), uid, level)
    _save_scene_colors(str(network_id), str(scene_id), colores)

    return jsonify({
        "ok": True,
        "captured": captured,
        "colores": {uid: c for uid, c in colores.items() if c},
        "skipped": skipped,
    })


@app.route("/logos/<path:filename>")
def logos(filename):
    return send_from_directory(LOGOS_DIR, filename)


@app.route("/manifest.webmanifest")
def manifest():
    """Manifiesto para «Añadir a pantalla de inicio» en iPad y iPhone.

    Va como ruta y no como fichero suelto en `static/` por dos razones: las
    rutas de los iconos salen de `url_for`, y el tipo MIME correcto
    (`application/manifest+json`) no se deduce de la extensión en todas las
    plataformas.

    Los iconos van a sangre, sin esquinas redondeadas ni transparencia: iOS y
    Android aplican su propia máscara. La marca ocupa el 62 % del lado, dentro
    del círculo seguro del 80 % que exige `maskable`, así que la misma imagen
    sirve para los dos usos.
    """
    resp = jsonify({
        "name": "CASAMBI — Informes de red",
        "short_name": "Casambi",
        "description": "Informes de redes de iluminación Casambi.",
        "lang": "es",
        "start_url": "/",
        "scope": "/",
        "display": "standalone",
        "background_color": "#FAF7F2",   # --fondo, para la pantalla de arranque
        # El casi negro de la barra superior: tiñe la barra del navegador y
        # así no se ve costura entre el navegador y la cabecera de la app.
        "theme_color": "#FAF7F2",
        "icons": [
            {"src": url_for("static", filename="iconos/icono-192.png"),
             "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": url_for("static", filename="iconos/icono-512.png"),
             "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {"src": url_for("static", filename="iconos/icono-512.png"),
             "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
    })
    resp.mimetype = "application/manifest+json"
    return resp
