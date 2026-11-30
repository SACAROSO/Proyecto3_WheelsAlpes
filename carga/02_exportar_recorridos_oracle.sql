SELECT v.id_viaje,
       TO_CHAR(v.fecha_hora_salida,'YYYY-MM-DD HH24:MI:SS') AS fecha_salida,
       TO_CHAR(v.fecha_hora_llegada,'YYYY-MM-DD HH24:MI:SS') AS fecha_llegada,
       v.placa,
       conductor.documento AS documento_conductor,
       conductor.nombre || ' ' || conductor.apellidos AS nombre_conductor,
       conductor.universidad AS universidad_conductor,
       pasajero.documento AS documento_pasajero,
       pasajero.nombre || ' ' || pasajero.apellidos AS nombre_pasajero,
       pasajero.universidad AS universidad_pasajero,
       l.nombre AS localidad_primera_parada,
       SUBSTR(v.ruta_general, -2) AS jornada
FROM Viajes v
JOIN Vehiculos ve ON ve.placa = v.placa
JOIN Estudiantes conductor ON conductor.documento = ve.documento_propietario
JOIN Viajes_Paradas vp ON vp.id_viaje = v.id_viaje AND vp.orden_parada = 1
JOIN Paradas p ON p.id_parada = vp.id_parada
JOIN Localidades l ON l.id_localidad = p.id_localidad
JOIN Solicitudes s ON s.id_viaje = v.id_viaje AND s.estado = 'ACEPTADA'
JOIN Estudiantes pasajero ON pasajero.documento = s.documento_pasajero
WHERE v.estado = 'COMPLETADO'
  AND v.ruta_general LIKE '% / Demo E3 __'
  AND conductor.correo LIKE 'conductor%.wheelsdemo@uniandes.edu.co'
  AND pasajero.correo LIKE 'pasajero%.wheelsdemo@uniandes.edu.co'
ORDER BY v.id_viaje, pasajero.documento;
