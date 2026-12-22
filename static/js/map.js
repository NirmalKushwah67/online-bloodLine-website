/**
 * Interactive OpenStreetMap Leaflet implementation
 */
function initBloodFinderMap(containerId, options = {}) {
    const mapElement = document.getElementById(containerId);
    if (!mapElement || typeof L === 'undefined') return;

    // Target Malwa-Nimar region coordinates:
    // Indore, Khargone, Mhow (Dr. Ambedkar Nagar), Pithampur, Dewas, Ujjain, Dhar
    const TARGET_CITY_COORDS = [
        [22.7196, 75.8577], // Indore
        [21.8235, 75.6102], // Khargone
        [22.5524, 75.7565], // Mhow (Dr. Ambedkar Nagar)
        [22.6133, 75.6807], // Pithampur
        [22.9676, 76.0534], // Dewas
        [23.1765, 75.7885], // Ujjain
        [22.6013, 75.3025], // Dhar
    ];

    // Default center (Indore & nearby Malwa-Nimar cities)
    const defaultLat = options.lat || 22.7196;
    const defaultLng = options.lng || 75.8577;
    const defaultZoom = options.zoom || 9;

    const map = L.map(containerId).setView([defaultLat, defaultLng], defaultZoom);
    const regionBounds = L.latLngBounds(TARGET_CITY_COORDS);
    map.fitBounds(regionBounds, { padding: [30, 30] });

    // OpenStreetMap Tile Layer
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    }).addTo(map);

    // Custom Icon helper
    const createCustomIcon = (color = '#c62828') => {
        return L.divIcon({
            className: 'custom-leaflet-marker',
            html: `<div style="background-color: ${color}; width: 24px; height: 24px; border-radius: 50%; border: 3px solid white; box-shadow: 0 2px 5px rgba(0,0,0,0.3); display: flex; align-items: center; justify-content: center; color: white; font-weight: bold; font-size: 11px;">&#x2665;</div>`,
            iconSize: [24, 24],
            iconAnchor: [12, 12]
        });
    };

    const escapeHtml = (value) => {
        if (value === null || value === undefined) return '';
        return String(value)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    };

    const sanitizePhone = (value) => {
        return String(value || '').replace(/[^+\d\s\-()]/g, '');
    };

    // Fetch hospital/center markers from backend JSON API
    const apiUrl = options.apiUrl || '/hospitals/api/json/';
    fetch(apiUrl)
        .then(res => res.json())
        .then(data => {
            if (data.hospitals && Array.isArray(data.hospitals)) {
                const markersGroup = L.featureGroup();
                data.hospitals.forEach(h => {
                    if (h.lat && h.lng) {
                        const markerColor = String(h.type || '').includes('Blood') ? '#2563eb' : '#c62828';
                        const marker = L.marker([h.lat, h.lng], {
                            icon: createCustomIcon(markerColor)
                        });

                        const safeName = escapeHtml(h.name);
                        const safeType = escapeHtml(h.type);
                        const safeCity = escapeHtml(h.city);
                        const safeAddress = escapeHtml(h.address);
                        const safePhone = escapeHtml(sanitizePhone(h.phone));
                        const safeId = Number.parseInt(h.id, 10) || 0;

                        const popupHtml = `
                            <div style="font-family: inherit; min-width: 200px;">
                                <h4 style="margin: 0 0 4px 0; color: #0f172a; font-size: 15px;">${safeName}</h4>
                                <p style="margin: 0 0 6px 0; font-size: 12px; color: #64748b;">${safeType} &bull; ${safeCity}</p>
                                <p style="margin: 0 0 6px 0; font-size: 13px;"><strong>Address:</strong> ${safeAddress}</p>
                                <p style="margin: 0 0 8px 0; font-size: 13px;"><strong>Phone:</strong> <a href="tel:${safePhone}">${safePhone}</a></p>
                                <a href="/hospitals/${safeId}/" style="display: inline-block; padding: 4px 10px; background-color: #c62828; color: white; border-radius: 4px; font-size: 12px; text-decoration: none; font-weight: bold;">View Inventory</a>
                            </div>
                        `;
                        marker.bindPopup(popupHtml);
                        markersGroup.addLayer(marker);
                    }
                });

                markersGroup.addTo(map);
            }
        })
        .catch(err => console.error("Map JSON fetch error:", err));

    return map;
}

document.addEventListener('DOMContentLoaded', () => {
    if (document.getElementById('leafletMap')) {
        initBloodFinderMap('leafletMap');
    }
});
