import os
from datetime import date, datetime, time, timedelta, timezone
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

client = MongoClient("mongodb://ISIS2304E02202620:hZgMWuLSUyuM@157.253.236.88:8087")
#client = MongoClient(os.environ["MONGODB_URI"])
db = client["ISIS2304E02202620"]

class NuevaResena(BaseModel):
    id_viaje: int
    documento_pasajero: str
    calificacion: int = Field(ge=1, le=5)
    comentario: str


class ActualizarResena(BaseModel):
    calificacion: int = Field(ge=1, le=5)
    comentario: str


class RespuestaConductor(BaseModel):
    texto: str


class NuevaCalificacionPasajero(BaseModel):
    id_viaje: int
    documento_conductor: str
    documento_pasajero: str
    calificacion: int = Field(ge=1, le=5)
    comentario: str | None = Field(default=None, max_length=500)


class ParticipanteRecorrido(BaseModel):
    documento: str = Field(min_length=1, max_length=20)
    nombre: str = Field(min_length=1)
    universidad: str = Field(min_length=1)


class RecorridoCompletado(BaseModel):
    id_viaje: int = Field(strict=True, ge=1, le=2_147_483_647)
    fecha_recorrido: datetime
    placa: str = Field(min_length=1)
    zona_origen: str = Field(min_length=1)
    conductor: ParticipanteRecorrido
    pasajeros: list[ParticipanteRecorrido] = Field(min_length=1)


def registrar_recorrido_completado(datos: RecorridoCompletado):
    documentos_pasajeros = {pasajero.documento for pasajero in datos.pasajeros}
    if (
        datos.fecha_recorrido.utcoffset() is None
        or datos.fecha_recorrido.microsecond != 0
        or len(documentos_pasajeros) != len(datos.pasajeros)
        or datos.conductor.documento in documentos_pasajeros
    ):
        raise HTTPException(422, "Revisa la fecha y los participantes del recorrido.")

    fecha_utc = datos.fecha_recorrido.astimezone(timezone.utc)
    recorrido = {
        "id_viaje": datos.id_viaje,
        "fecha_recorrido": fecha_utc,
        "estado": "COMPLETADO",
        "placa": datos.placa,
        "zona_origen": datos.zona_origen,
        "conductor": datos.conductor.model_dump(),
        "pasajeros": [pasajero.model_dump() for pasajero in datos.pasajeros],
    }
    coleccion = db["recorridos_completados"]
    filtro = {"id_viaje": datos.id_viaje}
    try:
        resultado = coleccion.update_one(filtro, {"$setOnInsert": recorrido}, upsert=True)
    except DuplicateKeyError:
        # Si otra petición insertó el mismo ID, validar el registro que ganó.
        resultado = None

    if resultado is not None and resultado.upserted_id is not None:
        return {"id_viaje": datos.id_viaje, "insertado": True}

    existente = coleccion.find_one(filtro)
    if existente is None:
        raise HTTPException(503, "No se pudo confirmar el recorrido. Vuelve a intentar.")

    fecha_existente = existente["fecha_recorrido"]
    if fecha_existente.tzinfo is None:
        fecha_existente = fecha_existente.replace(tzinfo=timezone.utc)

    if (
        existente["estado"] != "COMPLETADO"
        or existente["placa"] != datos.placa
        or existente["zona_origen"] != datos.zona_origen
        or fecha_existente != fecha_utc
        or existente["conductor"]["documento"] != datos.conductor.documento
        or {pasajero["documento"] for pasajero in existente["pasajeros"]}
        != documentos_pasajeros
    ):
        raise HTTPException(409, "El recorrido guardado no coincide con Oracle.")

    return {"id_viaje": datos.id_viaje, "insertado": False}




@app.get("/")
def inicio():
    return {"estado": "API de Wheels Alpes funcionando correctamente"}


@app.get("/conexion")
def probar_conexion():
    try:
        client.admin.command("ping")
        return {
            "estado": "Conexión con MongoDB correcta",
            "base_datos": db.name,
        }
    except Exception as error:
        return {
            "estado": "Error de conexión",
            "detalle": str(error),
        }


