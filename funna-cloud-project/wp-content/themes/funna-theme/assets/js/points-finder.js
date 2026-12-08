/**
 * Fun-na Travel — Points Finder ("Where Can My Points Take Me?") Reverse-Search Engine
 */
(function () {
    'use strict';

    var dataEl = document.getElementById('funna-pf-data');
    if (!dataEl) {
        return;
    }

    var DATASET = { stays: [], routes: [], airports: [], regions: [], cards: [] };
    try {
        DATASET = JSON.parse(dataEl.textContent || '{}');
    } catch (e) {
        return;
    }

    var stays = Array.isArray(DATASET.stays) ? DATASET.stays : [];
    var routes = Array.isArray(DATASET.routes) ? DATASET.routes : [];
    var rawCards = Array.isArray(DATASET.cards) ? DATASET.cards : [];
    var cards = rawCards.filter(function (c) {
        var u = String((c && c.url) || '').trim().toLowerCase();
        return u.indexOf('https://') === 0 && u.indexOf('fun-na.com') === -1 && u.indexOf('/contact') === -1;
    });

    // DOM elements
    var elCurrency = document.getElementById('pf-currency');
    var elSlider = document.getElementById('pf-points-slider');
    var elInput = document.getElementById('pf-points-input');
    var elNightsDec = document.getElementById('pf-nights-dec');
    var elNightsInc = document.getElementById('pf-nights-inc');
    var elNightsLabel = document.getElementById('pf-nights-label');
    var elAirport = document.getElementById('pf-airport');
    var elRegion = document.getElementById('pf-region');
    var elFamily = document.getElementById('pf-family-toggle');
    var elSort = document.getElementById('pf-sort');
    var elReset = document.getElementById('pf-reset');
    var elEmptyReset = document.getElementById('pf-empty-reset');

    var elSummaryHeadline = document.getElementById('pf-summary-headline');
    var elSummarySubline = document.getElementById('pf-summary-subline');
    var elStatCpp = document.getElementById('pf-stat-cpp');
    var elStatCash = document.getElementById('pf-stat-cash');
    var elStatRoutes = document.getElementById('pf-stat-routes');
    var elShowingCount = document.getElementById('pf-showing-count');

    var elStaysGrid = document.getElementById('pf-stays-grid');
    var elStaysEmpty = document.getElementById('pf-stays-empty');
    var elLoadMoreWrap = document.getElementById('pf-load-more-wrap');
    var elLoadMore = document.getElementById('pf-load-more');

    var elRoutesSection = document.getElementById('pf-routes-section');
    var elRoutesCount = document.getElementById('pf-routes-count');
    var elRoutesGrid = document.getElementById('pf-routes-grid');

    var elAlmostWrap = document.getElementById('pf-almost-wrap');
    var elAlmostGrid = document.getElementById('pf-almost-grid');
    var elCardsHeading = document.getElementById('pf-cards-heading');
    var elCardsGrid = document.getElementById('pf-cards-grid');

    var PAGE_SIZE = 24;
    var state = {
        currency: 'all',
        points: 100000,
        nights: 3,
        airport: 'any',
        region: 'all',
        family: false,
        sort: 'cpp',
        visibleCount: PAGE_SIZE
    };

    var CURRENCY_RULES = {
        chase: {
            label: 'Chase Ultimate Rewards',
            loyaltySlugs: ['world-of-hyatt', 'marriott-bonvoy', 'ihg-one-rewards'],
            partnerTokens: ['chase', 'ultimate rewards'],
            cardTokens: ['sapphire', 'chase', 'ultimate rewards', 'freedom']
        },
        amex: {
            label: 'Amex Membership Rewards',
            loyaltySlugs: ['hilton-honors', 'marriott-bonvoy', 'choice-privileges'],
            partnerTokens: ['amex', 'american express', 'membership rewards'],
            cardTokens: ['platinum', 'gold card', 'membership rewards', 'american express', 'hilton']
        },
        capital_one: {
            label: 'Capital One Miles',
            loyaltySlugs: ['accor-live-limitless', 'choice-privileges', 'wyndham-rewards'],
            partnerTokens: ['capital one'],
            cardTokens: ['capital one', 'venture', 'bilt', 'sapphire']
        },
        citi: {
            label: 'Citi ThankYou Points',
            loyaltySlugs: ['choice-privileges', 'wyndham-rewards', 'accor-live-limitless'],
            partnerTokens: ['citi', 'thankyou'],
            cardTokens: ['citi', 'strata', 'thankyou', 'bilt', 'platinum']
        },
        bilt: {
            label: 'Bilt Rewards',
            loyaltySlugs: ['world-of-hyatt', 'ihg-one-rewards', 'accor-live-limitless'],
            partnerTokens: ['bilt'],
            cardTokens: ['bilt', 'sapphire', 'world of hyatt']
        },
        hyatt: {
            label: 'World of Hyatt',
            loyaltySlugs: ['world-of-hyatt'],
            partnerTokens: ['hyatt'],
            cardTokens: ['world of hyatt', 'sapphire', 'bilt']
        },
        marriott: {
            label: 'Marriott Bonvoy',
            loyaltySlugs: ['marriott-bonvoy'],
            partnerTokens: ['marriott', 'bonvoy'],
            cardTokens: ['marriott bonvoy', 'sapphire', 'platinum', 'bilt']
        },
        hilton: {
            label: 'Hilton Honors',
            loyaltySlugs: ['hilton-honors'],
            partnerTokens: ['hilton'],
            cardTokens: ['hilton honors', 'platinum', 'bilt']
        },
        ihg: {
            label: 'IHG One Rewards',
            loyaltySlugs: ['ihg-one-rewards'],
            partnerTokens: ['ihg'],
            cardTokens: ['ihg one rewards', 'sapphire', 'bilt']
        },
        accor: {
            label: 'Accor Live Limitless',
            loyaltySlugs: ['accor-live-limitless'],
            partnerTokens: ['accor'],
            cardTokens: ['accor live limitless', 'bilt', 'sapphire']
        },
        choice: {
            label: 'Choice Privileges',
            loyaltySlugs: ['choice-privileges'],
            partnerTokens: ['choice'],
            cardTokens: ['choice privileges', 'platinum', 'sapphire']
        },
        wyndham: {
            label: 'Wyndham Rewards',
            loyaltySlugs: ['wyndham-rewards'],
            partnerTokens: ['wyndham'],
            cardTokens: ['wyndham rewards', 'bilt', 'sapphire']
        }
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

    function stayMatchesCurrency(stay, currency) {
        if (currency === 'all' || !CURRENCY_RULES[currency]) {
            return true;
        }
        var rule = CURRENCY_RULES[currency];
        var slug = String(stay.loyalty_program || '').toLowerCase();
        if (rule.loyaltySlugs.indexOf(slug) !== -1) {
            return true;
        }
        // For direct hotel programs (hyatt/marriott/hilton/ihg/accor/choice/wyndham), match strictly by loyalty slug
        var isDirectHotel = ['hyatt', 'marriott', 'hilton', 'ihg', 'accor', 'choice', 'wyndham'].indexOf(currency) !== -1;
        if (isDirectHotel) {
            return false;
        }
        var partners = Array.isArray(stay.transfer_partners) ? stay.transfer_partners : [];
        for (var i = 0; i < partners.length; i++) {
            var pNorm = norm(partners[i]);
            for (var j = 0; j < rule.partnerTokens.length; j++) {
                if (pNorm.indexOf(rule.partnerTokens[j]) !== -1) {
                    return true;
                }
            }
        }
        return false;
    }

    function routeMatchesCurrency(route, currency) {
        if (currency === 'all' || !CURRENCY_RULES[currency]) {
            return true;
        }
        var rule = CURRENCY_RULES[currency];
        var partners = Array.isArray(route.transfer_partners) ? route.transfer_partners : [];
        var hay = norm([route.airline, route.program].concat(partners).join(' '));
        for (var i = 0; i < rule.partnerTokens.length; i++) {
            if (hay.indexOf(rule.partnerTokens[i]) !== -1) {
                return true;
            }
        }
        return false;
    }

    function calcStayMetrics(stay, nights) {
        var ptsNight = Number(stay.points_low) || 0;
        var slug = String(stay.loyalty_program || '').toLowerCase();
        if (state.currency === 'bilt' && slug === 'world-of-hyatt' && Number(DATASET.bilt_hyatt_mult) > 1) {
            ptsNight = Math.ceil(ptsNight * Number(DATASET.bilt_hyatt_mult));
        }
        var cashNight = Number(stay.cash_low) || 0;
        var feeNight = stay.waives_resort_fee ? (Number(stay.resort_fee) || 0) : 0;
        var totalPts = ptsNight * nights;
        var totalCashSaved = (cashNight + feeNight) * nights;
        var cpp = ptsNight > 0 ? ((cashNight + feeNight) / ptsNight) * 100 : 0;
        return {
            totalPts: totalPts,
            totalCashSaved: totalCashSaved,
            cpp: cpp
        };
    }

    function findPairedRoute(stay, matchingRoutes) {
        if (state.airport === 'any' || !matchingRoutes.length) {
            return null;
        }
        var destNorm = norm(stay.destination_name);
        if (!destNorm) {
            return null;
        }
        for (var i = 0; i < matchingRoutes.length; i++) {
            var r = matchingRoutes[i];
            var rDest = norm(r.dest_city);
            if (rDest && (rDest.indexOf(destNorm) !== -1 || destNorm.indexOf(rDest) !== -1)) {
                return r;
            }
        }
        return null;
    }

    function renderStayCard(entry, isAlmost) {
        var s = entry.stay;
        var m = entry.metrics;
        var cppVal = m.cpp;
        var isHighCpp = cppVal >= 2.0;
        var cppBadgeCls = isHighCpp
            ? 'bg-funna-teal text-white'
            : (cppVal >= 1.2 ? 'bg-amber-100 text-funna-navy' : 'bg-gray-100 text-gray-600');
        var locText = [s.destination_name, s.country].filter(Boolean).join(', ');
        var remaining = state.points - m.totalPts;
        var gap = m.totalPts - state.points;

        var routeBadgeHtml = '';
        if (entry.pairedRoute) {
            var pr = entry.pairedRoute;
            var durText = pr.duration ? ' • ' + esc(pr.duration) + 'h' : '';
            routeBadgeHtml =
                '<div class="mb-3 inline-flex items-center gap-1.5 text-[10px] font-black text-funna-navy bg-funna-teal/15 border border-funna-teal/30 px-2.5 py-1 rounded-full">' +
                    '<i data-lucide="plane" class="w-3 h-3 text-funna-teal shrink-0"></i>' +
                    '<span>Pairs with ' + esc(pr.origin_code) + ' &rarr; ' + esc(pr.dest_code) + durText + '</span>' +
                '</div>';
        }

        var statusPillHtml = isAlmost
            ? '<span class="inline-flex items-center gap-1 text-[10px] font-black text-funna-red bg-funna-red/10 border border-funna-red/20 px-2.5 py-0.5 rounded-full">Only ' + fmtNum(gap) + ' pts away</span>'
            : '<span class="inline-flex items-center gap-1 text-[10px] font-bold text-funna-teal">' + fmtNum(remaining) + ' pts left over</span>';

        var relUrl = String(s.url || '').replace(/^https?:\/\/[^/]+/, '') || String(s.url || '');
        var tripItem = {
            id: s.id,
            silo: 'stay',
            title: s.title,
            url: relUrl,
            img: s.image || '',
            loc: locText,
            city: s.destination_name || '',
            slug: s.location_slug || '',
            pts: Number(s.points_low) || 0,
            cash: Number(s.cash_low) || 0,
            prog: s.loyalty_program || '',
            partners: Array.isArray(s.transfer_partners) ? s.transfer_partners : [],
            book_url: s.stay22_url || ''
        };
        var saveBtnHtml =
            '<button type="button" data-nosnippet' +
            ' class="funna-save-btn inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-white/95 hover:bg-funna-navy text-funna-navy hover:text-white border border-funna-navy/15 backdrop-blur-md shadow-md text-[10px] font-black uppercase tracking-wider transition-all cursor-pointer absolute top-3 right-3 z-20"' +
            ' data-trip-variant="card"' +
            ' data-trip-id="' + esc(s.id) + '"' +
            ' data-trip-item="' + esc(JSON.stringify(tripItem)) + '"' +
            ' aria-pressed="false"' +
            ' aria-label="Save ' + esc(s.title) + ' to My Trip"' +
            ' title="Save ' + esc(s.title) + ' to My Trip for later">' +
                '<svg data-trip-heart class="w-3.5 h-3.5 shrink-0 text-funna-red transition-transform" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/></svg>' +
                '<span data-trip-btn-label>Save</span>' +
            '</button>';

        var cmpSummary = {
            id: s.id,
            title: s.title,
            city: s.destination_name || '',
            img: s.image || '',
            url: relUrl
        };
        var compareBtnHtml =
            '<button type="button"' +
            ' class="funna-compare-btn inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-white/90 hover:bg-white text-funna-navy border border-funna-navy/15 backdrop-blur-md shadow-md text-[10px] font-black uppercase tracking-wider transition-all cursor-pointer absolute bottom-3 right-3 z-20"' +
            ' data-compare-variant="card"' +
            ' data-compare-id="' + esc(s.id) + '"' +
            ' data-compare-item="' + esc(JSON.stringify(cmpSummary)) + '"' +
            ' aria-pressed="false"' +
            ' aria-label="Compare ' + esc(s.title) + ' side-by-side">' +
                '<svg class="w-3.5 h-3.5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="18" cy="18" r="3"/><circle cx="6" cy="6" r="3"/><path d="M13 6h3a2 2 0 0 1 2 2v7"/><path d="M11 18H8a2 2 0 0 1-2-2V9"/></svg>' +
                '<span data-compare-btn-label>+ Compare</span>' +
            '</button>';

        var inlineSaveBtnHtml =
            '<button type="button" data-nosnippet' +
            ' class="funna-save-btn inline-flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-full bg-funna-cream hover:bg-funna-navy text-funna-navy hover:text-white border border-funna-navy/15 text-[10px] font-black uppercase tracking-wider transition-colors cursor-pointer w-full"' +
            ' data-trip-variant="inline"' +
            ' data-trip-id="' + esc(s.id) + '"' +
            ' data-trip-item="' + esc(JSON.stringify(tripItem)) + '"' +
            ' aria-pressed="false"' +
            ' aria-label="Save ' + esc(s.title) + ' to My Trip"' +
            ' title="Save ' + esc(s.title) + ' to My Trip for later">' +
                '<svg data-trip-heart class="w-3.5 h-3.5 shrink-0 text-funna-red transition-transform" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/></svg>' +
                '<span data-trip-btn-label>Save to Trip</span>' +
            '</button>';

        return (
            '<article class="group bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden hover:shadow-xl hover:shadow-funna-navy/10 hover:-translate-y-1 transition-all duration-300 flex flex-col">' +
                '<div class="relative h-44 overflow-hidden bg-funna-navy">' +
                    '<img src="' + esc(s.image) + '" alt="' + esc(s.title) + '" loading="lazy" class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500 ease-out">' +
                    '<div class="absolute top-3 left-3 max-w-[calc(100%-5.75rem)] bg-funna-navy/85 backdrop-blur-md border border-white/20 px-2.5 py-1 rounded-full text-[10px] font-black text-white tracking-wider uppercase truncate">' +
                        esc(s.loyalty_label) +
                    '</div>' +
                    saveBtnHtml +
                    compareBtnHtml +
                    (cppVal > 0
                        ? '<div class="absolute bottom-3 left-3 px-2.5 py-1 rounded-full text-[10px] font-black shadow-md ' + cppBadgeCls + '">' + cppVal.toFixed(2) + '&cent;/pt</div>'
                        : '') +
                '</div>' +
                '<div class="p-4 md:p-5 flex flex-col flex-grow">' +
                    '<div class="flex items-center justify-between gap-2 mb-1 text-[10px] font-black uppercase tracking-wider text-funna-navy/60">' +
                        '<span class="inline-flex items-center gap-1 truncate"><i data-lucide="map-pin" class="w-3 h-3 text-funna-red shrink-0"></i><span class="truncate">' + esc(locText) + '</span></span>' +
                        (s.waives_resort_fee ? '<span class="text-funna-teal shrink-0">$0 Resort Fee</span>' : '') +
                    '</div>' +
                    '<h3 class="text-lg md:text-xl font-black text-funna-navy font-heading leading-snug mb-2 group-hover:text-funna-teal transition-colors line-clamp-2">' +
                        '<a href="' + esc(s.url) + '">' + esc(s.title) + '</a>' +
                    '</h3>' +
                    routeBadgeHtml +
                    '<div class="grid grid-cols-2 gap-2 bg-funna-cream/70 rounded-xl p-2.5 border border-funna-navy/5 mb-3">' +
                        '<div>' +
                            '<span class="block text-[9px] font-black uppercase tracking-wider text-gray-400">' + state.nights + (state.nights === 1 ? ' Night' : ' Nights') + ' Total</span>' +
                            '<span class="text-sm font-black text-funna-navy">' + fmtNum(m.totalPts) + ' pts</span>' +
                        '</div>' +
                        '<div>' +
                            '<span class="block text-[9px] font-black uppercase tracking-wider text-gray-400">Est. Cash Saved</span>' +
                            '<span class="text-sm font-black text-funna-teal">' + (m.totalCashSaved > 0 ? '$' + fmtNum(m.totalCashSaved) : 'Varies') + '</span>' +
                        '</div>' +
                    '</div>' +
                    '<div class="mb-3">' + statusPillHtml + '</div>' +
                    '<div class="mt-auto pt-3 border-t border-gray-100 space-y-2">' +
                        '<div class="grid grid-cols-1 sm:grid-cols-2 gap-2">' +
                            '<a href="' + esc(s.url) + '" class="inline-flex items-center justify-center px-3 py-2 bg-funna-red text-white text-[10px] font-black tracking-brand rounded-full hover:bg-funna-navy transition-colors whitespace-nowrap">' +
                                'View Hotel Guide &rarr;' +
                            '</a>' +
                            '<a href="' + esc(s.stay22_url) + '" target="_blank" rel="nofollow sponsored noopener" data-ga-event="stay22_booking_click" data-booking-type="stay" class="inline-flex items-center justify-center px-3 py-2 bg-funna-cream text-funna-navy border border-funna-navy/15 text-[10px] font-black uppercase tracking-wider rounded-full hover:bg-funna-navy hover:text-white transition-colors whitespace-nowrap">' +
                                'Check Cash Rates &rarr;' +
                            '</a>' +
                        '</div>' +
                        inlineSaveBtnHtml +
                    '</div>' +
                '</div>' +
            '</article>'
        );
    }

    function renderRouteCard(r) {
        var chips = (r.transfer_partners || []).slice(0, 3).map(function (tp) {
            return '<span class="text-[9px] font-black uppercase bg-funna-cream text-funna-teal px-2 py-0.5 rounded border border-funna-teal/15">' + esc(tp) + '</span>';
        }).join('');
        return (
            '<article class="bg-white rounded-2xl border border-funna-navy/10 p-4 shadow-sm flex flex-col justify-between gap-3">' +
                '<div>' +
                    '<div class="flex items-center justify-between gap-2 mb-1.5">' +
                        '<span class="text-xs font-black text-funna-navy bg-funna-cream px-2.5 py-0.5 rounded-full border border-funna-navy/10">' +
                            esc(r.origin_code || r.origin_city) + ' &rarr; ' + esc(r.dest_code || r.dest_city) +
                        '</span>' +
                        (r.is_direct ? '<span class="text-[10px] font-black uppercase text-funna-teal">Nonstop</span>' : '') +
                    '</div>' +
                    '<h3 class="text-base font-black text-funna-navy font-heading leading-snug mb-1">' +
                        esc((r.origin_city || r.origin_code) + ' to ' + (r.dest_city || r.dest_code)) +
                    '</h3>' +
                    '<p class="text-xs font-bold text-gray-500 mb-2">' +
                        esc([r.airline, r.program, r.duration ? r.duration + ' hrs' : ''].filter(Boolean).join(' • ')) +
                    '</p>' +
                    (r.sweet_spot_notes ? '<p class="text-xs text-gray-600 leading-relaxed line-clamp-2 mb-2.5">' + esc(r.sweet_spot_notes) + '</p>' : '') +
                    (chips ? '<div class="flex flex-wrap gap-1">' + chips + '</div>' : '') +
                '</div>' +
                '<div class="pt-2.5 border-t border-gray-100 flex items-center justify-between gap-2">' +
                    '<a href="' + esc(r.url) + '" class="text-[11px] font-black text-funna-navy hover:text-funna-teal transition-colors">Route Guide &rarr;</a>' +
                    '<a href="' + esc(r.google_flights_url) + '" target="_blank" rel="noopener noreferrer" class="inline-flex items-center gap-1 px-3 py-1.5 rounded-full bg-funna-navy text-white text-[10px] font-black uppercase tracking-wider hover:bg-funna-teal transition-colors">' +
                        'Google Flights &nearr;' +
                    '</a>' +
                '</div>' +
            '</article>'
        );
    }

    function cardPriorityTie(c) {
        var sid = String((c && c.sync_id) || '').toLowerCase();
        if (sid.indexOf('sapphire_preferred') !== -1) return 9;
        if (sid.indexOf('amex_platinum') !== -1) return 8;
        if (sid.indexOf('amex_gold') !== -1) return 7;
        if (sid.indexOf('bilt_blue') !== -1) return 6;
        if (sid.indexOf('sapphire_reserve') !== -1) return 5;
        if (sid.indexOf('hilton_honors_aspire') !== -1) return 4;
        if (sid.indexOf('hilton_honors_amex') !== -1) return 3;
        if (sid.indexOf('freedom_unlimited') !== -1) return 2;
        if (sid.indexOf('freedom_flex') !== -1) return 1;
        return 0;
    }

    function renderCardsSection() {
        var rule = CURRENCY_RULES[state.currency];
        var matched = [];

        if (rule) {
            var ruleLabelNorm = norm(rule.label);
            cards.forEach(function (c) {
                var hay = norm([c.name, c.issuer, c.ecosystem].concat(c.partners || []).join(' '));
                var nameEco = norm([c.name, c.ecosystem].join(' '));
                var ecoNorm = norm(c.ecosystem);
                var score = (ruleLabelNorm && ecoNorm === ruleLabelNorm) ? 30 : 0;
                for (var i = 0; i < rule.cardTokens.length; i++) {
                    var tok = rule.cardTokens[i];
                    if (nameEco.indexOf(tok) !== -1) {
                        score += (i === 0 ? 22 : 8);
                    } else if (hay.indexOf(tok) !== -1) {
                        score += (i === 0 ? 10 : 5);
                    }
                }
                if (score > 0) {
                    matched.push({ card: c, score: score, tie: cardPriorityTie(c) });
                }
            });
            matched.sort(function (a, b) { return (b.score - a.score) || (b.tie - a.tie); });
            if (elCardsHeading) {
                elCardsHeading.textContent = 'Best Cards to Earn ' + rule.label;
            }
        } else {
            // Default showcase across issuers: Sapphire Preferred, Amex Platinum, Bilt Blue
            var defaultOrder = ['card_chase_sapphire_preferred', 'card_amex_platinum', 'card_bilt_blue', 'card_chase_sapphire_reserve', 'card_hilton_honors_aspire'];
            cards.forEach(function (c) {
                var idx = defaultOrder.indexOf(String(c.sync_id || '').toLowerCase());
                matched.push({ card: c, score: idx !== -1 ? (100 - idx * 10) : 10, tie: cardPriorityTie(c) });
            });
            matched.sort(function (a, b) { return (b.score - a.score) || (b.tie - a.tie); });
            if (elCardsHeading) {
                elCardsHeading.textContent = 'Best Cards to Boost Your Points Balance';
            }
        }

        var topCards = matched.slice(0, 3).map(function (x) { return x.card; });
        if (!topCards.length) {
            topCards = cards.slice(0, 3);
        }

        elCardsGrid.innerHTML = topCards.map(function (c) {
            var isAmex = Boolean(c.is_amex) || /american express|amex/i.test(String(c.issuer || ''));
            return (
                '<div class="bg-funna-navy text-white rounded-2xl p-5 shadow-md border border-white/10 flex flex-col justify-between gap-3">' +
                    '<div class="space-y-2.5">' +
                        '<div class="flex flex-wrap items-center justify-between gap-2">' +
                            '<span class="inline-flex items-center gap-1 bg-funna-red text-white text-[10px] font-black uppercase tracking-wider px-2.5 py-0.5 rounded-full">' +
                                '<i data-lucide="sparkles" class="w-3 h-3"></i>' + esc(c.best_for) +
                            '</span>' +
                            '<span class="text-[10px] font-black uppercase tracking-widest text-funna-teal">' + esc(c.issuer) + '</span>' +
                        '</div>' +
                        '<h4 class="font-black text-xl text-white font-heading leading-snug">' + esc(c.name) + '</h4>' +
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
                        '<a href="' + esc(c.url) + '" target="_blank" rel="nofollow sponsored noopener" data-ga-event="credit_card_cta_click" data-card-name="' + esc(c.name) + '" data-page-type="points_finder" class="inline-flex items-center justify-center w-full bg-funna-red text-white py-2.5 px-4 rounded-full font-black text-[10px] tracking-brand hover:bg-white hover:text-funna-navy transition-all shadow-md">' +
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

    function syncUrl() {
        if (!window.history || !window.history.replaceState) {
            return;
        }
        var url = new URL(window.location.href);
        var map = [
            ['currency', state.currency, 'all'],
            ['points', String(state.points), '100000'],
            ['nights', String(state.nights), '3'],
            ['airport', state.airport, 'any'],
            ['region', state.region, 'all'],
            ['family', state.family ? '1' : '0', '0'],
            ['sort', state.sort, 'cpp']
        ];
        map.forEach(function (row) {
            if (row[1] && row[1] !== row[2]) {
                url.searchParams.set(row[0], row[1]);
            } else {
                url.searchParams.delete(row[0]);
            }
        });
        window.history.replaceState({}, '', url.pathname + (url.search ? url.search : '') + url.hash);
    }

    var gaTimer = null;
    function trackSearch(affordableCount) {
        if (typeof window.gtag !== 'function') {
            return;
        }
        if (gaTimer) {
            window.clearTimeout(gaTimer);
        }
        gaTimer = window.setTimeout(function () {
            gaTimer = null;
            try {
                window.gtag('event', 'points_finder_search', {
                    currency: state.currency,
                    points_balance: state.points,
                    nights: state.nights,
                    airport: state.airport,
                    region: state.region,
                    affordable_count: affordableCount
                });
            } catch (e) {}
        }, 900);
    }

    function updateFamilyButtonVisual() {
        if (!elFamily) return;
        elFamily.setAttribute('aria-pressed', state.family ? 'true' : 'false');
        if (state.family) {
            elFamily.classList.remove('bg-funna-cream', 'text-funna-navy', 'border-funna-navy/15');
            elFamily.classList.add('bg-funna-red', 'text-white', 'border-funna-red', 'shadow-sm');
        } else {
            elFamily.classList.remove('bg-funna-red', 'text-white', 'border-funna-red', 'shadow-sm');
            elFamily.classList.add('bg-funna-cream', 'text-funna-navy', 'border-funna-navy/15');
        }
    }

    function render() {
        elNightsLabel.textContent = state.nights + (state.nights === 1 ? ' Night' : ' Nights');
        elSlider.value = String(state.points);
        elInput.value = String(state.points);
        updateFamilyButtonVisual();

        // Filter matching flight routes
        var matchedRoutes = routes.filter(function (r) {
            if (state.airport !== 'any' && r.origin_code !== state.airport) {
                return false;
            }
            return routeMatchesCurrency(r, state.currency);
        });

        // Filter & score stays
        var affordable = [];
        var almostThere = [];

        for (var i = 0; i < stays.length; i++) {
            var s = stays[i];
            if (!stayMatchesCurrency(s, state.currency)) continue;
            if (state.region !== 'all' && s.region_slug !== state.region) continue;
            if (state.family && !s.is_family_friendly) continue;

            var m = calcStayMetrics(s, state.nights);
            var paired = findPairedRoute(s, matchedRoutes);
            var entry = { stay: s, metrics: m, pairedRoute: paired };

            if (m.totalPts <= state.points) {
                affordable.push(entry);
            } else {
                var diff = m.totalPts - state.points;
                if (diff <= 100000) {
                    almostThere.push(entry);
                }
            }
        }

        // Sort affordable stays
        affordable.sort(function (a, b) {
            if (state.sort === 'points') {
                return a.metrics.totalPts - b.metrics.totalPts || b.metrics.cpp - a.metrics.cpp;
            }
            if (state.sort === 'cash') {
                return b.metrics.totalCashSaved - a.metrics.totalCashSaved || b.metrics.cpp - a.metrics.cpp;
            }
            // Default: Best Value (CPP)
            return b.metrics.cpp - a.metrics.cpp || b.metrics.totalCashSaved - a.metrics.totalCashSaved;
        });

        // Prefer almost-there stays within +50k..+100k (or closest above balance) sorted by CPP
        almostThere.sort(function (a, b) {
            return b.metrics.cpp - a.metrics.cpp || a.metrics.totalPts - b.metrics.totalPts;
        });

        // Live stats
        var destSet = {};
        var topCpp = 0;
        var maxCash = 0;
        for (var k = 0; k < affordable.length; k++) {
            var dn = affordable[k].stay.destination_name;
            if (dn) destSet[dn] = true;
            if (affordable[k].metrics.cpp > topCpp) topCpp = affordable[k].metrics.cpp;
            if (affordable[k].metrics.totalCashSaved > maxCash) maxCash = affordable[k].metrics.totalCashSaved;
        }
        var destCount = Object.keys(destSet).length;
        var currLabel = CURRENCY_RULES[state.currency] ? CURRENCY_RULES[state.currency].label : 'all programs';

        if (affordable.length > 0) {
            elSummaryHeadline.textContent = 'You can book ' + fmtNum(affordable.length) + ' ' + (affordable.length === 1 ? 'stay' : 'stays') + ' across ' + destCount + ' ' + (destCount === 1 ? 'destination' : 'destinations');
            elSummarySubline.textContent = 'With ' + fmtNum(state.points) + ' pts (' + currLabel + ') for ' + state.nights + (state.nights === 1 ? ' night' : ' nights') + (state.airport !== 'any' ? ' departing ' + state.airport : '') + '.';
        } else {
            elSummaryHeadline.textContent = '0 stays fit ' + fmtNum(state.points) + ' pts for ' + state.nights + (state.nights === 1 ? ' night' : ' nights') + ' yet';
            elSummarySubline.textContent = 'Check the aspirational stays below that you can unlock with a single welcome bonus.';
        }

        elStatCpp.textContent = topCpp > 0 ? topCpp.toFixed(2) + '¢/pt' : '—';
        elStatCash.textContent = maxCash > 0 ? '$' + fmtNum(maxCash) : '—';
        elStatRoutes.textContent = fmtNum(matchedRoutes.length);

        // Render Affordable Stays Grid
        if (affordable.length === 0) {
            elStaysGrid.innerHTML = '';
            elStaysEmpty.classList.remove('hidden');
            elLoadMoreWrap.classList.add('hidden');
            elShowingCount.textContent = '0 affordable stays';
        } else {
            elStaysEmpty.classList.add('hidden');
            var slice = affordable.slice(0, state.visibleCount);
            elStaysGrid.innerHTML = slice.map(function (e) { return renderStayCard(e, false); }).join('');
            elShowingCount.textContent = 'Showing ' + slice.length + ' of ' + affordable.length + ' affordable stays';
            if (affordable.length > state.visibleCount) {
                elLoadMoreWrap.classList.remove('hidden');
                elLoadMore.textContent = 'Show More Stays (' + (affordable.length - state.visibleCount) + ' remaining)';
            } else {
                elLoadMoreWrap.classList.add('hidden');
            }
        }

        // Render Matching Flight Routes
        if (matchedRoutes.length > 0) {
            elRoutesSection.classList.remove('hidden');
            var routeSlice = matchedRoutes.slice(0, 6);
            elRoutesCount.textContent = 'Showing ' + routeSlice.length + ' of ' + matchedRoutes.length + ' routes' + (state.airport !== 'any' ? ' from ' + state.airport : '');
            elRoutesGrid.innerHTML = routeSlice.map(renderRouteCard).join('');
        } else {
            elRoutesSection.classList.add('hidden');
        }

        // Render Almost There section (up to 3)
        var almostSlice = almostThere.slice(0, 3);
        if (almostSlice.length > 0) {
            elAlmostWrap.classList.remove('hidden');
            elAlmostGrid.innerHTML = almostSlice.map(function (e) { return renderStayCard(e, true); }).join('');
        } else {
            elAlmostWrap.classList.add('hidden');
        }

        // Render dynamic top-up credit cards
        renderCardsSection();

        // Re-hydrate Lucide icons & saved trip buttons
        if (window.lucide && typeof window.lucide.createIcons === 'function') {
            window.lucide.createIcons();
        }
        if (window.FunnaTrip && typeof window.FunnaTrip.syncButtons === 'function') {
            window.FunnaTrip.syncButtons();
        }
        if (window.FunnaCompare && typeof window.FunnaCompare.syncButtons === 'function') {
            window.FunnaCompare.syncButtons();
        }

        syncUrl();
        trackSearch(affordable.length);
    }

    function hydrateFromUrl() {
        var params = new URLSearchParams(window.location.search);
        var c = (params.get('currency') || '').trim().toLowerCase();
        if (c && (c === 'all' || CURRENCY_RULES[c])) {
            state.currency = c;
            elCurrency.value = c;
        }
        var pts = parseInt(params.get('points') || '', 10);
        if (!isNaN(pts) && pts >= 10000 && pts <= 500000) {
            state.points = pts;
        }
        var n = parseInt(params.get('nights') || '', 10);
        if (!isNaN(n) && n >= 1 && n <= 7) {
            state.nights = n;
        }
        var ap = (params.get('airport') || '').trim().toUpperCase();
        if (ap && Array.from(elAirport.options).some(function (o) { return o.value === ap; })) {
            state.airport = ap;
            elAirport.value = ap;
        }
        var reg = (params.get('region') || '').trim().toLowerCase();
        if (reg && Array.from(elRegion.options).some(function (o) { return o.value === reg; })) {
            state.region = reg;
            elRegion.value = reg;
        }
        if (params.get('family') === '1') {
            state.family = true;
        }
        var srt = (params.get('sort') || '').trim().toLowerCase();
        if (['cpp', 'points', 'cash'].indexOf(srt) !== -1) {
            state.sort = srt;
            elSort.value = srt;
        }
    }

    function resetAll() {
        state.currency = 'all';
        state.points = 100000;
        state.nights = 3;
        state.airport = 'any';
        state.region = 'all';
        state.family = false;
        state.sort = 'cpp';
        state.visibleCount = PAGE_SIZE;
        elCurrency.value = 'all';
        elAirport.value = 'any';
        elRegion.value = 'all';
        elSort.value = 'cpp';
        render();
    }

    // Event bindings
    elCurrency.addEventListener('change', function () {
        state.currency = elCurrency.value;
        state.visibleCount = PAGE_SIZE;
        render();
    });
    elSlider.addEventListener('input', function () {
        state.points = Math.max(10000, Math.min(500000, parseInt(elSlider.value, 10) || 100000));
        state.visibleCount = PAGE_SIZE;
        render();
    });
    elInput.addEventListener('change', function () {
        state.points = Math.max(10000, Math.min(500000, parseInt(elInput.value, 10) || 100000));
        state.visibleCount = PAGE_SIZE;
        render();
    });
    document.querySelectorAll('[data-pf-preset]').forEach(function (btn) {
        btn.addEventListener('click', function () {
            state.points = parseInt(btn.getAttribute('data-pf-preset'), 10) || 100000;
            state.visibleCount = PAGE_SIZE;
            render();
        });
    });
    elNightsDec.addEventListener('click', function () {
        if (state.nights > 1) {
            state.nights -= 1;
            state.visibleCount = PAGE_SIZE;
            render();
        }
    });
    elNightsInc.addEventListener('click', function () {
        if (state.nights < 7) {
            state.nights += 1;
            state.visibleCount = PAGE_SIZE;
            render();
        }
    });
    elAirport.addEventListener('change', function () {
        state.airport = elAirport.value;
        state.visibleCount = PAGE_SIZE;
        render();
    });
    elRegion.addEventListener('change', function () {
        state.region = elRegion.value;
        state.visibleCount = PAGE_SIZE;
        render();
    });
    elFamily.addEventListener('click', function () {
        state.family = !state.family;
        state.visibleCount = PAGE_SIZE;
        render();
    });
    elSort.addEventListener('change', function () {
        state.sort = elSort.value;
        state.visibleCount = PAGE_SIZE;
        render();
    });
    elLoadMore.addEventListener('click', function () {
        state.visibleCount += PAGE_SIZE;
        render();
    });
    elReset.addEventListener('click', resetAll);
    if (elEmptyReset) {
        elEmptyReset.addEventListener('click', resetAll);
    }

    hydrateFromUrl();
    render();
})();
