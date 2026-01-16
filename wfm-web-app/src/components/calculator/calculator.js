// File: /wfm-web-app/wfm-web-app/src/components/calculator/calculator.js

document.addEventListener('DOMContentLoaded', function () {
    const gastoTotalInput = document.getElementById('gastoTotal');
    const gastoPeajeInput = document.getElementById('gastoPeaje');
    const calculateButton = document.querySelector('.calculate-btn');
    const resultsContainer = document.getElementById('results-puntos');

    calculateButton.addEventListener('click', calcularBeneficios);

    function calcularBeneficios() {
        const gastoTotal = parseFloat(gastoTotalInput.value.replace(/,/g, '')) || 0;
        const gastoPeaje = parseFloat(gastoPeajeInput.value.replace(/,/g, '')) || 0;

        const puntosAcumulados = calcularPuntos(gastoTotal, gastoPeaje);
        mostrarResultados(puntosAcumulados);
    }

    function calcularPuntos(gastoTotal, gastoPeaje) {
        const porcentajePuntos = 0.02; // 2% de puntos por gasto total
        const puntosPorPeaje = 1; // 1 punto por cada peso en peaje
        const puntosTotal = (gastoTotal * porcentajePuntos) + (gastoPeaje * puntosPorPeaje);
        return puntosTotal;
    }

    function mostrarResultados(puntos) {
        resultsContainer.innerHTML = `<div class="result-value">${puntos.toFixed(2)} Puntos</div>`;
        resultsContainer.style.display = 'grid';
    }

    function formatInput(input) {
        const value = input.value.replace(/,/g, '');
        if (!isNaN(value) && value !== '') {
            input.value = Number(value).toLocaleString();
        }
    }

    // Expose formatInput function to global scope
    window.formatInput = formatInput;
});