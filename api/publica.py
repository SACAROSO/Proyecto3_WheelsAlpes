import os
from secrets import compare_digest

from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import APIKeyHeader

from api.main import (
    actualizar_resena,
    consultar_historial_conductor,
    consultar_resenas_conductor,
    consultar_resenas_pasajero,
    crear_resena,
    eliminar_resena,
    eliminar_resena_por_conductor,
    responder_resena, 
    consultar_calificaciones_pasajero, 
    crear_calificacion_pasajero,
    consultar_top_conductores,
    consultar_evolucion_conductor,
    consultar_conductores_por_universidad,
    consultar_reputacion_conductor,
    consultar_reputacion_pasajero,
    registrar_recorrido_completado
)

app = FastAPI()

cabecera_clave_apex = APIKeyHeader(name="X-APEX-Key", auto_error=False)


def verificar_clave_apex(
    clave_recibida: str | None = Depends(cabecera_clave_apex),
):
    clave_configurada = os.getenv("APEX_API_KEY")

    if not clave_configurada:
        raise HTTPException(
            status_code=503,
            detail="El acceso a la API de reseñas no está configurado",
        )

    if not clave_recibida or not compare_digest(
        clave_recibida.encode("utf-8"),
        clave_configurada.encode("utf-8"),
    ):
        raise HTTPException(
            status_code=401,
            detail="Clave de API ausente o incorrecta",
        )


app.add_api_route(
    "/conductores/{documento}/resenas",
    consultar_resenas_conductor,
    methods=["GET"],
)

app.add_api_route(
    "/resenas",
    crear_resena,
    methods=["POST"],
    dependencies=[Depends(verificar_clave_apex)],
)

app.add_api_route(
    "/resenas/{id_viaje}/pasajeros/{documento}",
    actualizar_resena,
    methods=["PUT"],
    dependencies=[Depends(verificar_clave_apex)],
)

app.add_api_route(
    "/resenas/pasajeros/{documento}",
    consultar_resenas_pasajero,
    methods=["GET"],
    dependencies=[Depends(verificar_clave_apex)],
)

app.add_api_route(
    "/resenas/{id_viaje}/pasajeros/{documento}",
    eliminar_resena,
    methods=["DELETE"],
    dependencies=[Depends(verificar_clave_apex)],
)

app.add_api_route(
    "/resenas/conductores/{documento}/historial",
    consultar_historial_conductor,
    methods=["GET"],
    dependencies=[Depends(verificar_clave_apex)],
)

app.add_api_route(
    "/resenas/{id_viaje}/conductores/{documento_conductor}/pasajeros/{documento_pasajero}",
    eliminar_resena_por_conductor,
    methods=["DELETE"],
    dependencies=[Depends(verificar_clave_apex)],
)

app.add_api_route(
    "/resenas/{id_viaje}/conductores/{documento_conductor}/pasajeros/{documento_pasajero}/respuesta",
    responder_resena,
    methods=["PUT"],
    dependencies=[Depends(verificar_clave_apex)],
)

app.add_api_route(
    "/resenas/calificaciones-pasajeros",
    crear_calificacion_pasajero,
    methods=["POST"],
    dependencies=[Depends(verificar_clave_apex)],
)

app.add_api_route(
    "/pasajeros/{documento}/calificaciones",
    consultar_calificaciones_pasajero,
    methods=["GET"],
)

app.add_api_route(
    "/resenas/consultas/top-conductores",
    consultar_top_conductores,
    methods=["GET"],
    dependencies=[Depends(verificar_clave_apex)],
)

app.add_api_route(
    "/resenas/consultas/evolucion-conductor/{documento}",
    consultar_evolucion_conductor,
    methods=["GET"],
    dependencies=[Depends(verificar_clave_apex)],
)

app.add_api_route(
    "/resenas/consultas/conductores-por-universidad",
    consultar_conductores_por_universidad,
    methods=["GET"],
    dependencies=[Depends(verificar_clave_apex)],
)

app.add_api_route(
    "/resenas/analitica/conductores/{documento}/reputacion",
    consultar_reputacion_conductor,
    methods=["GET"],
    dependencies=[Depends(verificar_clave_apex)],
)

app.add_api_route(
    "/resenas/analitica/pasajeros/{documento}/reputacion",
    consultar_reputacion_pasajero,
    methods=["GET"],
    dependencies=[Depends(verificar_clave_apex)],
)

app.add_api_route(
    "/resenas/recorridos-completados",
    registrar_recorrido_completado,
    methods=["PUT"],
    dependencies=[Depends(verificar_clave_apex)],
)