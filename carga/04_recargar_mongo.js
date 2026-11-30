(() => {
  const fs = require("fs");
  const nombres = ["recorridos_completados", "resenas_conductores", "calificaciones_pasajeros"];
  const baseConfirmada = process.env.WHEELS_MONGO_DB;
  const modo = process.env.WHEELS_MONGO_MODO || "validar";

  if (!baseConfirmada || db.getName() !== baseConfirmada ||
      !["validar", "aplicar", "aplicar-standalone"].includes(modo)) {
    throw new Error("Confirma la base seleccionada en WHEELS_MONGO_DB y el modo de ejecución.");
  }

  const lote = EJSON.parse(fs.readFileSync("carga_mongo.json", "utf8"), { relaxed: false });
  if (Object.keys(lote).length !== nombres.length ||
      !nombres.every(nombre => Array.isArray(lote[nombre]) && lote[nombre].length > 0) ||
      lote.recorridos_completados.length !== 120) {
    throw new Error("El archivo de carga no corresponde al lote de Wheels Alpes.");
  }

  const serializar = valor => EJSON.stringify(valor, null, 0, { relaxed: false });

  function coinciden(esperados, actuales) {
    if (esperados.length !== actuales.length) return false;
    const ordenar = documentos => documentos.map(serializar).sort();
    return JSON.stringify(ordenar(esperados)) === JSON.stringify(ordenar(actuales));
  }

  function verificarColeccion(base, nombre, esperados) {
    if (!coinciden(esperados, base.getCollection(nombre).find().toArray())) {
      throw new Error("La verificación de contenido falló en " + nombre);
    }
  }

  const prefijo = "wheels_tmp_" + new ObjectId().toString() + "_";
  const plan = nombres.map(nombre => {
    const [informacion] = db.getCollectionInfos({ name: nombre });
    if (!informacion || informacion.type !== "collection") {
      throw new Error("Falta la colección " + nombre);
    }
    const opciones = informacion.options;
    if (!opciones.validator || (opciones.validationLevel || "strict") !== "strict" ||
        (opciones.validationAction || "error") !== "error" ||
        Object.keys(opciones).some(clave =>
          !["validator", "validationLevel", "validationAction", "collation"].includes(clave))) {
      throw new Error("Revisa los validadores y opciones de " + nombre);
    }

    const indices = db.getCollection(nombre).getIndexes();
    if (indices.some(indice => "expireAfterSeconds" in indice)) {
      throw new Error("Revisa el índice TTL antes de reemplazar " + nombre);
    }

    // Asignar IDs antes de validar permite comparar exactamente los documentos almacenados.
    const nuevos = lote[nombre].map(documento => ({ _id: new ObjectId(), ...documento }));
    return { nombre, opciones, indices, nuevos, temporal: prefijo + nombre };
  });

  const temporales = [];
  try {
    for (const { opciones, indices, nuevos, temporal } of plan) {
      db.createCollection(temporal, opciones);
      temporales.push(temporal);
      const coleccion = db.getCollection(temporal);
      for (const indice of indices) {
        if (indice.name === "_id_") continue;
        const { key, v, ns, ...configuracion } = indice;
        coleccion.createIndex(key, configuracion);
      }
      coleccion.insertMany(nuevos, { ordered: true });
      verificarColeccion(db, temporal, nuevos);
    }
  } finally {
    for (const temporal of temporales) db.getCollection(temporal).drop();
  }

  const totales = Object.fromEntries(plan.map(({ nombre, nuevos }) => [nombre, nuevos.length]));
  printjson({ validado: true, modo, totales });
  if (modo === "validar") return;

  const informacionServidor = db.adminCommand({ hello: 1 });
  const admiteTransacciones = Boolean(informacionServidor.setName || informacionServidor.msg === "isdbgrid");
  if (!admiteTransacciones && modo !== "aplicar-standalone") {
    throw new Error("El servidor es standalone. Usa aplicar-standalone con APEX y la API sin escrituras.");
  }

  const anteriores = Object.fromEntries(plan.map(({ nombre, opciones, indices }) => [
    nombre, { opciones, indices, documentos: db.getCollection(nombre).find().toArray() },
  ]));
  const archivoRespaldo = "respaldo_mongo_" + new ObjectId().toString() + ".json";
  fs.writeFileSync(archivoRespaldo, serializar({ base: db.getName(), colecciones: anteriores }),
                   { flag: "wx", mode: 0o600 });
  printjson({ respaldo: archivoRespaldo });

  function insertar(coleccion, documentos) {
    if (documentos.length) coleccion.insertMany(documentos, { ordered: true });
  }

  function reemplazar(base, modificadas) {
    for (const { nombre } of plan) {
      verificarColeccion(base, nombre, anteriores[nombre].documentos);
    }
    for (const { nombre, nuevos } of plan) {
      const coleccion = base.getCollection(nombre);
      modificadas.push(nombre);
      coleccion.deleteMany({});
      insertar(coleccion, nuevos);
      verificarColeccion(base, nombre, nuevos);
    }
  }

  if (admiteTransacciones) {
    const sesion = db.getMongo().startSession();
    try {
      sesion.withTransaction(() => reemplazar(sesion.getDatabase(db.getName()), []),
                             { readConcern: { level: "snapshot" }, writeConcern: { w: "majority" } });
    } finally {
      sesion.endSession();
    }
  } else {
    const modificadas = [];
    try {
      reemplazar(db, modificadas);
    } catch (error) {
      const fallos = [];
      for (const nombre of modificadas.reverse()) {
        try {
          const coleccion = db.getCollection(nombre);
          coleccion.deleteMany({});
          insertar(coleccion, anteriores[nombre].documentos);
          verificarColeccion(db, nombre, anteriores[nombre].documentos);
        } catch (fallo) {
          fallos.push(nombre + ": " + fallo.message);
        }
      }
      if (fallos.length) {
        throw new Error("Error: " + error.message + ". Recuperación incompleta; respaldo " +
                        archivoRespaldo + ". " + fallos.join("; "));
      }
      throw error;
    }
  }

  for (const { nombre, nuevos } of plan) verificarColeccion(db, nombre, nuevos);
  printjson({ reemplazado: true, base: db.getName(), totales });
})();
