# Recarga de prueba de Wheels Alpes

| Datos | Cantidad |
|---|---:|
| Conductores | 20 |
| Pasajeros | 150 |
| Pasajeros distintos por conductor en viajes completados | 15 |
| Vehículos | 20 |
| Viajes completados | 120 |
| Viajes programados | 20 |
| Viajes en curso | 1 |
| Viajes cancelados | 1 |
| Solicitudes | 426 |
| Recorridos completados en MongoDB | 120 |
| Recorridos inicialmente disponibles para probar ambas escrituras de reputación | 20 viajes, 60 pares |

El lote conserva las cuentas Oracle con rol `ADMINISTRADOR` para mantener el acceso administrativo. Reemplaza los demás datos de las siete tablas del proyecto. En MongoDB reemplaza los documentos de `recorridos_completados`, `resenas_conductores` y `calificaciones_pasajeros` conservando las colecciones, los índices y los validadores.

## Oracle APEX

1. En SQL Workshop, ejecuta las consultas de `00_revisar_oracle.sql`. Confirma el esquema de análisis de la app 16053. Si la app original 184067 comparte ese esquema, una recarga cambiará los datos que ven ambas aplicaciones. Confirma también qué base MongoDB usa la API de reseñas. Ambas aplicaciones pueden compartirla aunque cambie el esquema de Oracle.
2. Conserva un respaldo de los datos Oracle de las siete tablas. Durante el reemplazo coordinado, pausa las escrituras desde APEX y la API hasta que ambos motores estén cargados.
3. Ejecuta `01_recargar_oracle.sql` en SQL Workshop con la constante `aplicar` en `FALSE`. El esquema confirmado es `WKSP_WORKSPACEPRUEBAFBD1`. Como las cuatro columnas de ID carecen de identidad y valor por defecto, el bloque asigna IDs a partir del máximo previo de cada tabla. APEX asigna los IDs de nuevos viajes y solicitudes con `MAX(id) + 1`. En SQL Commands, pega el bloque completo. En SQL Scripts o SQLcl, añade `/` en una línea aparte después del bloque. El ensayo revierte los cambios en las tablas.
4. Si el ensayo es correcto, ejecuta el mismo bloque con `aplicar := TRUE`. Exporta el resultado de `02_exportar_recorridos_oracle.sql` como CSV UTF-8, con encabezados y las 360 filas. Guárdalo como `recorridos_oracle.csv`. Ese CSV vincula los documentos MongoDB con los IDs que realmente asignó Oracle.

## MongoDB

En la carpeta descomprimida, ejecuta con Python 3:

```powershell
python 03_generar_carga_mongo.py recorridos_oracle.csv
```

El generador escribe `carga_mongo.json` y muestra el resumen de los casos de consulta. Si ya existe un JSON de una pasada anterior, usa una carpeta limpia o retira ese archivo. El script de Mongo lee `carga_mongo.json` de la carpeta actual.

En Windows PowerShell, define `WHEELS_MONGO_DB` con el nombre de la base que usa la API. Usa la conexión autenticada que ya tienes en mongosh y asegúrate de seleccionar esa misma base.

```powershell
$env:WHEELS_MONGO_DB = 'NOMBRE_CONFIRMADO'
$env:WHEELS_MONGO_MODO = 'validar'
```

Desde mongosh, en esa carpeta:

```javascript
load("04_recargar_mongo.js")
```

El modo `validar` prueba el lote con los índices y validadores vigentes en colecciones temporales. Tras verificar el resumen, inicia mongosh con `WHEELS_MONGO_MODO` en `aplicar` y vuelve a cargar el script. Si el servidor es standalone, usa `aplicar-standalone` con las escrituras pausadas. Ese modo aplica el reemplazo por colección e intenta restaurar los documentos originales si detecta un error. Conserva el archivo `respaldo_mongo_*.json` que genera el script. Mantén pausadas las escrituras si queda pendiente una restauración.

## Prueba desde APEX

Las cuentas sintéticas son `conductor001.wheelsdemo@uniandes.edu.co` a `conductor020.wheelsdemo@uniandes.edu.co` y `pasajero001.wheelsdemo@uniandes.edu.co` a `pasajero150.wheelsdemo@uniandes.edu.co`. La clave común de estas cuentas de prueba es `WheelsDemo26!`.

- Entra como pasajero 001 y abre el viaje completado del conductor 001 cuya ruta termina en **Demo E3 06**. Prueba crear, editar y eliminar una reseña. El mismo recorrido permite que el conductor califique al pasajero 001.
- Entra como conductor 001 para evaluar el historial de reseñas, responder a una reseña recibida y revisar el tablero con reseñas activas, respondidas y eliminadas.
- Para las consultas de reputación, usa el rango de los últimos seis meses completos y prueba **Top conductores**, **Evolución del conductor** y **Comparativo por universidad**. Para este último, prueba Universidad de los Andes. Si el período cruza enero, elige por separado el año de cada tramo en la evolución mensual.
- En **Viajes disponibles**, revisa los viajes programados. El pasajero 007 puede solicitar el viaje programado del conductor 001 si todavía tiene cupos. El conductor 001 tiene además una solicitud pendiente de ese viaje para probar la aceptación o el rechazo.
