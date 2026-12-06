/**
 * Fun-na Travel — Interactive Credit Card Transfer Partners Matrix Engine
 * 100% client-side filtering & shareable URL params (Cloudflare edge-cache safe).
 */
(function () {
    'use strict';

    var dataEl = document.getElementById('funna-tp-data');
    if (!dataEl) {
        return;
    }

    var HUB = { partners: [], cards: [], ecosystems: {}, pointsFinderBase: '/points-finder/' };
    try {
        HUB = JSON.parse(dataEl.textContent || '{}');
    } catch (e) {
        return;
    }

    var partners = Array.isArray(HUB.partners) ? HUB.partners : [];
    var rawCards = Array.isArray(HUB.cards) ? HUB.cards : [];
    var cards = rawCards.filter(function (c) {
        var u = String((c && c.url) || '').trim().toLowerCase();
        return u.indexOf('https://') === 0 && u.indexOf('fun-na.com') === -1 && u.indexOf('/contact') === -1;
    });
    var pfBase = String(HUB.pointsFinderBase || '/points-finder/');

    var ecoButtons = Array.prototype.slice.call(document.querySelectorAll('[data-tp-eco]'));
    var typeButtons = Array.prototype.slice.call(document.querySelectorAll('[data-tp-type]'));
    var elSearch = document.getElementById('tp-search');
    var elReset = document.getElementById('tp-reset');
    var elEmptyReset = document.getElementById('tp-empty-reset');
    var elShowingCount = document.getElementById('tp-showing-count');
    var elGrid = document.getElementById('tp-partners-grid');
    var elEmpty = document.getElementById('tp-empty');
    var elCardsHeading = document.getElementById('tp-cards-heading');
    var elCardsGrid = document.getElementById('tp-cards-grid');

    var VALID_ECOS = ['all', 'chase', 'amex', 'bilt', 'capital_one', 'citi'];
    var VALID_TYPES = ['all', 'hotels', 'airlines'];

    var ECO_LABELS = {
        all: 'Transferable Points',
        chase: 'Chase Ultimate Rewards',
        amex: 'Amex Membership Rewards',
        bilt: 'Bilt Rewards',
        capital_one: 'Capital One Miles',
        citi: 'Citi ThankYou Points'
    };

    var state = {
        ecosystem: 'all',
        type: 'all',
        q: ''
    };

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
        try {
            window.gtag('event', name, params || {});
        } catch (e) {}
    }

    function hydrateFromUrl() {
        try {
            var params = new URLSearchParams(window.location.search || '');
            var eco = (params.get('ecosystem') || '').trim().toLowerCase();
            var tp = (params.get('type') || '').trim().toLowerCase();
            var q = (params.get('q') || '').trim();
            if (VALID_ECOS.indexOf(eco) !== -1) state.ecosystem = eco;
            if (VALID_TYPES.indexOf(tp) !== -1) state.type = tp;
            if (q) {
                state.q = q;
                if (elSearch) elSearch.value = q;
            }
        } catch (e) {}
    }

    function syncUrl() {
        if (!window.history || !window.history.replaceState) return;
        try {
            var url = new URL(window.location.href);
            if (state.ecosystem !== 'all') url.searchParams.set('ecosystem', state.ecosystem);
            else url.searchParams.delete('ecosystem');

            if (state.type !== 'all') url.searchParams.set('type', state.type);
            else url.searchParams.delete('type');

            if (state.q.trim() !== '') url.searchParams.set('q', state.q.trim());
            else url.searchParams.delete('q');

            window.history.replaceState({}, '', url.pathname + (url.search ? url.search : '') + url.hash);
        } catch (e) {}
    }

    function updateControlVisuals() {
        for (var i = 0; i < ecoButtons.length; i++) {
            var b = ecoButtons[i];
            var active = b.getAttribute('data-tp-eco') === state.ecosystem;
            b.setAttribute('aria-pressed', active ? 'true' : 'false');
            if (active) {
                b.className = 'px-4 py-2 rounded-full text-xs font-black border transition-all cursor-pointer bg-funna-red text-white border-funna-red shadow-sm';
            } else {
                b.className = 'px-4 py-2 rounded-full text-xs font-black border transition-all cursor-pointer bg-funna-cream text-funna-navy border-funna-navy/15 hover:border-funna-teal hover:text-funna-teal';
            }
        }

        for (var j = 0; j < typeButtons.length; j++) {
            var tb = typeButtons[j];
            var tActive = tb.getAttribute('data-tp-type') === state.type;
            tb.setAttribute('aria-pressed', tActive ? 'true' : 'false');
            if (tActive) {
                tb.className = 'px-3.5 py-1.5 rounded-full text-xs font-black transition-all cursor-pointer bg-funna-navy text-white shadow-sm';
            } else {
                tb.className = 'px-3.5 py-1.5 rounded-full text-xs font-black transition-all cursor-pointer text-funna-navy/75 hover:text-funna-navy';
            }
        }
    }

    function findEcoEntry(partner, ecoCode) {
        var list = Array.isArray(partner.ecosystems) ? partner.ecosystems : [];
        for (var i = 0; i < list.length; i++) {
            if (list[i].code === ecoCode) return list[i];
        }
        return null;
    }

    function partnerMatches(p) {
        if (state.type !== 'all' && p.partner_type !== state.type) {
            return false;
        }
        if (state.ecosystem !== 'all' && !findEcoEntry(p, state.ecosystem)) {
            return false;
        }
        var qNorm = norm(state.q);
        if (qNorm) {
            var sampleTitles = Array.isArray(p.samples)
                ? p.samples.map(function (s) { return (s.title || '') + ' ' + (s.meta || ''); }).join(' ')
                : '';
            var ecoNames = Array.isArray(p.ecosystems)
                ? p.ecosystems.map(function (e) { return e.full + ' ' + e.label; }).join(' ')
                : '';
            var hay = norm([p.name, p.program_name, p.code, p.alliance, p.sweet_spot_note, sampleTitles, ecoNames].join(' '));
            if (hay.indexOf(qNorm) === -1) {
                return false;
            }
        }
        return true;
    }

    function renderPartnerCard(p) {
        var activeEco = state.ecosystem !== 'all' ? findEcoEntry(p, state.ecosystem) : null;
        var displayRatio = activeEco ? activeEco.ratio : p.primary_ratio;
        var displaySpeed = activeEco ? activeEco.speed : p.typical_speed;
        var isSweet = activeEco ? Boolean(activeEco.highlight) : Boolean(p.is_sweet_spot);

        var isHotel = p.partner_type === 'hotels';
        var typeBadge = isHotel
            ? '<span class="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-funna-navy text-white text-[10px] font-black uppercase tracking-wider">Hotel Chain</span>'
            : '<span class="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-funna-cream border border-funna-navy/15 text-funna-navy text-[10px] font-black uppercase tracking-wider">' + esc(p.code ? p.code + ' • Airline' : 'Airline') + '</span>';

        var ratioBadge = isSweet
            ? '<span class="inline-flex items-center gap-1 px-3 py-1 rounded-full bg-funna-teal text-funna-navy text-[11px] font-black uppercase tracking-wider shadow-sm">' +
                  esc(displayRatio) + ' Sweet Spot' +
              '</span>'
            : '<span class="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-funna-cream border border-funna-navy/15 text-funna-navy text-[11px] font-black uppercase tracking-wider">' +
                  esc(displayRatio) + ' Ratio' +
              '</span>';

        var speedIcon = displaySpeed.toLowerCase().indexOf('instant') !== -1 ? '⚡ ' : '⏱ ';

        var ecoChips = (p.ecosystems || []).map(function (e) {
            var selected = (state.ecosystem !== 'all' && e.code === state.ecosystem);
            var cls = selected
                ? 'bg-funna-red text-white border-funna-red'
                : (e.highlight ? 'bg-funna-teal/15 text-funna-navy border-funna-teal/35' : 'bg-funna-cream text-funna-navy/85 border-funna-navy/10');
            return (
                '<span class="inline-flex items-center gap-1 px-2.5 py-1 rounded-full border text-[10px] font-black ' + cls + '">' +
                    esc(e.label) + ' <span class="opacity-80">' + esc(e.ratio) + '</span>' +
                '</span>'
            );
        }).join('');

        var samples = Array.isArray(p.samples) ? p.samples : [];
        var samplesHtml = '';
        if (samples.length > 0) {
            var countNoun = isHotel
                ? (p.bookable_count + (p.bookable_count === 1 ? ' Synced Stay' : ' Synced Stays'))
                : (p.bookable_count + (p.bookable_count === 1 ? ' Award Route' : ' Award Routes'));
            samplesHtml =
                '<div class="bg-funna-cream/65 rounded-xl p-3 border border-funna-navy/10 space-y-1.5">' +
                    '<div class="flex items-center justify-between gap-2">' +
                        '<span class="text-[10px] font-black uppercase tracking-wider text-funna-navy/65">' + esc(countNoun) + ' on Fun-na</span>' +
                        '<span class="text-[10px] font-bold text-funna-teal">' + esc(speedIcon + displaySpeed) + '</span>' +
                    '</div>' +
                    '<ul class="space-y-1">' +
                        samples.map(function (s) {
                            return (
                                '<li class="flex items-center justify-between gap-2 text-xs">' +
                                    '<a href="' + esc(s.url) + '" class="font-extrabold text-funna-navy hover:text-funna-red transition-colors truncate">' +
                                        esc(s.title) +
                                    '</a>' +
                                    (s.meta ? '<span class="text-[10px] font-black text-funna-teal shrink-0">' + esc(s.meta) + '</span>' : '') +
                                '</li>'
                            );
                        }).join('') +
                    '</ul>' +
                '</div>';
        } else {
            samplesHtml =
                '<div class="bg-funna-cream/65 rounded-xl px-3 py-2 border border-funna-navy/10 flex items-center justify-between text-[11px] font-bold text-funna-navy/70">' +
                    '<span>Partner Loyalty Program</span>' +
                    '<span class="text-funna-teal font-black">' + esc(speedIcon + displaySpeed) + '</span>' +
                '</div>';
        }

        // Dynamic Points Finder target URL
        var pfCurr = p.pf_currency || 'all';
        if (!isHotel && state.ecosystem !== 'all') {
            pfCurr = state.ecosystem;
        }
        var pfHref = pfBase + '?currency=' + encodeURIComponent(pfCurr) + (!isHotel ? '#pf-routes-section' : '');

        return (
            '<article class="bg-white rounded-2xl border border-funna-navy/10 p-5 shadow-sm hover:shadow-xl hover:shadow-funna-navy/10 transition-all duration-300 flex flex-col justify-between gap-4">' +
                '<div class="space-y-3">' +
                    '<div class="flex flex-wrap items-center justify-between gap-2">' +
                        typeBadge +
                        ratioBadge +
                    '</div>' +
                    '<div>' +
                        '<h2 class="text-xl md:text-2xl font-black text-funna-navy font-heading leading-snug">' +
                            esc(p.name) +
                        '</h2>' +
                        (p.subtitle ? '<p class="text-[11px] font-black uppercase tracking-wider text-gray-400 mt-0.5">' + esc(p.subtitle) + '</p>' : '') +
                    '</div>' +
                    (p.sweet_spot_note ? '<p class="text-xs text-gray-600 leading-relaxed">' + esc(p.sweet_spot_note) + '</p>' : '') +
                    '<div>' +
                        '<span class="block text-[9px] font-black uppercase tracking-[0.16em] text-gray-400 mb-1.5">Connected Bank Currencies</span>' +
                        '<div class="flex flex-wrap gap-1.5">' + ecoChips + '</div>' +
                    '</div>' +
                    samplesHtml +
                '</div>' +
                '<div class="pt-3 border-t border-gray-100">' +
                    '<a href="' + esc(pfHref) + '"' +
                       ' data-tp-pf-link="' + esc(p.id) + '"' +
                       ' class="inline-flex items-center justify-center w-full py-2.5 px-4 rounded-full bg-funna-navy text-white text-[11px] font-black uppercase tracking-wider hover:bg-funna-red transition-colors">' +
                        'Explore Bookable Trips in Points Finder &rarr;' +
                    '</a>' +
                '</div>' +
            '</article>'
        );
    }

    function scoreCardForEcosystem(c, eco) {
        var sid = String(c.sync_id || '').toLowerCase();
        var cardEco = norm(c.ecosystem);

        if (eco === 'chase') {
            if (sid.indexOf('sapphire_preferred') !== -1) return 100;
            if (sid.indexOf('sapphire_reserve') !== -1) return 95;
            if (sid.indexOf('freedom_unlimited') !== -1) return 85;
            if (sid.indexOf('freedom_flex') !== -1) return 80;
            return 0;
        }
        if (eco === 'amex') {
            if (sid.indexOf('amex_platinum') !== -1) return 100;
            if (sid.indexOf('amex_gold') !== -1) return 95;
            if (sid.indexOf('hilton_honors_aspire') !== -1) return 80;
            if (sid.indexOf('hilton_honors_amex') !== -1) return 75;
            return 0;
        }
        if (eco === 'bilt') {
            if (sid.indexOf('bilt_blue') !== -1) return 100;
            if (sid.indexOf('sapphire_preferred') !== -1) return 70;
            if (sid.indexOf('sapphire_reserve') !== -1) return 65;
            return 0;
        }
        if (eco === 'capital_one' || eco === 'citi') {
            if (cardEco.indexOf(eco.replace('_', ' ')) !== -1) return 100;
            // Fallback to active transferable alternatives sharing overlapping partners (Flying Blue, BA, Accor, Choice, Wyndham)
            if (sid.indexOf('sapphire_preferred') !== -1) return 80;
            if (sid.indexOf('amex_platinum') !== -1) return 75;
            if (sid.indexOf('bilt_blue') !== -1) return 70;
            return 0;
        }

        // All ecosystems default showcase across Chase, Amex, Bilt, and Hilton
        if (sid.indexOf('sapphire_preferred') !== -1) return 100;
        if (sid.indexOf('amex_platinum') !== -1) return 96;
        if (sid.indexOf('bilt_blue') !== -1) return 92;
        if (sid.indexOf('sapphire_reserve') !== -1) return 88;
        if (sid.indexOf('amex_gold') !== -1) return 84;
        if (sid.indexOf('freedom_unlimited') !== -1) return 78;
        return 50;
    }

    function renderCards() {
        if (!elCardsGrid) return;

        if (elCardsHeading) {
            if (state.ecosystem === 'chase' || state.ecosystem === 'amex' || state.ecosystem === 'bilt') {
                elCardsHeading.textContent = 'Top Cards to Earn ' + ECO_LABELS[state.ecosystem];
            } else if (state.ecosystem === 'capital_one' || state.ecosystem === 'citi') {
                elCardsHeading.textContent = 'Top Flexible Transferable-Points Alternatives';
            } else {
                elCardsHeading.textContent = 'Top Cards to Earn Transferable Points';
            }
        }

        var scored = [];
        for (var i = 0; i < cards.length; i++) {
            var sc = scoreCardForEcosystem(cards[i], state.ecosystem);
            if (sc > 0) {
                scored.push({ card: cards[i], score: sc });
            }
        }
        scored.sort(function (a, b) { return b.score - a.score; });

        var maxShow = (state.ecosystem === 'chase') ? 4 : (state.ecosystem === 'all' ? 6 : 3);
        var chosen = scored.slice(0, maxShow).map(function (x) { return x.card; });

        elCardsGrid.className = chosen.length === 4
            ? 'grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4'
            : 'grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 md:gap-5';

        elCardsGrid.innerHTML = chosen.map(function (c) {
            var isAmex = Boolean(c.is_amex) || /american express|amex/i.test(String(c.issuer || ''));
            return (
                '<div class="bg-funna-navy text-white rounded-2xl p-5 shadow-md border border-white/10 flex flex-col justify-between gap-3">' +
                    '<div class="space-y-2.5">' +
                        '<div class="flex flex-wrap items-center justify-between gap-2">' +
                            '<span class="inline-flex items-center gap-1 bg-funna-red text-white text-[10px] font-black uppercase tracking-wider px-2.5 py-0.5 rounded-full">' +
                                esc(c.best_for || 'Points Pick') +
                            '</span>' +
                            '<span class="text-[10px] font-black uppercase tracking-widest text-funna-teal">' + esc(c.issuer) + '</span>' +
                        '</div>' +
                        '<h3 class="font-black text-xl text-white font-heading leading-snug">' + esc(c.name) + '</h3>' +
                        '<div class="grid grid-cols-2 gap-2">' +
                            '<div class="bg-white/10 rounded-xl p-2.5 border border-white/10">' +
                                '<span class="block text-[9px] font-black uppercase tracking-wider text-funna-teal mb-0.5">Welcome Offer</span>' +
                                '<span class="text-xs font-black text-white leading-snug block">' + esc(c.bonus || 'See Offer') + '</span>' +
                                (c.spend ? '<span class="text-[10px] text-white/70 block mt-0.5 leading-tight">' + esc(c.spend) + '</span>' : '') +
                            '</div>' +
                            '<div class="bg-white/10 rounded-xl p-2.5 border border-white/10 flex flex-col justify-center">' +
                                '<span class="block text-[9px] font-black uppercase tracking-wider text-white/60 mb-0.5">Annual Fee</span>' +
                                '<span class="text-sm font-black text-white">' + esc(c.fee) + '</span>' +
                            '</div>' +
                        '</div>' +
                        (c.perk ? '<p class="text-white/85 text-xs leading-relaxed">' + esc(c.perk) + '</p>' : '') +
                    '</div>' +
                    '<div class="mt-auto pt-1">' +
                        '<a href="' + esc(c.url) + '"' +
                           ' target="_blank"' +
                           ' rel="nofollow sponsored noopener"' +
                           ' data-ga-event="credit_card_cta_click"' +
                           ' data-card-name="' + esc(c.name) + '"' +
                           ' data-page-type="transfer_partners_hub"' +
                           ' class="inline-flex items-center justify-center w-full bg-funna-red text-white py-2.5 px-4 rounded-full font-black text-[10px] tracking-brand hover:bg-white hover:text-funna-navy transition-all shadow-md">' +
                            'View Offer &rarr;' +
                        '</a>' +
                        '<p class="text-[10px] text-white/60 text-center mt-1.5 leading-tight">' +
                            (isAmex ? 'Welcome offers vary &bull; ' : '') + 'Rates &amp; Fees &bull; Terms Apply' +
                        '</p>' +
                    '</div>' +
                '</div>'
            );
        }).join('');
    }

    function render(pushUrl) {
        updateControlVisuals();
        var visible = partners.filter(partnerMatches);

        if (elShowingCount) {
            var ecoNote = state.ecosystem !== 'all' ? ' for ' + ECO_LABELS[state.ecosystem] : '';
            elShowingCount.textContent = 'Showing ' + fmtNum(visible.length) + ' of ' + fmtNum(partners.length) + ' transfer partners' + ecoNote;
        }

        if (visible.length === 0) {
            elGrid.innerHTML = '';
            elEmpty.classList.remove('hidden');
        } else {
            elEmpty.classList.add('hidden');
            elGrid.innerHTML = visible.map(renderPartnerCard).join('');
        }

        renderCards();

        if (pushUrl) {
            syncUrl();
        }
    }

    // Bind controls
    ecoButtons.forEach(function (btn) {
        btn.addEventListener('click', function () {
            state.ecosystem = btn.getAttribute('data-tp-eco') || 'all';
            render(true);
            sendGa('transfer_partners_filter', {
                ecosystem: state.ecosystem,
                partner_type: state.type
            });
        });
    });

    typeButtons.forEach(function (btn) {
        btn.addEventListener('click', function () {
            state.type = btn.getAttribute('data-tp-type') || 'all';
            render(true);
            sendGa('transfer_partners_filter', {
                ecosystem: state.ecosystem,
                partner_type: state.type
            });
        });
    });

    if (elSearch) {
        elSearch.addEventListener('input', function () {
            state.q = elSearch.value || '';
            render(true);
        });
    }

    function resetAll() {
        state.ecosystem = 'all';
        state.type = 'all';
        state.q = '';
        if (elSearch) elSearch.value = '';
        render(true);
    }

    if (elReset) elReset.addEventListener('click', resetAll);
    if (elEmptyReset) elEmptyReset.addEventListener('click', resetAll);

    hydrateFromUrl();
    render(false);
})();