@app.get("/conductores/{documento}/resenas")
def consultar_resenas_conductor(
    documento: str,
    ordenar_por: str = "fecha",
    pagina: int = 1,
    limite: int = 10,
):
    if pagina < 1:
        raise HTTPException(
            status_code=400,
            detail="La página debe ser mayor o igual a 1",
        )

    if limite < 1 or limite > 50:
        raise HTTPException(
            status_code=400,
            detail="El límite debe estar entre 1 y 50",
        )

    if ordenar_por == "fecha":
        campo_orden = "fecha_creacion"
    elif ordenar_por == "utilidad":
        campo_orden = "utilidad"
    else:
        raise HTTPException(
            status_code=400,
            detail="Solo se puede ordenar por fecha o utilidad",
        )

    filtro = {
        "conductor.documento": documento,
        "estado": "PUBLICADA",
    }

    total = db["resenas_conductores"].count_documents(filtro)

    resenas = db["resenas_conductores"].find(
        filtro,
        {
            "_id": 0,
            "fecha_creacion": 1,
            "calificacion": 1,
            "comentario": 1,
            "pasajero.nombre": 1,
            "utilidad": 1,
            "respuesta_conductor.texto": 1,
            "respuesta_conductor.fecha": 1,
        },
    ).sort(campo_orden, -1).skip((pagina - 1) * limite).limit(limite)

    return {
        "pagina": pagina,
        "limite": limite,
        "total": total,
        "resenas": list(resenas),
    }


@app.get("/pasajeros/{documento}/resenas")
def consultar_resenas_pasajero(documento: str):
    resenas = db["resenas_conductores"].find(
        {"pasajero.documento": documento},
        {
            "_id": 0,
            "id_viaje": 1,
            "conductor.nombre": 1,
            "fecha_creacion": 1,
            "calificacion": 1,
            "comentario": 1,
            "estado": 1,
            "respuesta_conductor.texto": 1,
        },
    ).sort("fecha_creacion", -1)

    return list(resenas)


@app.post("/resenas")
def crear_resena(datos: NuevaResena):
    comentario = datos.comentario.strip()

    if not comentario:
        raise HTTPException(
            status_code=422,
            detail="Escribe un comentario para publicar la reseña",
        )

    recorrido = db["recorridos_completados"].find_one(
        {
            "id_viaje": datos.id_viaje,
            "estado": "COMPLETADO",
            "pasajeros.documento": datos.documento_pasajero,
        }
    )

    if recorrido is None:
        raise HTTPException(
            status_code=404,
            detail="No existe un recorrido completado para este pasajero",
        )

    resena_existente = db["resenas_conductores"].find_one(
        {
            "id_viaje": datos.id_viaje,
            "pasajero.documento": datos.documento_pasajero,
        }
    )

    if resena_existente is not None:
        raise HTTPException(
            status_code=409,
            detail="El pasajero ya publicó una reseña para este viaje",
        )

    pasajero = None
    for participante in recorrido["pasajeros"]:
        if participante["documento"] == datos.documento_pasajero:
            pasajero = participante
            break

    nueva_resena = {
        "id_viaje": datos.id_viaje,
        "fecha_recorrido": recorrido["fecha_recorrido"],
        "fecha_creacion": datetime.now(),
        "conductor": recorrido["conductor"],
        "pasajero": pasajero,
        "zona_origen": recorrido["zona_origen"],
        "calificacion": datos.calificacion,
        "comentario": comentario,
        "estado": "PUBLICADA",
        "utilidad": 0,
    }

    try:
        db["resenas_conductores"].insert_one(nueva_resena)
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="El pasajero ya publicó una reseña para este viaje") from None

    return {
        "mensaje": "Reseña creada correctamente",
        "id_viaje": datos.id_viaje,
    }


@app.put("/resenas/{id_viaje}/pasajeros/{documento}")
def actualizar_resena(id_viaje: int, documento: str, datos: ActualizarResena):
    comentario = datos.comentario.strip()

    if not comentario:
        raise HTTPException(
            status_code=422,
            detail="Escribe un comentario para guardar los cambios",
        )

    resultado = db["resenas_conductores"].update_one(
        {
            "id_viaje": id_viaje,
            "pasajero.documento": documento,
            "estado": "PUBLICADA",
        },
        {
            "$set": {
                "calificacion": datos.calificacion,
                "comentario": datos.comentario,
            }
        },
    )

    if resultado.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail="No se encontró una reseña publicada para modificar",
        )

    return {"mensaje": "Reseña actualizada correctamente", "id_viaje": id_viaje}


