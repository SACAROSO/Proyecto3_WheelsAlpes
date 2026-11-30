"""Genera un lote MongoDB desde el CSV de viajes completados de Oracle."""

import argparse
import csv
import json
from pathlib import Path

from vista_previa_wheels_alpes import generar_lote, leer_recorridos, resumir


def bson_extendido(valor):
    if hasattr(valor, "isoformat"):
        return {"$date": valor.isoformat()}
    if type(valor) is int:
        return {"$numberInt": str(valor)}
    if isinstance(valor, list):
        return [bson_extendido(item) for item in valor]
    if isinstance(valor, dict):
        return {campo: bson_extendido(item) for campo, item in valor.items()}
    return valor


def construir_lote(archivo):
    viajes = leer_recorridos(archivo)
    jornadas = {}
    with archivo.open(encoding="utf-8-sig", newline="") as entrada:
        for fila in csv.DictReader(entrada):
            identificador = int(fila["ID_VIAJE"])
            jornada = int(fila["JORNADA"])
            if jornadas.setdefault(identificador, jornada) != jornada:
                raise ValueError(f"Jornadas diferentes para el viaje {identificador}.")

    conductores = {}
    for identificador, (recorrido, _) in viajes.items():
        conductor = recorrido["conductor"]["documento"]
        if len(recorrido["pasajeros"]) != 3 or not 1 <= jornadas[identificador] <= 6:
            raise ValueError(f"El viaje {identificador} no coincide con la recarga.")
        grupo = conductores.setdefault(conductor, {})
        jornada = jornadas[identificador]
        if jornada in grupo:
            raise ValueError(f"Jornada repetida para el conductor {conductor}.")
        grupo[jornada] = {pasajero["documento"] for pasajero in recorrido["pasajeros"]}

    pasajeros = set()
    if len(conductores) != 20 or len(viajes) != 120:
        raise ValueError("Se esperaban 20 conductores y 120 viajes completados.")
    for jornadas_conductor in conductores.values():
        distintos = set.union(*(jornadas_conductor[j] for j in range(1, 6)))
        if len(distintos) != 15:
            raise ValueError("Cada conductor debe tener 15 pasajeros distintos.")
        pasajeros.update(distintos)
    if len(pasajeros) != 150:
        raise ValueError("Se esperaban 150 pasajeros distintos en el conjunto.")

    para_resenar = {
        identificador: viaje
        for identificador, viaje in sorted(viajes.items())
        if jornadas[identificador] < 6
    }
    resenas, calificaciones, reservas = generar_lote(para_resenar)

    # Caso reproducible para el tablero del conductor 001, aun si Oracle asigna otros IDs.
    resenas_conductor = [
        resena for resena in resenas
        if resena["conductor"]["documento"] == "7000000001" and resena["estado"] == "PUBLICADA"
    ]
    if len(resenas_conductor) < 2:
        raise ValueError("Faltan reseñas de prueba para el conductor 001.")
    primera, segunda = resenas_conductor[:2]
    primera["respuesta_conductor"] = {
        "texto": "Gracias por compartir tu experiencia.",
        "fecha": primera["fecha_creacion"],
    }
    segunda.pop("respuesta_conductor", None)
    segunda["estado"] = "ELIMINADA"
    segunda["eliminacion"] = {"fecha": segunda["fecha_creacion"], "eliminado_por": "CONDUCTOR"}

    lote = {
        "recorridos_completados": [recorrido for recorrido, _ in viajes.values()],
        "resenas_conductores": resenas,
        "calificaciones_pasajeros": calificaciones,
    }
    resumen = resumir(viajes, resenas, calificaciones, reservas)
    resumen.pop("incluye_viaje_163")
    resumen["viajes_completados_sin_resenas_iniciales"] = sum(j == 6 for j in jornadas.values())
    return lote, resumen


if __name__ == "__main__":
    argumentos = argparse.ArgumentParser(description=__doc__)
    argumentos.add_argument("csv", type=Path)
    argumentos.add_argument("--salida", type=Path, default=Path("carga_mongo.json"))
    opciones = argumentos.parse_args()
    try:
        lote, resumen = construir_lote(opciones.csv)
        with opciones.salida.open("x", encoding="utf-8") as salida:
            json.dump(bson_extendido(lote), salida, ensure_ascii=False, indent=2)
        print(json.dumps(resumen, ensure_ascii=False, indent=2))
    except (KeyError, OSError, ValueError) as error:
        argumentos.exit(1, f"No se pudo preparar la recarga: {error}\n")
