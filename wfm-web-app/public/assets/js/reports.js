document.addEventListener('DOMContentLoaded', function() {
    let bonoChart;
    let datosActuales = [];
    const tipoReporte = document.getElementById('tipoReporte');
    const searchInput = document.getElementById('searchInput');
    const tablaDatos = document.getElementById('tablaDatos');

    async function init() {
        await cargarDatos(tipoReporte.value);
        configurarEventListeners();
    }

    async function cargarDatos(tipo) {
        try {
            mostrarCarga(true);
            const response = await fetch(`/api/datos/${tipo}`);
            if (!response.ok) throw new Error(`Error HTTP: ${response.status}`);
            const data = await response.json();
            datosActuales = Array.isArray(data) ? data : [];
            console.log("Datos cargados:", datosActuales);
            actualizarResumen();
            actualizarTabla();
            actualizarGrafico();
        } catch (error) {
            console.error('Error al cargar los datos:', error);
            mostrarError('No se pudieron cargar los datos. Por favor, intente de nuevo más tarde.');
        } finally {
            mostrarCarga(false);
        }
    }

    function actualizarResumen() {
        if (datosActuales.length === 0) return;
        document.getElementById('totalEmpleados').textContent = datosActuales.length;
        const totalBonos = datosActuales.reduce((sum, item) => {
            const bono = parseFloat(item.bono || item.monto || item.total || 0);
            return sum + (isNaN(bono) ? 0 : bono);
        }, 0);
        const bonoPromedio = totalBonos / datosActuales.length;
        document.getElementById('promedioBono').textContent = `$${bonoPromedio.toFixed(2)}`;
        const tendencia = Math.random() * 20 - 10;
        const tendenciaElement = document.getElementById('tendenciaBono');
        tendenciaElement.textContent = `${tendencia > 0 ? '+' : ''}${tendencia.toFixed(1)}%`;
        tendenciaElement.className = `tendencia ${tendencia >= 0 ? 'positiva' : 'negativa'}`;
    }

    function getColumnConfig(tipo) {
        if (tipo === 'retencion') {
            return [
                { key: 'id_empleado', label: 'ID' },
                { key: 'nombre', label: 'Nombre' },
                { key: 'metricas.adherencia', label: 'ADHERENCIA' },
                { key: 'metricas.utilizacion', label: 'UTILIZACION' },
                { key: 'metricas.tipificacion', label: '% TIPIFICACIÓN' },
                { key: 'metricas.aht', label: 'AHT' },
                { key: 'metricas.calidad', label: 'CALIDAD' },
                { key: 'metricas.cancelaciones', label: 'Cancelaciones' },
                { key: 'metricas.retenciones', label: 'Retenciones' },
                { key: 'metricas.total_retenciones', label: 'RETENCIONES + CANCELACIONES' },
                { key: 'metricas.porcentaje_retencion_antes', label: '% RETENCION ANTES DE MAL CALIFICADAS' },
                { key: 'metricas.mal_calificadas', label: 'MAL CALIFICADAS' },
                { key: 'metricas.retenciones_despues', label: 'RETENCIONES DESPUES DE MAL CALIFICADAS' },
                { key: 'metricas.porcentaje_retencion_despues', label: '% RETENCION DESPUES DE MAL CALIFICADAS' },
                { key: 'costo', label: 'COSTO' },
                { key: 'asistencia.llamadas_atendidas', label: 'LLAMADAS ATENDIDAS' },
                { key: 'asistencia.dias_laborados', label: 'LABORADOS' },
                { key: 'asistencia.faltas', label: 'FALTAS' },
                { key: 'asistencia.incapacidades', label: 'INCAPACIDADES' },
                { key: 'asistencia.faltas_dia_oficial', label: 'FALTAS EN DIA OFICIAL' },
                { key: 'asistencia.cartas', label: 'CARTAS' },
                { key: 'fechas.ingreso', label: 'FECHA DE INGRESO' },
                { key: 'fechas.periodo', label: 'PERIODO' },
                { key: 'fechas.mes_productivo', label: 'MES DE PRODUCTIVO' },
                { key: 'fechas.mes_pago', label: 'MES DE PAGO' }
            ];
        } else if (tipo === 'asignacion') {
            return [
                { key: 'asig', label: 'ASIG' },
                { key: 'q', label: 'Q' },
                { key: 'mes', label: 'Mes' },
                { key: 'mes_num', label: 'MES #' },
                { key: 'tiempo_asig', label: 'TIEMPO DE ASIG.' },
                { key: 'tipificacion', label: 'TIPIFICACION' }
            ];
        } else if (tipo === 'servicios_atom') {
            return [
                { key: 'aht', label: 'AHT' },
                { key: 'calidad', label: 'calidad' },
                { key: 'mes', label: 'MES' },
                { key: 'estatus', label: 'ESTATUS' },
                { key: 'tipificacion', label: 'tipificacion' },
                { key: 'service_level', label: 'service level' }
            ];
        }
        return [];
    }

    function getNestedValue(obj, key) {
        return key.split('.').reduce((acc, k) => (acc && acc[k] !== undefined) ? acc[k] : '', obj);
    }

    function actualizarTabla(filtro = '') {
        const tipo = tipoReporte.value;
        const columns = getColumnConfig(tipo);
        const thead = document.createElement('thead');
        const headRow = document.createElement('tr');
        columns.forEach(col => {
            const th = document.createElement('th');
            th.textContent = col.label;
            headRow.appendChild(th);
        });
        thead.appendChild(headRow);

        const tbody = document.createElement('tbody');
        const datosFiltrados = filtrarDatos(filtro);
        if (datosFiltrados.length === 0) {
            const tr = document.createElement('tr');
            const td = document.createElement('td');
            td.colSpan = columns.length;
            td.className = 'text-center py-4';
            td.textContent = 'No se encontraron registros';
            tr.appendChild(td);
            tbody.appendChild(tr);
        } else {
            datosFiltrados.forEach(item => {
                const tr = document.createElement('tr');
                columns.forEach(col => {
                    const td = document.createElement('td');
                    td.textContent = getNestedValue(item, col.key);
                    tr.appendChild(td);
                });
                tbody.appendChild(tr);
            });
        }
        tablaDatos.innerHTML = '';
        tablaDatos.appendChild(thead);
        tablaDatos.appendChild(tbody);
    }

    function filtrarDatos(termino, exacto = false) {
        if (!termino) return datosActuales;
        const busqueda = termino.toLowerCase().trim();
        if (exacto) {
            return datosActuales.filter(item => String(item.id_empleado || '').toLowerCase() === busqueda);
        }
        return datosActuales.filter(item => {
            const nombre = String(item.nombre || '').toLowerCase();
            const numEmpleado = String(item.id_empleado || '').toLowerCase();
            const puesto = String(item.puesto || '').toLowerCase();
            return (
                nombre.includes(busqueda) ||
                numEmpleado.includes(busqueda) ||
                puesto.includes(busqueda)
            );
        });
    }

    function actualizarGrafico() {
        const ctx = document.getElementById('bonoChart').getContext('2d');
        const tipo = tipoReporte.value;
        if (bonoChart) bonoChart.destroy();

        if (tipo === 'retencion') {
            // Agrupar por periodo y calcular promedio de CALIDAD por periodo
            const periodos = {};
            datosActuales.forEach(item => {
                const periodo = item.fechas && item.fechas.periodo ? item.fechas.periodo : 'Sin periodo';
                const calidad = item.metricas && typeof item.metricas.calidad === 'number'
                    ? item.metricas.calidad
                    : null;
                if (calidad !== null) {
                    if (!periodos[periodo]) periodos[periodo] = [];
                    periodos[periodo].push(calidad);
                }
            });
            const labels = Object.keys(periodos);
            const datos = labels.map(p => {
                const arr = periodos[p];
                return arr.length ? (arr.reduce((a, b) => a + b, 0) / arr.length) : 0;
            });
            bonoChart = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: labels,
                    datasets: [{
                        label: '% Calidad',
                        data: datos,
                        borderColor: '#28a745',
                        backgroundColor: 'rgba(40, 167, 69, 0.1)',
                        borderWidth: 2,
                        tension: 0.3,
                        fill: true
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: { position: 'top' },
                        tooltip: { mode: 'index', intersect: false }
                    },
                    scales: {
                        y: { beginAtZero: true, max: 100, title: { display: true, text: '% Calidad' } },
                        x: { grid: { display: false } }
                    }
                }
            });
        } else {
            // Por defecto, gráfico vacío o de bono
            const meses = ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic'];
            const datos = Array(12).fill().map(() => Math.floor(Math.random() * 1000) + 500);
            bonoChart = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: meses,
                    datasets: [{
                        label: 'Bono promedio',
                        data: datos,
                        borderColor: '#4361ee',
                        backgroundColor: 'rgba(67, 97, 238, 0.1)',
                        borderWidth: 2,
                        tension: 0.3,
                        fill: true
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: { position: 'top' },
                        tooltip: { mode: 'index', intersect: false }
                    },
                    scales: {
                        y: { beginAtZero: true, grid: { color: 'rgba(0, 0, 0, 0.05)' } },
                        x: { grid: { display: false } }
                    }
                }
            });
        }
    }

    function configurarEventListeners() {
        tipoReporte.addEventListener('change', () => {
            cargarDatos(tipoReporte.value);
        });
        searchInput.addEventListener('input', (e) => {
            actualizarTabla(e.target.value);
        });
        const btnBuscar = document.getElementById('btnBuscar');
        if (btnBuscar) {
            btnBuscar.addEventListener('click', () => {
                const value = searchInput.value;
                actualizarTabla(value);
                // Búsqueda exacta por id_empleado
                const resultados = filtrarDatos(value, true);
                tablaDatos.innerHTML = '';
                const tbody = document.createElement('tbody');
                if (resultados.length === 0) {
                    const tr = document.createElement('tr');
                    tr.innerHTML = '<td colspan="6" class="text-center py-4">No se encontró el agente</td>';
                    tbody.appendChild(tr);
                } else {
                    resultados.forEach(item => {
                        const tr = document.createElement('tr');
                        tr.innerHTML = `
                            <td>${item.id_empleado || ''}</td>
                            <td>${item.nombre || ''}</td>
                            <td>${item.puesto || ''}</td>
                            <td>${item.supervisor || ''}</td>
                            <td>${item.fechas && item.fechas.periodo ? item.fechas.periodo : ''}</td>
                            <td>$${item.costo !== undefined ? item.costo.toFixed(2) : ''}</td>
                        `;
                        tbody.appendChild(tr);
                    });
                }
                tablaDatos.appendChild(tbody);
            });
        }
    }

    function mostrarCarga(mostrar) {
        const appContainer = document.querySelector('.app-container');
        if (mostrar) {
            appContainer.classList.add('loading');
        } else {
            appContainer.classList.remove('loading');
        }
    }

    function mostrarError(mensaje) {
        alert(mensaje);
    }

    window.mostrarDetalle = function(nombre) {
        const empleado = datosActuales.find(e => (e.nombre || e.empleado) === nombre);
        if (!empleado) return;
        const modalBody = document.getElementById('detalleModalBody');
        modalBody.innerHTML = `
            <h4>${nombre}</h4>
            <div class="search-container">
                <i class="bi bi-search"></i>
                <input type="text" id="searchInput" placeholder="Buscar número de empleado...">
                <button id="btnBuscar" class="btn btn-primary" style="margin-left:8px;">Buscar</button>
            </div>
            <div class="row mt-4">
                <div class="col-md-6">
                    <p><strong>Puesto:</strong> ${empleado.puesto || 'N/A'}</p>
                    <p><strong>Número de empleado:</strong> ${empleado.numero_empleado || empleado.empleado_id || empleado.id || 'N/A'}</p>
                    <p><strong>Departamento:</strong> ${empleado.departamento || empleado.area || 'N/A'}</p>
                </div>
                <div class="col-md-6">
                    <p><strong>Bono actual:</strong> $${(empleado.bono || empleado.monto || 0).toFixed(2)}</p>
                    <p><strong>Período:</strong> ${empleado.periodo || empleado.fecha || 'N/A'}</p>
                    <p><strong>Estatus:</strong> <span class="badge bg-success">Activo</span></p>
                </div>
            </div>
            <div class="mt-4">
                <h5>Historial de bonos</h5>
                <div class="table-responsive">
                    <table class="table table-sm">
                        <thead>
                            <tr>
                                <th>Período</th>
                                <th>Bono</th>
                                <th>Métricas</th>
                                <th>Estatus</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td>${new Date().toLocaleDateString('es-MX', {month: 'long', year: 'numeric'})}</td>
                                <td>$${(empleado.bono || empleado.monto || 0).toFixed(2)}</td>
                                <td>${Math.floor(Math.random() * 100)}% cumplimiento</td>
                                <td><span class="badge bg-success">Pagado</span></td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        `;
        const modal = new bootstrap.Modal(document.getElementById('detalleModal'));
        modal.show();
    };

    init();
});
