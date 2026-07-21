// Booking Page JavaScript
// Handles location search, map navigation, and parking slot selection.

var map = null;
var markers = {};
var searchMarker = null;
var mapInitialized = false;
var refreshIntervalId = null;
var lastSearchCoords = null;
var lastSearchQuery = '';
var focusSlotId = null;
var allSlots = [];
var filteredSlots = [];
var activeSlotId = null;
var currentFilters = {
    maxPrice: 1000,
    parkingType: 'all',
    availability: 'all'
};

function initializeScrollReveal() {
    var searchSection = document.getElementById('searchSection');
    var revealItems = document.querySelectorAll('[data-reveal]');

    if (!revealItems.length) {
        return;
    }

    if (typeof window.IntersectionObserver !== 'function') {
        revealItems.forEach(function (item) {
            item.classList.add('is-visible');
        });
        return;
    }

    var observer = new IntersectionObserver(function (entries, activeObserver) {
        entries.forEach(function (entry) {
            if (!entry.isIntersecting) {
                return;
            }

            entry.target.classList.add('is-visible');
            activeObserver.unobserve(entry.target);
        });
    }, {
        root: searchSection || null,
        threshold: 0.18,
        rootMargin: '0px 0px -12% 0px'
    });

    revealItems.forEach(function (item) {
        observer.observe(item);
    });
}

function initializeSearchSectionScrollButtons() {
    var triggerButtons = document.querySelectorAll('[data-scroll-target]');

    triggerButtons.forEach(function (button) {
        button.addEventListener('click', function () {
            var targetId = button.getAttribute('data-scroll-target');
            if (!targetId) {
                return;
            }

            var target = document.getElementById(targetId);
            if (!target) {
                return;
            }

            target.scrollIntoView({
                behavior: 'smooth',
                block: 'start'
            });
        });
    });
}

function initializeMap() {
    if (mapInitialized) {
        return;
    }

    map = L.map('map').setView([13.0827, 80.2707], 12);

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© OpenStreetMap contributors',
        maxZoom: 19,
        minZoom: 10
    }).addTo(map);

    // Ensure default Leaflet marker assets resolve consistently.
    L.Icon.Default.mergeOptions({
        iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
        iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
        shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png'
    });

    mapInitialized = true;

    setTimeout(function () {
        map.invalidateSize();
    }, 100);
}

function showMapContainer() {
    var searchSection = document.getElementById('searchSection');
    var mapContainer = document.getElementById('mapContainer');
    var bookingContainer = document.querySelector('.book-parking-container');

    searchSection.style.display = 'none';
    mapContainer.style.display = 'flex';
    if (bookingContainer) {
        bookingContainer.classList.add('map-active');
    }

    initializeMap();

    setTimeout(function () {
        map.invalidateSize();
    }, 150);
}

function showSearchError(message) {
    var errorEl = document.getElementById('searchError');
    errorEl.textContent = message;
    errorEl.style.display = 'block';
}

function clearSearchError() {
    var errorEl = document.getElementById('searchError');
    errorEl.textContent = '';
    errorEl.style.display = 'none';
}

function showResolvedAddress(addressText) {
    var resolvedEl = document.getElementById('searchResolvedAddress');
    if (!resolvedEl) {
        return;
    }

    if (!addressText) {
        resolvedEl.textContent = '';
        resolvedEl.style.display = 'none';
        return;
    }

    resolvedEl.textContent = 'Detected location: ' + addressText;
    resolvedEl.style.display = 'block';
}

