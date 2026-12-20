"""
Portada: el resumen de todas las redes y la lista de lo que pide atención.

Los umbrales salen del barrido de las 46 redes reales (2026-11-24): la mayoría
no se ven desde la nube, y avisar de cada una taparía los problemas atendibles.
"""

from __future__ import annotations

from datetime import datetime, timedelta

import app as app_module
import report

import pytest

from conftest import META_RED, RED_ID

AHORA = datetime(2026, 11, 24, 12, 0)
RED = {"units": [{"id": i, "name": f"Luz {i}", "type": "Luminaire"} for i in (1, 2, 3)],
       "gateway": {"name": "CGW-1"}}
EN_LINEA = {"units": [{"id": i, "online": True} for i in (1, 2, 3)]}


def _punto(unidad, momento: datetime, valor):
    """`momento` en hora de Guatemala; la nube lo manda en UTC (+6 h)."""
    utc = momento + timedelta(hours=6)
    return {"unit": unidad, "key": "online", "value": str(float(valor)),
            "time": utc.strftime("%Y-%m-%dT%H:%M:%S.5+00:00")}


def _corte_de_red(inicio: datetime, segundos: int) -> list:
    puntos = []
    for u in (1, 2, 3):
        puntos += [_punto(u, inicio, 0),
                   _punto(u, inicio + timedelta(seconds=segundos), 1)]
    return puntos


def _registro_con_cortes(*inicios) -> dict:
    arranque = AHORA - timedelta(days=20)
    puntos = []
    for u in (1, 2, 3):
        puntos += [_punto(u, arranque, 0), _punto(u, arranque + timedelta(seconds=20), 1)]
    for inicio in inicios:
        puntos += _corte_de_red(inicio, 60)
    puntos.sort(key=lambda p: p["time"])
    return {"puntos": puntos, "truncado": False}


def _fila(**cambios) -> dict:
    fila = {"id": "r", "nombre": "Red", "sitio": "",
            **report.resumen_red(RED, EN_LINEA, None, ahora=AHORA)}
    fila.update(cambios)
    return fila


# ── resumen_red ───────────────────────────────────────────────────────────────

def test_solo_cuentan_los_cortes_de_la_ultima_semana():
    registro = _registro_con_cortes(AHORA - timedelta(days=10),
                                    AHORA - timedelta(days=2),
                                    AHORA - timedelta(hours=3))
    r = report.resumen_red(RED, EN_LINEA, registro, ahora=AHORA)
    assert r["historial"] == "ok"
    assert r["cortes_red"] == 2
    assert r["red_caida"] == "2 min"


def test_sin_registro_no_hay_cortes_sino_historial_ausente():
    r = report.resumen_red(RED, EN_LINEA, None, ahora=AHORA)
    assert r["historial"] == "error"
    assert r["cortes_red"] == 0 and r["caidas_parciales"] == 0


def test_un_cgw_es_gateway_fijo_y_un_movil_no():
    assert report.resumen_red(RED, EN_LINEA, None, ahora=AHORA)["gateway_fijo"]
    movil = dict(RED, gateway={"name": "Galaxy Tab A with S Pen"})
    assert not report.resumen_red(movil, EN_LINEA, None, ahora=AHORA)["gateway_fijo"]


# ── avisos_portada ────────────────────────────────────────────────────────────

def test_equipos_sin_senal_en_una_red_que_responde():
    avisos = report.avisos_portada([_fila(responden=36, no_responden=15)])
    assert avisos[0]["texto"] == "15 de 51 equipos sin señal"
    assert avisos[0]["grave"]


def test_pocos_equipos_sin_senal_es_aviso_no_fallo():
    avisos = report.avisos_portada([_fila(responden=75, no_responden=4)])
    assert not avisos[0]["grave"]


def test_un_corte_suelto_no_avisa_y_varios_si():
    assert report.avisos_portada([_fila(cortes_red=1, historial="ok")]) == []
    aviso = report.avisos_portada([_fila(cortes_red=17, red_caida="3 h 54 min",
                                         historial="ok")])[0]
    assert aviso["texto"] == "17 cortes de toda la red en 7 días, 3 h 54 min sin conexión"
    assert aviso["detalle"] == "Gateway o energía"
    assert aviso["grave"]


def test_muchas_caidas_parciales_avisan():
    aviso = report.avisos_portada([_fila(caidas_parciales=652, historial="ok")])[0]
    assert "652 caídas parciales" in aviso["texto"]
    assert aviso["detalle"] == "Equipos que entran y salen de la malla"


