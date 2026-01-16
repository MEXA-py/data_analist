<!-- INCIDENCIAS / VACACIONES – botón lanzador -->
<div style="text-align:center;margin:2rem 0;">
    <button id="incidenciasBtn"
            style="background:#e00398;color:#fff;border:none;padding:1rem 2.2rem;
                   font-size:1.1rem;border-radius:8px;cursor:pointer;">
      Solicitar incidencia / vacaciones
    </button>
  </div>
  
  <!-- Overlay oculto -->
  <div id="incidenciasOverlay"
       style="display:none;position:fixed;inset:0;background:rgba(0,0,0,.65);
              z-index:9999;">
    <div style="width:90%;max-width:800px;height:90%;margin:5% auto;
                background:#fff;border-radius:10px;overflow:hidden;position:relative;">
      <!-- botón cerrar -->
      <button onclick="document.getElementById('incidenciasOverlay').style.display='none'"
              style="position:absolute;top:10px;right:10px;background:#e00398;
                     color:#fff;border:none;padding:.35rem .7rem;border-radius:50%;
                     font-size:1.1rem;cursor:pointer;">✕</button>
  
      <!-- IFRAME Web-app -->
      <iframe src="https://script.google.com/macros/s/AKfycbwNA1fAm8FfqBLoKup3BVyTnbnx1Eir3YpBM1LWAAq38C6b6GMDPEJ6mcZOLag4Od9N/exec"   <!-- ← pega aquí la URL real -->
              style="width:100%;height:100%;border:none;"></iframe>
    </div>
  </div>
  
  <script>
    // mostrar el overlay al hacer clic
    document.getElementById('incidenciasBtn').onclick = () =>
      document.getElementById('incidenciasOverlay').style.display = 'block';
  </script>
  