function escapeHtml(value) {
    return String(value || '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
}

var PARKING_TYPE_COLORS = {
    'Apartment': '#3498db',      // Blue
    'Hospital': '#e74c3c',       // Red
    'College': '#2ecc71',        // Green
    'Office': '#f39c12',         // Orange
    'Private Lot': '#9b59b6',    // Purple
    'Public': '#f1c40f',         // Yellow
    'Mall Parking': '#8b4513',   // Brown
    'Metro Parking': '#e91e63'   // Pink
};

function getMarkerIconByParkingType(parkingType) {
    var type = String(parkingType || 'Public').trim();
    var color = PARKING_TYPE_COLORS[type] || '#95a5a6';  // Gray as default
    
    // Create a map pin SVG icon
    var svgPinHtml = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="32" height="32" fill="' + color + '" stroke="white" stroke-width="1.5">' +
        '<path d="M12 2C7.58 2 4 5.58 4 10c0 5.25 8 13 8 13s8-7.75 8-13c0-4.42-3.58-8-8-8zm0 11c-1.66 0-3-1.34-3-3s1.34-3 3-3 3 1.34 3 3-1.34 3-3 3z"/>' +
        '</svg>';
    
    return L.divIcon({
        className: 'parkshare-slot-marker-icon',
        html: '<div style="display:flex;align-items:center;justify-content:center;width:32px;height:40px;">' + svgPinHtml + '</div>',
        iconSize: [32, 40],
        iconAnchor: [16, 40],
        popupAnchor: [0, -40]
    });
}

function getMarkerIconByAvailability(availabilityStatus) {
    var status = String(availabilityStatus || 'available').toLowerCase();
    var color = '#2ecc71';

    if (status === 'limited') {
        color = '#f1c40f';
    } else if (status === 'fully_booked') {
        color = '#e74c3c';
    }

    return L.divIcon({
        className: 'parkshare-slot-marker-icon',
        html: '<span style="display:inline-block;width:16px;height:16px;border-radius:50%;background:' + color + ';border:2px solid #ffffff;box-shadow:0 0 0 1px rgba(0,0,0,0.3);"></span>',
        iconSize: [16, 16],
        iconAnchor: [8, 8],
        popupAnchor: [0, -8]
    });
}

function formatAvailabilityStatus(status) {
    var normalized = String(status || 'available').toLowerCase();
    if (normalized === 'fully_booked') {
        return 'Fully Booked';
    }
    if (normalized === 'limited') {
        return 'Limited';
    }
    return 'Available';
}

function formatRating(avgRating, ratingCount) {
    if (!ratingCount || ratingCount <= 0) {
        return 'No ratings yet';
    }
    return '⭐ ' + Number(avgRating || 0).toFixed(1) + ' rating';
}

function calculateDistanceKm(lat1, lng1, lat2, lng2) {
    var toRad = function (deg) {
        return deg * (Math.PI / 180);
    };

    var earthRadiusKm = 6371;
    var deltaLat = toRad(lat2 - lat1);
    var deltaLng = toRad(lng2 - lng1);
    var a = Math.sin(deltaLat / 2) * Math.sin(deltaLat / 2) +
        Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) *
        Math.sin(deltaLng / 2) * Math.sin(deltaLng / 2);
    var c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
    return earthRadiusKm * c;
}

function isLikelyWaterCoordinate(lat, lng) {
    if (typeof lat !== 'number' || typeof lng !== 'number') {
        return true;
    }

    if (!(lat >= 6 && lat <= 38 && lng >= 68 && lng <= 98)) {
        return true;
    }

    // Conservative Chennai coast rule to avoid sea markers.
    if (lat >= 12.6 && lat <= 13.35 && lng >= 80.34) {
        return true;
    }

    return false;
}

async function geocodeLocation(locationQuery) {
    var url = 'https://nominatim.openstreetmap.org/search?q=' + encodeURIComponent(locationQuery) + '&format=json&limit=1';
    var response = await fetch(url, {
        headers: {
            'Accept': 'application/json'
        }
    });

    if (!response.ok) {
        throw new Error('Location search failed');
    }

    var result = await response.json();

    if (!Array.isArray(result) || result.length === 0) {
        alert('Location not found');
        throw new Error('Location not found');
    }

    var lat = parseFloat(result[0].lat);
    var lon = parseFloat(result[0].lon);

    if (!Number.isFinite(lat) || !Number.isFinite(lon)) {
        throw new Error('Invalid location coordinates');
    }

    console.log(lat, lon);

    return {
        lat: lat,
        lng: lon,
        displayName: result[0].display_name || locationQuery
    };
}

function updateSearchMarker(lat, lon) {
    var latitude = parseFloat(lat);
    var longitude = parseFloat(lon);

    if (!Number.isFinite(latitude) || !Number.isFinite(longitude)) {
        return;
    }

    if (searchMarker) {
        map.removeLayer(searchMarker);
    }

    searchMarker = L.marker([latitude, longitude]).addTo(map)
        .bindPopup('Selected Location')
        .openPopup();
}

