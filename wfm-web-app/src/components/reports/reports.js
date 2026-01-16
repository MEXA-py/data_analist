/**
 * Script principal para la visualización de Bonos WFM
 * Maneja la carga de datos, filtrado y visualización de información de bonos
 */

document.addEventListener('DOMContentLoaded', function() {
    // Elementos del DOM
    const searchBtn = document.getElementById('search-btn');
    const employeeNumberInput = document.getElementById('employee-number');
    const dateFromInput = document.getElementById('date-from');
    const dateToInput = document.getElementById('date-to');
    const agentInfoSection = document.getElementById('agent-info');
    const agentNameEl = document.getElementById('agent-name');
    const agentIdEl = document.getElementById('agent-id');
    const supervisorEl = document.getElementById('supervisor');
    const hiredDateEl = document.getElementById('hired-date');
    const avgBonusEl = document.getElementById('avg-bonus');
    const lastPeriodBonusEl = document.getElementById('last-period-bonus');
    const lastPeriodEl = document.getElementById('last-period');
    const bestBonusEl = document.getElementById('best-bonus');
    const bestPeriodEl = document.getElementById('best-period');
    const bonusTrendEl = document.getElementById('bonus-trend');
    const bonusTableBody = document.getElementById('bonus-table-body');
    const exportCsvBtn = document.getElementById('export-csv');
    const modal = document.getElementById('details-modal');
    const closeModalBtn = document.querySelector('.close-modal');
    const periodDetailsEl = document.getElementById('period-details');
    
    // Variables globales
    let bonusChart = null;
    let currentAgentData = null;
    let allMonthsData = [];
    
    // Configurar fechas por defecto (últimos 6 meses)
    function setDefaultDateRange() {
        const today = new Date();
        const sixMonthsAgo = new Date();
        sixMonthsAgo.setMonth(today.getMonth() - 5); // Hace 6 meses
        
        dateToInput.value = today.toISOString().slice(0, 7);
        dateFromInput.value = sixMonthsAgo.toISOString().slice(0, 7);
    }
    
    // Inicialización
    function init() {
        setDefaultDateRange();
        setupEventListeners();
        
        // Cargar datos de ejemplo (en producción, esto vendría de una API)
        loadSampleData();
    }
    
    // Configurar event listeners
    function setupEventListeners() {
        searchBtn.addEventListener('click', handleSearch);
        exportCsvBtn.addEventListener('click', exportToCsv);
        closeModalBtn.addEventListener('click', closeModal);
        window.addEventListener('click', (e) => {
            if (e.target === modal) {
                closeModal();
            }
        });
        
        // Permitir búsqueda con Enter
        employeeNumberInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                handleSearch();
            }
        });
    }
    
    // Manejar búsqueda de agente
    async function handleSearch() {
        const employeeNumber = employeeNumberInput.value.trim();
        
        if (!employeeNumber) {
            alert('Por favor ingresa un número de empleado');
            return;
        }
        
        // Mostrar carga
        searchBtn.disabled = true;
        searchBtn.textContent = 'Buscando...';
        
        try {
            // En un entorno real, aquí haríamos una petición a una API
            // const response = await fetch(`/api/agents/${employeeNumber}?from=${dateFromInput.value}&to=${dateToInput.value}`);
            // const data = await response.json();
            
            // Simular carga de datos
            await new Promise(resolve => setTimeout(resolve, 800));
            
            // Datos de ejemplo (simulando respuesta de API)
            const agentData = findAgentData(employeeNumber);
            
            if (!agentData) {
                throw new Error('No se encontró el agente con el número proporcionado');
            }
            
            currentAgentData = agentData;
            displayAgentInfo(agentData);
            updateDashboard(agentData);
            renderBonusChart(agentData.bonusHistory);
            renderBonusTable(agentData.bonusHistory);
            
            // Mostrar sección de agente
            agentInfoSection.style.display = 'block';
            
            // Hacer scroll suave a la sección de resultados
            agentInfoSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
            
        } catch (error) {
            console.error('Error al buscar agente:', error);
            alert('Error al buscar el agente: ' + error.message);
        } finally {
            searchBtn.disabled = false;
            searchBtn.textContent = 'Buscar';
        }
    }
    
    // Mostrar información del agente
    function displayAgentInfo(agentData) {
        agentNameEl.textContent = agentData.name;
        agentIdEl.textContent = agentData.employeeNumber;
        supervisorEl.textContent = agentData.supervisor || 'No especificado';
        hiredDateEl.textContent = agentData.hireDate || 'No especificada';
    }
    
    // Actualizar el dashboard con los datos del agente
    function updateDashboard(agentData) {
        const history = agentData.bonusHistory;
        if (history.length === 0) return;
        
        // Calcular bono promedio
        const totalBonus = history.reduce((sum, item) => sum + parseFloat(item.bonus), 0);
        const avgBonus = totalBonus / history.length;
        
        // Obtener último período
        const lastPeriod = history[history.length - 1];
        
        // Encontrar mejor período
        const bestPeriod = [...history].sort((a, b) => parseFloat(b.bonus) - parseFloat(a.bonus))[0];
        
        // Actualizar UI
        avgBonusEl.textContent = formatCurrency(avgBonus);
        lastPeriodBonusEl.textContent = formatCurrency(lastPeriod.bonus);
        lastPeriodEl.textContent = formatPeriod(lastPeriod.period);
        bestBonusEl.textContent = formatCurrency(bestPeriod.bonus);
        bestPeriodEl.textContent = formatPeriod(bestPeriod.period);
        
        // Calcular tendencia (comparar con el período anterior)
        if (history.length > 1) {
            const prevPeriod = history[history.length - 2];
            const change = ((lastPeriod.bonus - prevPeriod.bonus) / prevPeriod.bonus) * 100;
            
            let trendClass = 'trend-neutral';
            let trendIcon = '→';
            
            if (Math.abs(change) > 0.5) { // Umbral del 0.5% para considerar cambio significativo
                if (change > 0) {
                    trendClass = 'trend-up';
                    trendIcon = '↑';
                } else {
                    trendClass = 'trend-down';
                    trendIcon = '↓';
                }
            }
            
            bonusTrendEl.innerHTML = `
                <span class="trend-icon ${trendClass}">${trendIcon}</span>
                <span class="trend-text ${trendClass}">${Math.abs(change).toFixed(1)}% ${change >= 0 ? 'más' : 'menos'} que el período anterior</span>
            `;
        } else {
            bonusTrendEl.innerHTML = '<span class="trend-icon">→</span> <span class="trend-text">Sin datos previos</span>';
        }
    }
    
    // Renderizar gráfico de bonos
    function renderBonusChart(history) {
        const ctx = document.getElementById('bonus-chart').getContext('2d');
        
        // Ordenar por fecha
        const sortedHistory = [...history].sort((a, b) => {
            return new Date(a.period) - new Date(b.period);
        });
        
        const labels = sortedHistory.map(item => formatPeriod(item.period));
        const bonusData = sortedHistory.map(item => item.bonus);
        const targetData = sortedHistory.map(item => item.target || 0);
        
        // Destruir gráfico anterior si existe
        if (bonusChart) {
            bonusChart.destroy();
        }
        
        // Crear nuevo gráfico
        bonusChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [
                    {
                        label: '% Asignación',
                        data: bonusData,
                        borderColor: '#024076',
                        backgroundColor: 'rgba(2, 64, 118, 0.1)',
                        borderWidth: 2,
                        tension: 0.3,
                        fill: true
                    },
                    {
                        label: 'Meta',
                        data: targetData,
                        borderColor: '#4CAF50',
                        borderWidth: 2,
                        borderDash: [5, 5],
                        pointRadius: 0
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: false
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                let label = context.dataset.label || '';
                                if (label) {
                                    label += ': ';
                                }
                                if (context.parsed.y !== null) {
                                    label += context.parsed.y + '%';
                                }
                                return label;
                            }
                        }
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        max: 120,
                        ticks: {
                            callback: function(value) {
                                return value + '%';
                            }
                        }
                    }
                }
            }
        });
    }
    
    // Renderizar tabla de bonos
    function renderBonusTable(history) {
        // Ordenar por fecha (más reciente primero)
        const sortedHistory = [...history].sort((a, b) => {
            return new Date(b.period) - new Date(a.period);
        });
        
        // Limpiar tabla
        bonusTableBody.innerHTML = '';
        
        // Llenar tabla
        sortedHistory.forEach(item => {
            const row = document.createElement('tr');
            
            // Determinar clase de estado según el bono
            let statusClass = '';
            if (item.bonus >= 100) statusClass = 'text-success';
            else if (item.bonus >= 80) statusClass = 'text-warning';
            else statusClass = 'text-danger';
            
            row.innerHTML = `
                <td>${formatPeriod(item.period)}</td>
                <td>${item.assignment || 'N/A'}</td>
                <td class="${statusClass}">${item.bonus.toFixed(2)}%</td>
                <td>${formatCurrency(calculateBonusAmount(item.bonus, item.salary || 10000))}</td>
                <td>
                    <button class="details-button" data-period="${item.period}">
                        Ver detalles
                    </button>
                </td>
            `;
            
            bonusTableBody.appendChild(row);
        });
        
        // Agregar event listeners a los botones de detalles
        document.querySelectorAll('.details-button').forEach(button => {
            button.addEventListener('click', (e) => {
                const period = e.target.getAttribute('data-period');
                showPeriodDetails(period);
            });
        });
    }
    
    // Mostrar detalles de un período específico
    function showPeriodDetails(period) {
        if (!currentAgentData) return;
        
        const periodData = currentAgentData.bonusHistory.find(item => item.period === period);
        if (!periodData) return;
        
        // Crear contenido del modal
        periodDetailsEl.innerHTML = `
            <h3>${formatPeriod(period)}</h3>
            <div class="detail-row">
                <span class="detail-label">Asignación:</span>
                <span class="detail-value">${periodData.assignment || 'N/A'}</span>
            </div>
            <div class="detail-row">
                <span class="detail-label">% Cumplimiento:</span>
                <span class="detail-value">${periodData.bonus.toFixed(2)}%</span>
            </div>
            <div class="detail-row">
                <span class="detail-label">Bono calculado:</span>
                <span class="detail-value">${formatCurrency(calculateBonusAmount(periodData.bonus, periodData.salary || 10000))}</span>
            </div>
            <div class="detail-row">
                <span class="detail-label">Meta:</span>
                <span class="detail-value">${periodData.target || 100}%</span>
            </div>
            <div class="detail-row">
                <span class="detail-label">Días trabajados:</span>
                <span class="detail-value">${periodData.daysWorked || 'N/A'}</span>
            </div>
            <div class="detail-notes">
                <h4>Notas:</h4>
                <p>${periodData.notes || 'Sin notas adicionales para este período.'}</p>
            </div>
        `;
        
        // Mostrar modal
        modal.style.display = 'flex';
        document.body.style.overflow = 'hidden'; // Prevenir scroll del body
    }
    
    // Cerrar modal
    function closeModal() {
        modal.style.display = 'none';
        document.body.style.overflow = 'auto'; // Restaurar scroll del body
    }
    
    // Exportar datos a CSV
    function exportToCsv() {
        if (!currentAgentData) return;
        
        const headers = ['Período', 'Asignación', '% Cumplimiento', 'Bono', 'Meta', 'Días trabajados'];
        const data = currentAgentData.bonusHistory.map(item => ({
            'Período': formatPeriod(item.period),
            'Asignación': item.assignment || 'N/A',
            '% Cumplimiento': item.bonus.toFixed(2) + '%',
            'Bono': formatCurrency(calculateBonusAmount(item.bonus, item.salary || 10000)),
            'Meta': (item.target || 100) + '%',
            'Días trabajados': item.daysWorked || 'N/A'
        }));
        
        // Crear contenido CSV
        let csvContent = headers.join(',') + '\n';
        
        data.forEach(row => {
            csvContent += Object.values(row).map(value => `"${value}"`).join(',') + '\n';
        });
        
        // Crear archivo y descargar
        const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.setAttribute('href', url);
        link.setAttribute('download', `bonos_${currentAgentData.employeeNumber}_${new Date().toISOString().slice(0, 10)}.csv`);
        link.style.visibility = 'hidden';
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    }
    
    // Funciones de utilidad
    function formatCurrency(amount) {
        return new Intl.NumberFormat('es-MX', {
            style: 'currency',
            currency: 'MXN',
            minimumFractionDigits: 2
        }).format(amount);
    }
    
    function formatPeriod(period) {
        if (!period) return 'N/A';
        
        // Asumimos que el período está en formato YYYY-MM
        const [year, month] = period.split('-');
        const monthNames = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'];
        
        return `${monthNames[parseInt(month) - 1]} ${year}`;
    }
    
    function calculateBonusAmount(percentage, baseSalary) {
        // Ejemplo: si el bono es del 100%, se paga el 10% del salario base
        const bonusRate = 0.10; // 10% del salario base por 100% de cumplimiento
        return (percentage / 100) * baseSalary * bonusRate;
    }
    
    // Función para cargar datos de ejemplo (simulando una API)
    function loadSampleData() {
        // Datos de ejemplo para simular la respuesta de una API
        allMonthsData = [
            // Datos para A-13 (ejemplo)
            {
                employeeNumber: 'A-13',
                name: 'NERI SALAZAR HECTOR RICARDO',
                supervisor: 'BAUTISTA MORALES MONICA',
                hireDate: '10/11/2014',
                campaign: 'ASIGNACION - VIAL',
                salary: 12000,
                bonusHistory: [
                    { period: '2025-01', assignment: 'ASIGNACION - VIAL', bonus: 78.50, target: 80, daysWorked: 22, notes: 'Cumplimiento por debajo de la meta' },
                    { period: '2025-02', assignment: 'ASIGNACION - VIAL', bonus: 85.20, target: 80, daysWorked: 20, notes: 'Buen desempeño' },
                    { period: '2025-03', assignment: 'ASIGNACION - VIAL', bonus: 92.75, target: 85, daysWorked: 21, notes: 'Excelente desempeño' },
                    { period: '2025-04', assignment: 'ASIGNACION - VIAL', bonus: 88.30, target: 85, daysWorked: 22, notes: 'Cumplimiento por encima de la meta' },
                    { period: '2025-05', assignment: 'ASIGNACION - VIAL', bonus: 95.50, target: 85, daysWorked: 20, notes: 'Desempeño destacado' },
                    { period: '2025-06', assignment: 'ASIGNACION - VIAL', bonus: 98.25, target: 90, daysWorked: 21, notes: 'Mejor desempeño del mes' },
                ]
            },
            // Agregar más agentes según sea necesario
        ];
    }
    
    // Función para encontrar datos de un agente por su número de empleado
    function findAgentData(employeeNumber) {
        // En un entorno real, esto sería una búsqueda en la base de datos
        const agent = allMonthsData.find(agent => 
            agent.employeeNumber.toLowerCase() === employeeNumber.toLowerCase()
        );
        
        if (!agent) return null;
        
        // Filtrar por rango de fechas si se especificó
        const fromDate = dateFromInput.value ? new Date(dateFromInput.value + '-01') : null;
        const toDate = dateToInput.value ? new Date(dateToInput.value + '-01') : null;
        
        const filteredAgent = { ...agent };
        
        if (fromDate || toDate) {
            filteredAgent.bonusHistory = agent.bonusHistory.filter(item => {
                const itemDate = new Date(item.period + '-01');
                return (!fromDate || itemDate >= fromDate) && 
                       (!toDate || itemDate <= toDate);
            });
        }
        
        return filteredAgent;
    }
    
    // Iniciar la aplicación
    init();
});

document.addEventListener('DOMContentLoaded', function() {
    // Elementos del DOM
    const searchBtn = document.getElementById('search-btn');
    const employeeNumberInput = document.getElementById('employee-number');
    const dateFromInput = document.getElementById('date-from');
    const dateToInput = document.getElementById('date-to');
    const agentInfoSection = document.getElementById('agent-info');
    const agentName = document.getElementById('agent-name');
    const agentId = document.getElementById('agent-id');
    const supervisor = document.getElementById('supervisor');
    const hiredDate = document.getElementById('hired-date');
    const avgBonus = document.getElementById('avg-bonus');
    const lastPeriodBonus = document.getElementById('last-period-bonus');
    const lastPeriod = document.getElementById('last-period');
    const bestBonus = document.getElementById('best-bonus');
    const bestPeriod = document.getElementById('best-period');
    const bonusTrend = document.getElementById('bonus-trend');
    const exportCsvBtn = document.getElementById('export-csv');
    const bonusTable = document.getElementById('bonus-table');
    const detailsModal = document.getElementById('details-modal');
    const modalContent = document.querySelector('.modal-content');
    const closeModal = document.querySelector('.close');
        </div>
    );
};

export default Reports;