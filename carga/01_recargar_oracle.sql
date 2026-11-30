DECLARE
    esquema_confirmado CONSTANT VARCHAR2(128) := 'WKSP_WORKSPACEPRUEBAFBD1';
    aplicar CONSTANT BOOLEAN := FALSE;
    ahora_bogota CONSTANT DATE := CAST(SYSTIMESTAMP AT TIME ZONE 'America/Bogota' AS DATE);
    inicio_mes CONSTANT DATE := TRUNC(ahora_bogota, 'MM');
    clave_pruebas CONSTANT VARCHAR2(40) := 'WheelsDemo26!';
    hash_clave Estudiantes.contrasena%TYPE;
    universidades CONSTANT SYS.ODCIVARCHAR2LIST := SYS.ODCIVARCHAR2LIST(
        'Universidad de los Andes', 'Pontificia Universidad Javeriana',
        'Universidad Nacional de Colombia'
    );
    nombres CONSTANT SYS.ODCIVARCHAR2LIST := SYS.ODCIVARCHAR2LIST(
        'Lucía','Mateo','Sara','Tomás','Valentina','Nicolás','Isabel','Gabriel','Elena','David'
    );
    apellidos CONSTANT SYS.ODCIVARCHAR2LIST := SYS.ODCIVARCHAR2LIST(
        'Vera','Prieto','Ríos','Mora','Cruz','Franco','Salas','Lara','Reyes','Arias'
    );
    zonas CONSTANT SYS.ODCIVARCHAR2LIST := SYS.ODCIVARCHAR2LIST(
        'Suba', 'Chapinero', 'Usaquén', 'La Candelaria'
    );
    puntos CONSTANT SYS.ODCIVARCHAR2LIST := SYS.ODCIVARCHAR2LIST(
        'Portal Suba', 'Universidad Javeriana', 'Portal Norte', 'Universidad de los Andes'
    );
    direcciones CONSTANT SYS.ODCIVARCHAR2LIST := SYS.ODCIVARCHAR2LIST(
        'Av. Suba con TV 91', 'Cra. 7 con Cl. 40', 'Autopista Norte con Cl. 172', 'Cra. 1 con Cl. 18A'
    );
    TYPE identificadores IS TABLE OF NUMBER INDEX BY PLS_INTEGER;
    paradas_origen identificadores;
    localidad Localidades.id_localidad%TYPE;
    ultimo_id_localidad NUMBER;
    ultimo_id_parada NUMBER;
    ultimo_id_solicitud NUMBER;
    ultimo_id_viaje NUMBER;
    cantidad NUMBER;
    promedio NUMBER;

    FUNCTION documento(tipo VARCHAR2, numero PLS_INTEGER) RETURN VARCHAR2 IS
    BEGIN
        RETURN tipo || TO_CHAR(numero, 'FM000000000');
    END;

    PROCEDURE agregar_estudiante(tipo VARCHAR2, numero PLS_INTEGER) IS
        documento_estudiante Estudiantes.documento%TYPE := documento(tipo, numero);
        perfil VARCHAR2(12);
    BEGIN
        perfil := CASE tipo WHEN '7' THEN 'conductor' ELSE 'pasajero' END;
        INSERT INTO Estudiantes (
            documento, tipo_documento, nombre, apellidos, universidad, programa,
            correo, celular, contrasena, rol
        ) VALUES (
            documento_estudiante, 'CC', nombres(MOD(numero - 1, 10) + 1),
            apellidos(MOD(numero - 1, 10) + 1) || ' ' ||
                apellidos(MOD(TRUNC((numero - 1) / 10) + numero + TO_NUMBER(tipo), 10) + 1),
            universidades(MOD(TRUNC((numero - 1) / 3) + numero - 1, universidades.COUNT) + 1),
            CASE MOD(numero, 3) WHEN 0 THEN 'Economía' WHEN 1 THEN 'Ingeniería de Sistemas'
                ELSE 'Ingeniería Industrial' END,
            perfil || TO_CHAR(numero, 'FM000') || '.wheelsdemo@uniandes.edu.co',
            '300' || tipo || TO_CHAR(numero, 'FM000000'),
            hash_clave, 'ESTUDIANTE'
        );
    END;

    PROCEDURE agregar_viaje(conductor PLS_INTEGER, jornada PLS_INTEGER, estado_viaje VARCHAR2,
                            salida DATE, llegada DATE) IS
        viaje Viajes.id_viaje%TYPE;
        parada_origen Paradas.id_parada%TYPE;
        parada_destino Paradas.id_parada%TYPE;
        numero_pasajero PLS_INTEGER;
        documento_pasajero Estudiantes.documento%TYPE;
        estado_solicitud Solicitudes.estado%TYPE;
        fecha_solicitud DATE;
        zona PLS_INTEGER := MOD(conductor - 1, 3) + 1;
    BEGIN
        parada_origen := paradas_origen(zona);
        parada_destino := paradas_origen(4);
        ultimo_id_viaje := ultimo_id_viaje + 1;
        INSERT INTO Viajes (
            id_viaje, fecha_hora_salida, fecha_hora_llegada, ruta_general, cupos_ofrecidos, costo,
            estado, distancia_km, duracion_min, placa
        ) VALUES (
            ultimo_id_viaje, salida, llegada,
            zonas(zona) || ' - Universidad de los Andes / Demo E3 ' || TO_CHAR(jornada, 'FM00'),
            4, 3000 + 500 * MOD(conductor, 7), estado_viaje, 8 + zona + MOD(conductor, 6),
            CASE WHEN llegada IS NOT NULL THEN 45 END, 'WLD' || TO_CHAR(conductor, 'FM000')
        ) RETURNING id_viaje INTO viaje;

        INSERT INTO Viajes_Paradas (id_viaje, id_parada, orden_parada)
        VALUES (viaje, parada_origen, 1);
        INSERT INTO Viajes_Paradas (id_viaje, id_parada, orden_parada)
        VALUES (viaje, parada_destino, 2);

        FOR asiento IN 1..3 LOOP
            numero_pasajero := MOD((conductor - 1) * 8 + MOD(jornada - 1, 5) * 3 + asiento - 1, 150) + 1;
            documento_pasajero := documento('8', numero_pasajero);
            estado_solicitud := CASE
                WHEN estado_viaje = 'CANCELADO' THEN 'CANCELADA'
                WHEN estado_viaje = 'PROGRAMADO' AND asiento = 1 THEN 'PENDIENTE'
                WHEN estado_viaje = 'PROGRAMADO' AND asiento = 3 THEN 'RECHAZADA'
                ELSE 'ACEPTADA'
            END;
            fecha_solicitud := LEAST(salida, ahora_bogota) - 2;
            ultimo_id_solicitud := ultimo_id_solicitud + 1;
            INSERT INTO Solicitudes (
                id_solicitud, estado, fecha_solicitud, fecha_actualizacion,
                documento_pasajero, id_viaje, id_parada
            ) VALUES (
                ultimo_id_solicitud, estado_solicitud, fecha_solicitud,
                CASE WHEN estado_solicitud <> 'PENDIENTE' THEN fecha_solicitud + 1/24 END,
                documento_pasajero, viaje, parada_origen
            );
        END LOOP;
    END;
