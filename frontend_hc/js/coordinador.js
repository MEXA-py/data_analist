// js/coordinador.js
import { apiFetch } from "./api.js";

let empleadoActual = null;
let opciones = {};

// Campos a mostrar
const camposPerfil    = ["num_empleado","nombre","campaña","horario","descanso","puesto"];
const camposPlantilla = ["num_empleado","nombre","campaña","horario","descanso","puesto"];

const tblPerfilBody       = document.querySelector("#tblPerfil tbody");
const tblPlantillaBody    = document.querySelector("#tblPlantilla tbody");
const modalCambio         = document.getElementById("modalCambio");
const campoSelect         = document.getElementById("campoSelect");
const valorSelect         = document.getElementById("valorSelect");
const empleadoSel         = document.getElementById("empleadoSeleccionado");
const btnCerrarModal      = document.getElementById("btnCerrarModal");
const btnEnviarCambio     = document.getElementById("btnEnviarCambio");
const modalSolicitudes    = document.getElementById("modalSolicitudes");
const tituloSolicitudes   = document.getElementById("tituloSolicitudes");
const tblSolicitudesBody  = document.querySelector("#tblSolicitudes tbody");
const btnCerrarSolicitudes= document.getElementById("btnCerrarSolicitudes");
const btnPendientes       = document.getElementById("btnPendientes");
const btnAprobadas        = document.getElementById("btnAprobadas");

// 1️⃣ Cargar mi perfil
async function cargarPerfil() {
  try {
    const perfil = await apiFetch("/empleados/mi-perfil","GET",null,true);
    tblPerfilBody.innerHTML = "";
    camposPerfil.forEach(key => {
      const val = perfil[key] ?? "";
      tblPerfilBody.insertAdjacentHTML("beforeend",
        `<tr><td>${key}</td><td>${val}</td></tr>`
      );
    });
  } catch {
    tblPerfilBody.innerHTML = `<tr><td colspan="2">Sin datos de perfil</td></tr>`;
  }
}

// 2️⃣ Cargar y agrupar mi plantilla
async function cargarPlantilla() {
  try {
    const lista = await apiFetch("/empleados/mi-equipo","GET",null,true);
    const supervisors = lista.filter(emp =>
      emp.puesto?.toLowerCase() === "supervisor"
    );
    tblPlantillaBody.innerHTML = "";
    let idx = 1;
    for (const sup of supervisors) {
      // Supervisor
      const supCols = camposPlantilla.map(f=>`<td>${sup[f]||""}</td>`).join("");
      tblPlantillaBody.insertAdjacentHTML("beforeend",
        `<tr class="sup-row">
           <td>${idx++}</td>${supCols}
           <td><button class="btn"
             onclick="abrirModal('${sup.num_empleado}','${sup.nombre}')">
             Solicitar</button></td>
         </tr>`
      );
      // Agentes
      const agents = lista.filter(emp => emp.supervisor === sup.nombre);
      for (const ag of agents) {
        const agCols = camposPlantilla.map(f=>`<td>${ag[f]||""}</td>`).join("");
        tblPlantillaBody.insertAdjacentHTML("beforeend",
          `<tr class="agent-row">
             <td></td>${agCols}
             <td><button class="btn"
               onclick="abrirModal('${ag.num_empleado}','${ag.nombre}')">
               Solicitar</button></td>
           </tr>`
        );
      }
    }
  } catch (e) {
    console.error("Error cargando plantilla:", e);
    tblPlantillaBody.innerHTML =
      `<tr><td colspan="${camposPlantilla.length+2}">No se pudo cargar plantilla</td></tr>`;
  }
}

// 3️⃣ Cargar opciones de cambio
async function cargarOpciones() {
  try {
    opciones = await apiFetch("/empleados/opciones-cambio","GET",null,true);
    Object.keys(opciones).forEach(c => {
      campoSelect.insertAdjacentHTML("beforeend", `<option value="${c}">${c}</option>`);
    });
    campoSelect.addEventListener("change", () => {
      valorSelect.innerHTML = "";
      (opciones[campoSelect.value] || []).forEach(v => {
        valorSelect.insertAdjacentHTML("beforeend", `<option>${v}</option>`);
      });
    });
  } catch {
    console.error("Error cargando opciones");
  }
}

// 4️⃣ Modal de cambio
window.abrirModal = (num, nombre) => {
  empleadoActual = num;
  empleadoSel.textContent = `Empleado: ${num} – ${nombre}`;
  valorSelect.innerHTML = "";
  modalCambio.style.display = "flex";
};
btnCerrarModal.addEventListener("click", () => modalCambio.style.display = "none");

// 5️⃣ Enviar solicitud
btnEnviarCambio.addEventListener("click", async () => {
  const campo = campoSelect.value, val = valorSelect.value;
  if (!campo || !val) return alert("Selecciona campo y valor");
  try {
    await apiFetch("/solicitudes","POST",
      { num_empleado: empleadoActual, cambios: [{ campo, valor_nuevo: val }] },
      true
    );
    alert("✅ Solicitud enviada");
    modalCambio.style.display = "none";
  } catch {
    alert("❌ Error al enviar solicitud");
  }
});

// 6️⃣ Mostrar solicitudes filtrando en backend
async function mostrarSolicitudes(estado) {
  try {
    const data = await apiFetch(`/solicitudes?estado=${estado}`, "GET", null, true);
    tituloSolicitudes.textContent = `Solicitudes ${estado}`;
    tblSolicitudesBody.innerHTML = "";
    data.forEach(sol =>
      sol.detalles.forEach(det =>
        tblSolicitudesBody.insertAdjacentHTML("beforeend",
          `<tr>
             <td>${sol.id_solicitud}</td>
             <td>${sol.num_empleado}</td>
             <td>${det.campo}</td>
             <td>${det.valor_anterior}</td>
             <td>${det.valor_nuevo}</td>
             <td>${sol.estado}</td>
           </tr>`
        )
      )
    );
    modalSolicitudes.style.display = "flex";
  } catch {
    alert("Error al cargar solicitudes");
  }
}
btnCerrarSolicitudes.addEventListener("click", () => modalSolicitudes.style.display = "none");
btnPendientes.addEventListener("click", () => mostrarSolicitudes("Pendiente"));
btnAprobadas.addEventListener("click", () => mostrarSolicitudes("Aprobado"));

// 🔟 Inicialización
window.addEventListener("DOMContentLoaded", async () => {
  await cargarPerfil();
  await cargarPlantilla();
  await cargarOpciones();
});
