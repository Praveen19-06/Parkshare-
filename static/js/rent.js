// Rent Parking Page JavaScript

// Initialize Map for location selection
var map = L.map('map').setView([13.0827, 80.2707], 12);

// Add OpenStreetMap tiles
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '© OpenStreetMap contributors',
    maxZoom: 19,
    minZoom: 10
}).addTo(map);

var selectedMarker = null;
var selectedLat = null;
var selectedLng = null;
var lastGeocodeQuery = '';

function formatDateTime12h(dateValue) {
    if (!dateValue) {
        return 'Not selected';
    }

    var date = new Date(dateValue);
    if (Number.isNaN(date.getTime())) {
        return 'Not selected';
    }

    return date.toLocaleString('en-US', {
        year: 'numeric',
        month: 'short',
        day: '2-digit',
        hour: 'numeric',
        minute: '2-digit',
        hour12: true
    });
}

function updateSelectedCoordinates(lat, lng, sourceLabel) {
    selectedLat = lat;
    selectedLng = lng;

    if (selectedMarker) {
        map.removeLayer(selectedMarker);
    }

    selectedMarker = L.marker([lat, lng], {
        icon: L.icon({
            iconUrl: 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-red.png',
            shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/0.7.7/images/marker-shadow.png',
            iconSize: [25, 41],
            iconAnchor: [12, 41],
            popupAnchor: [1, -34],
            shadowSize: [41, 41]
        })
    }).addTo(map).bindPopup(sourceLabel || 'Selected Location');

    selectedMarker.openPopup();

    document.getElementById('latitude').value = selectedLat.toFixed(8);
    document.getElementById('longitude').value = selectedLng.toFixed(8);
    document.getElementById('latDisplay').textContent = selectedLat.toFixed(8);
    document.getElementById('lngDisplay').textContent = selectedLng.toFixed(8);
}

function setLocateButtonLoading(isLoading) {
    var locateButton = document.getElementById('locateAddressBtn');
    if (!locateButton) {
        return;
    }

    if (isLoading) {
        if (!locateButton.dataset.originalText) {
            locateButton.dataset.originalText = locateButton.textContent;
        }
        locateButton.disabled = true;
        locateButton.innerHTML = '<span class="inline-spinner" aria-hidden="true"></span> Locating...';
        return;
    }

    locateButton.disabled = false;
    locateButton.innerHTML = locateButton.dataset.originalText || 'Locate Address on Map';
}

async function geocodeAddressQuery(queryText) {
    var url = '/geocode?query=' + encodeURIComponent(queryText);
    var response = await fetch(url, {
        headers: {
            'Accept': 'application/json'
        }
    });

    if (!response.ok) {
        var errorPayload = await response.json().catch(function () { return {}; });
        throw new Error(errorPayload.error || 'Unable to geocode location');
    }

    var result = await response.json();

    return {
        lat: parseFloat(result.lat),
        lng: parseFloat(result.lng)
    };
}

function buildAddressQuery() {
    var parkingName = (document.getElementById('parkingName').value || '').trim();
    var apartmentName = (document.getElementById('apartmentName').value || '').trim();
    var address = (document.getElementById('address').value || '').trim();
    var area = (document.getElementById('area').value || '').trim();
    var city = (document.getElementById('city').value || '').trim();

    // Prefer precise address, then progressively fall back to broader location hints.
    var exactParts = [address, area, city].filter(function (part) { return part.length > 0; });
    if (exactParts.length >= 2) {
        return exactParts.join(', ');
    }

    var fallbackParts = [apartmentName || parkingName, address, area, city].filter(function (part) {
        return part.length > 0;
    });
    return fallbackParts.join(', ');
}

function uniqueNonEmptyParts(parts) {
    var seen = {};
    var cleaned = [];

    parts.forEach(function (part) {
        var value = String(part || '').trim();
        if (!value) {
            return;
        }

        var key = value.toLowerCase();
        if (seen[key]) {
            return;
        }

        seen[key] = true;
        cleaned.push(value);
    });

    return cleaned;
}

