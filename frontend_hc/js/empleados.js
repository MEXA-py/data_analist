import { apiFetch } from "./api.js";

// Función para crear solicitud
async function crearSolicitud(e) {
  e.preventDefault();

  const numEmpleado = document.querySelector("#num_empleado").value;
  const campo = document.querySelector("#campo").value;
  const valorNuevo = document.querySelector("#valor_nuevo").value;

  if (!numEmpleado || !campo || !valorNuevo) {
    alert("Por favor llena todos los campos");
    return;
  }

  const data = {
    num_empleado: numEmpleado,
    cambios: [{ campo: campo, valor_nuevo: valorNuevo }]
  };

  try {
    const res = await apiFetch("/solicitudes", "POST", data, true);
    alert(`✅ Solicitud creada (ID: ${res.id_solicitud})`);
  } catch (err) {
    console.error(err);
    alert("❌ Error al crear la solicitud");
  }
}

// Vincular evento al botón
document.addEventListener("DOMContentLoaded", () => {
  const form = document.querySelector("#formSolicitud");
  if (form) form.addEventListener("submit", crearSolicitud);
});
