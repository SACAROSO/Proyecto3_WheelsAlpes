SELECT SYS_CONTEXT('USERENV','CURRENT_SCHEMA') AS esquema_actual FROM dual;

SELECT table_name, column_name, data_default, identity_column
FROM user_tab_cols
WHERE (table_name, column_name) IN (
    ('LOCALIDADES','ID_LOCALIDAD'), ('PARADAS','ID_PARADA'),
    ('VIAJES','ID_VIAJE'), ('SOLICITUDES','ID_SOLICITUD')
)
ORDER BY table_name;

SELECT table_name, trigger_name, triggering_event, status
FROM user_triggers
WHERE table_name IN (
    'ESTUDIANTES','VEHICULOS','LOCALIDADES','PARADAS','VIAJES',
    'VIAJES_PARADAS','SOLICITUDES'
)
ORDER BY table_name, trigger_name;

SELECT table_name, constraint_name, constraint_type, status, validated, search_condition_vc
FROM user_constraints
WHERE table_name IN (
    'ESTUDIANTES','VEHICULOS','LOCALIDADES','PARADAS','VIAJES',
    'VIAJES_PARADAS','SOLICITUDES'
)
ORDER BY table_name, constraint_type, constraint_name;
