db = db.getSiblingDB("ISIS2304E02202620");

db.createCollection("recorridos_completados", {
    validator: {
        $jsonSchema: {
            bsonType: "object",
            required: [
                "id_viaje",
                "fecha_recorrido",
                "estado",
                "placa",
                "zona_origen",
                "conductor",
                "pasajeros"
            ],
            properties: {
                _id: {
                    bsonType: "objectId"
                },
                id_viaje: {
                    bsonType: "int",
                    description: "Identificador del viaje existente en Oracle"
                },
                fecha_recorrido: {
                    bsonType: "date"
                },
                estado: {
                    bsonType: "string",
                    enum: ["COMPLETADO"]
                },
                placa: {
                    bsonType: "string"
                },
                zona_origen: {
                    bsonType: "string"
                },
                conductor: {
                    bsonType: "object",
                    required: [
                        "documento",
                        "nombre",
                        "universidad"
                    ],
                    properties: {
                        documento: {
                            bsonType: "string"
                        },
                        nombre: {
                            bsonType: "string"
                        },
                        universidad: {
                            bsonType: "string"
                        }
                    }
                },
                pasajeros: {
                    bsonType: "array",
                    items: {
                        bsonType: "object",
                        required: [
                            "documento",
                            "nombre"
                        ],
                        properties: {
                            documento: {
                                bsonType: "string"
                            },
                            nombre: {
                                bsonType: "string"
                            }
                        }
                    }
                }
            }
        }
    },
    validationLevel: "strict",
    validationAction: "error"
});

db.createCollection("resenas_conductores", {
    validator: {
        $jsonSchema: {
            bsonType: "object",
            required: [
                "id_viaje",
                "fecha_recorrido",
                "fecha_creacion",
                "conductor",
                "pasajero",
                "zona_origen",
                "calificacion",
                "comentario",
                "estado",
                "utilidad"
            ],
            properties: {
                _id: {
                    bsonType: "objectId"
                },
                id_viaje: {
                    bsonType: "int"
                },
                fecha_recorrido: {
                    bsonType: "date"
                },
                fecha_creacion: {
                    bsonType: "date"
                },
                fecha_actualizacion: {
                    bsonType: "date"
                },
                conductor: {
                    bsonType: "object",
                    required: [
                        "documento",
                        "nombre",
                        "universidad"
                    ],
                    properties: {
                        documento: {
                            bsonType: "string"
                        },
                        nombre: {
                            bsonType: "string"
                        },
                        universidad: {
                            bsonType: "string"
                        }
                    }
                },
                pasajero: {
                    bsonType: "object",
                    required: [
                        "documento",
                        "nombre"
                    ],
                    properties: {
                        documento: {
                            bsonType: "string"
                        },
                        nombre: {
                            bsonType: "string"
                        }
                    }
                },
                zona_origen: {
                    bsonType: "string"
                },
                calificacion: {
                    bsonType: "int",
                    minimum: 1,
                    maximum: 5
                },
                comentario: {
                    bsonType: "string",
                    minLength: 1,
                    maxLength: 1000
                },
                estado: {
                    bsonType: "string",
                    enum: [
                        "PUBLICADA",
                        "ELIMINADA",
                        "DESTACADA"
                    ]
                },
                utilidad: {
                    bsonType: "int",
                    minimum: 0
                },
                respuesta_conductor: {
                    bsonType: "object",
                    required: [
                        "texto",
                        "fecha"
                    ],
                    properties: {
                        texto: {
                            bsonType: "string",
                            minLength: 1,
                            maxLength: 1000
                        },
                        fecha: {
                            bsonType: "date"
                        }
                    }
                },
                eliminacion: {
                    bsonType: "object",
                    required: [
                        "fecha",
                        "eliminado_por"
                    ],
                    properties: {
                        fecha: {
                            bsonType: "date"
                        },
                        eliminado_por: {
                            bsonType: "string",
                            enum: [
                                "PASAJERO",
                                "CONDUCTOR"
                            ]
                        },
                        motivo: {
                            bsonType: "string"
                        }
                    }
                }
            }
        }
    },
    validationLevel: "strict",
    validationAction: "error"
});

db.createCollection("calificaciones_pasajeros", {
    validator: {
        $jsonSchema: {
            bsonType: "object",
            required: [
                "id_viaje",
                "fecha_recorrido",
                "fecha_creacion",
                "conductor",
                "pasajero",
                "calificacion",
                "estado"
            ],
            properties: {
                _id: {
                    bsonType: "objectId"
                },
                id_viaje: {
                    bsonType: "int"
                },
                fecha_recorrido: {
                    bsonType: "date"
                },
                fecha_creacion: {
                    bsonType: "date"
                },
                fecha_actualizacion: {
                    bsonType: "date"
                },
                conductor: {
                    bsonType: "object",
                    required: [
                        "documento",
                        "nombre"
                    ],
                    properties: {
                        documento: {
                            bsonType: "string"
                        },
                        nombre: {
                            bsonType: "string"
                        }
                    }
                },
                pasajero: {
                    bsonType: "object",
                    required: [
                        "documento",
                        "nombre",
                        "universidad"
                    ],
                    properties: {
                        documento: {
                            bsonType: "string"
                        },
                        nombre: {
                            bsonType: "string"
                        },
                        universidad: {
                            bsonType: "string"
                        }
                    }
                },
                calificacion: {
                    bsonType: "int",
                    minimum: 1,
                    maximum: 5
                },
                comentario: {
                    bsonType: "string",
                    maxLength: 500
                },
                estado: {
                    bsonType: "string",
                    enum: [
                        "PUBLICADA",
                        "ELIMINADA"
                    ]
                }
            }
        }
    },
    validationLevel: "strict",
    validationAction: "error"
});

db.recorridos_completados.createIndex(
    { id_viaje: 1 },
    { unique: true }
);

db.resenas_conductores.createIndex(
    {
        id_viaje: 1,
        "pasajero.documento": 1
    },
    { unique: true }
);

db.calificaciones_pasajeros.createIndex(
    {
        id_viaje: 1,
        "pasajero.documento": 1
    },
    { unique: true }
);

db.resenas_conductores.createIndex({
    "conductor.documento": 1,
    estado: 1,
    fecha_creacion: -1
});

db.resenas_conductores.createIndex({
    "pasajero.documento": 1,
    fecha_creacion: -1
});

db.calificaciones_pasajeros.createIndex({
    "pasajero.documento": 1,
    fecha_creacion: -1
});