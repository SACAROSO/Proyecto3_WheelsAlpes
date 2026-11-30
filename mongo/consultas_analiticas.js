// Pipelines exactos de api/main.py para los parámetros de las capturas. Solo lectura.
(() => {
  if (db.getName() !== "ISIS2304E02202620" && !db.getName().startsWith("wheels_demo_")) {
    throw new Error("Selecciona la base del proyecto o una base wheels_demo_.");
  }
  const casos = {
    "RFC1 General": [
      {
        "coleccion": "resenas_conductores",
        "pipeline": [
          {
            "$match": {
              "estado": "PUBLICADA",
              "fecha_recorrido": {
                "$gte": {
                  "$date": "2026-05-01T00:00:00Z"
                },
                "$lt": {
                  "$date": "2026-12-01T00:00:00Z"
                }
              }
            }
          },
          {
            "$group": {
              "_id": "$conductor.documento",
              "nombre_conductor": {
                "$first": "$conductor.nombre"
              },
              "calificacion_promedio": {
                "$avg": "$calificacion"
              },
              "total_resenas": {
                "$sum": 1
              }
            }
          },
          {
            "$lookup": {
              "from": "recorridos_completados",
              "let": {
                "documento_conductor": "$_id"
              },
              "pipeline": [
                {
                  "$match": {
                    "$expr": {
                      "$and": [
                        {
                          "$eq": [
                            "$conductor.documento",
                            "$$documento_conductor"
                          ]
                        },
                        {
                          "$eq": [
                            "$estado",
                            "COMPLETADO"
                          ]
                        },
                        {
                          "$gte": [
                            "$fecha_recorrido",
                            {
                              "$date": "2026-05-01T00:00:00Z"
                            }
                          ]
                        },
                        {
                          "$lt": [
                            "$fecha_recorrido",
                            {
                              "$date": "2026-12-01T00:00:00Z"
                            }
                          ]
                        }
                      ]
                    }
                  }
                },
                {
                  "$count": "cantidad"
                }
              ],
              "as": "viajes"
            }
          },
          {
            "$project": {
              "_id": 0,
              "documento_conductor": "$_id",
              "nombre_conductor": 1,
              "calificacion_promedio": {
                "$round": [
                  "$calificacion_promedio",
                  2
                ]
              },
              "total_resenas": 1,
              "viajes_completados": {
                "$ifNull": [
                  {
                    "$arrayElemAt": [
                      "$viajes.cantidad",
                      0
                    ]
                  },
                  0
                ]
              }
            }
          },
          {
            "$sort": {
              "calificacion_promedio": -1,
              "total_resenas": -1
            }
          },
          {
            "$limit": 10
          }
        ]
      }
    ],
    "RFC1 Suba": [
      {
        "coleccion": "resenas_conductores",
        "pipeline": [
          {
            "$match": {
              "estado": "PUBLICADA",
              "fecha_recorrido": {
                "$gte": {
                  "$date": "2026-05-01T00:00:00Z"
                },
                "$lt": {
                  "$date": "2026-12-01T00:00:00Z"
                }
              },
              "zona_origen": "Suba"
            }
          },
          {
            "$group": {
              "_id": "$conductor.documento",
              "nombre_conductor": {
                "$first": "$conductor.nombre"
              },
              "calificacion_promedio": {
                "$avg": "$calificacion"
              },
              "total_resenas": {
                "$sum": 1
              }
            }
          },
          {
            "$lookup": {
              "from": "recorridos_completados",
              "let": {
                "documento_conductor": "$_id"
              },
              "pipeline": [
                {
                  "$match": {
                    "$expr": {
                      "$and": [
                        {
                          "$eq": [
                            "$conductor.documento",
                            "$$documento_conductor"
                          ]
                        },
                        {
                          "$eq": [
                            "$estado",
                            "COMPLETADO"
                          ]
                        },
                        {
                          "$gte": [
                            "$fecha_recorrido",
                            {
                              "$date": "2026-05-01T00:00:00Z"
                            }
                          ]
                        },
                        {
                          "$lt": [
                            "$fecha_recorrido",
                            {
                              "$date": "2026-12-01T00:00:00Z"
                            }
                          ]
                        },
                        {
                          "$eq": [
                            "$zona_origen",
                            "Suba"
                          ]
                        }
                      ]
                    }
                  }
                },
                {
                  "$count": "cantidad"
                }
              ],
              "as": "viajes"
            }
          },
          {
            "$project": {
              "_id": 0,
              "documento_conductor": "$_id",
              "nombre_conductor": 1,
              "calificacion_promedio": {
                "$round": [
                  "$calificacion_promedio",
                  2
                ]
              },
              "total_resenas": 1,
              "viajes_completados": {
                "$ifNull": [
                  {
                    "$arrayElemAt": [
                      "$viajes.cantidad",
                      0
                    ]
                  },
                  0
                ]
              }
            }
          },
          {
            "$sort": {
              "calificacion_promedio": -1,
              "total_resenas": -1
            }
          },
          {
            "$limit": 10
          }
        ]
      }
    ],
    "RFC2 Evolución mensual": [
      {
        "coleccion": "resenas_conductores",
        "pipeline": [
          {
            "$match": {
              "conductor.documento": "7000000001",
              "estado": "PUBLICADA",
              "fecha_recorrido": {
                "$gte": {
                  "$date": "2026-01-01T00:00:00Z"
                },
                "$lt": {
                  "$date": "2027-01-01T00:00:00Z"
                }
              }
            }
          },
          {
            "$group": {
              "_id": {
                "$month": "$fecha_recorrido"
              },
              "calificacion_promedio": {
                "$avg": "$calificacion"
              },
              "total_resenas": {
                "$sum": 1
              }
            }
          },
          {
            "$project": {
              "_id": 0,
              "mes": "$_id",
              "calificacion_promedio": {
                "$round": [
                  "$calificacion_promedio",
                  2
                ]
              },
              "total_resenas": 1
            }
          },
          {
            "$sort": {
              "mes": 1
            }
          }
        ]
      }
    ],
    "RFC3 Universidad de los Andes": [
      {
        "coleccion": "recorridos_completados",
        "pipeline": [
          {
            "$match": {
              "estado": "COMPLETADO",
              "conductor.universidad": "Universidad de los Andes"
            }
          },
          {
            "$sort": {
              "fecha_recorrido": -1
            }
          },
          {
            "$group": {
              "_id": "$conductor.documento",
              "nombre_conductor": {
                "$first": "$conductor.nombre"
              },
              "universidad": {
                "$first": "$conductor.universidad"
              },
              "zona_origen": {
                "$first": "$zona_origen"
              }
            }
          },
          {
            "$lookup": {
              "from": "resenas_conductores",
              "let": {
                "documento_conductor": "$_id"
              },
              "pipeline": [
                {
                  "$match": {
                    "$expr": {
                      "$and": [
                        {
                          "$eq": [
                            "$conductor.documento",
                            "$$documento_conductor"
                          ]
                        },
                        {
                          "$eq": [
                            "$estado",
                            "PUBLICADA"
                          ]
                        }
                      ]
                    }
                  }
                },
                {
                  "$sort": {
                    "fecha_recorrido": -1
                  }
                }
              ],
              "as": "resenas"
            }
          },
          {
            "$addFields": {
              "zona_comparacion": {
                "$cond": [
                  {
                    "$gt": [
                      {
                        "$size": "$resenas"
                      },
                      0
                    ]
                  },
                  {
                    "$arrayElemAt": [
                      "$resenas.zona_origen",
                      0
                    ]
                  },
                  "$zona_origen"
                ]
              }
            }
          },
          {
            "$lookup": {
              "from": "resenas_conductores",
              "let": {
                "zona_conductor": "$zona_comparacion"
              },
              "pipeline": [
                {
                  "$match": {
                    "$expr": {
                      "$and": [
                        {
                          "$eq": [
                            "$zona_origen",
                            "$$zona_conductor"
                          ]
                        },
                        {
                          "$eq": [
                            "$estado",
                            "PUBLICADA"
                          ]
                        }
                      ]
                    }
                  }
                },
                {
                  "$group": {
                    "_id": null,
                    "promedio": {
                      "$avg": "$calificacion"
                    }
                  }
                }
              ],
              "as": "promedio_zona"
            }
          },
          {
            "$addFields": {
              "total_resenas": {
                "$size": "$resenas"
              },
              "calificacion_promedio": {
                "$avg": "$resenas.calificacion"
              },
              "resenas_respondidas": {
                "$size": {
                  "$filter": {
                    "input": "$resenas",
                    "as": "resena",
                    "cond": {
                      "$ne": [
                        {
                          "$ifNull": [
                            "$$resena.respuesta_conductor",
                            null
                          ]
                        },
                        null
                      ]
                    }
                  }
                }
              },
              "promedio_zonal": {
                "$ifNull": [
                  {
                    "$arrayElemAt": [
                      "$promedio_zona.promedio",
                      0
                    ]
                  },
                  null
                ]
              }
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
              "calificacion_promedio": {
                "$round": [
                  "$calificacion_promedio",
                  2
                ]
              },
              "porcentaje_respuestas": {
                "$cond": [
                  {
                    "$gt": [
                      "$total_resenas",
                      0
                    ]
                  },
                  {
                    "$round": [
                      {
                        "$multiply": [
                          {
                            "$divide": [
                              "$resenas_respondidas",
                              "$total_resenas"
                            ]
                          },
                          100
                        ]
                      },
                      2
                    ]
                  },
                  0
                ]
              },
              "promedio_zonal": {
                "$round": [
                  "$promedio_zonal",
                  2
                ]
              },
              "por_debajo_promedio_zonal": {
                "$cond": [
                  {
                    "$and": [
                      {
                        "$ne": [
                          "$calificacion_promedio",
                          null
                        ]
                      },
                      {
                        "$ne": [
                          "$promedio_zonal",
                          null
                        ]
                      }
                    ]
                  },
                  {
                    "$lt": [
                      "$calificacion_promedio",
                      "$promedio_zonal"
                    ]
                  },
                  null
                ]
              }
            }
          },
          {
            "$sort": {
              "calificacion_promedio": -1,
              "nombre_conductor": 1
            }
          }
        ]
      }
    ],
    "RFA1 Mayo a noviembre": [
      {
        "coleccion": "resenas_conductores",
        "pipeline": [
          {
            "$match": {
              "conductor.documento": "7000000001",
              "fecha_recorrido": {
                "$gte": {
                  "$date": "2026-05-01T00:00:00Z"
                },
                "$lt": {
                  "$date": "2026-12-01T00:00:00Z"
                }
              }
            }
          },
          {
            "$facet": {
              "recibidas": [
                {
                  "$count": "total"
                }
              ],
              "eliminadas": [
                {
                  "$match": {
                    "estado": "ELIMINADA"
                  }
                },
                {
                  "$count": "total"
                }
              ],
              "indicadores": [
                {
                  "$match": {
                    "estado": {
                      "$in": [
                        "PUBLICADA",
                        "DESTACADA"
                      ]
                    }
                  }
                },
                {
                  "$group": {
                    "_id": null,
                    "total_visibles": {
                      "$sum": 1
                    },
                    "promedio": {
                      "$avg": "$calificacion"
                    },
                    "respondidas": {
                      "$sum": {
                        "$cond": [
                          {
                            "$ne": [
                              {
                                "$ifNull": [
                                  "$respuesta_conductor",
                                  null
                                ]
                              },
                              null
                            ]
                          },
                          1,
                          0
                        ]
                      }
                    }
                  }
                }
              ],
              "evolucion": [
                {
                  "$match": {
                    "estado": {
                      "$in": [
                        "PUBLICADA",
                        "DESTACADA"
                      ]
                    }
                  }
                },
                {
                  "$group": {
                    "_id": {
                      "$dateToString": {
                        "format": "%Y-%m",
                        "date": "$fecha_recorrido"
                      }
                    },
                    "promedio": {
                      "$avg": "$calificacion"
                    }
                  }
                },
                {
                  "$sort": {
                    "_id": 1
                  }
                },
                {
                  "$project": {
                    "_id": 0,
                    "mes": "$_id",
                    "calificacion_promedio": {
                      "$round": [
                        "$promedio",
                        2
                      ]
                    }
                  }
                }
              ]
            }
          }
        ]
      }
    ],
    "RFA1 Julio": [
      {
        "coleccion": "resenas_conductores",
        "pipeline": [
          {
            "$match": {
              "conductor.documento": "7000000001",
              "fecha_recorrido": {
                "$gte": {
                  "$date": "2026-07-01T00:00:00Z"
                },
                "$lt": {
                  "$date": "2026-08-01T00:00:00Z"
                }
              }
            }
          },
          {
            "$facet": {
              "recibidas": [
                {
                  "$count": "total"
                }
              ],
              "eliminadas": [
                {
                  "$match": {
                    "estado": "ELIMINADA"
                  }
                },
                {
                  "$count": "total"
                }
              ],
              "indicadores": [
                {
                  "$match": {
                    "estado": {
                      "$in": [
                        "PUBLICADA",
                        "DESTACADA"
                      ]
                    }
                  }
                },
                {
                  "$group": {
                    "_id": null,
                    "total_visibles": {
                      "$sum": 1
                    },
                    "promedio": {
                      "$avg": "$calificacion"
                    },
                    "respondidas": {
                      "$sum": {
                        "$cond": [
                          {
                            "$ne": [
                              {
                                "$ifNull": [
                                  "$respuesta_conductor",
                                  null
                                ]
                              },
                              null
                            ]
                          },
                          1,
                          0
                        ]
                      }
                    }
                  }
                }
              ],
              "evolucion": [
                {
                  "$match": {
                    "estado": {
                      "$in": [
                        "PUBLICADA",
                        "DESTACADA"
                      ]
                    }
                  }
                },
                {
                  "$group": {
                    "_id": {
                      "$dateToString": {
                        "format": "%Y-%m",
                        "date": "$fecha_recorrido"
                      }
                    },
                    "promedio": {
                      "$avg": "$calificacion"
                    }
                  }
                },
                {
                  "$sort": {
                    "_id": 1
                  }
                },
                {
                  "$project": {
                    "_id": 0,
                    "mes": "$_id",
                    "calificacion_promedio": {
                      "$round": [
                        "$promedio",
                        2
                      ]
                    }
                  }
                }
              ]
            }
          }
        ]
      }
    ],
    "RFA2 Mayo a noviembre": [
      {
        "coleccion": "resenas_conductores",
        "pipeline": [
          {
            "$match": {
              "pasajero.documento": "8000000001",
              "fecha_recorrido": {
                "$gte": {
                  "$date": "2026-05-01T00:00:00Z"
                },
                "$lt": {
                  "$date": "2026-12-01T00:00:00Z"
                }
              }
            }
          },
          {
            "$group": {
              "_id": null,
              "total_resenas_escritas": {
                "$sum": 1
              },
              "promedio_otorgado": {
                "$avg": "$calificacion"
              },
              "resenas_con_respuesta": {
                "$sum": {
                  "$cond": [
                    {
                      "$ne": [
                        {
                          "$ifNull": [
                            "$respuesta_conductor",
                            null
                          ]
                        },
                        null
                      ]
                    },
                    1,
                    0
                  ]
                }
              }
            }
          }
        ]
      },
      {
        "coleccion": "calificaciones_pasajeros",
        "pipeline": [
          {
            "$match": {
              "pasajero.documento": "8000000001",
              "fecha_recorrido": {
                "$gte": {
                  "$date": "2026-05-01T00:00:00Z"
                },
                "$lt": {
                  "$date": "2026-12-01T00:00:00Z"
                }
              },
              "estado": "PUBLICADA"
            }
          },
          {
            "$group": {
              "_id": null,
              "promedio_recibido": {
                "$avg": "$calificacion"
              }
            }
          }
        ]
      }
    ],
    "RFA2 Octubre a noviembre": [
      {
        "coleccion": "resenas_conductores",
        "pipeline": [
          {
            "$match": {
              "pasajero.documento": "8000000001",
              "fecha_recorrido": {
                "$gte": {
                  "$date": "2026-10-01T00:00:00Z"
                },
                "$lt": {
                  "$date": "2026-12-01T00:00:00Z"
                }
              }
            }
          },
          {
            "$group": {
              "_id": null,
              "total_resenas_escritas": {
                "$sum": 1
              },
              "promedio_otorgado": {
                "$avg": "$calificacion"
              },
              "resenas_con_respuesta": {
                "$sum": {
                  "$cond": [
                    {
                      "$ne": [
                        {
                          "$ifNull": [
                            "$respuesta_conductor",
                            null
                          ]
                        },
                        null
                      ]
                    },
                    1,
                    0
                  ]
                }
              }
            }
          }
        ]
      },
      {
        "coleccion": "calificaciones_pasajeros",
        "pipeline": [
          {
            "$match": {
              "pasajero.documento": "8000000001",
              "fecha_recorrido": {
                "$gte": {
                  "$date": "2026-10-01T00:00:00Z"
                },
                "$lt": {
                  "$date": "2026-12-01T00:00:00Z"
                }
              },
              "estado": "PUBLICADA"
            }
          },
          {
            "$group": {
              "_id": null,
              "promedio_recibido": {
                "$avg": "$calificacion"
              }
            }
          }
        ]
      }
    ]
  };
  for (const [caso, operaciones] of Object.entries(casos)) {
    for (const {coleccion, pipeline} of operaciones) {
      const consulta = EJSON.parse(JSON.stringify(pipeline));
      const documentos = db.getCollection(coleccion).aggregate(consulta).toArray();
      printjson({ caso, coleccion, documentos });
    }
  }
})();
