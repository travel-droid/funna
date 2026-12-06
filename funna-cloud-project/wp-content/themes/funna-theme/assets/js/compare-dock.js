/**
 * Fun-na Travel — Site-Wide "+ Compare" Toggle & Floating Compare Dock
 * 100% localStorage persisted (`funna_compare_v1`) — zero PHP sessions or cookies.
 */
(function () {
    'use strict';

    var STORAGE_KEY = 'funna_compare_v1';
    var MAX_ITEMS = 3;

    var dockEl = document.getElementById('funna-compare-dock');
    var pillsEl = document.getElementById('funna-compare-dock-pills');
    var clearBtn = document.getElementById('funna-compare-dock-clear');
    var ctaLink = document.getElementById('funna-compare-dock-cta');
    var ctaLabel = document.getElementById('funna-compare-dock-cta-label');
    var compareBase = (dockEl && dockEl.getAttribute('data-compare-base')) || '/compare/';

    function esc(str) {
        return String(str == null ? '' : str)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    function sendGa(name, params) {
        if (typeof window.gtag !== 'function') return;
        try { window.gtag('event', name, params || {}); } catch (e) {}
    }

    function loadItems() {
        try {
            var raw = window.localStorage.getItem(STORAGE_KEY);
            if (!raw) return [];
            var parsed = JSON.parse(raw);
            var arr = Array.isArray(parsed) ? parsed : (parsed && Array.isArray(parsed.items) ? parsed.items : []);
            var clean = [];
            var seen = {};
            for (var i = 0; i < arr.length; i++) {
                var it = arr[i];
                if (!it || typeof it !== 'object') continue;
                var id = parseInt(it.id, 10);
                if (!id || seen[id]) continue;
                seen[id] = true;
                clean.push({
                    id: id,
                    title: String(it.title || 'Stay'),
                    city: String(it.city || ''),
                    img: String(it.img || ''),
                    url: String(it.url || '')
                });
                if (clean.length >= MAX_ITEMS) break;
            }
            return clean;
        } catch (e) {
            return [];
        }
    }

    var items = loadItems();

    function saveItems() {
        try {
            window.localStorage.setItem(STORAGE_KEY, JSON.stringify({ items: items }));
        } catch (e) {}
    }

    function hasId(id) {
        var n = parseInt(id, 10);
        if (!n) return false;
        for (var i = 0; i < items.length; i++) {
            if (items[i].id === n) return true;
        }
        return false;
    }

    function syncButtons() {
        var btns = document.querySelectorAll('.funna-compare-btn');
        for (var i = 0; i < btns.length; i++) {
            var btn = btns[i];
            var id = btn.getAttribute('data-compare-id');
            if (!id && btn.getAttribute('data-compare-item')) {
                try {
                    var p = JSON.parse(btn.getAttribute('data-compare-item') || '{}');
                    if (p && p.id) {
                        id = String(p.id);
                        btn.setAttribute('data-compare-id', id);
                    }
                } catch (e) {}
            }
            var active = hasId(id);
            var variant = btn.getAttribute('data-compare-variant') || 'card';
            var lbl = btn.querySelector('[data-compare-btn-label]');

            btn.setAttribute('aria-pressed', active ? 'true' : 'false');
            if (lbl) {
                lbl.textContent = active ? 'Comparing' : '+ Compare';
            }

            if (variant === 'hero') {
                if (active) {
                    btn.classList.remove('bg-white/15', 'hover:bg-white/25', 'border-white/30', 'text-white');
                    btn.classList.add('bg-funna-teal', 'text-funna-navy', 'border-funna-teal');
                } else {
                    btn.classList.add('bg-white/15', 'hover:bg-white/25', 'border-white/30', 'text-white');
                    btn.classList.remove('bg-funna-teal', 'text-funna-navy', 'border-funna-teal');
                }
            } else {
                if (active) {
                    btn.classList.remove('bg-white/90', 'hover:bg-white', 'text-funna-navy', 'border-funna-navy/15');
                    btn.classList.add('bg-funna-teal', 'text-funna-navy', 'border-funna-teal');
                } else {
                    btn.classList.add('bg-white/90', 'hover:bg-white', 'text-funna-navy', 'border-funna-navy/15');
                    btn.classList.remove('bg-funna-teal', 'text-funna-navy', 'border-funna-teal');
                }
            }
        }
    }

    function renderDock() {
        syncButtons();
        if (!dockEl || !pillsEl) return;

        if (!items.length) {
            dockEl.classList.add('hidden');
            return;
        }

        dockEl.classList.remove('hidden');
        pillsEl.innerHTML = items.map(function (it) {
            return (
                '<div class="inline-flex items-center gap-2 bg-white/10 border border-white/15 rounded-full pl-1.5 pr-2.5 py-1 shrink-0 max-w-[210px]">' +
                    (it.img
                        ? '<img src="' + esc(it.img) + '" alt="" class="w-6 h-6 rounded-full object-cover shrink-0 bg-funna-navy">'
                        : '') +
                    '<span class="text-[11px] font-bold text-white truncate">' + esc(it.title) + '</span>' +
                    '<button type="button"' +
                            ' data-compare-dock-remove="' + esc(it.id) + '"' +
                            ' aria-label="Remove ' + esc(it.title) + ' from comparison"' +
                            ' class="text-white/60 hover:text-funna-red transition-colors cursor-pointer shrink-0">' +
                        '<svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18"/><path d="m6 6 12 12"/></svg>' +
                    '</button>' +
                '</div>'
            );
        }).join('');

        var idsParam = items.map(function (it) { return it.id; }).join(',');
        var sep = compareBase.indexOf('?') === -1 ? '?' : '&';
        if (ctaLink) {
            ctaLink.setAttribute('href', compareBase + sep + 'ids=' + encodeURIComponent(idsParam));
        }
        if (ctaLabel) {
            ctaLabel.textContent = 'Compare Now (' + items.length + ')';
        }
    }

    function toggleItem(payload) {
        if (!payload || !payload.id) return;
        var id = parseInt(payload.id, 10);
        if (!id) return;

        var existingIdx = -1;
        for (var i = 0; i < items.length; i++) {
            if (items[i].id === id) {
                existingIdx = i;
                break;
            }
        }

        if (existingIdx !== -1) {
            items.splice(existingIdx, 1);
        } else {
            if (items.length >= MAX_ITEMS) {
                items.shift();
            }
            items.push({
                id: id,
                title: String(payload.title || 'Stay'),
                city: String(payload.city || ''),
                img: String(payload.img || ''),
                url: String(payload.url || '')
            });
            sendGa('hotel_compare_queue_add', { hotel_id: id, hotel_title: String(payload.title || '') });
        }

        saveItems();
        renderDock();
    }

    document.addEventListener('click', function (evt) {
        var t = evt.target;
        if (!t || typeof t.closest !== 'function') return;

        var cmpBtn = t.closest('.funna-compare-btn');
        if (cmpBtn) {
            evt.preventDefault();
            evt.stopPropagation();
            var raw = cmpBtn.getAttribute('data-compare-item');
            if (raw) {
                try {
                    toggleItem(JSON.parse(raw));
                } catch (e) {}
            }
            return;
        }

        var remBtn = t.closest('[data-compare-dock-remove]');
        if (remBtn) {
            evt.preventDefault();
            var rid = parseInt(remBtn.getAttribute('data-compare-dock-remove'), 10);
            items = items.filter(function (it) { return it.id !== rid; });
            saveItems();
            renderDock();
        }
    });

    if (clearBtn) {
        clearBtn.addEventListener('click', function () {
            items = [];
            saveItems();
            renderDock();
        });
    }

    window.addEventListener('storage', function (evt) {
        if (evt && evt.key === STORAGE_KEY) {
            items = loadItems();
            renderDock();
        }
    });

    window.FunnaCompare = {
        syncButtons: syncButtons,
        refresh: function () {
            items = loadItems();
            renderDock();
        }
    };

    renderDock();
})();