@app.delete("/resenas/{id_viaje}/pasajeros/{documento}")
def eliminar_resena(id_viaje: int, documento: str):
    resultado = db["resenas_conductores"].update_one(
        {
            "id_viaje": id_viaje,
            "pasajero.documento": documento,
            "estado": "PUBLICADA",
        },
        {"$set": {"estado": "ELIMINADA"}},
    )

    if resultado.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail="No se encontró una reseña publicada para eliminar",
        )

    return {"mensaje": "Reseña eliminada correctamente", "id_viaje": id_viaje}

def responder_resena(
    id_viaje: int,
    documento_conductor: str,
    documento_pasajero: str,
    datos: RespuestaConductor,
):
    texto = datos.texto.strip()

    if not texto:
        raise HTTPException(
            status_code=422,
            detail="La respuesta no puede estar vacía.",
        )

    resultado = db["resenas_conductores"].update_one(
        {
            "id_viaje": id_viaje,
            "conductor.documento": documento_conductor,
            "pasajero.documento": documento_pasajero,
            "estado": "PUBLICADA",
        },
        {
            "$set": {
                "respuesta_conductor": {
                    "texto": texto,
                    "fecha": datetime.now(),
                }
            }
        },
    )

    if resultado.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail="No se encontró una reseña publicada para responder.",
        )

    return {
        "mensaje": "Respuesta guardada correctamente.",
        "id_viaje": id_viaje,
    }

@app.post("/calificaciones-pasajeros")
def crear_calificacion_pasajero(datos: NuevaCalificacionPasajero):
    recorrido = db["recorridos_completados"].find_one(
        {
            "id_viaje": datos.id_viaje,
            "estado": "COMPLETADO",
            "conductor.documento": datos.documento_conductor,
            "pasajeros.documento": datos.documento_pasajero,
        }
    )

    if recorrido is None:
        raise HTTPException(
            status_code=404,
            detail="No existe un recorrido completado con este conductor y pasajero.",
        )

    pasajero = next(
        participante
        for participante in recorrido["pasajeros"]
        if participante["documento"] == datos.documento_pasajero
    )

    calificaciones = db["calificaciones_pasajeros"]
    mensaje_duplicado = "Este pasajero ya fue calificado en este viaje."

    if calificaciones.find_one(
        {
            "id_viaje": datos.id_viaje,
            "pasajero.documento": datos.documento_pasajero,
        },
        {"_id": 1},
    ) is not None:
        raise HTTPException(status_code=409, detail=mensaje_duplicado)

    comentario = (datos.comentario or "").strip() or None

    nueva_calificacion = {
        "id_viaje": datos.id_viaje,
        "fecha_recorrido": recorrido["fecha_recorrido"],
        "fecha_creacion": datetime.now(),
        "conductor": {
            "documento": recorrido["conductor"]["documento"],
            "nombre": recorrido["conductor"]["nombre"],
        },
        "pasajero": pasajero,
        "calificacion": datos.calificacion,
        "estado": "PUBLICADA",
    }
    if comentario is not None:
        nueva_calificacion["comentario"] = comentario

    try:
        calificaciones.insert_one(nueva_calificacion)
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail=mensaje_duplicado)

    return {
        "mensaje": "Pasajero calificado correctamente.",
        "id_viaje": datos.id_viaje,
    }


def consultar_calificaciones_pasajero(documento: str):
    calificaciones = db["calificaciones_pasajeros"].find(
        {"pasajero.documento": documento, "estado": "PUBLICADA"},
        {
            "_id": 0,
            "calificacion": 1,
            "comentario": 1,
            "fecha_creacion": 1,
        },
    ).sort("fecha_creacion", -1)

    return list(calificaciones)


def eliminar_resena_por_conductor(
    id_viaje: int,
    documento_conductor: str,
    documento_pasajero: str,
):
    resultado = db["resenas_conductores"].update_one(
        {
            "id_viaje": id_viaje,
            "conductor.documento": documento_conductor,
            "pasajero.documento": documento_pasajero,
            "estado": "PUBLICADA",
        },
        {
            "$set": {
                "estado": "ELIMINADA",
                "fecha_eliminacion": datetime.now(),
                "eliminado_por": "CONDUCTOR",
            }
        },
    )

    if resultado.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail="No se encontró una reseña publicada en el perfil del conductor",
        )

    return {
        "mensaje": "Reseña eliminada del perfil correctamente",
        "id_viaje": id_viaje,
    }


