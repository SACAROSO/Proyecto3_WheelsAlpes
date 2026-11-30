// Solo lectura. Ejecutar en Compass en la base del proyecto.
(() => {
  for (const nombre of ["recorridos_completados", "resenas_conductores", "calificaciones_pasajeros"]) {
    const [info] = db.getCollectionInfos({ name: nombre });
    if (!info) throw new Error("No existe " + nombre);
    printjson({ coleccion: nombre, opciones: info.options, indices: db.getCollection(nombre).getIndexes() });
  }
})();
