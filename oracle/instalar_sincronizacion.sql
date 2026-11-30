CREATE OR REPLACE PROCEDURE sincronizar_recorrido_resenas (
    viaje_seleccionado IN Viajes.id_viaje%TYPE,
    usuario_conectado IN Estudiantes.correo%TYPE,
    tipo_participante IN VARCHAR2
) AS
    documento_conductor Estudiantes.documento%TYPE;
    nombre_conductor VARCHAR2(4000);
    universidad_conductor Estudiantes.universidad%TYPE;
    placa_vehiculo Vehiculos.placa%TYPE;
    localidad_origen Localidades.nombre%TYPE;
    fecha_salida Viajes.fecha_hora_salida%TYPE;
    recorrido JSON_OBJECT_T := JSON_OBJECT_T();
    conductor_json JSON_OBJECT_T := JSON_OBJECT_T();
    pasajero_json JSON_OBJECT_T;
    pasajeros_json JSON_ARRAY_T := JSON_ARRAY_T();
    respuesta CLOB;
    codigo_http NUMBER;
BEGIN
    BEGIN
        SELECT e.documento, e.nombre || ' ' || e.apellidos, e.universidad,
               ve.placa, l.nombre, v.fecha_hora_salida
          INTO documento_conductor, nombre_conductor, universidad_conductor,
               placa_vehiculo, localidad_origen, fecha_salida
          FROM Viajes v
          JOIN Vehiculos ve ON ve.placa = v.placa
          JOIN Estudiantes e ON e.documento = ve.documento_propietario
          JOIN Viajes_Paradas vp ON vp.id_viaje = v.id_viaje
          JOIN Paradas p ON p.id_parada = vp.id_parada
          JOIN Localidades l ON l.id_localidad = p.id_localidad
         WHERE v.id_viaje = viaje_seleccionado
           AND v.estado = 'COMPLETADO'
           AND vp.orden_parada = (
               SELECT MIN(orden_parada) FROM Viajes_Paradas
                WHERE id_viaje = v.id_viaje
           )
           AND (
               (tipo_participante = 'CONDUCTOR'
                AND UPPER(TRIM(e.correo)) = UPPER(TRIM(usuario_conectado)))
               OR
               (tipo_participante = 'PASAJERO' AND EXISTS (
                   SELECT 1
                     FROM Solicitudes s
                     JOIN Estudiantes pasajero ON pasajero.documento = s.documento_pasajero
                    WHERE s.id_viaje = v.id_viaje
                      AND s.estado = 'ACEPTADA'
                      AND pasajero.documento <> e.documento
                      AND UPPER(TRIM(pasajero.correo)) = UPPER(TRIM(usuario_conectado))
               ))
           );
    EXCEPTION
        WHEN NO_DATA_FOUND THEN
            RAISE_APPLICATION_ERROR(-20080, 'No hay un recorrido completado válido para tu cuenta.');
    END;

    FOR pasajero IN (
        SELECT estudiante.documento, estudiante.nombre || ' ' || estudiante.apellidos AS nombre,
               estudiante.universidad
          FROM Estudiantes estudiante
         WHERE estudiante.documento <> documento_conductor
           AND EXISTS (
               SELECT 1
                 FROM Solicitudes s
                WHERE s.id_viaje = viaje_seleccionado
                  AND s.documento_pasajero = estudiante.documento
                  AND s.estado = 'ACEPTADA'
           )
         ORDER BY estudiante.documento
    ) LOOP
        pasajero_json := JSON_OBJECT_T();
        pasajero_json.put('documento', CAST(pasajero.documento AS VARCHAR2(20)));
        pasajero_json.put('nombre', CAST(pasajero.nombre AS VARCHAR2(4000)));
        pasajero_json.put('universidad', CAST(pasajero.universidad AS VARCHAR2(4000)));
        pasajeros_json.append(pasajero_json);
    END LOOP;

    IF pasajeros_json.get_size() = 0 THEN
        RAISE_APPLICATION_ERROR(-20081, 'El recorrido no tiene pasajeros aceptados.');
    END IF;

    conductor_json.put('documento', CAST(documento_conductor AS VARCHAR2(20)));
    conductor_json.put('nombre', nombre_conductor);
    conductor_json.put('universidad', CAST(universidad_conductor AS VARCHAR2(4000)));
    recorrido.put('id_viaje', viaje_seleccionado);
    recorrido.put('fecha_recorrido', TO_CHAR(fecha_salida, 'YYYY-MM-DD"T"HH24:MI:SS') || '-05:00');
    recorrido.put('placa', CAST(placa_vehiculo AS VARCHAR2(4000)));
    recorrido.put('zona_origen', CAST(localidad_origen AS VARCHAR2(4000)));
    recorrido.put('conductor', conductor_json);
    recorrido.put('pasajeros', pasajeros_json);

    APEX_WEB_SERVICE.SET_REQUEST_HEADERS(
        p_name_01 => 'Content-Type', p_value_01 => 'application/json', p_reset => TRUE
    );
    respuesta := APEX_WEB_SERVICE.MAKE_REST_REQUEST(
        p_url => 'https://wheels-alpes-resenas.onrender.com/resenas/recorridos-completados',
        p_http_method => 'PUT',
        p_transfer_timeout => 30,
        p_body => recorrido.to_clob(),
        p_credential_static_id => 'WHEELS_RESENAS_API'
    );
    codigo_http := APEX_WEB_SERVICE.G_STATUS_CODE;
    IF codigo_http = 409 THEN
        RAISE_APPLICATION_ERROR(-20082, 'El recorrido guardado en reseñas difiere de Oracle. No se modificó.');
    ELSIF NVL(codigo_http, 0) NOT IN (200, 201) THEN
        RAISE_APPLICATION_ERROR(-20083, 'No se pudo sincronizar el recorrido. HTTP: ' || NVL(codigo_http, 0));
    END IF;
END;
/
