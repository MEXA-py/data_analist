// This file contains the global JavaScript functionality for the web application, handling events and interactions across different components.

document.addEventListener('DOMContentLoaded', function() {
    // Initialize components or add event listeners here

    // Example: Event listener for a button click
    const calculateButton = document.querySelector('.calculate-btn');
    if (calculateButton) {
        calculateButton.addEventListener('click', function() {
            // Call the calculator function or any other functionality
            calcularBeneficios();
        });
    }

    // Additional global functions can be added here
});