def test_solo_avisa_del_gateway_caido_si_es_fijo():
    """Un móvil apagado como gateway es lo normal; un CGW-1 sin responder, no."""
    movil = _fila(nivel="gateway-offline", gateway="iPad", gateway_fijo=False)
    cgw = _fila(nivel="gateway-offline", gateway="CGW-1", gateway_fijo=True)
    sin = _fila(nivel="sin-gateway", gateway="", gateway_fijo=False)
    avisos = report.avisos_portada([movil, cgw, sin])
    assert [a["texto"] for a in avisos] == ["el gateway CGW-1 no responde"]


def test_lo_grave_va_primero_y_una_red_sale_una_sola_vez():
    leve = _fila(id="a", nombre="Leve", responden=75, no_responden=4)
    grave = _fila(id="b", nombre="Grave", responden=36, no_responden=15,
                  con_aviso=6)
    avisos = report.avisos_portada([leve, grave])
    assert [a["nombre"] for a in avisos] == ["Grave", "Leve"]
    assert avisos[0]["texto"] == "15 de 51 equipos sin señal · 6 con aviso de estado"


def test_una_red_que_no_se_pudo_leer_no_es_un_aviso():
    assert report.avisos_portada([_fila(nivel="error", con_aviso=3)]) == []


# ── La carga y la página ──────────────────────────────────────────────────────

def test_la_portada_muestra_cifras_y_la_tabla(cliente):
    html = cliente.get("/").get_data(as_text=True)
    assert "Visibles desde la nube" in html
    assert 'id="tbl-redes"' in html
    assert f'/network/{RED_ID}' in html
    assert "Red de prueba" in html


def test_cargar_el_resumen_lee_cada_red(app_cargada):
    app_module._state["resumen"] = None
    app_module._cargar_resumen()
    fila = app_module._state["resumen"]["redes"][0]
    assert fila["id"] == RED_ID and fila["nivel"] == "online"
    assert fila["historial"] == "vacio"


def test_una_red_que_falla_no_tumba_el_resumen(app_cargada, monkeypatch):
    app_module._state["resumen"] = None   # primera lectura: no hay fila que conservar

    def falla(network_id):
        raise app_module.CasambiAPIError("GET → 503")
    monkeypatch.setattr(app_cargada.cliente_api_falso, "get_network", falla)
    app_module._cargar_resumen()
    fila = app_module._state["resumen"]["redes"][0]
    assert fila["nivel"] == "error" and "503" in fila["error"]


def test_un_resumen_caducado_vuelve_a_la_pantalla_de_carga(app_cargada):
    app_module._state["resumen"]["momento"] -= app_module.VIDA_RESUMEN + 1
    # Una tarea ya en marcha: así no se lanza un hilo de verdad.
    app_module._tasks["tarea-resumen"] = {
        "active": True, "label": "…", "done": 0, "total": 0,
        "error": None, "clave": "resumen", "fin": None,
    }
    app_module._task_por_clave["resumen"] = "tarea-resumen"
    html = app_cargada.test_client().get("/").get_data(as_text=True)
    assert "task=tarea-resumen" in html


def test_actualizar_relee_sin_olvidar_el_resumen(cliente, monkeypatch):
    """Borrarlo dejaba sin fila anterior a la red que respondiera 429 justo
    entonces, y la portada salía en rojo: se relee con el viejo a la vista."""
    lanzadas = []
    monkeypatch.setattr(app_module, "_start_loading",
                        lambda clave, work: lanzadas.append(clave) or "t")
    app_module._state["resumen"]["momento"] -= app_module.ESPERA_ACTUALIZAR + 1
    previo = app_module._state["resumen"]
    r = cliente.post("/resumen/refresh")
    assert r.status_code == 302
    assert app_module._state["resumen"] is previo
    assert lanzadas == ["resumen"]


def test_actualizar_dos_veces_seguidas_no_relee(cliente, monkeypatch):
    lanzadas = []
    monkeypatch.setattr(app_module, "_start_loading",
                        lambda clave, work: lanzadas.append(clave) or "t")
    app_module._state["resumen"]["momento"] = app_module.time.monotonic()
    cliente.post("/resumen/refresh")
    assert lanzadas == []
    html = cliente.get("/").get_data(as_text=True)
    assert "menos de dos minutos" in html


