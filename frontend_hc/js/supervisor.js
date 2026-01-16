// js/supervisor.js
import { apiFetch } from "./api.js";

let empleadoActual = null;
let opciones = {};

// Referencias DOM
const tblPerfilBody = document.querySelector("#tblPerfil tbody");
const tblEquipoBody  = document.querySelector("#tblEquipo tbody");
const modal          = document.getElementById("modalCambio");
const campoSelect    = document.getElementById("campoSelect");
const valorSelect    = document.getElementById("valorSelect");
const empleadoSel    = document.getElementById("empleadoSeleccionado");
const btnCerrarModal = document.getElementById("btnCerrarModal");
const btnEnviarCambio= document.getElementById("btnEnviarCambio");

// Campos a mostrar en el perfil (en este orden)
const camposPerfil = [
  "num_empleado",
  "nombre",
  "campaña",
  "horario",
  "descanso",
  "puesto",
  "supervisor",
  "coordinador",
  "gerente"
];

// Campos a mostrar en la plantilla/equipo
const camposEquipo = [
  "num_empleado",
  "nombre",
  "campaña",
  "horario",
  "descanso",
  "puesto"
];

// 1. Cargar perfil del supervisor (solo camposPerfil)
async function cargarPerfil() {
  try {
    const perfil = await apiFetch("/empleados/mi-perfil", "GET", null, true);
    tblPerfilBody.innerHTML = "";
    camposPerfil.forEach(key => {
      const val = perfil[key] ?? "";
      tblPerfilBody.insertAdjacentHTML(
        "beforeend",
        `<tr><td>${key}</td><td>${val}</td></tr>`
      );
    });
  } catch (err) {
    console.error("Error al cargar perfil:", err);
    tblPerfilBody.innerHTML = '<tr><td colspan="2">Sin datos de perfil</td></tr>';
  }
}

// 2. Cargar plantilla/equipo (solo camposEquipo)
async function cargarEquipo() {
  try {
    const equipo = await apiFetch("/empleados/mi-equipo", "GET", null, true);
    tblEquipoBody.innerHTML = "";
    equipo.forEach((emp, idx) => {
      const cols = camposEquipo
        .map(field => `<td>${emp[field] ?? ""}</td>`)
        .join("");
      tblEquipoBody.insertAdjacentHTML(
        "beforeend",
        `<tr>
           <td>${idx + 1}</td>
           ${cols}
           <td><button class="btn" onclick="abrirModal('${emp.num_empleado}','${emp.nombre}')">Solicitar cambio</button></td>
         </tr>`
      );
    });
  } catch (err) {
    console.error("Error al cargar equipo:", err);
    tblEquipoBody.innerHTML = '<tr><td colspan="8">No se pudo cargar la plantilla</td></tr>';
  }
}

// 3. Cargar opciones de cambio desde el backend
async function cargarOpciones() {
  try {
    opciones = await apiFetch("/empleados/opciones-cambio", "GET", null, true);
  } catch (err) {
    console.error("Error cargando opciones de cambio:", err);
  }
}

// 4. Actualizar valores en el select según el campo elegido
function actualizarValores() {
  const campo = campoSelect.value;
  valorSelect.innerHTML = "";
  (opciones[campo] || []).forEach(val => {
    valorSelect.insertAdjacentHTML(
      "beforeend",
      `<option value="${val}">${val}</option>`
    );
  });
}

// 5. Abrir modal de solicitud
window.abrirModal = (num, nombre) => {
  empleadoActual = num;
  empleadoSel.textContent = `Empleado: ${num} - ${nombre}`;
  actualizarValores();
  modal.style.display = "flex";
};

// 6. Cerrar modal
btnCerrarModal.addEventListener("click", () => {
  modal.style.display = "none";
  campoSelect.value = "";
  valorSelect.innerHTML = "";
});

// 7. Enviar solicitud de cambio
btnEnviarCambio.addEventListener("click", async () => {
  const campo      = campoSelect.value;
  const valor_nuevo= valorSelect.value;
  if (!campo || !valor_nuevo) {
    alert("Selecciona un campo y un valor.");
    return;
  }
  try {
    await apiFetch(
      "/solicitudes",
      "POST",
      { num_empleado: empleadoActual, cambios: [{ campo, valor_nuevo }] },
      true
    );
    alert("✅ Solicitud enviada correctamente");
    modal.style.display = "none";
  } catch (err) {
    console.error("Error al enviar solicitud:", err);
    alert("❌ No se pudo enviar la solicitud.");
  }
});

// 8. Inicialización al cargar la página
window.addEventListener("DOMContentLoaded", async () => {
  // Llenar select de campos disponibles
  camposEquipo.concat([]) // reutilizamos camposEquipo u otro array si quieres
    .forEach(campo => campoSelect.insertAdjacentHTML(
      "beforeend",
      `<option value="${campo}">${campo}</option>`
    ));

  await cargarPerfil();
  await cargarEquipo();
  await cargarOpciones();
  campoSelect.addEventListener("change", actualizarValores);
});