def consultar_historial_conductor(documento: str, ordenar_por: str = "fecha"):
    campo_orden = "fecha_creacion"

    if ordenar_por == "calificacion":
        campo_orden = "calificacion"

    resenas = db["resenas_conductores"].find(
        {"conductor.documento": documento},
        {
            "_id": 0,
            "id_viaje": 1,
            "pasajero.documento": 1,
            "pasajero.nombre": 1,
            "fecha_creacion": 1,
            "calificacion": 1,
            "comentario": 1,
            "estado": 1,
            "utilidad": 1,
            "respuesta_conductor.texto": 1,
            "respuesta_conductor.fecha": 1,
            "fecha_eliminacion": 1,
            "eliminado_por": 1,
        },
    ).sort(campo_orden, -1)

    return list(resenas)


@app.get("/consultas/top-conductores")
def consultar_top_conductores(
    fecha_inicio: date,
    fecha_fin: date,
    zona_origen: str = "",
):
    if fecha_inicio > fecha_fin:
        raise HTTPException(
            status_code=400,
            detail="La fecha inicial no puede ser posterior a la fecha final",
        )

    inicio = datetime.combine(fecha_inicio, time.min)
    fin = datetime.combine(fecha_fin + timedelta(days=1), time.min)

    filtro_resenas = {
        "estado": "PUBLICADA",
        "fecha_recorrido": {"$gte": inicio, "$lt": fin},
    }

    condiciones_viajes = [
        {"$eq": ["$conductor.documento", "$$documento_conductor"]},
        {"$eq": ["$estado", "COMPLETADO"]},
        {"$gte": ["$fecha_recorrido", inicio]},
        {"$lt": ["$fecha_recorrido", fin]},
    ]

    if zona_origen != "":
        filtro_resenas["zona_origen"] = zona_origen
        condiciones_viajes.append({"$eq": ["$zona_origen", zona_origen]})

    consulta = [
        {"$match": filtro_resenas},
        {
            "$group": {
                "_id": "$conductor.documento",
                "nombre_conductor": {"$first": "$conductor.nombre"},
                "calificacion_promedio": {"$avg": "$calificacion"},
                "total_resenas": {"$sum": 1},
            }
        },
        {
            "$lookup": {
                "from": "recorridos_completados",
                "let": {"documento_conductor": "$_id"},
                "pipeline": [
                    {"$match": {"$expr": {"$and": condiciones_viajes}}},
                    {"$count": "cantidad"},
                ],
                "as": "viajes",
            }
        },
        {
            "$project": {
                "_id": 0,
                "documento_conductor": "$_id",
                "nombre_conductor": 1,
                "calificacion_promedio": {"$round": ["$calificacion_promedio", 2]},
                "total_resenas": 1,
                "viajes_completados": {
                    "$ifNull": [{"$arrayElemAt": ["$viajes.cantidad", 0]}, 0]
                },
            }
        },
        {"$sort": {"calificacion_promedio": -1, "total_resenas": -1}},
        {"$limit": 10},
    ]

    resultados = db["resenas_conductores"].aggregate(consulta)
    return list(resultados)


@app.get("/consultas/evolucion-conductor/{documento}")
def consultar_evolucion_conductor(documento: str, anio: int):
    if anio < 2000 or anio > 2100:
        raise HTTPException(status_code=400, detail="El año consultado no es válido")

    inicio = datetime(anio, 1, 1)
    fin = datetime(anio + 1, 1, 1)

    consulta = [
        {
            "$match": {
                "conductor.documento": documento,
                "estado": "PUBLICADA",
                "fecha_recorrido": {"$gte": inicio, "$lt": fin},
            }
        },
        {
            "$group": {
                "_id": {"$month": "$fecha_recorrido"},
                "calificacion_promedio": {"$avg": "$calificacion"},
                "total_resenas": {"$sum": 1},
            }
        },
        {
            "$project": {
                "_id": 0,
                "mes": "$_id",
                "calificacion_promedio": {"$round": ["$calificacion_promedio", 2]},
                "total_resenas": 1,
            }
        },
        {"$sort": {"mes": 1}},
    ]

    resultados = list(db["resenas_conductores"].aggregate(consulta))

    return {
        "documento_conductor": documento,
        "anio": anio,
        "evolucion": resultados,
    }


