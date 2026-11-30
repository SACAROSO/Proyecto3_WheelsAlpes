# Wheels Alpes · Entrega 3

Proyecto de ISIS1511, Universidad de los Andes. La versión de APEX incluida es la aplicación 16053.

| Ruta | Contenido |
|---|---|
| `docs/Informe_Wheels_Alpes_Entrega_3.pdf` | Informe, diseño, implementación y capturas de las pruebas. |
| `docs/resultados_observados_apex.json` | Transcripción de los resultados observados en APEX. |
| `apex/f16053.sql` | Export actualizado de la aplicación 16053. |
| `api/` | API FastAPI. El servicio usa el módulo `api.publica:app`. |
| `oracle/instalar_sincronizacion.sql` | Procedimiento Oracle para sincronizar recorridos completados. |
| `mongo/01_crear_colecciones.js` | Script original del proyecto para crear las tres colecciones y seis índices. Selecciona explícitamente la base del curso. |
| `mongo/esquemas/` | Definiciones JSON extraídas de ese script de creación. |
| `mongo/02_poblar_datos.js` | Carga inicial a partir de los documentos Extended JSON, para colecciones vacías. |
| `mongo/consultas_analiticas.js` | Pipelines extraídos de la API para RFC1–RFC3 y RFA1–RFA2, con los parámetros de las capturas. |
| `mongo/prueba_validacion_rf1_rf2.js` | Prueba de rechazo de 6 estrellas con los validadores de MongoDB. |
| `carga/` | Scripts de Oracle y MongoDB usados durante la recarga y lote inicial verificado. |

## API y configuración

Instala las dependencias con `python -m pip install -r requirements.txt`. Define `MONGODB_URI` para la conexión MongoDB y `APEX_API_KEY` para las rutas privadas. Introduce sus valores en el entorno de ejecución. En APEX, la credencial Web `WHEELS_RESENAS_API` envía la clave por la cabecera `X-APEX-Key`. Inicia el servicio con `python -m uvicorn api.publica:app`.

## Población y evidencias

- La carga inicial contiene 120 recorridos, 209 reseñas y 205 calificaciones. Los IDs del lote corresponden a la recarga Oracle del 30 de noviembre de 2026. Para otra recarga, exporta de nuevo los recorridos del esquema Oracle y regenera el lote con el archivo 03 en `carga/`.
- `mongo/02_poblar_datos.js` se ejecuta desde mongosh externo, con la raíz del proyecto como carpeta de trabajo y las colecciones ya creadas. Si la base tiene datos, los scripts de Compass en `carga/` permiten validar y aplicar el reemplazo de prueba con respaldo.
- `mongo/consultas_analiticas.js` es de solo lectura. Puede pegarse en Compass con la base seleccionada. El archivo de resultados en `docs/` recoge lo probado en APEX. La evidencia de ejecución directa del anexo en Compass está pendiente de adjuntar.
