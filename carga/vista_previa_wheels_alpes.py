"""Vista previa del lote de prueba. No se conecta a ninguna base ni escribe archivos."""

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from fractions import Fraction
from pathlib import Path


HORA_BOGOTA = timezone(timedelta(hours=-5))
FORMATO_FECHA = "%Y-%m-%d %H:%M:%S"
COMENTARIOS = (
    "Dato de prueba: la comunicación antes de la salida podría mejorar.",
    "Dato de prueba: hubo demoras en el punto de encuentro.",
    "Dato de prueba: el recorrido se completó según lo acordado.",
    "Dato de prueba: hubo buena comunicación durante el recorrido.",
    "Dato de prueba: el encuentro fue puntual y el recorrido fue cómodo.",
)
CAMPOS = (
    "ID_VIAJE", "FECHA_SALIDA", "FECHA_LLEGADA", "PLACA",
    "DOCUMENTO_CONDUCTOR", "NOMBRE_CONDUCTOR", "UNIVERSIDAD_CONDUCTOR",
    "DOCUMENTO_PASAJERO", "NOMBRE_PASAJERO", "UNIVERSIDAD_PASAJERO",
    "LOCALIDAD_PRIMERA_PARADA",
)


def leer_recorridos(archivo):
    contenido = archivo.read_bytes()
    try:
        texto = contenido.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = contenido.decode("cp1252")
    lector = csv.DictReader(texto.splitlines(keepends=True))
    if not set(CAMPOS).issubset(lector.fieldnames or []):
        raise ValueError("El CSV no tiene las columnas del reporte detallado de Oracle.")

    viajes = {}
    pares = set()
    for numero_fila, fila in enumerate(lector, start=2):
        if None in fila or any(not (fila.get(campo) or "").strip() for campo in CAMPOS):
            raise ValueError(f"Fila {numero_fila}: hay campos vacíos o columnas de más.")
        fila = {campo: fila[campo].strip() for campo in CAMPOS}
        try:
            identificador = int(fila["ID_VIAJE"])
            salida = datetime.strptime(fila["FECHA_SALIDA"], FORMATO_FECHA)
            llegada = datetime.strptime(fila["FECHA_LLEGADA"], FORMATO_FECHA)
        except ValueError:
            raise ValueError(f"Fila {numero_fila}: ID o fecha inválidos.") from None
        if not 0 < identificador <= 2_147_483_647 or llegada <= salida:
            raise ValueError(f"Fila {numero_fila}: ID fuera de rango o llegada inválida.")

        conductor = {
            "documento": fila["DOCUMENTO_CONDUCTOR"],
            "nombre": fila["NOMBRE_CONDUCTOR"],
            "universidad": fila["UNIVERSIDAD_CONDUCTOR"],
        }
        pasajero = {
            "documento": fila["DOCUMENTO_PASAJERO"],
            "nombre": fila["NOMBRE_PASAJERO"],
            "universidad": fila["UNIVERSIDAD_PASAJERO"],
        }
        par = (identificador, pasajero["documento"])
        if par in pares or conductor["documento"] == pasajero["documento"]:
            raise ValueError(f"Fila {numero_fila}: par duplicado o conductor como pasajero.")
        pares.add(par)
        datos = {
            "id_viaje": identificador,
            "fecha_recorrido": salida.replace(tzinfo=HORA_BOGOTA),
            "estado": "COMPLETADO",
            "placa": fila["PLACA"],
            "zona_origen": fila["LOCALIDAD_PRIMERA_PARADA"],
            "conductor": conductor,
        }
        llegada = llegada.replace(tzinfo=HORA_BOGOTA)
        if identificador not in viajes:
            viajes[identificador] = ({**datos, "pasajeros": []}, llegada)
        recorrido, fecha_llegada = viajes[identificador]
        if fecha_llegada != llegada or any(recorrido[campo] != valor for campo, valor in datos.items()):
            raise ValueError(f"Fila {numero_fila}: datos contradictorios para el mismo viaje.")
        recorrido["pasajeros"].append(pasajero)
    if not viajes:
        raise ValueError("El CSV no trae filas de datos.")
    return viajes


