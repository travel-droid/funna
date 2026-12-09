/**
 * Fun-na Travel — Client-Side "My Trip" Saved Itinerary & Live Points/Cash Budget Drawer
 * 100% localStorage persisted (zero cookies / sessions) to preserve Cloudflare edge caching.
 */
(function () {
    'use strict';

    var STORAGE_KEY = 'funna_trip_v1';
    var MAX_NIGHTS = 14;
    var MAX_GUESTS = 6;
    var MAX_HYDRATE_IDS = 25;

    var drawerEl = document.getElementById('funna-trip-drawer');
    if (!drawerEl) {
        return;
    }

    var config = {
        hydrateUrl: '/wp-json/funna/v1/trip-hydrate',
        subscribeUrl: '/wp-json/funna/v1/subscribe-trip',
        privacyUrl: '/privacy-policy/',
        pointsFinderUrl: '/points-finder/',
        cards: []
    };
    var configEl = document.getElementById('funna-trip-config');
    if (configEl) {
        try {
            var parsedCfg = JSON.parse(configEl.textContent || '{}');
            if (parsedCfg && typeof parsedCfg === 'object') {
                config = parsedCfg;
            }
        } catch (e) {}
    }

    var backdropEl = document.getElementById('funna-trip-backdrop');
    var panelEl = document.getElementById('funna-trip-panel');
    var closeBtnEl = document.getElementById('funna-trip-close-btn');
    var subtitleEl = document.getElementById('funna-trip-subtitle');
    var bannerEl = document.getElementById('funna-trip-banner');
    var bannerTextEl = document.getElementById('funna-trip-banner-text');
    var bannerDismissEl = document.getElementById('funna-trip-banner-dismiss');
    var cityTabsEl = document.getElementById('funna-trip-city-tabs');
    var emptyEl = document.getElementById('funna-trip-empty');
    var contentEl = document.getElementById('funna-trip-content');
    var footerEl = document.getElementById('funna-trip-footer');

    var nightsValEl = document.getElementById('funna-trip-nights-val');
    var nightsDecEl = document.getElementById('funna-trip-nights-dec');
    var nightsIncEl = document.getElementById('funna-trip-nights-inc');
    var guestsValEl = document.getElementById('funna-trip-guests-val');
    var guestsDecEl = document.getElementById('funna-trip-guests-dec');
    var guestsIncEl = document.getElementById('funna-trip-guests-inc');
    var ptsTotalEl = document.getElementById('funna-trip-pts-total');
    var cashSavedEl = document.getElementById('funna-trip-cash-saved');
    var cashTotalEl = document.getElementById('funna-trip-cash-total');

    var groupsEl = document.getElementById('funna-trip-groups');
    var cardBoxEl = document.getElementById('funna-trip-card-box');
    var compareLinkEl = document.getElementById('funna-trip-compare-link');
    var copyBtnEl = document.getElementById('funna-trip-copy-link');
    var copyLabelEl = document.getElementById('funna-trip-copy-label');
    var clearBtnEl = document.getElementById('funna-trip-clear');
    var leadFormEl = document.getElementById('funna-trip-lead-form');
    var leadEmailEl = document.getElementById('funna-trip-lead-email');
    var leadHpEl = document.getElementById('funna-trip-lead-hp');
    var leadSubmitEl = document.getElementById('funna-trip-lead-submit');
    var leadStatusEl = document.getElementById('funna-trip-lead-status');

    var state = loadState();
    var isOpen = false;
    var bannerTimer = null;
    var lastBudget = { totalPoints: 0, totalCash: 0, destSummary: '' };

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

    function clamp(val, min, max, fallback) {
        var n = parseInt(val, 10);
        if (isNaN(n)) return fallback;
        return Math.max(min, Math.min(max, n));
    }

    function sendGaEvent(name, params) {
        if (typeof window.gtag !== 'function') return;
        try {
            window.gtag('event', name, params || {});
        } catch (e) {}
    }

    function loadState() {
        var def = { items: [], nights: 3, guests: 2, activeCity: 'all' };
        try {
            var raw = window.localStorage.getItem(STORAGE_KEY);
            if (!raw) return def;
            var parsed = JSON.parse(raw);
            if (!parsed || typeof parsed !== 'object') return def;
            var cleanItems = Array.isArray(parsed.items)
                ? parsed.items.filter(function (it) { return it && parseInt(it.id, 10) > 0; })
                : [];
            return {
                items: cleanItems,
                nights: clamp(parsed.nights, 1, MAX_NIGHTS, 3),
                guests: clamp(parsed.guests, 1, MAX_GUESTS, 2),
                activeCity: typeof parsed.activeCity === 'string' && parsed.activeCity ? parsed.activeCity : 'all'
            };
        } catch (e) {
            return def;
        }
    }

    function saveState() {
        try {
            window.localStorage.setItem(STORAGE_KEY, JSON.stringify({
                items: state.items,
                nights: state.nights,
                guests: state.guests,
                activeCity: state.activeCity
            }));
        } catch (e) {}
    }

    function showBanner(msg) {
        if (!bannerEl || !bannerTextEl) return;
        bannerTextEl.innerHTML =
            '<svg class="w-4 h-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg>' +
            '<span>' + esc(msg) + '</span>';
        bannerEl.classList.remove('hidden');
        if (bannerTimer) window.clearTimeout(bannerTimer);
        bannerTimer = window.setTimeout(function () {
            hideBanner();
        }, 4500);
    }

    function hideBanner() {
        if (bannerTimer) {
            window.clearTimeout(bannerTimer);
            bannerTimer = null;
        }
        if (bannerEl) bannerEl.classList.add('hidden');
    }

    function getStayNights(item) {
        if (item && typeof item.nights === 'number' && item.nights >= 1 && item.nights <= MAX_NIGHTS) {
            return item.nights;
        }
        return state.nights;
    }

    function getCityKey(item) {
        return String((item && (item.city || item.slug || item.loc)) || 'Other').trim() || 'Other';
    }

    function hasSavedId(id) {
        var numId = parseInt(id, 10);
        if (!numId) return false;
        for (var i = 0; i < state.items.length; i++) {
            if (parseInt(state.items[i].id, 10) === numId) return true;
        }
        return false;
    }

    function updateHeaderBadges() {
        var count = state.items.length;
        var badges = document.querySelectorAll('[data-trip-badge]');
        for (var i = 0; i < badges.length; i++) {
            var b = badges[i];
            b.textContent = String(count);
            if (count > 0) {
                b.classList.remove('hidden');
                b.classList.add('inline-flex');
            } else {
                b.classList.add('hidden');
                b.classList.remove('inline-flex');
            }
        }
        if (subtitleEl) {
            subtitleEl.textContent = count + (count === 1 ? ' saved' : ' saved');
        }
    }

    function syncButtons() {
        var btns = document.querySelectorAll('.funna-save-btn');
        for (var i = 0; i < btns.length; i++) {
            var btn = btns[i];
            var id = btn.getAttribute('data-trip-id');
            if (!id && btn.getAttribute('data-trip-item')) {
                try {
                    var parsed = JSON.parse(btn.getAttribute('data-trip-item') || '{}');
                    if (parsed && parsed.id) {
                        id = String(parsed.id);
                        btn.setAttribute('data-trip-id', id);
                    }
                } catch (e) {}
            }
            var saved = hasSavedId(id);
            var variant = btn.getAttribute('data-trip-variant') || 'card';
            var heart = btn.querySelector('[data-trip-heart]');
            var label = btn.querySelector('[data-trip-btn-label]');

            btn.setAttribute('aria-pressed', saved ? 'true' : 'false');
            if (heart) {
                heart.setAttribute('fill', saved ? 'currentColor' : 'none');
                if (saved) {
                    heart.classList.remove('text-funna-red');
                } else {
                    heart.classList.add('text-funna-red');
                }
            }

            if (variant === 'hero') {
                if (saved) {
                    btn.classList.remove('bg-white', 'bg-white/15', 'hover:bg-white/25', 'hover:bg-funna-navy', 'text-funna-navy', 'border-white', 'border-white/30');
                    btn.classList.add('bg-funna-red', 'hover:bg-funna-red/90', 'text-white', 'border-funna-red');
                } else {
                    btn.classList.add('bg-white', 'hover:bg-funna-navy', 'text-funna-navy', 'border-white');
                    btn.classList.remove('bg-funna-red', 'hover:bg-funna-red/90', 'text-white', 'border-funna-red', 'bg-white/15', 'border-white/30');
                }
                if (label) label.textContent = saved ? 'Saved in My Trip' : 'Save to My Trip';
            } else if (variant === 'sidebar') {
                if (saved) {
                    btn.classList.remove('bg-funna-cream', 'hover:bg-funna-navy', 'text-funna-navy', 'border-funna-navy/15', 'hover:border-funna-navy');
                    btn.classList.add('bg-funna-red', 'hover:bg-funna-red/90', 'text-white', 'border-funna-red');
                } else {
                    btn.classList.add('bg-funna-cream', 'hover:bg-funna-navy', 'text-funna-navy', 'border-funna-navy/15', 'hover:border-funna-navy');
                    btn.classList.remove('bg-funna-red', 'hover:bg-funna-red/90', 'text-white', 'border-funna-red');
                }
                if (label) label.textContent = saved ? 'Saved in My Trip \u2713' : 'Save to My Trip \u2022 Plan for Later';
            } else if (variant === 'inline') {
                if (saved) {
                    btn.classList.remove('bg-funna-cream', 'hover:bg-funna-navy', 'text-funna-navy', 'border-funna-navy/15', 'hover:border-funna-navy');
                    btn.classList.add('bg-funna-red', 'hover:bg-funna-red/90', 'text-white', 'border-funna-red');
                } else {
                    btn.classList.add('bg-funna-cream', 'hover:bg-funna-navy', 'text-funna-navy', 'border-funna-navy/15', 'hover:border-funna-navy');
                    btn.classList.remove('bg-funna-red', 'hover:bg-funna-red/90', 'text-white', 'border-funna-red');
                }
                if (label) label.textContent = saved ? 'Saved' : 'Save to Trip';
            } else if (variant === 'popup') {
                if (saved) {
                    btn.classList.remove('bg-funna-cream', 'text-funna-navy', 'border-funna-navy/15');
                    btn.classList.add('bg-funna-red', 'text-white', 'border-funna-red');
                } else {
                    btn.classList.add('bg-funna-cream', 'text-funna-navy', 'border-funna-navy/15');
                    btn.classList.remove('bg-funna-red', 'text-white', 'border-funna-red');
                }
                if (label) label.textContent = saved ? 'Saved' : 'Save';
            } else {
                if (saved) {
                    btn.classList.remove('bg-white/95', 'bg-white/90', 'hover:bg-white', 'hover:bg-funna-navy', 'text-funna-navy', 'border-funna-navy/15', 'border-funna-navy/10');
                    btn.classList.add('bg-funna-red', 'hover:bg-funna-red/90', 'text-white', 'border-funna-red');
                } else {
                    btn.classList.add('bg-white/95', 'hover:bg-funna-navy', 'text-funna-navy', 'border-funna-navy/15');
                    btn.classList.remove('bg-funna-red', 'hover:bg-funna-red/90', 'text-white', 'border-funna-red', 'bg-white/90');
                }
                if (label) label.textContent = saved ? 'Saved' : 'Save';
            }
        }
    }

    var LOYALTY_CARD_RULES = {
        'world-of-hyatt': {
            cobrandTokens: ['hyatt'],
            transferTokens: ['chase', 'ultimate rewards', 'sapphire', 'bilt'],
            avoidTokens: ['hilton', 'marriott', 'ihg', 'wyndham', 'choice', 'delta', 'united', 'southwest', 'american airlines', 'alaska']
        },
        'hilton-honors': {
            cobrandTokens: ['hilton'],
            transferTokens: ['amex', 'american express', 'membership rewards', 'bilt'],
            avoidTokens: ['hyatt', 'marriott', 'ihg', 'wyndham', 'choice', 'delta', 'united', 'southwest', 'american airlines']
        },
        'marriott-bonvoy': {
            cobrandTokens: ['marriott', 'bonvoy'],
            transferTokens: ['chase', 'ultimate rewards', 'amex', 'membership rewards', 'bilt'],
            avoidTokens: ['hyatt', 'hilton', 'ihg', 'wyndham', 'choice', 'delta', 'united', 'southwest', 'american airlines']
        },
        'ihg-one-rewards': {
            cobrandTokens: ['ihg'],
            transferTokens: ['chase', 'ultimate rewards', 'sapphire', 'bilt'],
            avoidTokens: ['hyatt', 'hilton', 'marriott', 'wyndham', 'choice', 'delta', 'united', 'southwest']
        },
        'accor-live-limitless': {
            cobrandTokens: ['accor'],
            transferTokens: ['capital one', 'venture', 'citi', 'thankyou', 'bilt'],
            avoidTokens: ['hyatt', 'hilton', 'marriott', 'ihg', 'delta', 'united', 'southwest']
        },
        'wyndham-rewards': {
            cobrandTokens: ['wyndham'],
            transferTokens: ['capital one', 'venture', 'citi', 'thankyou'],
            avoidTokens: ['hyatt', 'hilton', 'marriott', 'ihg', 'delta', 'united', 'southwest']
        },
        'choice-privileges': {
            cobrandTokens: ['choice'],
            transferTokens: ['citi', 'thankyou', 'capital one', 'venture', 'amex'],
            avoidTokens: ['hyatt', 'hilton', 'marriott', 'ihg', 'delta', 'united', 'southwest']
        }
    };

    function selectBestCreditCard(filteredStays, totalPts) {
        var rawCards = Array.isArray(config.cards) ? config.cards : [];
        var cards = rawCards.filter(function (c) {
            var u = String((c && c.url) || '').trim().toLowerCase();
            return u.indexOf('https://') === 0 && u.indexOf('fun-na.com') === -1 && u.indexOf('/contact') === -1;
        });
        if (!cards.length) return null;

        // If user saved dining, activities, or cash stays without points stays, recommend a top dining/travel card
        if (totalPts <= 0) {
            var hasDining = state.items.some(function (it) { return it && it.silo === 'dining'; });
            for (var f = 0; f < cards.length; f++) {
                var fsid = String(cards[f].sync_id || '').toLowerCase();
                if (hasDining && fsid.indexOf('amex_gold') !== -1) return cards[f];
                if (!hasDining && fsid.indexOf('sapphire_preferred') !== -1) return cards[f];
            }
            return cards[0];
        }

        var pointsStays = filteredStays.filter(function (s) {
            return (Number(s.pts) || 0) > 0 && s.prog !== 'independent-cash' && s.prog !== 'independent-luxury';
        });
        if (!pointsStays.length) return cards[0];

        // Sort stays by total points contribution so primary loyalty program leads
        pointsStays.sort(function (a, b) {
            return ((Number(b.pts) || 0) * getStayNights(b)) - ((Number(a.pts) || 0) * getStayNights(a));
        });

        var primaryStay = pointsStays[0];
        var progNorm = norm(primaryStay.prog);
        var primaryRule = LOYALTY_CARD_RULES[primaryStay.prog] || null;
        var primaryPartnerNorms = Array.isArray(primaryStay.partners)
            ? primaryStay.partners.map(function (p) { return norm(p); })
            : [];

        var best = null;
        var bestScore = -1;

        for (var i = 0; i < cards.length; i++) {
            var c = cards[i];
            var cardIdentity = norm([c.name, c.ecosystem].join(' '));
            var partnerList = Array.isArray(c.partners) ? c.partners.map(function (p) { return norm(p); }) : [];
            var hay = norm([c.name, c.issuer, c.ecosystem].concat(c.partners || []).join(' '));
            var sid = String(c.sync_id || '').toLowerCase();
            var isFreedom = sid.indexOf('freedom') !== -1 || cardIdentity.indexOf('freedom') !== -1;
            var isDiningCard = sid.indexOf('amex_gold') !== -1 || cardIdentity.indexOf('gold card') !== -1;
            var score = 0;

            if (primaryRule) {
                // Only block rival co-brand card names/ecosystems (NOT multi-partner transferable cards)
                var blocked = false;
                for (var a = 0; a < primaryRule.avoidTokens.length; a++) {
                    if (cardIdentity.indexOf(primaryRule.avoidTokens[a]) !== -1) {
                        blocked = true;
                        break;
                    }
                }
                if (blocked) continue;

                for (var cb = 0; cb < primaryRule.cobrandTokens.length; cb++) {
                    if (cardIdentity.indexOf(primaryRule.cobrandTokens[cb]) !== -1) {
                        score += (Number(c.fee_num) > 0 ? 150 : 135);
                    }
                }
                if (progNorm && partnerList.indexOf(progNorm) !== -1) {
                    score += isDiningCard ? 60 : 95;
                }
                if (!isFreedom && !isDiningCard) {
                    for (var tt = 0; tt < primaryRule.transferTokens.length; tt++) {
                        if (cardIdentity.indexOf(primaryRule.transferTokens[tt]) !== -1) {
                            score += 35;
                        }
                    }
                }
            }

            // Secondary points-stay partner overlap
            for (var p = 0; p < primaryPartnerNorms.length; p++) {
                var tok = primaryPartnerNorms[p];
                if (tok && !isFreedom && hay.indexOf(tok.split(' ')[0]) !== -1) {
                    score += 20;
                }
            }

            if (sid.indexOf('sapphire_preferred') !== -1) score += 8;
            else if (sid.indexOf('sapphire_reserve') !== -1) score += 7;
            else if (sid.indexOf('bilt_blue') !== -1) score += 6;
            else if (sid.indexOf('amex_platinum') !== -1) score += 5;

            if (score > bestScore) {
                bestScore = score;
                best = c;
            }
        }

        return bestScore > 0 ? best : cards[0];
    }

    function renderCardBox(card, hasItems) {
        if (!cardBoxEl) return;
        if (!card || !hasItems) {
            cardBoxEl.innerHTML = '';
            cardBoxEl.classList.add('hidden');
            return;
        }

        var isAmex = Boolean(card.is_amex) || /american express|amex/i.test(String(card.issuer || ''));
        cardBoxEl.classList.remove('hidden');
        cardBoxEl.innerHTML =
            '<section class="bg-funna-navy text-white rounded-2xl p-4 sm:p-5 shadow-md border border-white/10 space-y-3" aria-label="Recommended points card">' +
                '<div class="flex items-center justify-between gap-2">' +
                    '<span class="inline-flex items-center gap-1 bg-funna-teal text-funna-navy text-[9px] font-black uppercase tracking-wider px-2.5 py-0.5 rounded-full">' +
                        esc(card.best_for || 'Top-Up Card Match') +
                    '</span>' +
                    '<span class="text-[10px] font-black uppercase tracking-widest text-white/70">' + esc(card.issuer) + '</span>' +
                '</div>' +
                '<div>' +
                    '<h4 class="text-lg font-black text-white font-heading leading-snug">' + esc(card.name) + '</h4>' +
                    (card.bonus ? '<p class="text-xs font-extrabold text-funna-teal mt-1">' + esc(card.bonus) + (card.fee ? ' &bull; ' + esc(card.fee) : '') + '</p>' : '') +
                    (card.spend ? '<p class="text-[11px] font-bold text-white/75 mt-0.5">Spend req: ' + esc(card.spend) + '</p>' : '') +
                    (card.perk ? '<p class="text-[11px] text-white/80 leading-relaxed mt-1">' + esc(card.perk) + '</p>' : '') +
                '</div>' +
                '<div class="pt-1">' +
                    '<a href="' + esc(card.url) + '"' +
                       ' target="_blank"' +
                       ' rel="nofollow sponsored noopener"' +
                       ' data-ga-event="credit_card_cta_click"' +
                       ' data-card-name="' + esc(card.name) + '"' +
                       ' data-page-type="trip_drawer"' +
                       ' class="w-full inline-flex items-center justify-center gap-1.5 py-2 px-4 rounded-full bg-funna-red text-white text-[10px] font-black uppercase tracking-wider hover:bg-white hover:text-funna-navy transition-colors shadow-sm">' +
                        'View Offer &rarr;' +
                    '</a>' +
                    '<div class="flex flex-wrap items-center justify-center gap-x-2 gap-y-0.5 mt-1.5 text-[10px] text-white/60">' +
                        (isAmex ? '<span>Welcome offers vary</span><span>&bull;</span>' : '') +
                        '<span>Rates &amp; Fees &bull; Terms Apply</span>' +
                        '<span>&bull;</span>' +
                        '<a href="#footer-disclosure" data-trip-disclosure-link class="underline hover:text-white transition-colors">Advertiser Disclosure</a>' +
                    '</div>' +
                '</div>' +
            '</section>';
    }

    function renderItemRow(item) {
        var nightsForStay = item.silo === 'stay' ? getStayNights(item) : state.nights;
        var priceText = '';
        var subMeta = '';
        var actionHtml = '';

        if (item.silo === 'stay') {
            var pts = Number(item.pts) || 0;
            var cash = Number(item.cash) || 0;
            if (pts > 0) {
                priceText = fmtNum(pts) + ' pts/nt';
                if (cash > 0) subMeta = 'Cash ~$' + fmtNum(cash) + '/nt';
            } else {
                priceText = cash > 0 ? '$' + fmtNum(cash) + '/nt' : 'Cash / Portal Stay';
            }
            if (item.book_url) {
                actionHtml =
                    '<a href="' + esc(item.book_url) + '"' +
                       ' target="_blank"' +
                       ' rel="nofollow sponsored noopener"' +
                       ' data-ga-event="stay22_booking_click"' +
                       ' data-booking-type="stay"' +
                       ' class="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-funna-cream border border-funna-navy/15 text-[10px] font-black uppercase tracking-wider text-funna-navy hover:bg-funna-navy hover:text-white transition-colors whitespace-nowrap">' +
                        'Check Rates &rarr;' +
                    '</a>';
            }
        } else if (item.silo === 'activity') {
            var actCash = Number(item.cash) || 0;
            priceText = actCash > 0 ? '$' + fmtNum(actCash) + '/adult' : 'Free';
            if (item.dur) subMeta = item.dur;
            if (item.book_url) {
                actionHtml =
                    '<a href="' + esc(item.book_url) + '"' +
                       ' target="_blank"' +
                       ' rel="nofollow sponsored noopener"' +
                       ' data-ga-event="stay22_booking_click"' +
                       ' data-booking-type="activity"' +
                       ' class="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-funna-cream border border-funna-navy/15 text-[10px] font-black uppercase tracking-wider text-funna-navy hover:bg-funna-navy hover:text-white transition-colors whitespace-nowrap">' +
                        'Tickets &rarr;' +
                    '</a>';
            }
        } else {
            var dinCash = Number(item.cash) || 55;
            priceText = (item.price || '$$') + ' (~$' + fmtNum(dinCash) + '/pp)';
            if (item.badge) subMeta = item.badge;
        }

        var stayStepperHtml = '';
        if (item.silo === 'stay') {
            stayStepperHtml =
                '<div class="inline-flex items-center gap-1 bg-funna-cream border border-funna-navy/10 rounded-full px-1.5 py-0.5">' +
                    '<button type="button" data-trip-item-nights="-1" data-trip-item-id="' + esc(item.id) + '" aria-label="Fewer nights for ' + esc(item.title) + '"' +
                            ' class="w-4 h-4 rounded-full hover:bg-funna-navy hover:text-white text-funna-navy font-black text-[10px] flex items-center justify-center transition-colors cursor-pointer">&minus;</button>' +
                    '<span class="text-[10px] font-black text-funna-navy px-1">' + nightsForStay + ' nt</span>' +
                    '<button type="button" data-trip-item-nights="1" data-trip-item-id="' + esc(item.id) + '" aria-label="More nights for ' + esc(item.title) + '"' +
                            ' class="w-4 h-4 rounded-full hover:bg-funna-navy hover:text-white text-funna-navy font-black text-[10px] flex items-center justify-center transition-colors cursor-pointer">+</button>' +
                '</div>';
        }

        return (
            '<div class="bg-white rounded-2xl border border-funna-navy/10 p-3 shadow-sm flex gap-3 items-start">' +
                '<a href="' + esc(item.url) + '" class="w-16 h-16 rounded-xl overflow-hidden bg-funna-navy shrink-0 block">' +
                    '<img src="' + esc(item.img) + '" alt="' + esc(item.title) + '" class="w-full h-full object-cover" loading="lazy">' +
                '</a>' +
                '<div class="flex-1 min-w-0">' +
                    '<div class="flex items-start justify-between gap-2">' +
                        '<div class="min-w-0">' +
                            (item.loc ? '<span class="block text-[9px] font-black uppercase tracking-wider text-funna-navy/55 truncate">' + esc(item.loc) + '</span>' : '') +
                            '<h4 class="text-sm font-black text-funna-navy font-heading leading-snug line-clamp-1">' +
                                '<a href="' + esc(item.url) + '" class="hover:text-funna-teal transition-colors">' + esc(item.title) + '</a>' +
                            '</h4>' +
                        '</div>' +
                        '<button type="button"' +
                                ' data-trip-remove="' + esc(item.id) + '"' +
                                ' aria-label="Remove ' + esc(item.title) + ' from My Trip"' +
                                ' class="p-1 rounded-full text-gray-400 hover:text-funna-red hover:bg-funna-cream transition-colors shrink-0 cursor-pointer">' +
                            '<svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/></svg>' +
                        '</button>' +
                    '</div>' +
                    '<div class="flex flex-wrap items-center gap-x-2 gap-y-1 mt-1 text-[11px] font-black text-funna-teal">' +
                        '<span>' + esc(priceText) + '</span>' +
                        (subMeta ? '<span class="text-[10px] font-bold text-gray-400">&bull; ' + esc(subMeta) + '</span>' : '') +
                    '</div>' +
                    ((stayStepperHtml || actionHtml)
                        ? '<div class="flex items-center justify-between gap-2 mt-2 pt-2 border-t border-gray-100">' +
                              '<div>' + stayStepperHtml + '</div>' +
                              '<div>' + actionHtml + '</div>' +
                          '</div>'
                        : '') +
                '</div>' +
            '</div>'
        );
    }

    function ensureEmptyStateRendered() {
        if (!emptyEl || emptyEl.getAttribute('data-hydrated')) return;
        var destUrl = String(config.destinationsUrl || '/destinations/');
        var pfUrl = String(config.pointsFinderUrl || '/points-finder/');
        emptyEl.innerHTML =
            '<div class="w-12 h-12 mx-auto rounded-full bg-funna-cream border border-funna-navy/10 flex items-center justify-center text-funna-red">' +
                '<svg class="w-6 h-6" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/></svg>' +
            '</div>' +
            '<div>' +
                '<h3 class="text-xl font-black text-funna-navy font-heading mb-1.5">' +
                    'Build Your Dream Points Trip' +
                '</h3>' +
                '<p class="text-xs sm:text-sm text-gray-500 leading-relaxed">' +
                    'Tap the heart icon on any stay, restaurant, or activity across Fun-na Travel to calculate live points needed, out-of-pocket cash, and shareable itineraries.' +
                '</p>' +
            '</div>' +
            '<div class="flex flex-col sm:flex-row gap-2.5 pt-1">' +
                '<a href="' + esc(destUrl) + '" class="flex-1 inline-flex items-center justify-center px-4 py-2.5 rounded-full bg-funna-cream border border-funna-navy/15 text-funna-navy text-[10px] font-black uppercase tracking-wider hover:bg-funna-navy hover:text-white transition-colors">' +
                    'Explore Destinations' +
                '</a>' +
                '<a href="' + esc(pfUrl) + '" class="flex-1 inline-flex items-center justify-center px-4 py-2.5 rounded-full bg-funna-red text-white text-[10px] font-black uppercase tracking-wider hover:bg-funna-navy transition-colors shadow-sm">' +
                    'Points Finder &rarr;' +
                '</a>' +
            '</div>';
        emptyEl.setAttribute('data-hydrated', '1');
    }

    function renderDrawer() {
        updateHeaderBadges();

        if (!state.items.length) {
            state.activeCity = 'all';
            ensureEmptyStateRendered();
            if (cityTabsEl) cityTabsEl.classList.add('hidden');
            if (emptyEl) emptyEl.classList.remove('hidden');
            if (contentEl) contentEl.classList.add('hidden');
            if (footerEl) footerEl.classList.add('hidden');
            return;
        }

        if (emptyEl) emptyEl.classList.add('hidden');
        if (contentEl) contentEl.classList.remove('hidden');
        if (footerEl) footerEl.classList.remove('hidden');

        // Build City Tabs if multiple destinations are saved
        var cityCounts = {};
        var cityOrder = [];
        for (var i = 0; i < state.items.length; i++) {
            var ck = getCityKey(state.items[i]);
            if (!cityCounts[ck]) {
                cityCounts[ck] = 0;
                cityOrder.push(ck);
            }
            cityCounts[ck] += 1;
        }

        if (state.activeCity !== 'all' && !cityCounts[state.activeCity]) {
            state.activeCity = 'all';
        }

        if (cityTabsEl) {
            if (cityOrder.length > 1) {
                var tabsHtml =
                    '<button type="button" data-trip-city="all" role="tab" aria-selected="' + (state.activeCity === 'all' ? 'true' : 'false') + '"' +
                            ' class="px-3 py-1 rounded-full text-[11px] font-black border shrink-0 whitespace-nowrap transition-colors cursor-pointer ' +
                            (state.activeCity === 'all' ? 'bg-funna-red text-white border-funna-red' : 'bg-funna-cream text-funna-navy border-funna-navy/10 hover:border-funna-teal') + '">' +
                        'All (' + state.items.length + ')' +
                    '</button>';
                for (var c = 0; c < cityOrder.length; c++) {
                    var cname = cityOrder[c];
                    var isCur = state.activeCity === cname;
                    tabsHtml +=
                        '<button type="button" data-trip-city="' + esc(cname) + '" role="tab" aria-selected="' + (isCur ? 'true' : 'false') + '"' +
                                ' class="px-3 py-1 rounded-full text-[11px] font-black border shrink-0 whitespace-nowrap transition-colors cursor-pointer ' +
                                (isCur ? 'bg-funna-red text-white border-funna-red' : 'bg-funna-cream text-funna-navy border-funna-navy/10 hover:border-funna-teal') + '">' +
                            esc(cname) + ' (' + cityCounts[cname] + ')' +
                        '</button>';
                }
                cityTabsEl.innerHTML = tabsHtml;
                cityTabsEl.classList.remove('hidden');
            } else {
                cityTabsEl.innerHTML = '';
                cityTabsEl.classList.add('hidden');
            }
        }

        var filtered = state.activeCity === 'all'
            ? state.items.slice()
            : state.items.filter(function (it) { return getCityKey(it) === state.activeCity; });

        var stays = filtered.filter(function (it) { return it.silo === 'stay'; });
        var activities = filtered.filter(function (it) { return it.silo === 'activity'; });
        var dining = filtered.filter(function (it) { return it.silo === 'dining'; });

        // Live Budget Calculations
        var totalPts = 0;
        var totalCashSaved = 0;
        var totalOutOfPocket = 0;

        for (var sIdx = 0; sIdx < stays.length; sIdx++) {
            var st = stays[sIdx];
            var n = getStayNights(st);
            var pts = Number(st.pts) || 0;
            var cash = Number(st.cash) || 0;
            if (pts > 0) {
                totalPts += pts * n;
                if (cash > 0) totalCashSaved += cash * n;
            } else if (cash > 0) {
                totalOutOfPocket += cash * n;
            }
        }
        for (var aIdx = 0; aIdx < activities.length; aIdx++) {
            totalOutOfPocket += (Number(activities[aIdx].cash) || 0) * state.guests;
        }
        for (var dIdx = 0; dIdx < dining.length; dIdx++) {
            totalOutOfPocket += (Number(dining[dIdx].cash) || 55) * state.guests;
        }

        if (nightsValEl) nightsValEl.textContent = String(state.nights);
        if (guestsValEl) guestsValEl.textContent = String(state.guests);
        if (ptsTotalEl) ptsTotalEl.textContent = fmtNum(totalPts) + ' pts';
        if (cashSavedEl) {
            if (totalCashSaved > 0) {
                cashSavedEl.textContent = 'Saves ~$' + fmtNum(totalCashSaved) + ' cash';
                cashSavedEl.classList.remove('hidden');
            } else {
                cashSavedEl.textContent = '';
                cashSavedEl.classList.add('hidden');
            }
        }
        if (cashTotalEl) cashTotalEl.textContent = '$' + fmtNum(totalOutOfPocket);
        lastBudget = {
            totalPoints: Math.round(totalPts),
            totalCash: Math.round(totalOutOfPocket),
            destSummary: cityOrder.slice(0, 3).join(', ')
        };

        // Render Grouped Sections
        var sectionSpecs = [
            { key: 'stay', label: 'Stays', rows: stays },
            { key: 'activity', label: 'Activities & Tours', rows: activities },
            { key: 'dining', label: 'Curated Dining', rows: dining }
        ];
        var groupsHtml = '';
        for (var g = 0; g < sectionSpecs.length; g++) {
            var spec = sectionSpecs[g];
            if (!spec.rows.length) continue;
            groupsHtml +=
                '<div class="space-y-2">' +
                    '<div class="flex items-center justify-between px-1">' +
                        '<h3 class="text-[11px] font-black uppercase tracking-[0.16em] text-funna-navy/70">' + esc(spec.label) + '</h3>' +
                        '<span class="text-[10px] font-black text-funna-teal">' + spec.rows.length + '</span>' +
                    '</div>' +
                    '<div class="space-y-2.5">' +
                        spec.rows.map(renderItemRow).join('') +
                    '</div>' +
                '</div>';
        }
        if (groupsEl) groupsEl.innerHTML = groupsHtml;

        // Update Side-by-Side Compare Bridge Link
        if (compareLinkEl) {
            if (stays.length >= 1) {
                var cmpIds = stays.slice(0, 3).map(function (st) { return st.id; }).join(',');
                compareLinkEl.setAttribute('href', '/compare/?ids=' + encodeURIComponent(cmpIds) + '&nights=' + encodeURIComponent(state.nights));
                compareLinkEl.textContent = 'Compare Stays (' + Math.min(3, stays.length) + ') \u2192';
                compareLinkEl.classList.remove('hidden');
            } else {
                compareLinkEl.classList.add('hidden');
            }
        }

        // Render Smart Card Match
        var bestCard = selectBestCreditCard(stays, totalPts);
        renderCardBox(bestCard, filtered.length > 0);
    }

    function openDrawer() {
        if (isOpen) return;
        isOpen = true;
        renderDrawer();
        drawerEl.classList.remove('hidden');
        drawerEl.setAttribute('aria-hidden', 'false');
        document.body.style.overflow = 'hidden';

        window.requestAnimationFrame(function () {
            if (backdropEl) {
                backdropEl.classList.remove('opacity-0');
                backdropEl.classList.add('opacity-100');
            }
            if (panelEl) {
                panelEl.classList.remove('translate-x-full');
                panelEl.classList.add('translate-x-0');
            }
        });

        if (closeBtnEl) {
            window.setTimeout(function () { closeBtnEl.focus(); }, 60);
        }

        sendGaEvent('trip_drawer_opened', {
            saved_count: state.items.length,
            page_path: window.location ? window.location.pathname : '/'
        });
    }

    function closeDrawer() {
        if (!isOpen) return;
        isOpen = false;
        drawerEl.setAttribute('aria-hidden', 'true');
        document.body.style.overflow = '';

        if (backdropEl) {
            backdropEl.classList.remove('opacity-100');
            backdropEl.classList.add('opacity-0');
        }
        if (panelEl) {
            panelEl.classList.remove('translate-x-0');
            panelEl.classList.add('translate-x-full');
        }

        window.setTimeout(function () {
            if (!isOpen) drawerEl.classList.add('hidden');
        }, 280);
    }

    var toastEl = null;
    var toastTimer = null;

    function showFloatingToast(item, added) {
        if (isOpen) return;
        if (!toastEl) {
            toastEl = document.createElement('div');
            toastEl.id = 'funna-trip-toast';
            toastEl.setAttribute('data-nosnippet', '');
            toastEl.setAttribute('role', 'status');
            toastEl.setAttribute('aria-live', 'polite');
            toastEl.className = 'fixed bottom-5 right-5 z-[9995] max-w-sm bg-funna-navy text-white rounded-2xl shadow-2xl border border-white/15 px-4 py-3 flex items-center gap-3 transition-all duration-200';
            document.body.appendChild(toastEl);
        }
        var cleanTitle = String((item && item.title) || 'Item').trim();
        if (cleanTitle.length > 36) cleanTitle = cleanTitle.slice(0, 34) + '\u2026';
        var count = state.items.length;

        if (added) {
            toastEl.innerHTML =
                '<div class="w-8 h-8 rounded-full bg-funna-red flex items-center justify-center shrink-0">' +
                    '<svg class="w-4 h-4 text-white" viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/></svg>' +
                '</div>' +
                '<div class="min-w-0 flex-1">' +
                    '<p class="text-xs font-black leading-snug truncate">Saved &ldquo;' + esc(cleanTitle) + '&rdquo;</p>' +
                    '<p class="text-[11px] text-white/75 font-semibold">Added to your saved trip shortlist</p>' +
                '</div>' +
                '<button type="button" data-trip-open class="px-3 py-1.5 rounded-full bg-funna-teal text-funna-navy hover:bg-white text-[10px] font-black uppercase tracking-wider transition-colors cursor-pointer shrink-0">' +
                    'My Trip (' + count + ')' +
                '</button>';
        } else {
            toastEl.innerHTML =
                '<div class="min-w-0 flex-1">' +
                    '<p class="text-xs font-bold text-white/90 truncate">Removed &ldquo;' + esc(cleanTitle) + '&rdquo; from My Trip</p>' +
                '</div>' +
                (count > 0
                    ? '<button type="button" data-trip-open class="px-2.5 py-1 rounded-full bg-white/15 hover:bg-white/25 text-white text-[10px] font-black uppercase tracking-wider transition-colors cursor-pointer shrink-0">My Trip (' + count + ')</button>'
                    : '');
        }
        toastEl.classList.remove('hidden');
        if (toastTimer) window.clearTimeout(toastTimer);
        toastTimer = window.setTimeout(function () {
            if (toastEl) toastEl.classList.add('hidden');
        }, 4200);
    }

    function toggleItem(item) {
        if (!item || !parseInt(item.id, 10)) return false;
        var numId = parseInt(item.id, 10);
        var idx = -1;
        for (var i = 0; i < state.items.length; i++) {
            if (parseInt(state.items[i].id, 10) === numId) {
                idx = i;
                break;
            }
        }

        var added = false;
        if (idx !== -1) {
            state.items.splice(idx, 1);
            sendGaEvent('trip_item_removed', {
                item_id: numId,
                silo: item.silo || '',
                city: item.city || ''
            });
        } else {
            item.id = numId;
            state.items.push(item);
            added = true;
            sendGaEvent('trip_item_saved', {
                item_id: numId,
                silo: item.silo || '',
                city: item.city || '',
                saved_count: state.items.length
            });
        }

        saveState();
        renderDrawer();
        syncButtons();
        showFloatingToast(item, added);
        return added;
    }

    function removeItemById(id) {
        var numId = parseInt(id, 10);
        if (!numId) return;
        for (var i = 0; i < state.items.length; i++) {
            if (parseInt(state.items[i].id, 10) === numId) {
                var removed = state.items.splice(i, 1)[0];
                sendGaEvent('trip_item_removed', {
                    item_id: numId,
                    silo: (removed && removed.silo) || '',
                    city: (removed && removed.city) || ''
                });
                break;
            }
        }
        saveState();
        renderDrawer();
        syncButtons();
    }

    function buildShareUrl() {
        var ids = state.items.map(function (it) { return parseInt(it.id, 10); }).filter(function (n) { return n > 0; }).slice(0, MAX_HYDRATE_IDS);
        var url = new URL(window.location.href);
        if (ids.length) {
            url.searchParams.set('trip', ids.join(','));
            url.searchParams.set('nights', String(state.nights));
            url.searchParams.set('guests', String(state.guests));
        } else {
            url.searchParams.delete('trip');
        }
        return url.toString();
    }

    function copyTextToClipboard(text, onDone) {
        if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
            navigator.clipboard.writeText(text).then(function () {
                onDone(true);
            }).catch(function () {
                fallbackCopy(text, onDone);
            });
            return;
        }
        fallbackCopy(text, onDone);
    }

    function fallbackCopy(text, onDone) {
        var ok = false;
        try {
            var ta = document.createElement('textarea');
            ta.value = text;
            ta.setAttribute('readonly', '');
            ta.style.position = 'fixed';
            ta.style.opacity = '0';
            document.body.appendChild(ta);
            ta.select();
            ok = document.execCommand('copy');
            document.body.removeChild(ta);
        } catch (e) {}
        onDone(ok);
    }

    function hydrateSharedTripFromUrl() {
        if (!window.location || !window.location.search) return;
        var params = new URLSearchParams(window.location.search);
        var rawTrip = (params.get('trip') || '').trim();
        if (!rawTrip) return;

        var ids = [];
        var seen = {};
        rawTrip.split(',').forEach(function (part) {
            var n = parseInt(part, 10);
            if (n > 0 && !seen[n] && ids.length < MAX_HYDRATE_IDS) {
                seen[n] = true;
                ids.push(n);
            }
        });
        if (!ids.length) return;

        var urlNights = params.get('nights');
        if (urlNights !== null) state.nights = clamp(urlNights, 1, MAX_NIGHTS, state.nights);
        var urlGuests = params.get('guests');
        if (urlGuests !== null) state.guests = clamp(urlGuests, 1, MAX_GUESTS, state.guests);

        var endpoint = String(config.hydrateUrl || '/wp-json/funna/v1/trip-hydrate');
        endpoint += (endpoint.indexOf('?') === -1 ? '?ids=' : '&ids=') + encodeURIComponent(ids.join(','));

        window.fetch(endpoint, { credentials: 'omit' })
            .then(function (resp) {
                if (!resp.ok) throw new Error('Hydrate HTTP ' + resp.status);
                return resp.json();
            })
            .then(function (items) {
                if (!Array.isArray(items) || !items.length) return;
                for (var i = 0; i < items.length; i++) {
                    var item = items[i];
                    if (!item || !parseInt(item.id, 10)) continue;
                    var numId = parseInt(item.id, 10);
                    if (!hasSavedId(numId)) {
                        item.id = numId;
                        state.items.push(item);
                    }
                }
                state.activeCity = 'all';
                saveState();
                renderDrawer();
                syncButtons();
                openDrawer();
                showBanner('Shared trip loaded!');
            })
            .catch(function () {});
    }

    // Event bindings inside drawer
    if (nightsDecEl) {
        nightsDecEl.addEventListener('click', function () {
            if (state.nights > 1) {
                state.nights -= 1;
                saveState();
                renderDrawer();
            }
        });
    }
    if (nightsIncEl) {
        nightsIncEl.addEventListener('click', function () {
            if (state.nights < MAX_NIGHTS) {
                state.nights += 1;
                saveState();
                renderDrawer();
            }
        });
    }
    if (guestsDecEl) {
        guestsDecEl.addEventListener('click', function () {
            if (state.guests > 1) {
                state.guests -= 1;
                saveState();
                renderDrawer();
            }
        });
    }
    if (guestsIncEl) {
        guestsIncEl.addEventListener('click', function () {
            if (state.guests < MAX_GUESTS) {
                state.guests += 1;
                saveState();
                renderDrawer();
            }
        });
    }
    if (clearBtnEl) {
        clearBtnEl.addEventListener('click', function () {
            state.items = [];
            state.activeCity = 'all';
            saveState();
            renderDrawer();
            syncButtons();
        });
    }
    if (copyBtnEl) {
        copyBtnEl.addEventListener('click', function () {
            var shareUrl = buildShareUrl();
            copyTextToClipboard(shareUrl, function () {
                showBanner('Link Copied!');
                if (copyLabelEl) {
                    copyLabelEl.textContent = 'Link Copied!';
                    window.setTimeout(function () {
                        if (copyLabelEl) copyLabelEl.textContent = 'Copy Shareable Trip Link';
                    }, 2200);
                }
                sendGaEvent('trip_link_copied', {
                    saved_count: state.items.length,
                    nights: state.nights,
                    guests: state.guests
                });
            });
        });
    }
    if (bannerDismissEl) {
        bannerDismissEl.addEventListener('click', hideBanner);
    }
    if (leadFormEl && leadEmailEl && leadSubmitEl && leadStatusEl) {
        leadFormEl.addEventListener('submit', function (evt) {
            evt.preventDefault();
            var email = String(leadEmailEl.value || '').trim();
            if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
                leadStatusEl.textContent = 'Please enter a valid email address.';
                leadStatusEl.className = 'text-[11px] font-bold leading-snug text-funna-red';
                return;
            }
            var tripIds = state.items
                .map(function (it) { return parseInt(it.id, 10); })
                .filter(function (n) { return n > 0; })
                .slice(0, MAX_HYDRATE_IDS);
            var hpVal = leadHpEl ? String(leadHpEl.value || '') : '';
            var endpoint = String(config.subscribeUrl || '/wp-json/funna/v1/subscribe-trip');

            leadSubmitEl.disabled = true;
            var origHtml = leadSubmitEl.innerHTML;
            leadSubmitEl.textContent = 'Sending\u2026';

            window.fetch(endpoint, {
                method: 'POST',
                credentials: 'omit',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    email: email,
                    source: 'trip_drawer',
                    trip_ids: tripIds,
                    nights: state.nights,
                    guests: state.guests,
                    share_url: buildShareUrl(),
                    destination_summary: lastBudget.destSummary || '',
                    total_points: lastBudget.totalPoints || 0,
                    total_cash: lastBudget.totalCash || 0,
                    hp_field: hpVal
                })
            })
                .then(function (resp) {
                    return resp.json().then(function (body) { return { status: resp.status, body: body }; });
                })
                .then(function (res) {
                    leadSubmitEl.disabled = false;
                    leadSubmitEl.innerHTML = origHtml;
                    if (res.status >= 200 && res.status < 300 && res.body && res.body.ok) {
                        leadEmailEl.value = '';
                        leadStatusEl.textContent = res.body.message || 'Sent! Check your inbox for your saved itinerary.';
                        leadStatusEl.className = 'text-[11px] font-bold leading-snug text-funna-teal';
                        showBanner('Itinerary & alerts saved!');
                        sendGaEvent('generate_lead', {
                            lead_source: 'trip_drawer',
                            saved_count: tripIds.length,
                            total_points: lastBudget.totalPoints || 0
                        });
                    } else {
                        leadStatusEl.textContent = (res.body && res.body.message) || 'Could not send itinerary right now. Please try again.';
                        leadStatusEl.className = 'text-[11px] font-bold leading-snug text-funna-red';
                    }
                })
                .catch(function () {
                    leadSubmitEl.disabled = false;
                    leadSubmitEl.innerHTML = origHtml;
                    leadStatusEl.textContent = 'Network error. Please try again shortly.';
                    leadStatusEl.className = 'text-[11px] font-bold leading-snug text-funna-red';
                });
        });
    }

    // Global click delegation for save buttons, drawer triggers & internal drawer controls
    document.addEventListener('click', function (evt) {
        var target = evt.target;
        if (!target || typeof target.closest !== 'function') return;

        var saveBtn = target.closest('.funna-save-btn');
        if (saveBtn) {
            evt.preventDefault();
            evt.stopPropagation();
            var raw = saveBtn.getAttribute('data-trip-item');
            if (!raw) return;
            try {
                var item = JSON.parse(raw);
                toggleItem(item);
            } catch (e) {}
            return;
        }

        if (target.closest('[data-trip-open]')) {
            evt.preventDefault();
            openDrawer();
            return;
        }

        if (target.closest('[data-trip-close]')) {
            evt.preventDefault();
            closeDrawer();
            return;
        }

        if (target.closest('[data-trip-disclosure-link]')) {
            closeDrawer();
            return;
        }

        var removeBtn = target.closest('[data-trip-remove]');
        if (removeBtn) {
            evt.preventDefault();
            removeItemById(removeBtn.getAttribute('data-trip-remove'));
            return;
        }

        var cityBtn = target.closest('[data-trip-city]');
        if (cityBtn) {
            evt.preventDefault();
            state.activeCity = cityBtn.getAttribute('data-trip-city') || 'all';
            saveState();
            renderDrawer();
            return;
        }

        var itemNightsBtn = target.closest('[data-trip-item-nights]');
        if (itemNightsBtn) {
            evt.preventDefault();
            var delta = parseInt(itemNightsBtn.getAttribute('data-trip-item-nights'), 10) || 0;
            var itemId = parseInt(itemNightsBtn.getAttribute('data-trip-item-id'), 10);
            for (var i = 0; i < state.items.length; i++) {
                if (parseInt(state.items[i].id, 10) === itemId) {
                    var currentN = getStayNights(state.items[i]);
                    state.items[i].nights = clamp(currentN + delta, 1, MAX_NIGHTS, currentN);
                    break;
                }
            }
            saveState();
            renderDrawer();
        }
    });

    document.addEventListener('keydown', function (evt) {
        if (evt.key === 'Escape' && isOpen) {
            closeDrawer();
        }
    });

    window.FunnaTrip = {
        open: openDrawer,
        close: closeDrawer,
        toggleItem: toggleItem,
        syncButtons: syncButtons,
        getState: function () { return state; }
    };

    renderDrawer();
    syncButtons();
    hydrateSharedTripFromUrl();
})();