async function loadParkingSlots(centerLat, centerLng, searchQuery) {
    try {
        var response = await fetch('/get_slots');
        if (!response.ok) {
            throw new Error('Failed to load parking slots');
        }

        var slots = await response.json();
        console.log(slots);
        var nearbySlots = slots
            .filter(function (slot) {
                return Number.isFinite(Number(slot.lat)) && Number.isFinite(Number(slot.lng));
            })
            .map(function (slot) {
                var distance = calculateDistanceKm(centerLat, centerLng, Number(slot.lat), Number(slot.lng));
                return Object.assign({}, slot, { distanceKm: distance });
            })
            .sort(function (a, b) {
                return a.distanceKm - b.distanceKm;
            });

        var recommendedSlotIds = new Set(
            nearbySlots
                .filter(function (slot) {
                    return String(slot.availability_status || 'available') !== 'fully_booked';
                })
                .slice(0, 3)
                .map(function (slot) {
                    return Number(slot.id);
                })
        );

        nearbySlots = nearbySlots.map(function (slot) {
            return Object.assign({}, slot, {
                isRecommended: recommendedSlotIds.has(Number(slot.id))
            });
        });

        console.log('[booking-map] search="' + (searchQuery || '') + '" totalSlots=' + slots.length + ' renderedSlots=' + nearbySlots.length);

        allSlots = nearbySlots;
        initializeFilterControls(nearbySlots);
        applyFiltersAndRender();
    } catch (error) {
        console.error('Error loading slots:', error);
        document.getElementById('parkingList').innerHTML =
            '<div class="error-message" style="margin: 20px;">Error loading parking slots. Please refresh.</div>';
    }
}

function initializeFilterControls(slots) {
    var priceRange = document.getElementById('priceRange');
    var priceRangeValue = document.getElementById('priceRangeValue');
    var parkingTypeFilter = document.getElementById('parkingTypeFilter');

    if (!priceRange) {
        return;
    }

    var maxPrice = slots.reduce(function (maxValue, slot) {
        var value = Number(slot.price) || 0;
        return value > maxValue ? value : maxValue;
    }, 0);

    var sanitizedMax = Math.max(100, Math.ceil(maxPrice / 10) * 10);
    priceRange.max = String(sanitizedMax);

    if (Number(currentFilters.maxPrice) > sanitizedMax || Number(currentFilters.maxPrice) <= 0) {
        currentFilters.maxPrice = sanitizedMax;
    }

    priceRange.value = String(currentFilters.maxPrice);
    if (priceRangeValue) {
        priceRangeValue.textContent = 'Up to ₹' + currentFilters.maxPrice;
    }

    var parkingTypes = Array.from(new Set(slots.map(function (slot) {
        return String(slot.parking_type || 'Parking').trim();
    }).filter(Boolean))).sort();

    if (parkingTypeFilter) {
        var existingOptions = Array.from(parkingTypeFilter.options).map(function (option) {
            return option.value;
        });

        parkingTypes.forEach(function (type) {
            if (existingOptions.indexOf(type) !== -1) {
                return;
            }

            var option = document.createElement('option');
            option.value = type;
            option.textContent = type;
            parkingTypeFilter.appendChild(option);
        });
    }

    renderParkingTypeLegend(parkingTypes);
}

function renderParkingTypeLegend(parkingTypes) {
    var legendContainer = document.getElementById('parkingTypeLegendItems');
    if (!legendContainer) {
        return;
    }

    legendContainer.innerHTML = '';

    parkingTypes.forEach(function (type) {
        var color = PARKING_TYPE_COLORS[type] || '#95a5a6';
        var item = document.createElement('span');
        item.innerHTML = '<span class="legend-dot" style="background:' + color + ';"></span>' + escapeHtml(type);
        legendContainer.appendChild(item);
    });
}

function readFiltersFromUi() {
    var priceRange = document.getElementById('priceRange');
    var parkingTypeFilter = document.getElementById('parkingTypeFilter');
    var availabilityFilter = document.getElementById('availabilityFilter');

    currentFilters.maxPrice = Number(priceRange && priceRange.value ? priceRange.value : currentFilters.maxPrice);
    currentFilters.parkingType = parkingTypeFilter ? parkingTypeFilter.value : 'all';
    currentFilters.availability = availabilityFilter ? availabilityFilter.value : 'all';

    var priceRangeValue = document.getElementById('priceRangeValue');
    if (priceRangeValue) {
        priceRangeValue.textContent = 'Up to ₹' + currentFilters.maxPrice;
    }
}

