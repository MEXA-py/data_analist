// js/auth.js
import { apiFetch } from "./api.js";

const pages = {
  admin:       "admin.html",
  supervisor:  "supervisor.html",
  coordinador: "coordinador.html",
  gerente:     "gerente.html",
  rh:          "rh.html",
  agente:      "perfil.html",
};

/* ---------- LOGIN ---------- */
const loginForm = document.getElementById("loginForm");
if (loginForm) {
  loginForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const email = document.getElementById("emailInput").value;
    const pwd   = document.getElementById("pwdInput").value;
    const msg   = document.getElementById("msg");
    msg.textContent = "⏳ comprobando…";

    try {
      const { access_token } = await apiFetch("/auth/login", "POST", { email, password: pwd }, false);
      localStorage.setItem("token", access_token);
      const me = await apiFetch("/auth/me");
      window.location.href = pages[me.rol] || "empleados.html";
    } catch (err) {
      msg.textContent = `❌ ${err.message}`;
    }
  });
}

/* ---------- REGISTRO ---------- */
const registerForm = document.getElementById("registerForm");
if (registerForm) {
  registerForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const msg = document.getElementById("msg");
    msg.textContent = "⏳ creando…";

    try {
      const num = document.getElementById("regNum").value.trim();
      const nom = document.getElementById("regNom").value.trim();
      const pwd = document.getElementById("regPwd").value;
      const rol = document.getElementById("regRol").value;
      const email = `${num}@gpmass.com`;

      await apiFetch("/auth/register", "POST", { nombre: nom, email, password: pwd, rol }, false);
      msg.textContent = "✅ Usuario creado";
    } catch (err) {
      msg.textContent = `❌ ${err.message}`;
    }
  });
}
