/**
 * Fun-na Travel — Side-by-Side Hotel Comparison Matrix Engine (/compare/)
 * 100% client-side (localStorage + URL params, zero PHP sessions/cookies).
 */
(function () {
    'use strict';

    var dataEl = document.getElementById('funna-compare-data');
    if (!dataEl) {
        return;
    }

    var DATASET = { hotels: [], cards: {}, presets: [] };
    try {
        DATASET = JSON.parse(dataEl.textContent || '{}');
    } catch (e) {
        return;
    }

    var hotels = Array.isArray(DATASET.hotels) ? DATASET.hotels : [];
    var cardsMap = (DATASET.cards && typeof DATASET.cards === 'object') ? DATASET.cards : {};
    var presets = Array.isArray(DATASET.presets) ? DATASET.presets : [];

    var byId = {};
    for (var i = 0; i < hotels.length; i++) {
        byId[String(hotels[i].id)] = hotels[i];
    }

    var TRIP_STORAGE_KEY = 'funna_trip_v1';
    var COMPARE_STORAGE_KEY = 'funna_compare_v1';

    var slotInputs = [
        document.querySelector('[data-cmp-input="0"]'),
        document.querySelector('[data-cmp-input="1"]'),
        document.querySelector('[data-cmp-input="2"]')
    ];
    var slotClearBtns = [
        document.querySelector('[data-cmp-clear-slot="0"]'),
        document.querySelector('[data-cmp-clear-slot="1"]'),
        document.querySelector('[data-cmp-clear-slot="2"]')
    ];
    var slotDropdowns = [
        document.querySelector('[data-cmp-dropdown="0"]'),
        document.querySelector('[data-cmp-dropdown="1"]'),
        document.querySelector('[data-cmp-dropdown="2"]')
    ];

    var elLoadTrip = document.getElementById('cmp-load-trip');
    var elLoadTripLabel = document.getElementById('cmp-load-trip-label');
    var presetBtns = Array.prototype.slice.call(document.querySelectorAll('[data-cmp-preset]'));
    var elNightsDec = document.getElementById('cmp-nights-dec');
    var elNightsInc = document.getElementById('cmp-nights-inc');
    var elNightsLabel = document.getElementById('cmp-nights-label');
    var seasonBtns = Array.prototype.slice.call(document.querySelectorAll('[data-cmp-season]'));
    var elCopyBtn = document.getElementById('cmp-copy-link');
    var elCopyLabel = document.getElementById('cmp-copy-label');
    var elToast = document.getElementById('cmp-toast');
    var elMatrixWrap = document.getElementById('cmp-matrix-wrap');
    var elMatrixTable = document.getElementById('cmp-matrix-table');
    var elEmpty = document.getElementById('cmp-empty');

    var state = {
        slots: [0, 0, 0],
        nights: 3,
        season: 'low'
    };

    var toastTimer = null;

    function esc(str) {
        return String(str == null ? '' : str)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    function fmtNum(n) {
        return Math.round(Number(n) || 0).toLocaleString('en-US');
    }

    function norm(s) {
        return String(s || '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
    }

    function sendGa(name, params) {
        if (typeof window.gtag !== 'function') return;
        try { window.gtag('event', name, params || {}); } catch (e) {}
    }

    function showToast(msg) {
        if (!elToast) return;
        elToast.textContent = msg;
        elToast.classList.remove('hidden');
        if (toastTimer) window.clearTimeout(toastTimer);
        toastTimer = window.setTimeout(function () {
            elToast.classList.add('hidden');
        }, 3800);
    }

    function getSavedTripStayIds() {
        try {
            var raw = window.localStorage.getItem(TRIP_STORAGE_KEY);
            if (!raw) return [];
            var parsed = JSON.parse(raw);
            if (!parsed || !Array.isArray(parsed.items)) return [];
            var out = [];
            for (var i = 0; i < parsed.items.length; i++) {
                var it = parsed.items[i];
                if (it && it.silo === 'stay') {
                    var hid = parseInt(it.id, 10);
                    if (hid > 0 && byId[String(hid)] && out.indexOf(hid) === -1) {
                        out.push(hid);
                    }
                }
            }
            return out;
        } catch (e) {
            return [];
        }
    }

    function getCompareDockIds() {
        try {
            var raw = window.localStorage.getItem(COMPARE_STORAGE_KEY);
            if (!raw) return [];
            var parsed = JSON.parse(raw);
            var arr = Array.isArray(parsed) ? parsed : (parsed && Array.isArray(parsed.items) ? parsed.items : []);
            var out = [];
            for (var i = 0; i < arr.length; i++) {
                var id = parseInt(typeof arr[i] === 'object' ? arr[i].id : arr[i], 10);
                if (id > 0 && byId[String(id)] && out.indexOf(id) === -1) {
                    out.push(id);
                }
            }
            return out.slice(0, 3);
        } catch (e) {
            return [];
        }
    }

    function syncToCompareDock() {
        try {
            var activeIds = state.slots.filter(function (id) { return id > 0 && byId[String(id)]; });
            var items = activeIds.map(function (id) {
                var h = byId[String(id)];
                return { id: h.id, title: h.title, city: h.city, img: h.img, url: h.url };
            });
            window.localStorage.setItem(COMPARE_STORAGE_KEY, JSON.stringify({ items: items }));
            if (window.FunnaCompare && typeof window.FunnaCompare.refresh === 'function') {
                window.FunnaCompare.refresh();
            }
        } catch (e) {}
    }

    function assignIdsToSlots(ids) {
        var clean = [];
        for (var i = 0; i < ids.length; i++) {
            var n = parseInt(ids[i], 10);
            if (n > 0 && byId[String(n)] && clean.indexOf(n) === -1) {
                clean.push(n);
            }
            if (clean.length >= 3) break;
        }
        state.slots = [clean[0] || 0, clean[1] || 0, clean[2] || 0];
    }

    function hydrateInitialState() {
        var params = new URLSearchParams(window.location.search || '');
        var rawIds = (params.get('ids') || '').trim();
        var rawNights = parseInt(params.get('nights') || '3', 10);
        var rawSeason = (params.get('season') || 'low').trim().toLowerCase();

        if (!isNaN(rawNights) && rawNights >= 1 && rawNights <= 10) {
            state.nights = rawNights;
        }
        if (rawSeason === 'high' || rawSeason === 'peak') {
            state.season = 'high';
        }

        if (rawIds) {
            var urlIds = rawIds.split(',').map(function (x) { return parseInt(x, 10); });
            assignIdsToSlots(urlIds);
        }

        var hasAny = state.slots.some(function (id) { return id > 0; });
        if (!hasAny) {
            var dockIds = getCompareDockIds();
            if (dockIds.length >= 2) {
                assignIdsToSlots(dockIds);
                hasAny = true;
            }
        }
        if (!hasAny && presets.length > 0 && Array.isArray(presets[0].ids)) {
            assignIdsToSlots(presets[0].ids);
        }
    }

    function syncUrl() {
        if (!window.history || !window.history.replaceState) return;
        try {
            var url = new URL(window.location.href);
            var activeIds = state.slots.filter(function (id) { return id > 0; });
            if (activeIds.length > 0) {
                url.searchParams.set('ids', activeIds.join(','));
            } else {
                url.searchParams.delete('ids');
            }
            if (state.nights !== 3) {
                url.searchParams.set('nights', String(state.nights));
            } else {
                url.searchParams.delete('nights');
            }
            if (state.season !== 'low') {
                url.searchParams.set('season', state.season);
            } else {
                url.searchParams.delete('season');
            }
            window.history.replaceState({}, '', url.pathname + (url.search ? url.search : '') + url.hash);
        } catch (e) {}
    }

    function updateTripBtnBadge() {
        if (!elLoadTripLabel) return;
        var tripStayIds = getSavedTripStayIds();
        if (tripStayIds.length > 0) {
            elLoadTripLabel.textContent = 'Load Saved Stays From My Trip (' + tripStayIds.length + ')';
        } else {
            elLoadTripLabel.textContent = 'Load Saved Stays From My Trip';
        }
    }

    function updateSlotInputs() {
        for (var s = 0; s < 3; s++) {
            var inp = slotInputs[s];
            var clr = slotClearBtns[s];
            if (!inp) continue;
            var hid = state.slots[s];
            var h = hid ? byId[String(hid)] : null;
            if (h) {
                inp.value = h.title + (h.city ? ' (' + h.city + ')' : '');
                if (clr) clr.classList.remove('hidden');
            } else {
                inp.value = '';
                if (clr) clr.classList.add('hidden');
            }
        }
    }

    function closeAllDropdowns() {
        for (var i = 0; i < slotDropdowns.length; i++) {
            if (slotDropdowns[i]) slotDropdowns[i].classList.add('hidden');
        }
    }

    function openDropdownForSlot(slotIdx, queryText) {
        var dd = slotDropdowns[slotIdx];
        if (!dd) return;
        var q = norm(queryText);
        var chosenIds = state.slots.filter(function (id, idx) { return id > 0 && idx !== slotIdx; });

        var matches = [];
        for (var i = 0; i < hotels.length; i++) {
            var h = hotels[i];
            if (chosenIds.indexOf(h.id) !== -1) continue;
            if (!q) {
                matches.push({ hotel: h, score: (h.pts_low > 0 ? 10 : 0) + (h.cash_low / 500) });
                continue;
            }
            var hay = norm([h.title, h.city, h.country, h.prog_label, h.prog].join(' '));
            if (hay.indexOf(q) !== -1) {
                var sc = norm(h.title).indexOf(q) === 0 ? 100 : (norm(h.city).indexOf(q) === 0 ? 80 : 40);
                matches.push({ hotel: h, score: sc });
            }
        }

        matches.sort(function (a, b) { return b.score - a.score; });
        var top = matches.slice(0, 20);

        if (!top.length) {
            dd.innerHTML = '<div class="px-4 py-3 text-xs font-bold text-gray-400">No matching stays found</div>';
        } else {
            dd.innerHTML = top.map(function (m) {
                var h = m.hotel;
                var rateTxt = h.is_ind
                    ? (h.cash_low > 0 ? '$' + fmtNum(h.cash_low) + '/nt' : 'Cash Stay')
                    : (fmtNum(h.pts_low) + ' pts/nt');
                return (
                    '<button type="button"' +
                            ' data-cmp-pick-slot="' + slotIdx + '"' +
                            ' data-cmp-pick-id="' + h.id + '"' +
                            ' class="w-full text-left px-3.5 py-2.5 hover:bg-funna-cream/80 flex items-center justify-between gap-2 transition-colors cursor-pointer">' +
                        '<div class="min-w-0">' +
                            '<span class="block text-xs font-black text-funna-navy truncate">' + esc(h.title) + '</span>' +
                            '<span class="block text-[10px] font-bold text-gray-400 truncate">' + esc([h.loc, h.prog_label].filter(Boolean).join(' • ')) + '</span>' +
                        '</div>' +
                        '<span class="text-[10px] font-black text-funna-teal shrink-0">' + esc(rateTxt) + '</span>' +
                    '</button>'
                );
            }).join('');
        }

        closeAllDropdowns();
        dd.classList.remove('hidden');
    }

    function calcHotelMetrics(h) {
        var isHigh = state.season === 'high';
        var nightlyPts = h.is_ind ? 0 : (isHigh ? (h.pts_high || h.pts_low) : h.pts_low);
        var nightlyCash = isHigh ? (h.cash_high || h.cash_low) : h.cash_low;
        var totalPts = nightlyPts * state.nights;
        var totalBaseCash = nightlyCash * state.nights;
        var totalResortFees = (h.fee || 0) * state.nights;
        var awardFeeSaved = (h.waives && !h.is_ind) ? totalResortFees : 0;
        var totalCashAvoided = totalBaseCash + awardFeeSaved;
        var cpp = (!h.is_ind && nightlyPts > 0 && nightlyCash > 0)
            ? (((nightlyCash + (h.waives ? (h.fee || 0) : 0)) / nightlyPts) * 100.0)
            : 0;

        return {
            nightlyPts: nightlyPts,
            totalPts: totalPts,
            nightlyCash: nightlyCash,
            totalBaseCash: totalBaseCash,
            totalResortFees: totalResortFees,
            totalOutOfPocketCashStay: totalBaseCash + totalResortFees,
            totalCashAvoided: totalCashAvoided,
            cpp: cpp
        };
    }

    function buildSaveBtnHtml(h) {
        var tripPayload = {
            id: h.id,
            silo: 'stay',
            title: h.title,
            url: h.url,
            img: h.img,
            loc: h.loc,
            city: h.city,
            slug: h.slug,
            pts: h.is_ind ? 0 : h.pts_low,
            cash: h.cash_low,
            prog: h.prog,
            partners: h.is_ind ? [] : (h.partners || []),
            book_url: h.book_url
        };
        return (
            '<button type="button" data-nosnippet' +
            ' class="funna-save-btn inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-white/95 hover:bg-funna-navy text-funna-navy hover:text-white border border-funna-navy/15 shadow-md text-[10px] font-black uppercase tracking-wider transition-all cursor-pointer"' +
            ' data-trip-variant="card"' +
            ' data-trip-id="' + esc(h.id) + '"' +
            ' data-trip-item="' + esc(JSON.stringify(tripPayload)) + '"' +
            ' aria-pressed="false"' +
            ' aria-label="Save ' + esc(h.title) + ' to My Trip"' +
            ' title="Save ' + esc(h.title) + ' to My Trip for later">' +
                '<svg data-trip-heart class="w-3.5 h-3.5 shrink-0 text-funna-red transition-transform" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/></svg>' +
                '<span data-trip-btn-label>Save</span>' +
            '</button>'
        );
    }

    function shortPartnerPill(name) {
        var low = String(name || '').toLowerCase();
        if (low.indexOf('chase') !== -1) return 'Chase';
        if (low.indexOf('amex') !== -1 || low.indexOf('american express') !== -1) return 'Amex';
        if (low.indexOf('bilt') !== -1) return 'Bilt';
        if (low.indexOf('capital one') !== -1) return 'Capital One';
        if (low.indexOf('citi') !== -1) return 'Citi';
        return name;
    }

    function renderMatrix() {
        updateTripBtnBadge();
        updateSlotInputs();

        elNightsLabel.textContent = state.nights + (state.nights === 1 ? ' Night' : ' Nights');
        seasonBtns.forEach(function (b) {
            var active = b.getAttribute('data-cmp-season') === state.season;
            b.setAttribute('aria-pressed', active ? 'true' : 'false');
            b.className = active
                ? 'px-3 py-1 rounded-full text-[11px] font-black transition-all cursor-pointer bg-funna-navy text-white shadow-sm'
                : 'px-3 py-1 rounded-full text-[11px] font-black transition-all cursor-pointer text-funna-navy/75 hover:text-funna-navy';
        });

        var activeCols = [];
        for (var s = 0; s < 3; s++) {
            var hid = state.slots[s];
            if (hid > 0 && byId[String(hid)]) {
                var h = byId[String(hid)];
                activeCols.push({ slot: s, hotel: h, m: calcHotelMetrics(h) });
            }
        }

        if (!activeCols.length) {
            elMatrixWrap.classList.add('hidden');
            elEmpty.classList.remove('hidden');
            return;
        }

        elEmpty.classList.add('hidden');
        elMatrixWrap.classList.remove('hidden');

        // Determine quantitative winners across active columns (only highlight when >= 2 comparable cols)
        var ptsCols = activeCols.filter(function (c) { return !c.hotel.is_ind && c.m.totalPts > 0; });
        var minPts = null;
        if (ptsCols.length >= 2) {
            minPts = Math.min.apply(null, ptsCols.map(function (c) { return c.m.totalPts; }));
        }

        var cashCols = activeCols.filter(function (c) { return c.m.totalOutOfPocketCashStay > 0; });
        var minCash = null;
        if (cashCols.length >= 2) {
            minCash = Math.min.apply(null, cashCols.map(function (c) { return c.m.totalOutOfPocketCashStay; }));
        }

        var cppCols = activeCols.filter(function (c) { return !c.hotel.is_ind && c.m.cpp > 0; });
        var maxCpp = null;
        if (cppCols.length >= 2) {
            maxCpp = Math.max.apply(null, cppCols.map(function (c) { return c.m.cpp; }));
        }

        var colWidthCls = activeCols.length === 3 ? 'min-w-[250px] w-1/3' : (activeCols.length === 2 ? 'min-w-[270px] w-1/2' : 'min-w-[300px] w-full');

        function rowHtml(label, sublabel, cellRenderer, extraRowAttrs) {
            return (
                '<tr class="border-b border-gray-100 last:border-b-0"' + (extraRowAttrs ? ' ' + extraRowAttrs : '') + '>' +
                    '<th scope="row" class="sticky left-0 z-10 bg-funna-cream/95 backdrop-blur-sm p-4 text-left align-top w-40 sm:w-48 min-w-[145px] border-r border-funna-navy/10">' +
                        '<span class="block text-xs font-black uppercase tracking-wider text-funna-navy">' + esc(label) + '</span>' +
                        (sublabel ? '<span class="block text-[10px] font-semibold text-gray-500 mt-0.5 leading-snug">' + esc(sublabel) + '</span>' : '') +
                    '</th>' +
                    activeCols.map(function (col) {
                        var cell = cellRenderer(col);
                        var winCls = cell.win ? 'bg-funna-teal/15' : 'bg-white';
                        return '<td class="p-4 align-top border-r border-gray-100 last:border-r-0 ' + colWidthCls + ' ' + winCls + '">' + cell.html + '</td>';
                    }).join('') +
                '</tr>'
            );
        }

        // (1) Sticky Property Header Row
        var headerRow =
            '<tr class="border-b border-funna-navy/10 bg-white">' +
                '<th scope="col" class="sticky left-0 z-20 bg-funna-navy text-white p-4 text-left align-bottom w-40 sm:w-48 min-w-[145px]">' +
                    '<span class="block text-[10px] font-black uppercase tracking-[0.18em] text-funna-teal mb-1">Comparison</span>' +
                    '<span class="block text-lg font-black font-heading leading-tight">' + activeCols.length + (activeCols.length === 1 ? ' Property' : ' Properties') + '</span>' +
                    '<span class="block text-[11px] text-white/70 font-bold mt-1">' + state.nights + (state.nights === 1 ? ' night' : ' nights') + ' &bull; ' + (state.season === 'high' ? 'Peak' : 'Off-Peak') + '</span>' +
                '</th>' +
                activeCols.map(function (col) {
                    var h = col.hotel;
                    return (
                        '<th scope="col" class="p-4 text-left align-top border-r border-gray-100 last:border-r-0 ' + colWidthCls + ' bg-white">' +
                            '<div class="relative h-40 rounded-xl overflow-hidden bg-funna-navy mb-3">' +
                                '<a href="' + esc(h.url) + '" class="block w-full h-full">' +
                                    '<img src="' + esc(h.img) + '" alt="' + esc(h.title) + '" class="w-full h-full object-cover hover:scale-105 transition-transform duration-500">' +
                                '</a>' +
                                '<div class="absolute top-2.5 right-2.5 flex items-center gap-1.5">' +
                                    buildSaveBtnHtml(h) +
                                    '<button type="button" data-cmp-remove-slot="' + col.slot + '" aria-label="Remove ' + esc(h.title) + ' from comparison" title="Remove from comparison" class="w-8 h-8 rounded-full bg-funna-navy/85 hover:bg-funna-red text-white flex items-center justify-center shadow-md transition-colors cursor-pointer">' +
                                        '<svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18"/><path d="m6 6 12 12"/></svg>' +
                                    '</button>' +
                                '</div>' +
                            '</div>' +
                            (h.loc ? '<span class="block text-[10px] font-black uppercase tracking-widest text-funna-teal mb-0.5">' + esc(h.loc) + '</span>' : '') +
                            '<a href="' + esc(h.url) + '" class="block text-lg sm:text-xl font-black text-funna-navy hover:text-funna-teal font-heading leading-snug mb-2">' +
                                esc(h.title) +
                            '</a>' +
                            '<button type="button" data-cmp-focus-slot="' + col.slot + '" class="inline-flex items-center gap-1 text-[10px] font-black uppercase tracking-wider text-funna-navy/60 hover:text-funna-red transition-colors cursor-pointer">' +
                                'Swap Hotel &uarr;' +
                            '</button>' +
                        '</th>'
                    );
                }).join('') +
            '</tr>';

        // (2) Loyalty Program & Transfer Partners
        var row2 = rowHtml('Loyalty & Partners', 'Chain & transferable currencies', function (col) {
            var h = col.hotel;
            if (h.is_ind) {
                return {
                    win: false,
                    html:
                        '<span class="inline-block px-2.5 py-1 rounded-full bg-funna-navy text-white text-[10px] font-black uppercase tracking-wider mb-1.5">Boutique / Cash &amp; Portal Stay</span>' +
                        '<p class="text-[11px] text-gray-500 leading-snug">Independent property — book with cash or travel portal perks (Amex FHR / Chase Travel).</p>'
                };
            }
            var partnerPills = (h.partners || []).map(function (p) {
                return '<span class="px-2 py-0.5 rounded-full bg-funna-cream border border-funna-navy/10 text-[10px] font-black text-funna-navy">' + esc(shortPartnerPill(p)) + '</span>';
            }).join('');
            return {
                win: false,
                html:
                    '<div class="flex flex-wrap items-center gap-1.5 mb-2">' +
                        '<span class="px-2.5 py-1 rounded-full bg-funna-navy text-white text-[10px] font-black uppercase tracking-wider">' + esc(h.prog_label) + '</span>' +
                        (h.tier ? '<span class="text-[10px] font-bold text-gray-400">' + esc(h.tier) + '</span>' : '') +
                    '</div>' +
                    (partnerPills ? '<div class="flex flex-wrap gap-1">' + partnerPills + '</div>' : '<span class="text-[11px] text-gray-400">Direct hotel points</span>')
            };
        });

        // (3) Nightly & Total Points Required
        var row3 = rowHtml('Points Required', state.nights + (state.nights === 1 ? ' night' : ' nights') + ' (' + (state.season === 'high' ? 'Peak' : 'Off-Peak') + ')', function (col) {
            var h = col.hotel;
            var m = col.m;
            if (h.is_ind || m.totalPts <= 0) {
                return {
                    win: false,
                    html: '<span class="text-sm font-black text-gray-500">Cash / Portal Stay</span><span class="block text-[11px] text-gray-400 mt-0.5">Not bookable on hotel chain points</span>'
                };
            }
            var isWin = (minPts !== null && m.totalPts === minPts);
            return {
                win: isWin,
                html:
                    (isWin ? '<span class="inline-block px-2 py-0.5 rounded-full bg-funna-teal text-funna-navy text-[9px] font-black uppercase tracking-wider mb-1">Lowest Points</span>' : '') +
                    '<div class="text-xl font-black text-funna-navy font-heading">' + fmtNum(m.totalPts) + ' pts</div>' +
                    '<div class="text-xs font-bold text-gray-500 mt-0.5">' + fmtNum(m.nightlyPts) + ' pts / night</div>'
            };
        });

        // (4) Nightly & Total Cash Rate + Resort Fee Policies
        var row4 = rowHtml('Cash Rate & Fees', 'Base rate + daily resort/dest. fees', function (col) {
            var h = col.hotel;
            var m = col.m;
            var isWin = (minCash !== null && m.totalOutOfPocketCashStay > 0 && m.totalOutOfPocketCashStay === minCash);
            var feeBadge = '';
            if (h.fee > 0) {
                feeBadge = '<div class="text-[11px] font-bold text-gray-500 mt-1">Resort fee: $' + fmtNum(h.fee) + '/nt ($' + fmtNum(m.totalResortFees) + ' total)</div>';
            } else {
                feeBadge = '<div class="text-[11px] font-bold text-funna-teal mt-1">$0 mandatory resort fee</div>';
            }
            var waivedPill = h.waives
                ? '<div class="mt-1.5 inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-funna-teal text-funna-navy text-[10px] font-black uppercase tracking-wider">Waived on Award Stays &#10003;</div>'
                : '';

            return {
                win: isWin,
                html:
                    (isWin ? '<span class="inline-block px-2 py-0.5 rounded-full bg-funna-teal text-funna-navy text-[9px] font-black uppercase tracking-wider mb-1">Lowest Cash Rate</span>' : '') +
                    '<div class="text-xl font-black text-funna-navy font-heading">' + (m.nightlyCash > 0 ? '$' + fmtNum(m.totalBaseCash) : 'Rates Vary') + '</div>' +
                    (m.nightlyCash > 0 ? '<div class="text-xs font-bold text-gray-500 mt-0.5">~$' + fmtNum(m.nightlyCash) + ' / night before tax</div>' : '') +
                    feeBadge +
                    waivedPill
            };
        });

        // (5) Real Cents-Per-Point (CPP) Value & Total Cash Saved
        var row5 = rowHtml('Points Value (CPP)', 'Includes waived resort fees', function (col) {
            var h = col.hotel;
            var m = col.m;
            if (h.is_ind || m.cpp <= 0) {
                return {
                    win: false,
                    html: '<span class="text-xs font-bold text-gray-500">N/A — Portal / Cash Redemption</span><span class="block text-[11px] text-gray-400 mt-0.5">1.0¢–1.5¢/pt typical portal floor</span>'
                };
            }
            var isWin = (maxCpp !== null && Math.abs(m.cpp - maxCpp) < 0.005);
            var isSweet = m.cpp >= 2.0;
            return {
                win: isWin,
                html:
                    '<div class="flex flex-wrap items-center gap-1.5 mb-1">' +
                        (isWin ? '<span class="px-2 py-0.5 rounded-full bg-funna-teal text-funna-navy text-[9px] font-black uppercase tracking-wider">Best Value</span>' : '') +
                        (isSweet ? '<span class="px-2 py-0.5 rounded-full bg-funna-navy text-funna-teal text-[9px] font-black uppercase tracking-wider">Sweet Spot &ge;2.0&cent;</span>' : '') +
                    '</div>' +
                    '<div class="text-2xl font-black text-funna-navy font-heading">' + m.cpp.toFixed(2) + '&cent; / pt</div>' +
                    '<div class="text-xs font-extrabold text-funna-teal mt-0.5">Saves ~$' + fmtNum(m.totalCashAvoided) + ' cash over ' + state.nights + ' nt</div>'
            };
        });

        // (6) Family & Room Logistics
        var row6 = rowHtml('Family & Logistics', 'Occupancy, policies & airport transfer', function (col) {
            var h = col.hotel;
            var chips = [];
            if (h.adults) {
                chips.push('<span class="px-2.5 py-0.5 rounded-full bg-funna-navy text-white text-[10px] font-black uppercase tracking-wider">Adults-Only</span>');
            } else if (h.family) {
                chips.push('<span class="px-2.5 py-0.5 rounded-full bg-funna-teal/20 text-funna-navy border border-funna-teal/40 text-[10px] font-black uppercase tracking-wider">Family-Friendly</span>');
            }
            if (h.all_inc) {
                chips.push('<span class="px-2.5 py-0.5 rounded-full bg-funna-red text-white text-[10px] font-black uppercase tracking-wider">All-Inclusive</span>');
            }
            if (h.kids_club) chips.push('<span class="px-2 py-0.5 rounded-full bg-funna-cream border border-funna-navy/10 text-[10px] font-bold text-funna-navy">Kids Club</span>');
            if (h.conn) chips.push('<span class="px-2 py-0.5 rounded-full bg-funna-cream border border-funna-navy/10 text-[10px] font-bold text-funna-navy">Connecting Rooms</span>');
            if (h.zero_pool) chips.push('<span class="px-2 py-0.5 rounded-full bg-funna-cream border border-funna-navy/10 text-[10px] font-bold text-funna-navy">Zero-Entry Pool</span>');

            return {
                win: false,
                html:
                    '<div class="space-y-1.5 text-xs text-funna-navy">' +
                        '<div class="font-black">' + (h.occ > 0 ? 'Up to ' + h.occ + ' guests / standard room' : 'Standard 2–3 guest occupancy') + '</div>' +
                        (h.air_mins > 0 ? '<div class="text-[11px] font-bold text-gray-500">~' + h.air_mins + ' mins from closest airport</div>' : '') +
                        (chips.length ? '<div class="flex flex-wrap gap-1 pt-1">' + chips.join('') + '</div>' : '') +
                    '</div>'
            };
        });

        // (7) Elite Status & Property Perks
        var row7 = rowHtml('Elite & Property Perks', 'Status benefits, lounge, spa & highlights', function (col) {
            var h = col.hotel;
            var perkBadges = [];
            if (h.lounge) perkBadges.push('<span class="px-2 py-0.5 rounded-full bg-funna-navy text-funna-teal text-[10px] font-black uppercase">Club Lounge</span>');
            if (h.spa) perkBadges.push('<span class="px-2 py-0.5 rounded-full bg-funna-cream border border-funna-navy/15 text-[10px] font-black text-funna-navy">Dedicated Spa</span>');
            (h.amenities || []).slice(0, 3).forEach(function (am) {
                perkBadges.push('<span class="px-2 py-0.5 rounded-full bg-funna-cream border border-gray-200 text-[10px] font-semibold text-gray-600">' + esc(am) + '</span>');
            });

            return {
                win: false,
                html:
                    '<div class="space-y-2">' +
                        (h.perks ? '<p class="text-xs text-gray-600 leading-relaxed">' + esc(h.perks) + '</p>' : '<p class="text-xs text-gray-400">Standard brand loyalty benefits apply.</p>') +
                        (perkBadges.length ? '<div class="flex flex-wrap gap-1">' + perkBadges.join('') + '</div>' : '') +
                    '</div>'
            };
        });

        // (8) Best Credit Card to Book Each Stay (data-nosnippet wrapper!)
        var row8 = rowHtml('Best Card to Book', 'Top matched points or hotel card', function (col) {
            var h = col.hotel;
            var card = null;
            if (Array.isArray(h.cids)) {
                for (var k = 0; k < h.cids.length; k++) {
                    var cand = cardsMap[String(h.cids[k])];
                    if (cand && cand.url && cand.url.toLowerCase().indexOf('/contact') === -1) {
                        card = cand;
                        break;
                    }
                }
            }
            if (!card) {
                return { win: false, html: '<span class="text-xs text-gray-400">See card offers</span>' };
            }
            var isAmex = Boolean(card.is_amex) || /american express|amex/i.test(String(card.issuer || ''));
            return {
                win: false,
                html:
                    '<div data-nosnippet class="bg-funna-navy text-white rounded-xl p-3.5 space-y-2.5">' +
                        '<div class="flex items-center justify-between gap-1.5">' +
                            '<span class="px-2 py-0.5 rounded-full bg-funna-red text-white text-[9px] font-black uppercase tracking-wider truncate">' + esc(card.best_for || 'Top Match') + '</span>' +
                            '<span class="text-[9px] font-black uppercase tracking-widest text-funna-teal shrink-0">' + esc(card.fee) + '</span>' +
                        '</div>' +
                        '<div class="text-sm font-black font-heading leading-snug">' + esc(card.name) + '</div>' +
                        (card.bonus ? '<div class="text-[11px] font-extrabold text-funna-teal">' + esc(card.bonus) + '</div>' : '') +
                        (card.spend ? '<div class="text-[10px] font-bold text-white/75 leading-snug">Spend req: ' + esc(card.spend) + '</div>' : '') +
                        '<a href="' + esc(card.url) + '"' +
                           ' target="_blank"' +
                           ' rel="nofollow sponsored noopener"' +
                           ' data-ga-event="credit_card_cta_click"' +
                           ' data-card-name="' + esc(card.name) + '"' +
                           ' data-page-type="hotel_compare"' +
                           ' class="w-full inline-flex items-center justify-center py-2 px-3 rounded-full bg-funna-red text-white text-[10px] font-black uppercase tracking-wider hover:bg-white hover:text-funna-navy transition-colors">' +
                            'View Offer &rarr;' +
                        '</a>' +
                        '<p class="text-[9px] text-white/60 text-center leading-tight">' +
                            (isAmex ? 'Welcome offers vary &bull; ' : '') +
                            'Rates &amp; Fees &bull; Terms Apply &bull; <a href="#footer-disclosure" class="underline hover:text-white">Disclosure</a>' +
                        '</p>' +
                    '</div>'
            };
        }, 'data-nosnippet');

        // (9) Direct Actions per column
        var row9 = rowHtml('Book or Read Guide', 'Live cash rates & full review', function (col) {
            var h = col.hotel;
            return {
                win: false,
                html:
                    '<div class="space-y-2">' +
                        '<a href="' + esc(h.book_url) + '"' +
                           ' target="_blank"' +
                           ' rel="nofollow sponsored noopener"' +
                           ' data-ga-event="stay22_booking_click"' +
                           ' data-booking-type="stay"' +
                           ' class="w-full inline-flex items-center justify-center py-2.5 px-4 rounded-full bg-funna-red text-white text-[10px] font-black uppercase tracking-wider hover:bg-funna-navy transition-colors shadow-sm">' +
                            'Check Live Cash Rates &rarr;' +
                        '</a>' +
                        '<a href="' + esc(h.url) + '"' +
                           ' class="w-full inline-flex items-center justify-center py-2 px-4 rounded-full bg-funna-cream border border-funna-navy/15 text-funna-navy text-[10px] font-black uppercase tracking-wider hover:bg-funna-navy hover:text-white transition-colors">' +
                            'Full Hotel Review &rarr;' +
                        '</a>' +
                    '</div>'
            };
        });

        elMatrixTable.innerHTML =
            '<table class="w-full border-collapse table-fixed">' +
                '<thead>' + headerRow + '</thead>' +
                '<tbody>' + row2 + row3 + row4 + row5 + row6 + row7 + row8 + row9 + '</tbody>' +
            '</table>';

        if (window.FunnaTrip && typeof window.FunnaTrip.syncButtons === 'function') {
            window.FunnaTrip.syncButtons();
        }
    }

    // Slot search bindings
    slotInputs.forEach(function (inp, idx) {
        if (!inp) return;
        inp.addEventListener('focus', function () {
            inp.select();
            openDropdownForSlot(idx, '');
        });
        inp.addEventListener('input', function () {
            openDropdownForSlot(idx, inp.value || '');
        });
    });

    slotClearBtns.forEach(function (btn, idx) {
        if (!btn) return;
        btn.addEventListener('click', function () {
            state.slots[idx] = 0;
            closeAllDropdowns();
            renderMatrix();
            syncUrl();
            syncToCompareDock();
        });
    });

    document.addEventListener('click', function (evt) {
        var t = evt.target;
        if (!t || typeof t.closest !== 'function') return;

        var pickBtn = t.closest('[data-cmp-pick-slot]');
        if (pickBtn) {
            var sIdx = parseInt(pickBtn.getAttribute('data-cmp-pick-slot'), 10);
            var hId = parseInt(pickBtn.getAttribute('data-cmp-pick-id'), 10);
            if (!isNaN(sIdx) && hId > 0) {
                state.slots[sIdx] = hId;
                closeAllDropdowns();
                renderMatrix();
                syncUrl();
                syncToCompareDock();
                sendGa('hotel_compare_select', { hotel_id: hId, slot: sIdx + 1 });
            }
            return;
        }

        var remBtn = t.closest('[data-cmp-remove-slot]');
        if (remBtn) {
            var rIdx = parseInt(remBtn.getAttribute('data-cmp-remove-slot'), 10);
            if (!isNaN(rIdx)) {
                state.slots[rIdx] = 0;
                renderMatrix();
                syncUrl();
                syncToCompareDock();
            }
            return;
        }

        var focusBtn = t.closest('[data-cmp-focus-slot]');
        if (focusBtn) {
            var fIdx = parseInt(focusBtn.getAttribute('data-cmp-focus-slot'), 10);
            if (!isNaN(fIdx) && slotInputs[fIdx]) {
                slotInputs[fIdx].scrollIntoView({ behavior: 'smooth', block: 'center' });
                window.setTimeout(function () {
                    slotInputs[fIdx].focus();
                    slotInputs[fIdx].select();
                }, 220);
            }
            return;
        }

        if (!t.closest('[data-cmp-slot]')) {
            closeAllDropdowns();
        }
    });

    if (elLoadTrip) {
        elLoadTrip.addEventListener('click', function () {
            var savedIds = getSavedTripStayIds();
            if (!savedIds.length) {
                showToast('No saved stays in My Trip yet — tap the heart icon on any hotel first!');
                return;
            }
            assignIdsToSlots(savedIds);
            renderMatrix();
            syncUrl();
            syncToCompareDock();
            showToast('Loaded ' + Math.min(3, savedIds.length) + ' saved ' + (savedIds.length === 1 ? 'stay' : 'stays') + ' from My Trip.');
            sendGa('hotel_compare_load_trip', { count: Math.min(3, savedIds.length) });
        });
    }

    presetBtns.forEach(function (btn) {
        btn.addEventListener('click', function () {
            var ids = (btn.getAttribute('data-cmp-preset') || '').split(',').map(function (x) { return parseInt(x, 10); });
            assignIdsToSlots(ids);
            renderMatrix();
            syncUrl();
            syncToCompareDock();
            sendGa('hotel_compare_preset', { label: btn.textContent.trim() });
        });
    });

    if (elNightsDec) {
        elNightsDec.addEventListener('click', function () {
            if (state.nights > 1) {
                state.nights -= 1;
                renderMatrix();
                syncUrl();
            }
        });
    }
    if (elNightsInc) {
        elNightsInc.addEventListener('click', function () {
            if (state.nights < 10) {
                state.nights += 1;
                renderMatrix();
                syncUrl();
            }
        });
    }

    seasonBtns.forEach(function (btn) {
        btn.addEventListener('click', function () {
            state.season = btn.getAttribute('data-cmp-season') === 'high' ? 'high' : 'low';
            renderMatrix();
            syncUrl();
        });
    });

    if (elCopyBtn) {
        elCopyBtn.addEventListener('click', function () {
            syncUrl();
            var shareUrl = window.location.href;
            if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
                navigator.clipboard.writeText(shareUrl).then(function () {
                    if (elCopyLabel) elCopyLabel.textContent = 'Copied!';
                    showToast('Shareable comparison link copied to clipboard.');
                    window.setTimeout(function () {
                        if (elCopyLabel) elCopyLabel.textContent = 'Copy Shareable Link';
                    }, 2200);
                });
            }
            sendGa('hotel_compare_share', { ids: state.slots.filter(Boolean).join(',') });
        });
    }

    hydrateInitialState();
    renderMatrix();
})();