function buildAddressQueryCandidates() {
    var parkingName = (document.getElementById('parkingName').value || '').trim();
    var apartmentName = (document.getElementById('apartmentName').value || '').trim();
    var address = (document.getElementById('address').value || '').trim();
    var area = (document.getElementById('area').value || '').trim();
    var city = (document.getElementById('city').value || '').trim() || 'Chennai';

    var candidates = [
        uniqueNonEmptyParts([address, area, city]).join(', '),
        uniqueNonEmptyParts([area, city]).join(', '),
        uniqueNonEmptyParts([address, city]).join(', '),
        uniqueNonEmptyParts([apartmentName, address, area, city]).join(', '),
        uniqueNonEmptyParts([parkingName, address, area, city]).join(', '),
        uniqueNonEmptyParts([address]).join(', '),
        uniqueNonEmptyParts([area]).join(', ')
    ].filter(function (q) {
        return q.length >= 3;
    });

    var uniqueCandidates = [];
    var seen = {};
    candidates.forEach(function (candidate) {
        var key = candidate.toLowerCase();
        if (seen[key]) {
            return;
        }
        seen[key] = true;
        uniqueCandidates.push(candidate);
    });

    return uniqueCandidates;
}

async function geocodeWithFallbackCandidates() {
    var candidates = buildAddressQueryCandidates();
    var lastError = null;

    for (var i = 0; i < candidates.length; i += 1) {
        try {
            var query = candidates[i];
            var coords = await geocodeAddressQuery(query);
            return {
                query: query,
                coords: coords
            };
        } catch (error) {
            lastError = error;
        }
    }

    throw lastError || new Error('Unable to geocode location');
}

async function locateTypedAddress() {
    var geoStatus = document.getElementById('geoStatus');
    var query = buildAddressQuery();

    if (!query || query.length < 3) {
        if (geoStatus) {
            geoStatus.textContent = 'Please enter a fuller address to locate';
        }
        return false;
    }

    try {
        setLocateButtonLoading(true);

        if (geoStatus) {
            geoStatus.textContent = 'Locating address...';
        }

        var geocodeResult = await geocodeWithFallbackCandidates();
        lastGeocodeQuery = geocodeResult.query;
        map.setView([geocodeResult.coords.lat, geocodeResult.coords.lng], 15);
        updateSelectedCoordinates(geocodeResult.coords.lat, geocodeResult.coords.lng, 'Located Address');

        if (geoStatus) {
            geoStatus.textContent = 'Address located on map';
        }
        return true;
    } catch (error) {
        if (geoStatus) {
            geoStatus.textContent = 'Could not locate this address. Please refine the address and try again.';
        }
        return false;
    } finally {
        setLocateButtonLoading(false);
    }
}

function setupDateTimePickers() {
    if (typeof flatpickr === 'undefined') {
        return;
    }

    var fromDisplay = document.getElementById('availableFromDisplay');
    var toDisplay = document.getElementById('availableToDisplay');

    var fromPicker = flatpickr('#availableFrom', {
        enableTime: true,
        time_24hr: false,
        dateFormat: 'Y-m-d\\TH:i',
        altInput: true,
        altFormat: 'd M Y, h:i K',
        onChange: function (selectedDates, dateStr) {
            if (fromDisplay) {
                fromDisplay.textContent = 'Selected: ' + formatDateTime12h(dateStr);
            }
        }
    });

    var toPicker = flatpickr('#availableTo', {
        enableTime: true,
        time_24hr: false,
        dateFormat: 'Y-m-d\\TH:i',
        altInput: true,
        altFormat: 'd M Y, h:i K',
        onChange: function (selectedDates, dateStr) {
            if (toDisplay) {
                toDisplay.textContent = 'Selected: ' + formatDateTime12h(dateStr);
            }
        }
    });

    return { fromPicker: fromPicker, toPicker: toPicker };
}

// Handle map clicks to select location
map.on('click', function(e) {
    updateSelectedCoordinates(e.latlng.lat, e.latlng.lng, 'Selected Location');

    var geoStatus = document.getElementById('geoStatus');
    if (geoStatus) {
        geoStatus.textContent = 'Location selected manually on map';
    }
});