BEGIN
    SAVEPOINT antes_de_recargar;
    IF SYS_CONTEXT('USERENV','CURRENT_SCHEMA') <> esquema_confirmado THEN
        RAISE_APPLICATION_ERROR(-20080, 'Confirma el esquema Oracle antes de ejecutar la recarga.');
    END IF;

    LOCK TABLE Solicitudes, Viajes_Paradas, Viajes, Vehiculos, Paradas, Localidades, Estudiantes
        IN EXCLUSIVE MODE NOWAIT;

    SELECT GREATEST(0, NVL(MAX(id_localidad), 0)) INTO ultimo_id_localidad FROM Localidades;
    SELECT GREATEST(0, NVL(MAX(id_parada), 0)) INTO ultimo_id_parada FROM Paradas;
    SELECT GREATEST(0, NVL(MAX(id_solicitud), 0)) INTO ultimo_id_solicitud FROM Solicitudes;
    SELECT GREATEST(0, NVL(MAX(id_viaje), 0)) INTO ultimo_id_viaje FROM Viajes;

    IF ultimo_id_viaje + 142 > 2147483647 THEN
        RAISE_APPLICATION_ERROR(-20083, 'Los IDs de viaje superan el rango BSON int32 de MongoDB.');
    END IF;

    DELETE FROM Solicitudes;
    DELETE FROM Viajes_Paradas;
    DELETE FROM Viajes;
    DELETE FROM Vehiculos;
    DELETE FROM Paradas;
    DELETE FROM Localidades;
    DELETE FROM Estudiantes WHERE rol <> 'ADMINISTRADOR';

    SELECT RAWTOHEX(STANDARD_HASH(clave_pruebas, 'SHA256')) INTO hash_clave FROM dual;

    FOR zona IN 1..zonas.COUNT LOOP
        ultimo_id_localidad := ultimo_id_localidad + 1;
        ultimo_id_parada := ultimo_id_parada + 1;
        INSERT INTO Localidades (id_localidad, nombre) VALUES (ultimo_id_localidad, zonas(zona))
        RETURNING id_localidad INTO localidad;
        INSERT INTO Paradas (id_parada, nombre, direccion, id_localidad)
        VALUES (ultimo_id_parada, puntos(zona), direcciones(zona), localidad)
        RETURNING id_parada INTO paradas_origen(zona);
    END LOOP;

    FOR pasajero IN 1..150 LOOP
        agregar_estudiante('8', pasajero);
    END LOOP;

    FOR conductor IN 1..20 LOOP
        DECLARE
            documento_conductor Estudiantes.documento%TYPE := documento('7', conductor);
        BEGIN
            agregar_estudiante('7', conductor);

            INSERT INTO Vehiculos (placa, marca, modelo, anio, color, cupos, documento_propietario)
            VALUES ('WLD' || TO_CHAR(conductor, 'FM000'), 'Renault', 'Duster',
                    2018 + MOD(conductor, 7), 'Gris', 4, documento_conductor);
        END;

        FOR jornada IN 1..6 LOOP
            DECLARE
                salida DATE := ADD_MONTHS(inicio_mes, jornada - 7) + 9 + conductor/24;
            BEGIN
                agregar_viaje(conductor, jornada, 'COMPLETADO', salida, salida + 45/1440);
            END;
        END LOOP;

        agregar_viaje(conductor, 7, 'PROGRAMADO',
                      TRUNC(ahora_bogota) + conductor + 8/24, NULL);
        IF conductor = 1 THEN
            agregar_viaje(conductor, 8, 'EN_CURSO', ahora_bogota - 20/1440, NULL);
            agregar_viaje(conductor, 9, 'CANCELADO', ahora_bogota + 5, NULL);
        END IF;
    END LOOP;

    SELECT COUNT(*) INTO cantidad FROM Viajes;
    IF cantidad <> 142 THEN
        RAISE_APPLICATION_ERROR(-20081, 'El total de viajes no corresponde al lote.');
    END IF;

    SELECT COUNT(*) INTO cantidad FROM Solicitudes;
    IF cantidad <> 426 THEN
        RAISE_APPLICATION_ERROR(-20084, 'El total de solicitudes no corresponde al lote.');
    END IF;

    SELECT AVG(pasajeros_distintos) INTO promedio
    FROM (
        SELECT ve.documento_propietario, COUNT(DISTINCT s.documento_pasajero) pasajeros_distintos
        FROM Vehiculos ve
        JOIN Viajes vi ON vi.placa = ve.placa AND vi.estado = 'COMPLETADO'
        JOIN Solicitudes s ON s.id_viaje = vi.id_viaje AND s.estado = 'ACEPTADA'
        GROUP BY ve.documento_propietario
    );
    IF promedio IS NULL OR promedio <> 15 THEN
        RAISE_APPLICATION_ERROR(-20082, 'El promedio de pasajeros distintos no corresponde al lote.');
    END IF;

    DBMS_OUTPUT.PUT_LINE('20 conductores, 150 pasajeros, 142 viajes, promedio de 15 pasajeros distintos.');
    IF aplicar THEN
        COMMIT;
        DBMS_OUTPUT.PUT_LINE('Recarga Oracle confirmada.');
    ELSE
        ROLLBACK TO antes_de_recargar;
        DBMS_OUTPUT.PUT_LINE('Ensayo completado. Se revirtieron los cambios en las tablas.');
    END IF;
EXCEPTION
    WHEN OTHERS THEN
        ROLLBACK TO antes_de_recargar;
        RAISE;
END;