@app.get("/consultas/conductores-por-universidad")
def consultar_conductores_por_universidad(universidad: str):
    consulta = [
        {"$match": {"estado": "COMPLETADO", "conductor.universidad": universidad}},
        {"$sort": {"fecha_recorrido": -1}},
        {
            "$group": {
                "_id": "$conductor.documento",
                "nombre_conductor": {"$first": "$conductor.nombre"},
                "universidad": {"$first": "$conductor.universidad"},
                "zona_origen": {"$first": "$zona_origen"},
            }
        },
        {
            "$lookup": {
                "from": "resenas_conductores",
                "let": {"documento_conductor": "$_id"},
                "pipeline": [
                    {
                        "$match": {
                            "$expr": {
                                "$and": [
                                    {"$eq": ["$conductor.documento", "$$documento_conductor"]},
                                    {"$eq": ["$estado", "PUBLICADA"]},
                                ]
                            }
                        }
                    },
                    {"$sort": {"fecha_recorrido": -1}},
                ],
                "as": "resenas",
            }
        },
        {
            "$addFields": {
                "zona_comparacion": {
                    "$cond": [
                        {"$gt": [{"$size": "$resenas"}, 0]},
                        {"$arrayElemAt": ["$resenas.zona_origen", 0]},
                        "$zona_origen",
                    ]
                }
            }
        },
        {
            "$lookup": {
                "from": "resenas_conductores",
                "let": {"zona_conductor": "$zona_comparacion"},
                "pipeline": [
                    {
                        "$match": {
                            "$expr": {
                                "$and": [
                                    {"$eq": ["$zona_origen", "$$zona_conductor"]},
                                    {"$eq": ["$estado", "PUBLICADA"]},
                                ]
                            }
                        }
                    },
                    {"$group": {"_id": None, "promedio": {"$avg": "$calificacion"}}},
                ],
                "as": "promedio_zona",
            }
        },
        {
            "$addFields": {
                "total_resenas": {"$size": "$resenas"},
                "calificacion_promedio": {"$avg": "$resenas.calificacion"},
                "resenas_respondidas": {
                    "$size": {
                        "$filter": {
                            "input": "$resenas",
                            "as": "resena",
                            "cond": {
                                "$ne": [
                                    {"$ifNull": ["$$resena.respuesta_conductor", None]},
                                    None,
                                ]
                            },
                        }
                    }
                },
                "promedio_zonal": {
                    "$ifNull": [{"$arrayElemAt": ["$promedio_zona.promedio", 0]}, None]
                },
            }
        },
        {
            "$project": {
                "_id": 0,
                "documento_conductor": "$_id",
                "nombre_conductor": 1,
                "universidad": 1,
                "zona_origen": "$zona_comparacion",
                "total_resenas": 1,
                "calificacion_promedio": {"$round": ["$calificacion_promedio", 2]},
                "porcentaje_respuestas": {
                    "$cond": [
                        {"$gt": ["$total_resenas", 0]},
                        {
                            "$round": [
                                {
                                    "$multiply": [
                                        {"$divide": ["$resenas_respondidas", "$total_resenas"]},
                                        100,
                                    ]
                                },
                                2,
                            ]
                        },
                        0,
                    ]
                },
                "promedio_zonal": {"$round": ["$promedio_zonal", 2]},
                "por_debajo_promedio_zonal": {
                    "$cond": [
                        {
                            "$and": [
                                {"$ne": ["$calificacion_promedio", None]},
                                {"$ne": ["$promedio_zonal", None]},
                            ]
                        },
                        {"$lt": ["$calificacion_promedio", "$promedio_zonal"]},
                        None,
                    ]
                },
            }
        },
        {"$sort": {"calificacion_promedio": -1, "nombre_conductor": 1}},
    ]

    resultados = db["recorridos_completados"].aggregate(consulta)
    return list(resultados)

