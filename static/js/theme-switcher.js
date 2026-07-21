// Theme Switcher for ParkShare+
// Manages light and dark theme toggling with localStorage persistence

(function() {
    'use strict';

    // Get theme from localStorage or default to light
    const getTheme = () => {
        return localStorage.getItem('parkshare-theme') || 'light';
    };

    // Save theme to localStorage
    const saveTheme = (theme) => {
        localStorage.setItem('parkshare-theme', theme);
    };

    // Apply theme to document
    const applyTheme = (theme) => {
        document.documentElement.setAttribute('data-theme', theme);
        
        // Update toggle button icon
        const themeToggle = document.getElementById('themeToggle');
        if (themeToggle) {
            const icon = themeToggle.querySelector('.theme-icon');
            if (icon) {
                icon.textContent = theme === 'dark' ? '☀️' : '🌙';
            }
            themeToggle.setAttribute('aria-label', `Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`);
        }
    };

    // Toggle between light and dark theme
    const toggleTheme = () => {
        const currentTheme = getTheme();
        const newTheme = currentTheme === 'light' ? 'dark' : 'light';
        saveTheme(newTheme);
        applyTheme(newTheme);
    };

    // Initialize theme on page load
    const initTheme = () => {
        const savedTheme = getTheme();
        applyTheme(savedTheme);
    };

    // Setup event listeners
    const setupEventListeners = () => {
        const themeToggle = document.getElementById('themeToggle');
        if (themeToggle) {
            themeToggle.addEventListener('click', toggleTheme);
        }
    };

    // Initialize when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => {
            initTheme();
            setupEventListeners();
        });
    } else {
        initTheme();
        setupEventListeners();
    }

    // Apply theme immediately to prevent flash
    initTheme();
})();
