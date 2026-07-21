// Initialize Map
var map = L.map('map').setView([13.0827, 80.2707], 12);

// Add OpenStreetMap tiles
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '© OpenStreetMap contributors',
    maxZoom: 19,
    minZoom: 10
}).addTo(map);

var markers = {};

// Fetch parking slots from API
function loadParkingSlots() {
    console.log('Loading parking slots...');
    fetch('/get_slots')
        .then(response => {
            console.log('/get_slots response status:', response.status);
            return response.json();
        })
        .then(slots => {
            console.log('Slots received:', slots.length, 'slots');
            console.log('First slot:', slots[0]);
            displaySlots(slots);
            addMarkersToMap(slots);
        })
        .catch(error => {
            console.error('Error loading slots:', error);
            document.getElementById('parkingList').innerHTML = 
                '<div class="error-message" style="margin: 20px!important;">Error loading parking slots. Please refresh.</div>';
        });
}

// Display slots in sidebar
function displaySlots(slots) {
    const slotsList = document.getElementById('parkingList');
    slotsList.innerHTML = '';

    if (slots.length === 0) {
        slotsList.innerHTML = '<div class="error-message" style="margin: 20px!important;">No parking slots available</div>';
        return;
    }

    slots.forEach(slot => {
        const slotDiv = document.createElement('div');
        slotDiv.className = 'booking-card';
        slotDiv.innerHTML = `
            <div class="booking-card-header">
                <h3>${slot.location}</h3>
            </div>
            <div class="booking-card-content">
                <p><strong>📍 Location:</strong> ${slot.location}</p>
                <p><strong>💰 Price:</strong> ₹${slot.price}/hour</p>
                <a href="/parking/${slot.id}" class="btn btn-primary btn-full" style="margin-top: 10px;">
                    View Details
                </a>
            </div>
        `;
        slotsList.appendChild(slotDiv);
    });
}

// Add markers to map
function addMarkersToMap(slots) {
    console.log('addMarkersToMap called with', slots.length, 'slots');
    
    // Clear existing markers
    Object.values(markers).forEach(marker => map.removeLayer(marker));
    markers = {};

    if (!slots || slots.length === 0) {
        console.warn('No slots provided to addMarkersToMap');
        return;
    }

    slots.forEach((slot, idx) => {
        try {
            console.log(`Slot ${idx}:`, slot.location, `lat=${slot.lat}, lng=${slot.lng}`);
            
            // Use Leaflet's default marker - it always works
            const marker = L.marker([slot.lat, slot.lng])
                .addTo(map)
                .bindPopup(`
                    <div style="text-align: center;">
                        <b>${slot.location}</b><br>
                        <span style="color: #e74c3c; font-weight: bold;">₹${slot.price}/hour</span><br>
                        <a href="/parking/${slot.id}" style="margin-top: 8px; padding: 6px 12px; background: #3498db; color: white; border: none; border-radius: 4px; cursor: pointer; text-decoration: none; display: inline-block;">
                            Book Now
                        </a>
                    </div>
                `);

            markers[slot.id] = marker;

            // Click marker to open details
            marker.on('click', function() {
                window.location.href = `/parking/${slot.id}`;
            });
        } catch (err) {
            console.error(`Error adding marker for slot ${idx}:`, err);
        }
    });
    
    console.log('Finished adding markers. Total markers:', Object.keys(markers).length);
}

// Load slots on page load
window.addEventListener('load', loadParkingSlots);

// Refresh slots every 30 seconds
setInterval(loadParkingSlots, 30000);

// Close sidebar button
const closeBtn = document.getElementById('closeSidebar');
if (closeBtn) {
    closeBtn.addEventListener('click', () => {
        document.querySelector('.parking-sidebar').style.display = 'none';
    });
}