def test_mientras_relee_la_portada_lo_dice(cliente, monkeypatch):
    monkeypatch.setattr(app_module, "_resumen_actualizandose", lambda: True)
    html = cliente.get("/").get_data(as_text=True)
    assert "Actualizando…" in html
    assert 'data-actualizando="1"' in html


# ── Marcas, cadena y redes plegadas ───────────────────────────────────────────

def test_un_equipo_sin_senal_no_es_grave_aunque_pase_del_diez_por_ciento():
    """En una red de ocho, uno es el 12 %: revisar, no actuar."""
    aviso = report.avisos_portada([_fila(responden=7, no_responden=1)])[0]
    assert not aviso["grave"]


def test_un_gateway_fijo_caido_es_de_actuar():
    cgw = _fila(nivel="gateway-offline", gateway="CGW-1", gateway_fijo=True)
    assert report.avisos_portada([cgw])[0]["grave"]


def test_el_aviso_de_estado_va_al_final():
    aviso = report.avisos_portada([_fila(con_aviso=3, cortes_red=53,
                                         red_caida="21 min", historial="ok")])[0]
    assert aviso["texto"].startswith("53 cortes")
    assert aviso["texto"].endswith("3 con aviso de estado")


def test_las_marcas_salen_de_los_avisos():
    filas = [_fila(id="a", responden=36, no_responden=15),
             _fila(id="b", responden=75, no_responden=4),
             _fila(id="c"),
             _fila(id="d", nivel="gateway-offline", gateway="iPhone", gateway_fijo=False),
             _fila(id="e", nivel="sin-gateway"),
             _fila(id="f", nivel="error")]
    assert app_module._marcas_red(filas) == {
        "a": "actuar", "b": "revisar", "c": "bien", "d": "nada", "e": "nada",
        "f": "error"}


def test_la_cadena_dice_donde_se_corta():
    fijo = app_module.cadena(_fila(nivel="gateway-offline", gateway="CGW-1",
                                   gateway_fijo=True))
    assert "el gateway CGW-1 no responde" in fijo
    assert 'class="corte"' in fijo
    movil = app_module.cadena(_fila(nivel="gateway-offline", gateway="iPad",
                                    gateway_fijo=False))
    assert "pasarela móvil apagada" in movil
    assert "corte" not in movil and "nodo-mal" not in movil
    sana = app_module.cadena(_fila())
    assert "3 de 3 equipos con señal" in sana


def test_la_portada_pliega_lo_que_no_hay_que_vigilar(cliente):
    app_module._state["resumen"]["redes"].append(
        {**_fila(id="quieta", nombre="Red sin gateway", nivel="sin-gateway"),
         "leida": AHORA})
    html = cliente.get("/").get_data(as_text=True)
    assert 'id="redes-quietas" hidden' in html
    assert "1 red sin nada que vigilar" in html
    assert html.index('id="redes-quietas"') < html.index("Red sin gateway")


def test_la_barra_lateral_pinta_el_estado_de_cada_red(cliente):
    html = cliente.get(f"/network/{RED_ID}").get_data(as_text=True)
    assert 'class="marca marca-' in html


def test_abrir_una_red_pone_al_dia_su_fila(app_cargada):
    app_module._state["resumen"]["redes"][0]["nivel"] = "gateway-offline"
    app_module._fetch_network_data(RED_ID)
    assert app_module._state["resumen"]["redes"][0]["nivel"] == "online"


def test_desde_una_red_se_vuelve_a_la_portada(cliente):
    html = cliente.get(f"/network/{RED_ID}").get_data(as_text=True)
    assert 'class="volver-portada"' in html
    assert "Resumen de redes" in html


# ── Monitoreo: la portada se pone al día sola ─────────────────────────────────

def test_la_version_es_la_hora_de_la_lectura(cliente):
    assert cliente.get("/resumen/version").get_json() == {
        "version": "2026-09-18T12:00:00"}
    app_module._state["resumen"] = None
    assert cliente.get("/resumen/version").get_json() == {"version": None}


def test_la_portada_lleva_lo_necesario_para_comparar(cliente):
    html = cliente.get("/").get_data(as_text=True)
    assert 'data-version="2026-09-18T12:00:00"' in html
    assert f'data-red="{RED_ID}"' in html
    assert 'data-estado="En línea"' in html


def test_en_escritorio_ni_se_relee_sola_ni_lo_promete(cliente):
    assert app_module.arrancar_monitor() is False
    html = cliente.get("/").get_data(as_text=True)
    assert "Se actualiza sola" not in html
    assert 'data-monitor=""' in html


