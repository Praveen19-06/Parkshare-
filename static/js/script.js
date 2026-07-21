// Utility Functions for ParkShare+

function formatDateTime(dateTimeString) {
	const date = new Date(dateTimeString);
	return date.toLocaleDateString() + ' ' + date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

function formatCurrency(amount) {
	return '₹' + parseFloat(amount).toFixed(2);
}

function calculateDuration(startTime, endTime) {
	const start = new Date(startTime);
	const end = new Date(endTime);
	const durationMs = end - start;
	const durationHours = durationMs / (1000 * 60 * 60);
	return Math.max(durationHours, 0.5);
}

function showNotification(message, type = 'info', duration = 3000) {
	const notification = document.createElement('div');
	const bgColor = type === 'success' ? '#27ae60' : type === 'error' ? '#e74c3c' : '#3498db';

	notification.style.cssText = `
		position: fixed;
		top: 20px;
		right: 20px;
		padding: 16px 24px;
		background: ${bgColor};
		color: white;
		border-radius: 6px;
		box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
		z-index: 9999;
		font-weight: 500;
		animation: slideIn 0.3s ease-out;
	`;
	notification.textContent = message;
	document.body.appendChild(notification);

	setTimeout(() => {
		notification.style.animation = 'slideOut 0.3s ease-out';
		setTimeout(() => notification.remove(), 300);
	}, duration);
}

const styleSheet = document.createElement('style');
styleSheet.textContent = `
	@keyframes slideIn {
		from { transform: translateX(400px); opacity: 0; }
		to { transform: translateX(0); opacity: 1; }
	}
	@keyframes slideOut {
		from { transform: translateX(0); opacity: 1; }
		to { transform: translateX(400px); opacity: 0; }
	}
`;
document.head.appendChild(styleSheet);

function apiCall(endpoint, method = 'GET', data = null) {
	const options = {
		method: method,
		headers: { 'Content-Type': 'application/json' }
	};

	if (data) {
		options.body = JSON.stringify(data);
	}

	return fetch(endpoint, options)
		.then(response => {
			if (!response.ok) {
				throw new Error(`HTTP error! status: ${response.status}`);
			}
			return response.json();
		})
		.catch(error => {
			console.error('API Error:', error);
			throw error;
		});
}

function onDocumentReady(callback) {
	if (document.readyState === 'loading') {
		document.addEventListener('DOMContentLoaded', callback);
	} else {
		callback();
	}
}

function initializeTooltips() {
	if (typeof bootstrap !== 'undefined' && bootstrap.Tooltip) {
		document.querySelectorAll('[data-bs-toggle="tooltip"]').forEach(el => {
			new bootstrap.Tooltip(el);
		});
	}
}

function handleLogout() {
	const logoutBtn = document.querySelector('a[href="/logout"]');
	if (logoutBtn) {
		logoutBtn.addEventListener('click', function(e) {
			if (!confirm('Are you sure you want to logout?')) {
				e.preventDefault();
			}
		});
	}
}

onDocumentReady(() => {
	handleLogout();
	initializeTooltips();
});
