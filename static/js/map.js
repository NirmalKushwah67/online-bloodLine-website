/**
 * Interactive OpenStreetMap Leaflet implementation
 */
function initBloodFinderMap(containerId, options = {}) {
    const mapElement = document.getElementById(containerId);
    if (!mapElement || typeof L === 'undefined') return;

    // Default center (India center or Ahmedabad/Delhi center)
    const defaultLat = options.lat || 23.0225;
    const defaultLng = options.lng || 72.5714;
    const defaultZoom = options.zoom || 11;

    const map = L.map(containerId).setView([defaultLat, defaultLng], defaultZoom);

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

    // Fetch hospital/center markers from backend JSON API
    const apiUrl = options.apiUrl || '/hospitals/api/json/';
    fetch(apiUrl)
        .then(res => res.json())
        .then(data => {
            if (data.hospitals && Array.isArray(data.hospitals)) {
                const markersGroup = L.featureGroup();
                data.hospitals.forEach(h => {
                    if (h.lat && h.lng) {
                        const markerColor = h.type.includes('Blood') ? '#2563eb' : '#c62828';
                        const marker = L.marker([h.lat, h.lng], {
                            icon: createCustomIcon(markerColor)
                        });

                        const popupHtml = `
                            <div style="font-family: inherit; min-width: 200px;">
                                <h4 style="margin: 0 0 4px 0; color: #0f172a; font-size: 15px;">${h.name}</h4>
                                <p style="margin: 0 0 6px 0; font-size: 12px; color: #64748b;">${h.type} &bull; ${h.city}</p>
                                <p style="margin: 0 0 6px 0; font-size: 13px;"><strong>Address:</strong> ${h.address}</p>
                                <p style="margin: 0 0 8px 0; font-size: 13px;"><strong>Phone:</strong> <a href="tel:${h.phone}">${h.phone}</a></p>
                                <a href="/hospitals/${h.id}/" style="display: inline-block; padding: 4px 10px; background-color: #c62828; color: white; border-radius: 4px; font-size: 12px; text-decoration: none; font-weight: bold;">View Inventory</a>
                            </div>
                        `;
                        marker.bindPopup(popupHtml);
                        markersGroup.addLayer(marker);
                    }
                });

                markersGroup.addTo(map);

                if (data.hospitals.length > 0) {
                    map.fitBounds(markersGroup.getBounds(), { padding: [30, 30] });
                }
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
