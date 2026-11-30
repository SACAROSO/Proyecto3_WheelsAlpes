// Ejecutar en mongosh de Compass, en la base de Wheels Alpes.
(() => {
  const original = "resenas_conductores";
  const temporal = "prueba_validacion_" + new ObjectId().toString();
  if (db.getName() !== "ISIS2304E02202620") {
    throw new Error("Selecciona la base ISIS2304E02202620.");
  }
  const [info] = db.getCollectionInfos({ name: original });
  const valida = db.getCollection(original).findOne({
    id_viaje: 171,
    "pasajero.documento": "8000000001"
  });
  if (!info?.options?.validator || !valida) {
    throw new Error("Se requiere el validador y la reseña de prueba del viaje 171.");
  }

  db.createCollection(temporal, info.options);
  try {
    const coleccion = db.getCollection(temporal);
    coleccion.insertOne(valida);

    const { _id, ...datos } = valida;
    const casos = [
      ["RF1 — insertar con 6 estrellas", () =>
        coleccion.insertOne({ ...datos, calificacion: NumberInt(6) })],
      ["RF2 — editar a 6 estrellas", () =>
        coleccion.updateOne({ _id }, { $set: { calificacion: NumberInt(6) } })]
    ];

    for (const [prueba, ejecutar] of casos) {
      try {
        ejecutar();
        printjson({ prueba, bloqueada_por_validador: false });
      } catch (error) {
        printjson({
          prueba,
          bloqueada_por_validador: error.code === 121,
          codigo: error.code
        });
      }
    }
  } finally {
    db.getCollection(temporal).drop();
  }
})();
