// Ejecutar desde la raíz del proyecto, en mongosh, para poblar colecciones vacías.
(() => {
  const fs = require("fs");
  const nombres = ["recorridos_completados", "resenas_conductores", "calificaciones_pasajeros"];
  const base = db.getName();
  if (base !== "ISIS2304E02202620" && !base.startsWith("wheels_demo_")) {
    throw new Error("Selecciona la base del proyecto o una base wheels_demo_.");
  }
  const lote = EJSON.parse(fs.readFileSync("carga/carga_mongo.json", "utf8"), { relaxed: false });
  const plan = nombres.map(nombre => {
    if (!db.getCollectionInfos({ name: nombre }).length) {
      throw new Error("Falta crear la colección " + nombre);
    }
    const coleccion = db.getCollection(nombre);
    if (coleccion.countDocuments({}) !== 0) {
      throw new Error("La colección " + nombre + " ya contiene datos.");
    }
    if (!Array.isArray(lote[nombre]) || lote[nombre].length === 0 ||
        (nombre === "recorridos_completados" && lote[nombre].length !== 120)) {
      throw new Error("El lote no tiene el número esperado de documentos de " + nombre);
    }
    const documentos = lote[nombre].map(documento => ({ ...documento, _id: new ObjectId() }));
    return { nombre, coleccion, documentos };
  });
  const escritas = [];
  try {
    for (const paso of plan) {
      escritas.push(paso);
      paso.coleccion.insertMany(paso.documentos, { ordered: true });
      if (paso.coleccion.countDocuments({}) !== paso.documentos.length) {
        throw new Error("No coincide el total de " + paso.nombre);
      }
    }
  } catch (error) {
    for (const { coleccion, documentos } of escritas.reverse()) {
      coleccion.deleteMany({ _id: { $in: documentos.map(documento => documento._id) } });
    }
    throw error;
  }
  printjson({ base, totales: Object.fromEntries(plan.map(({ nombre, documentos }) => [nombre, documentos.length])) });
})();
