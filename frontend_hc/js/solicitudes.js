import { apiFetch } from "./api.js";

document.addEventListener("DOMContentLoaded", () => {
  const modal = document.getElementById("modalSolicitud");
  const closeBtn = modal.querySelector(".close");
  const empleadoSeleccionado = document.getElementById("empleadoSeleccionado");
  const cambiosContainer = document.getElementById("cambiosContainer");
  const btnAgregarCambio = document.getElementById("btnAgregarCambio");
  const btnEnviarSolicitud = document.getElementById("btnEnviarSolicitud");
  const msgSolicitud = document.getElementById("msgSolicitud");

  let numEmpleadoActual = "";
  let cambios = [];

  // ✅ Función para crear un grupo de campos
  function crearCambio() {
    const div = document.createElement("div");
    div.style.marginBottom = "8px";

    div.innerHTML = `
      <select class="campo">
        <option value="">-- Selecciona campo --</option>
        <option value="horario">Horario</option>
        <option value="descanso">Día descanso</option>
        <option value="supervisor">Supervisor</option>
        <option value="coordinador">Coordinador</option>
        <option value="gerente">Gerente</option>
      </select>
      <input type="text" class="valorNuevo" placeholder="Nuevo valor" required />
      <button type="button" class="btnQuitar">❌</button>
    `;

    div.querySelector(".btnQuitar").addEventListener("click", () => div.remove());
    cambiosContainer.appendChild(div);
  }

  // ✅ Abrir modal
  document.querySelectorAll(".btnSolicitar").forEach((btn) => {
    btn.addEventListener("click", () => {
      numEmpleadoActual = btn.dataset.num;
      empleadoSeleccionado.textContent = numEmpleadoActual;
      cambiosContainer.innerHTML = "";
      crearCambio(); // agrega el primer grupo
      modal.style.display = "flex";
    });
  });

  // ✅ Cerrar modal
  closeBtn.addEventListener("click", () => (modal.style.display = "none"));
  window.addEventListener("click", (e) => {
    if (e.target === modal) modal.style.display = "none";
  });

  // ✅ Agregar más cambios
  btnAgregarCambio.addEventListener("click", () => crearCambio());

  // ✅ Enviar solicitud
  btnEnviarSolicitud.addEventListener("click", async () => {
    const cambiosFinal = Array.from(cambiosContainer.children).map((div) => ({
      campo: div.querySelector(".campo").value,
      valor_anterior: "", // puedes llenarlo si tienes los datos previos
      valor_nuevo: div.querySelector(".valorNuevo").value.trim(),
    }));

    if (cambiosFinal.some((c) => !c.campo || !c.valor_nuevo)) {
      msgSolicitud.textContent = "⚠️ Completa todos los campos.";
      msgSolicitud.style.color = "red";
      return;
    }

    try {
      await apiFetch("/solicitudes", "POST", {
        num_empleado: numEmpleadoActual,
        cambios: cambiosFinal,
      });

      msgSolicitud.textContent = "✅ Solicitud enviada con éxito";
      msgSolicitud.style.color = "green";
      setTimeout(() => (modal.style.display = "none"), 1500);
    } catch (err) {
      msgSolicitud.textContent = `❌ Error: ${err.message}`;
      msgSolicitud.style.color = "red";
    }
  });
});