// Set default times
window.addEventListener('DOMContentLoaded', function() {
    setupDateTimePickers();
    var locateAddressBtn = document.getElementById('locateAddressBtn');

    const now = new Date();
    const tomorrow = new Date(now.getTime() + 24 * 60 * 60 * 1000);

    var defaultFrom = now.toISOString().slice(0, 16);
    var defaultTo = tomorrow.toISOString().slice(0, 16);

    document.getElementById('availableFrom').value = defaultFrom;
    document.getElementById('availableTo').value = defaultTo;

    var fromDisplay = document.getElementById('availableFromDisplay');
    var toDisplay = document.getElementById('availableToDisplay');
    if (fromDisplay) {
        fromDisplay.textContent = 'Selected: ' + formatDateTime12h(defaultFrom);
    }
    if (toDisplay) {
        toDisplay.textContent = 'Selected: ' + formatDateTime12h(defaultTo);
    }

    if (locateAddressBtn) {
        locateAddressBtn.addEventListener('click', locateTypedAddress);
    }

    ['parkingName', 'apartmentName', 'address', 'area', 'city'].forEach(function (fieldId) {
        var field = document.getElementById(fieldId);
        if (!field) {
            return;
        }

        field.addEventListener('input', function () {
            lastGeocodeQuery = '';
        });
    });
});

// Form submission
document.getElementById('rentForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const parkingName = document.getElementById('parkingName').value.trim();
    const parkingType = document.getElementById('parkingType').value;
    const apartmentName = document.getElementById('apartmentName').value.trim();
    const address = document.getElementById('address').value.trim();
    const area = document.getElementById('area').value.trim();
    const city = document.getElementById('city').value.trim();
    const price = document.getElementById('price').value;
    const availableFrom = document.getElementById('availableFrom').value;
    const availableTo = document.getElementById('availableTo').value;
    const latitude = document.getElementById('latitude').value;
    const longitude = document.getElementById('longitude').value;
    const errorDiv = document.getElementById('errorMessage');
    const successDiv = document.getElementById('successMessage');
    
    // Clear messages
    errorDiv.style.display = 'none';
    successDiv.style.display = 'none';
    
    // Validation
    if (!parkingName || !parkingType || !address || !area || !city || !price || !availableFrom || !availableTo) {
        errorDiv.textContent = 'Please fill in all required fields';
        errorDiv.style.display = 'block';
        return;
    }
    
    if (!latitude || !longitude) {
        errorDiv.textContent = 'Click "Locate Address on Map" after typing address, or click map to select location';
        errorDiv.style.display = 'block';
        return;
    }

    const finalLatitude = document.getElementById('latitude').value;
    const finalLongitude = document.getElementById('longitude').value;
    
    if (parseFloat(price) <= 0) {
        errorDiv.textContent = 'Price must be greater than 0';
        errorDiv.style.display = 'block';
        return;
    }
    
    const startDateTime = new Date(availableFrom);
    const endDateTime = new Date(availableTo);
    
    if (endDateTime <= startDateTime) {
        errorDiv.textContent = 'Available until must be after available from';
        errorDiv.style.display = 'block';
        return;
    }
    
    // Build location string
    const location = apartmentName ? `${apartmentName}, ${area}` : `${parkingName}, ${area}`;
    
    try {
        const response = await fetch('/rent-parking', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                name: parkingName,
                parking_type: parkingType,
                apartment_name: apartmentName,
                address: address,
                area: area,
                city: city,
                location: location,
                price_per_hour: parseFloat(price),
                available_from: availableFrom,
                available_to: availableTo,
                latitude: parseFloat(finalLatitude),
                longitude: parseFloat(finalLongitude)
            })
        });
        
        if (response.ok) {
            const data = await response.json();
            successDiv.textContent = '✅ Parking space listed successfully! Redirecting to dashboard...';
            successDiv.style.display = 'block';
            
            setTimeout(() => {
                window.location.href = '/dashboard';
            }, 2000);
        } else {
            const error = await response.json();
            errorDiv.textContent = error.error || 'Failed to list parking space';
            errorDiv.style.display = 'block';
        }
    } catch (error) {
        errorDiv.textContent = 'An error occurred. Please try again.';
        errorDiv.style.display = 'block';
    }
});
