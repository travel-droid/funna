/**
 * Interactive Concierge Map for single-destinations.php (Leaflet 1.9.4 + OpenStreetMap)
 */
(function () {
    'use strict';

    function escapeHtml(str) {
        return String(str || '')
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    function toPopupThumb(url) {
        if (!url) return '';
        if (url.indexOf('images.unsplash.com') !== -1) {
            try {
                const parsed = new URL(url);
                parsed.searchParams.set('auto', 'format');
                parsed.searchParams.set('fit', 'crop');
                parsed.searchParams.set('w', '480');
                parsed.searchParams.set('q', '75');
                return parsed.toString();
            } catch (e) {
                return url;
            }
        }
        return url;
    }

    function createPinIcon(type) {
        const styles = {
            stay: {
                bg: '#0b3252',
                label: 'Stay',
                svg: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#ffffff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 4v16"/><path d="M2 8h18a2 2 0 0 1 2 2v10"/><path d="M2 17h20"/><path d="M6 8v9"/></svg>'
            },
            dining: {
                bg: '#d82823',
                label: 'Dining',
                svg: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#ffffff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 2v7c0 1.1.9 2 2 2h4a2 2 0 0 0 2-2V2"/><path d="M7 2v20"/><path d="M21 15V2v0a5 5 0 0 0-5 5v6c0 1.1.9 2 2 2h3Zm0 0v7"/></svg>'
            },
            activity: {
                bg: '#6bb1a6',
                label: 'Activity',
                svg: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#ffffff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"/></svg>'
            }
        };
        const cfg = styles[type] || styles.activity;

        return L.divIcon({
            className: 'funna-pin-wrapper',
            html: '<div style="width:34px;height:34px;border-radius:9999px;background:' + cfg.bg + ';border:2.5px solid #ffffff;box-shadow:0 4px 12px rgba(11,50,82,0.32);display:flex;align-items:center;justify-content:center;transition:transform 0.15s ease;">' + cfg.svg + '</div>',
            iconSize: [34, 34],
            iconAnchor: [17, 17],
            popupAnchor: [0, -18]
        });
    }

    function buildPopupHtml(poi) {
        const typeMeta = {
            stay: { label: 'STAY', badgeBg: '#0b3252', badgeColor: '#ffffff' },
            dining: { label: 'DINING', badgeBg: '#d82823', badgeColor: '#ffffff' },
            activity: { label: 'ACTIVITY', badgeBg: '#6bb1a6', badgeColor: '#0b3252' }
        }[poi.type] || { label: 'PLACE', badgeBg: '#0b3252', badgeColor: '#ffffff' };

        const thumbUrl = toPopupThumb(poi.image);
        const thumbHtml = thumbUrl
            ? '<div style="width:100%;height:96px;overflow:hidden;background:#0b3252;"><img src="' + escapeHtml(thumbUrl) + '" alt="' + escapeHtml(poi.title) + '" style="width:100%;height:96px;object-fit:cover;display:block;" loading="lazy"></div>'
            : '';

        const badgeText = poi.badge ? typeMeta.label + ' \u2022 ' + poi.badge : typeMeta.label;
        const gmapsUrl = 'https://www.google.com/maps/search/?api=1&query=' + encodeURIComponent(poi.lat + ',' + poi.lng);
        let saveBtnHtml = '';
        if (poi.trip_item && poi.trip_item.id) {
            saveBtnHtml =
                '<button type="button" class="funna-save-btn inline-flex items-center gap-1 px-2.5 py-1 rounded-full border border-funna-navy/15 bg-funna-cream text-funna-navy font-black text-[10px] uppercase tracking-wider cursor-pointer transition-colors"' +
                ' data-trip-variant="popup"' +
                ' data-trip-id="' + escapeHtml(poi.trip_item.id) + '"' +
                ' data-trip-item="' + escapeHtml(JSON.stringify(poi.trip_item)) + '"' +
                ' aria-pressed="false"' +
                ' aria-label="Save ' + escapeHtml(poi.title) + ' to My Trip">' +
                    '<svg data-trip-heart width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/></svg>' +
                    '<span data-trip-btn-label>Save</span>' +
                '</button>';
        }

        return (
            '<div style="font-family:\'Nunito\',sans-serif;background:#ffffff;color:#0b3252;">' +
                thumbHtml +
                '<div style="padding:12px;">' +
                    '<span style="display:inline-block;font-size:9px;font-weight:800;letter-spacing:0.12em;text-transform:uppercase;padding:2px 8px;border-radius:9999px;background:' + typeMeta.badgeBg + ';color:' + typeMeta.badgeColor + ';margin-bottom:6px;">' +
                        escapeHtml(badgeText) +
                    '</span>' +
                    '<h4 style="margin:0 0 8px;font-family:\'Playfair Display\',serif;font-size:14px;line-height:1.3;font-weight:900;color:#0b3252;">' +
                        escapeHtml(poi.title) +
                    '</h4>' +
                    '<div style="display:flex;align-items:center;justify-content:space-between;gap:6px;padding-top:8px;border-top:1px solid #f1f5f9;">' +
                        '<a href="' + escapeHtml(poi.url) + '" style="font-size:11px;font-weight:900;color:#d82823;text-decoration:none;letter-spacing:0.04em;">View Guide &rarr;</a>' +
                        '<div style="display:flex;align-items:center;gap:6px;">' +
                            saveBtnHtml +
                            '<a href="' + escapeHtml(gmapsUrl) + '" target="_blank" rel="noopener" style="font-size:11px;font-weight:700;color:#6bb1a6;text-decoration:none;">Map</a>' +
                        '</div>' +
                    '</div>' +
                '</div>' +
            '</div>'
        );
    }

    function initConciergeMap() {
        const container = document.querySelector('[data-concierge-map]');
        if (!container || typeof L === 'undefined') return;

        let pois = [];
        try {
            pois = JSON.parse(container.dataset.pois || '[]');
            if (!Array.isArray(pois)) pois = [];
        } catch (e) {
            pois = [];
        }

        const centerLat = parseFloat(container.dataset.centerLat || '');
        const centerLng = parseFloat(container.dataset.centerLng || '');
        const hasCenter = !Number.isNaN(centerLat) && !Number.isNaN(centerLng);
        const defaultCenter = hasCenter
            ? [centerLat, centerLng]
            : (pois.length > 0 ? [pois[0].lat, pois[0].lng] : [0, 0]);

        const map = L.map(container, {
            center: defaultCenter,
            zoom: 12,
            scrollWheelZoom: false,
            zoomControl: true
        });

        const cartoKey = (container.dataset.cartoKey || '').trim();
        if (cartoKey) {
            L.tileLayer('https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png', {
                attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/" target="_blank" rel="noopener">CARTO</a>',
                subdomains: 'abcd',
                maxZoom: 19
            }).addTo(map);
        } else {
            L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
                attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors',
                maxZoom: 19
            }).addTo(map);
        }

        // Prevent page scroll hijacking while allowing wheel zoom after deliberate map click
        map.on('click', function () {
            map.scrollWheelZoom.enable();
        });
        map.on('mouseout', function () {
            map.scrollWheelZoom.disable();
        });
        map.on('popupopen', function () {
            if (window.FunnaTrip && typeof window.FunnaTrip.syncButtons === 'function') {
                window.FunnaTrip.syncButtons();
            }
        });

        const activeLayer = L.featureGroup().addTo(map);
        const markerEntries = pois.map(function (poi) {
            const marker = L.marker([poi.lat, poi.lng], {
                icon: createPinIcon(poi.type),
                title: poi.title
            });
            marker.bindPopup(buildPopupHtml(poi), {
                className: 'funna-map-popup',
                maxWidth: 240,
                minWidth: 220
            });
            return { poi: poi, marker: marker };
        });

        let currentFilter = 'all';

        function fitVisibleBounds(animate) {
            const bounds = activeLayer.getBounds();
            if (bounds && bounds.isValid()) {
                map.fitBounds(bounds, {
                    padding: [40, 40],
                    maxZoom: 15,
                    animate: animate !== false
                });
            } else if (hasCenter) {
                map.setView([centerLat, centerLng], 12, { animate: animate !== false });
            }
        }

        function applyMapFilter(category, animate) {
            currentFilter = category || 'all';
            activeLayer.clearLayers();
            markerEntries.forEach(function (entry) {
                if (currentFilter === 'all' || entry.poi.type === currentFilter) {
                    activeLayer.addLayer(entry.marker);
                }
            });
            fitVisibleBounds(animate);
        }

        const ACTIVE_CLASSES = ['bg-funna-red', 'text-white', 'border-funna-red', 'shadow-sm', 'shadow-funna-red/20'];
        const INACTIVE_CLASSES = ['bg-funna-cream', 'text-funna-navy', 'border-funna-navy/10', 'hover:border-funna-teal', 'hover:text-funna-teal'];

        const controls = document.querySelector('[data-map-controls]');
        if (controls) {
            const filterButtons = Array.from(controls.querySelectorAll('[data-map-filter]'));
            filterButtons.forEach(function (btn) {
                btn.addEventListener('click', function () {
                    const cat = btn.dataset.mapFilter || 'all';
                    filterButtons.forEach(function (b) {
                        const isActive = b === btn;
                        b.setAttribute('aria-pressed', isActive ? 'true' : 'false');
                        if (isActive) {
                            b.classList.remove.apply(b.classList, INACTIVE_CLASSES);
                            b.classList.add.apply(b.classList, ACTIVE_CLASSES);
                        } else {
                            b.classList.remove.apply(b.classList, ACTIVE_CLASSES);
                            b.classList.add.apply(b.classList, INACTIVE_CLASSES);
                        }
                    });
                    applyMapFilter(cat, true);
                });
            });

            const resetBtn = controls.querySelector('[data-map-reset]');
            if (resetBtn) {
                resetBtn.addEventListener('click', function () {
                    fitVisibleBounds(true);
                });
            }
        }

        applyMapFilter('all', false);
        setTimeout(function () {
            map.invalidateSize();
            fitVisibleBounds(false);
        }, 250);
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initConciergeMap);
    } else {
        initConciergeMap();
    }
})();