function applyFiltersAndRender() {
    readFiltersFromUi();

    filteredSlots = allSlots.filter(function (slot) {
        var price = Number(slot.price) || 0;
        var type = String(slot.parking_type || '').trim();
        var availability = String(slot.availability_status || 'available').toLowerCase();

        var matchesPrice = price <= currentFilters.maxPrice;
        var matchesType = currentFilters.parkingType === 'all' || type === currentFilters.parkingType;
        var matchesAvailability = currentFilters.availability === 'all' || availability === currentFilters.availability;

        return matchesPrice && matchesType && matchesAvailability;
    });

    displaySlots(filteredSlots);
    addMarkersToMap(filteredSlots);
}

function focusSlotOnMap(slotId, shouldOpenPopup) {
    var numericSlotId = Number(slotId);
    var marker = markers[numericSlotId];
    if (!marker) {
        return;
    }

    activeSlotId = numericSlotId;
    map.panTo(marker.getLatLng(), { animate: true, duration: 0.55 });

    Object.keys(markers).forEach(function (key) {
        var markerElement = markers[key] && markers[key].getElement ? markers[key].getElement() : null;
        if (!markerElement) {
            return;
        }
        markerElement.classList.remove('marker-focused');
    });

    var focusedElement = marker.getElement();
    if (focusedElement) {
        focusedElement.classList.add('marker-focused');
    }

    var cards = document.querySelectorAll('.booking-card');
    cards.forEach(function (card) {
        card.classList.toggle('is-active', Number(card.dataset.slotId) === numericSlotId);
    });

    if (shouldOpenPopup) {
        marker.openPopup();
    }
}

function displaySlots(slots) {
    if (!slots || slots.length === 0) {
        return;
    }
}

function addMarkersToMap(slots) {
    Object.values(markers).forEach(function (marker) {
        map.removeLayer(marker);
    });
    markers = {};
    var markerLatLngs = [];

    for (var i = 0; i < slots.length; i += 1) {
        var slot = slots[i];
        if (!Number.isFinite(Number(slot.lat)) || !Number.isFinite(Number(slot.lng))) {
            continue;
        }
        var markerLat = Number(slot.lat);
        var markerLng = Number(slot.lng);
        var icon = getMarkerIconByParkingType(slot.parking_type);
        var availabilityStatusLabel = formatAvailabilityStatus(slot.availability_status);
        var availabilityColor = '#2ecc71';
        if (String(slot.availability_status) === 'limited') {
            availabilityColor = '#d4a100';
        } else if (String(slot.availability_status) === 'fully_booked') {
            availabilityColor = '#e74c3c';
        }
        var canBook = String(slot.availability_status) !== 'fully_booked';
        var bookButtonHtml = canBook
            ? '<a href="/parking/' + slot.id + '" class="custom-popup-btn primary">Book</a>'
            : '<span class="custom-popup-btn secondary" style="cursor: not-allowed;">Fully Booked</span>';

        var popupHtml =
            '<div class="custom-popup-container">' +
                '<div class="custom-popup-header">' +
                    '<h3>' + escapeHtml(slot.name || slot.location) + '</h3>' +
                '</div>' +
                '<div class="custom-popup-body">' +
                    '<p><strong>Type</strong><span>' + escapeHtml(slot.parking_type || 'Parking') + '</span></p>' +
                    '<p><strong>Address</strong><span>' + escapeHtml(slot.full_address || slot.location) + '</span></p>' +
                    '<p><strong>Distance</strong><span>' + Number(slot.distanceKm || 0).toFixed(1) + ' km</span></p>' +
                    '<p><strong>Status</strong><span class="badge" style="background-color: ' + availabilityColor + '1A; color:' + availabilityColor + ';">' + escapeHtml(availabilityStatusLabel) + '</span></p>' +
                    '<p><strong>Price</strong><span class="custom-popup-price">₹' + escapeHtml(slot.price) + '/hour</span></p>' +
                '</div>' +
                '<div class="custom-popup-actions">' + bookButtonHtml + '</div>' +
            '</div>';

        var marker = L.marker([markerLat, markerLng], { icon: icon })
            .addTo(map)
            .bindPopup(popupHtml, {
                className: 'parkshare-popup',
                maxWidth: 320,
                minWidth: 250
            });

        (function (currentMarker, currentSlotId) {
            currentMarker.on('mouseover', function () {
                var markerElement = currentMarker.getElement();
                if (markerElement) {
                    markerElement.classList.add('marker-hovered');
                }
            });

            currentMarker.on('mouseout', function () {
                var markerElement = currentMarker.getElement();
                if (markerElement) {
                    markerElement.classList.remove('marker-hovered');
                }
            });

            currentMarker.on('click', function () {
                focusSlotOnMap(currentSlotId, false);
            });
        })(marker, slot.id);

        markers[slot.id] = marker;
        markerLatLngs.push([markerLat, markerLng]);
    }

    if (markerLatLngs.length > 1) {
        map.fitBounds(markerLatLngs, { padding: [30, 30], maxZoom: 12 });
    }

    if (focusSlotId && markers[focusSlotId]) {
        focusSlotOnMap(focusSlotId, true);
        focusSlotId = null;
    } else if (activeSlotId && markers[activeSlotId]) {
        focusSlotOnMap(activeSlotId, false);
    }
}

