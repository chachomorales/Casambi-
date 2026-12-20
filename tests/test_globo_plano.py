"""
Globo de estado de los marcadores del plano.

Las reglas son las de Conectividad: sin un equipo que responda no hay lectura,
y el valor que conserva una unidad desconectada no se enseña como actual.
"""

from __future__ import annotations

import json
import re

import app as app_module

from conftest import RED_ID


def _globo(live, categoria="Luminaria", estado="Responde", **extra):
    elemento = {"id": 5, "name": "Downlight", "category": categoria,
                "vendor": "Eulum", "model": "TRED", **extra}
    dispositivo = {"id": 5, "estado": estado, "aviso": "", "escena": "-"}
    return app_module._estado_para_plano([elemento], {5: live}, [dispositivo],
                                         {10: "Planta baja"})["5"]


def _filas(globo):
    return dict(globo["filas"])


def test_encendida_apagada_y_regulada():
    assert _filas(_globo({"online": True, "on": True, "dimLevel": 1.0}))["Luz"] == "Encendida"
    assert _filas(_globo({"online": True, "on": False, "dimLevel": 0.6}))["Luz"] == "Apagada"
    assert _filas(_globo({"online": True, "on": True, "dimLevel": 0}))["Luz"] == "Apagada"
    assert _filas(_globo({"online": True, "on": True, "dimLevel": 0.4}))["Luz"] == "Regulada al 40 %"


def test_rgbw_da_color_y_blanco():
    live = {"online": True, "on": True, "dimLevel": 1.0, "controls": [[
        {"type": "Color", "name": "rgb", "rgb": "rgb(255,  0,  4)"},
        {"type": "White", "name": "white", "value": 0.25}]]}
    g = _globo(live)
    assert g["color"] == "#FF0004"
    assert _filas(g)["Color"] == "#FF0004" and _filas(g)["Blanco"] == "25 %"


def test_bateria_sobrecalentamiento_rele_y_controles_desconocidos():
    live = {"online": True, "controls": [[
        {"type": "BatteryLevel", "name": "battery", "value": 0.8},
        {"type": "Overheat", "name": "overheat", "status": "ok"},
        {"type": "OnOff", "name": "Relay", "value": 1},
        {"type": "Humidity", "name": "humedad", "value": 41}]]}
    filas = _filas(_globo(live, categoria="Sensor"))
    assert filas["Batería"] == "80 %"
    assert filas["Sobrecalentamiento"] == "No"
    assert filas["Relay"] == "Encendido"
    assert filas["humedad"] == "41"


def test_varios_canales_salen_uno_por_uno():
    live = {"online": True, "on": True, "dimLevel": 0.5, "controls": [[
        {"type": "Dimmer", "name": "dimmer0", "value": 1.0},
        {"type": "Dimmer", "name": "dimmer1", "value": 0.2}]]}
    filas = _filas(_globo(live))
    assert filas["dimmer0"] == "100 %" and filas["dimmer1"] == "20 %"


def test_sin_lectura_no_enseña_el_ultimo_valor():
    live = {"online": False, "on": True, "dimLevel": 0.4, "groupId": 10,
            "controls": [[{"type": "Color", "rgb": "rgb(0, 0, 255)"}]]}
    g = _globo(live, estado="Sin lectura")
    filas = _filas(g)
    assert g["clase"] == "sin-lectura" and g["color"] is None
    assert "Luz" not in filas and "Color" not in filas
    assert filas["Modelo"] == "Eulum TRED" and filas["Grupo"] == "Planta baja"


def test_la_pagina_lleva_el_estado_para_el_globo(cliente):
    html = cliente.get(f"/network/{RED_ID}").get_data(as_text=True)
    m = re.search(r'<script type="application/json" id="estado-plano" nonce="[^"]+">(.*?)</script>',
                  html, re.S)
    assert m, "falta el bloque de estado del plano"
    estados = json.loads(m.group(1))
    assert estados["1"]["estado"] == "Responde"
    assert dict(estados["1"]["filas"])["Luz"] in ("Encendida", "Apagada") \
        or dict(estados["1"]["filas"])["Luz"].startswith("Regulada")