@app.get("/analitica/conductores/{documento}/reputacion")
def consultar_reputacion_conductor(
    documento: str,
    fecha_inicio: date,
    fecha_fin: date,
):
    if fecha_inicio > fecha_fin:
        raise HTTPException(
            status_code=400,
            detail="La fecha inicial no puede ser posterior a la fecha final",
        )

    inicio = datetime.combine(fecha_inicio, time.min)
    fin = datetime.combine(fecha_fin + timedelta(days=1), time.min)

    consulta = [
        {
            "$match": {
                "conductor.documento": documento,
                "fecha_recorrido": {"$gte": inicio, "$lt": fin},
            }
        },
        {
            "$facet": {
                "recibidas": [{"$count": "total"}],
                "eliminadas": [
                    {"$match": {"estado": "ELIMINADA"}},
                    {"$count": "total"},
                ],
                "indicadores": [
                    {"$match": {"estado": {"$in": ["PUBLICADA", "DESTACADA"]}}},
                    {
                        "$group": {
                            "_id": None,
                            "total_visibles": {"$sum": 1},
                            "promedio": {"$avg": "$calificacion"},
                            "respondidas": {
                                "$sum": {
                                    "$cond": [
                                        {
                                            "$ne": [
                                                {"$ifNull": ["$respuesta_conductor", None]},
                                                None,
                                            ]
                                        },
                                        1,
                                        0,
                                    ]
                                }
                            },
                        }
                    },
                ],
                "evolucion": [
                    {"$match": {"estado": {"$in": ["PUBLICADA", "DESTACADA"]}}},
                    {
                        "$group": {
                            "_id": {
                                "$dateToString": {
                                    "format": "%Y-%m",
                                    "date": "$fecha_recorrido",
                                }
                            },
                            "promedio": {"$avg": "$calificacion"},
                        }
                    },
                    {"$sort": {"_id": 1}},
                    {
                        "$project": {
                            "_id": 0,
                            "mes": "$_id",
                            "calificacion_promedio": {"$round": ["$promedio", 2]},
                        }
                    },
                ],
            }
        },
    ]

    resultado = next(db["resenas_conductores"].aggregate(consulta))
    indicadores = resultado["indicadores"]
    resumen = indicadores[0] if indicadores else None

    return {
        "total_resenas_recibidas": (
            resultado["recibidas"][0]["total"] if resultado["recibidas"] else 0
        ),
        "total_resenas_eliminadas": (
            resultado["eliminadas"][0]["total"] if resultado["eliminadas"] else 0
        ),
        "calificacion_promedio": round(resumen["promedio"], 2) if resumen else None,
        "porcentaje_respuestas": (
            round(100 * resumen["respondidas"] / resumen["total_visibles"], 2)
            if resumen else 0
        ),
        "evolucion": resultado["evolucion"],
    }


@app.get("/analitica/pasajeros/{documento}/reputacion")
def consultar_reputacion_pasajero(
    documento: str,
    fecha_inicio: date,
    fecha_fin: date,
):
    if fecha_inicio > fecha_fin:
        raise HTTPException(
            status_code=400,
            detail="La fecha inicial no puede ser posterior a la fecha final",
        )

    inicio = datetime.combine(fecha_inicio, time.min)
    fin = datetime.combine(fecha_fin + timedelta(days=1), time.min)

    filtro = {
        "pasajero.documento": documento,
        "fecha_recorrido": {"$gte": inicio, "$lt": fin},
    }

    consulta_resenas = [
        {"$match": filtro},
        {
            "$group": {
                "_id": None,
                "total_resenas_escritas": {"$sum": 1},
                "promedio_otorgado": {"$avg": "$calificacion"},
                "resenas_con_respuesta": {
                    "$sum": {
                        "$cond": [
                            {"$ne": [{"$ifNull": ["$respuesta_conductor", None]}, None]},
                            1,
                            0,
                        ]
                    }
                },
            }
        },
    ]

    consulta_calificaciones = [
        {"$match": {**filtro, "estado": "PUBLICADA"}},
        {"$group": {"_id": None, "promedio_recibido": {"$avg": "$calificacion"}}},
    ]

    resenas = next(db["resenas_conductores"].aggregate(consulta_resenas), {})
    calificaciones = next(
        db["calificaciones_pasajeros"].aggregate(consulta_calificaciones), {}
    )

    promedio_otorgado = resenas.get("promedio_otorgado")
    promedio_recibido = calificaciones.get("promedio_recibido")

    return {
        "total_resenas_escritas": resenas.get("total_resenas_escritas", 0),
        "promedio_otorgado": (
            round(promedio_otorgado, 2) if promedio_otorgado is not None else None
        ),
        "resenas_con_respuesta": resenas.get("resenas_con_respuesta", 0),
        "promedio_recibido": (
            round(promedio_recibido, 2) if promedio_recibido is not None else None
        ),
    }