function startAutoRefresh() {
    if (refreshIntervalId) {
        return;
    }

    refreshIntervalId = setInterval(function () {
        if (lastSearchCoords) {
            loadParkingSlots(lastSearchCoords.lat, lastSearchCoords.lng, lastSearchQuery);
        }
    }, 30000);
}

async function performLocationSearch() {
    var input = document.getElementById('locationInput');
    var searchBtn = document.getElementById('searchBtn');
    var locationQuery = (input.value || '').trim();

    clearSearchError();
    showResolvedAddress('');

    if (!locationQuery) {
        showSearchError('Please enter a location to search.');
        return;
    }

    var originalBtnText = searchBtn.textContent;
    searchBtn.disabled = true;
    searchBtn.textContent = 'Searching...';

    try {
        var coords = await geocodeLocation(locationQuery);
        lastSearchCoords = coords;
        lastSearchQuery = locationQuery;
        showResolvedAddress(coords.displayName);

        showMapContainer();
        map.setView([coords.lat, coords.lng], 14);
        updateSearchMarker(coords.lat, coords.lng);

        await loadParkingSlots(coords.lat, coords.lng, locationQuery);
        startAutoRefresh();
    } catch (error) {
        if (error.message === 'Location not found') {
            showSearchError('Location not found. Try another place name.');
        } else {
            showSearchError('Unable to search location right now. Please try again.');
        }
    } finally {
        searchBtn.disabled = false;
        searchBtn.textContent = originalBtnText;
    }
}

document.addEventListener('DOMContentLoaded', function () {
    var searchBtn = document.getElementById('searchBtn');
    var locationInput = document.getElementById('locationInput');
    var priceRange = document.getElementById('priceRange');
    var parkingTypeFilter = document.getElementById('parkingTypeFilter');
    var availabilityFilter = document.getElementById('availabilityFilter');

    initializeScrollReveal();
    initializeSearchSectionScrollButtons();

    if (searchBtn) {
        searchBtn.addEventListener('click', performLocationSearch);
    }

    if (locationInput) {
        locationInput.addEventListener('keydown', function (event) {
            if (event.key === 'Enter') {
                event.preventDefault();
                performLocationSearch();
            }
        });
    }

    [priceRange, parkingTypeFilter, availabilityFilter].forEach(function (filterControl) {
        if (!filterControl) {
            return;
        }

        filterControl.addEventListener('input', applyFiltersAndRender);
        filterControl.addEventListener('change', applyFiltersAndRender);
    });

    var queryParams = new URLSearchParams(window.location.search);
    var slotId = queryParams.get('slot_id');
    if (slotId) {
        fetch('/get_slot/' + slotId)
            .then(function (response) { return response.json(); })
            .then(async function (slot) {
                if (!slot || !slot.lat || !slot.lng) {
                    return;
                }

                focusSlotId = parseInt(slotId, 10);
                lastSearchCoords = { lat: slot.lat, lng: slot.lng };
                lastSearchQuery = slot.area || slot.location || '';
                showMapContainer();
                map.setView([slot.lat, slot.lng], 15);
                await loadParkingSlots(slot.lat, slot.lng, lastSearchQuery);
                startAutoRefresh();
            })
            .catch(function () {
                // Ignore deep-link errors and keep default page behavior.
            });
    }
});