def test_con_monitor_la_portada_lo_dice(cliente, monkeypatch):
    monkeypatch.setattr(app_module.config, "MONITOR_ACTIVO", True)
    html = cliente.get("/").get_data(as_text=True)
    assert "Se actualiza sola cada 15 min" in html
    assert 'data-monitor="15"' in html


def test_una_red_que_falla_al_releer_conserva_su_fila(app_cargada, monkeypatch):
    """Un 429 pasajero no debe pintar la red de «No se pudo leer»."""
    app_module._cargar_resumen()
    buena = app_module._state["resumen"]["redes"][0]

    leer = app_cargada.cliente_api_falso.get_network

    def falla_la_nuestra(network_id):
        if network_id == RED_ID:
            raise app_module.CasambiAPIError("GET → 429")
        return leer(network_id)

    otra = dict(META_RED, id="otra-red", name="Otra red")
    monkeypatch.setattr(app_module, "_get_networks", lambda: [dict(META_RED), otra])
    monkeypatch.setattr(app_cargada.cliente_api_falso, "get_network", falla_la_nuestra)
    app_module._cargar_resumen()
    filas = {f["id"]: f for f in app_module._state["resumen"]["redes"]}
    assert filas[RED_ID]["nivel"] == buena["nivel"] and filas[RED_ID]["anterior"]
    assert "429" in filas[RED_ID]["error"]
    assert filas["otra-red"]["nivel"] == "online" and not filas["otra-red"].get("anterior")


def test_si_no_responde_ninguna_se_queda_la_lectura_anterior(app_cargada, monkeypatch):
    previa = app_module._state["resumen"]

    def falla(network_id):
        raise app_module.CasambiAPIError("GET → 429")
    monkeypatch.setattr(app_cargada.cliente_api_falso, "get_network", falla)
    with pytest.raises(app_module.CasambiAPIError):
        app_module._cargar_resumen()
    assert app_module._state["resumen"] is previa


def test_un_429_se_reintenta(monkeypatch):
    import casambi_api

    class Resp:
        def __init__(self, codigo):
            self.status_code, self.headers = codigo, {"Retry-After": "0"}
    respuestas = [Resp(429), Resp(429), Resp(200)]
    monkeypatch.setattr(casambi_api.time, "sleep", lambda s: None)
    assert casambi_api._con_reintentos(lambda: respuestas.pop(0)).status_code == 200


def test_releer_la_lista_no_tira_el_resumen(cliente):
    """«Releer lista» tiraba el resumen, y con un 429 la portada salía entera
    en «No se pudo leer». Ahora solo lo da por caducado: index() lo relee con
    la lectura anterior a la que agarrarse."""
    previo = app_module._state["resumen"]
    cliente.post("/redes/refresh")
    resumen = app_module._state["resumen"]
    assert resumen is not None
    assert resumen["redes"] is previo["redes"]
    assert app_module._resumen_vigente() is None


def test_la_frase_separa_actuar_de_revisar(cliente, monkeypatch):
    """Pintar de rojo las redes que solo hay que revisar gastaba el rojo."""
    monkeypatch.setattr(app_module, "avisos_portada", lambda redes: [
        {"id": "a", "nombre": "A", "texto": "x", "detalle": "", "grave": True},
        {"id": "b", "nombre": "B", "texto": "y", "detalle": "", "grave": False},
        {"id": "c", "nombre": "C", "texto": "z", "detalle": "", "grave": False}])
    html = cliente.get("/").get_data(as_text=True)
    assert '<span class="actuar">1 red para actuar</span>' in html
    assert '<span class="revisar">2 para revisar</span>' in html


def test_una_red_sin_leer_no_es_roja():
    """Un 429 es no saber, no algo que atender: gris discontinuo."""
    import pathlib
    css = (pathlib.Path(__file__).parent.parent / "static" / "style.css").read_text()
    regla = next(l for l in css.splitlines() if l.startswith(".marca-error"))
    assert "--actuar" not in regla


def test_la_causa_de_una_lectura_fallida_no_ensena_la_api():
    """«GET /v1/networks/…/state → 429:» no le dice nada a quien mira."""
    causa = app_module._causa_lectura(Exception("GET /v1/networks/abc/state → 429:"))
    assert "/v1/" not in causa
    assert causa.startswith("La nube pidió esperar")
    assert "Casambi no respondió" in app_module._causa_lectura(Exception("Read timed out"))