def generar_lote(viajes):
    resenas = []
    calificaciones = []
    reservas = []
    for orden_viaje, (identificador, (recorrido, llegada)) in enumerate(sorted(viajes.items())):
        pasajeros = sorted(recorrido["pasajeros"], key=lambda pasajero: pasajero["documento"])
        for posicion, pasajero in enumerate(pasajeros):
            if posicion > 0 and posicion == len(pasajeros) - 1 and orden_viaje % 4 == 0:
                reservas.append(identificador)
                continue
            clave = f"entrega3:{identificador}:{pasajero['documento']}"
            valores = hashlib.sha256(clave.encode("utf-8")).digest()
            fecha_creacion = llegada + timedelta(minutes=15 + valores[0])
            datos = {
                "id_viaje": identificador,
                "fecha_recorrido": recorrido["fecha_recorrido"],
                "fecha_creacion": fecha_creacion,
                "conductor": recorrido["conductor"],
                "pasajero": pasajero,
            }
            if posicion == 0 or valores[1] % 5 < 3:
                puntuacion = 1 + valores[2] % 5
                resena = {
                    **datos, "zona_origen": recorrido["zona_origen"],
                    "calificacion": puntuacion, "comentario": COMENTARIOS[puntuacion - 1],
                    "estado": "PUBLICADA", "utilidad": valores[3] % 8,
                }
                if posicion > 0 and valores[4] % 7 == 0:
                    resena["estado"] = "ELIMINADA"
                    resena["eliminacion"] = {
                        "fecha": fecha_creacion + timedelta(hours=5),
                        "eliminado_por": "PASAJERO" if valores[5] % 2 else "CONDUCTOR",
                    }
                elif valores[4] % 3 == 0:
                    resena["respuesta_conductor"] = {
                        "texto": "Dato de prueba: gracias por compartir tu experiencia.",
                        "fecha": fecha_creacion + timedelta(hours=3),
                    }
                resenas.append(resena)
            if posicion == 0 or valores[6] % 5 < 3:
                calificaciones.append({
                    **datos, "fecha_creacion": fecha_creacion + timedelta(minutes=10),
                    "calificacion": 1 + valores[7] % 5, "estado": "PUBLICADA",
                })
    return resenas, calificaciones, reservas


def resumir(viajes, resenas, calificaciones, reservas):
    visibles = [resena for resena in resenas if resena["estado"] == "PUBLICADA"]
    meses = defaultdict(set)
    universidades = defaultdict(lambda: defaultdict(list))
    zonas = defaultdict(set)
    puntuaciones_por_zona = defaultdict(lambda: defaultdict(list))
    periodos = defaultdict(set)
    for resena in visibles:
        conductor = resena["conductor"]
        documento = conductor["documento"]
        fecha = resena["fecha_recorrido"]
        meses[documento].add((fecha.year, fecha.month))
        periodos[fecha.year].add(documento)
        universidades[conductor["universidad"]][documento].append(resena["calificacion"])
        zonas[resena["zona_origen"]].add(documento)
        puntuaciones_por_zona[resena["zona_origen"]][documento].append(resena["calificacion"])
    respondidas = [resena for resena in visibles if "respuesta_conductor" in resena]
    eliminadas = [resena for resena in resenas if resena["estado"] == "ELIMINADA"]
    conductores_con_respuesta = {resena["conductor"]["documento"] for resena in respondidas}
    conductores_con_eliminacion = {resena["conductor"]["documento"] for resena in eliminadas}
    pasajeros_con_respuesta = {resena["pasajero"]["documento"] for resena in respondidas}
    pasajeros_calificados = {calificacion["pasajero"]["documento"] for calificacion in calificaciones}
    casos_conductor = sum(
        len(meses[documento]) > 1
        for documento in conductores_con_respuesta & conductores_con_eliminacion
    )
    comparativos = sum(
        len({Fraction(sum(puntos), len(puntos)) for puntos in conductores.values()}) > 1
        for conductores in universidades.values()
    )
    zonas_con_diferencias = sum(
        len({Fraction(sum(puntos), len(puntos)) for puntos in conductores.values()}) > 1
        for conductores in puntuaciones_por_zona.values()
    )
    pares_con_actividad = {
        (datos["id_viaje"], datos["pasajero"]["documento"])
        for datos in resenas + calificaciones
    }
    total_pares = sum(len(recorrido["pasajeros"]) for recorrido, _ in viajes.values())
    return {
        "recorridos_completados": len(viajes),
        "pares_viaje_pasajero": total_pares,
        "resenas_conductores": len(resenas),
        "resenas_por_estado": dict(Counter(resena["estado"] for resena in resenas)),
        "resenas_publicadas_con_respuesta": len(respondidas),
        "calificaciones_pasajeros": len(calificaciones),
        "pares_sin_resena_ni_calificacion": total_pares - len(pares_con_actividad),
        "reservas_intencionales": len(reservas),
        "rfc1_conductores_en_el_mismo_anio": {
            anio: len(conductores) for anio, conductores in sorted(periodos.items())
        },
        "rfc1_conductores_por_localidad": {
            zona: len(conductores) for zona, conductores in sorted(zonas.items())
        },
        "rfc2_maximo_meses_de_un_conductor": max(map(len, meses.values()), default=0),
        "rfc3_universidades_con_promedios_distintos": comparativos,
        "rfc3_localidades_con_promedios_distintos": zonas_con_diferencias,
        "rfa1_conductores_con_respuesta_eliminacion_y_varios_meses": casos_conductor,
        "rfa2_pasajeros_con_resena_respondida_y_calificacion": len(
            pasajeros_con_respuesta & pasajeros_calificados
        ),
        "incluye_viaje_163": 163 in viajes,
    }


def main():
    argumentos = argparse.ArgumentParser(description=__doc__)
    argumentos.add_argument("csv", type=Path, help="Reporte detallado de Oracle.")
    opciones = argumentos.parse_args()
    try:
        viajes = leer_recorridos(opciones.csv)
        resenas, calificaciones, reservas = generar_lote(viajes)
        resumen = resumir(viajes, resenas, calificaciones, reservas)
    except (OSError, ValueError) as error:
        argumentos.exit(1, f"No se pudo preparar la vista previa: {error}\n")
    print(json.dumps(resumen, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
