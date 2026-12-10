/**
 * Fun-na Travel — Lightweight GA4 Custom Event Tracking
 * Uses event delegation on document with zero layout impact.
 */
(function () {
    'use strict';

    function sendEvent(eventName, params) {
        if (typeof window.gtag !== 'function') {
            return;
        }
        try {
            window.gtag('event', eventName, params || {});
        } catch (err) {
            // Never let analytics throw on user interactions
        }
    }

    function getPageType() {
        var cls = (document.body && document.body.className) ? document.body.className : '';
        if (cls.indexOf('funna-compare-page') !== -1) return 'compare';
        if (cls.indexOf('funna-transfer-partners-page') !== -1) return 'strategy_hub';
        if (cls.indexOf('funna-elite-perks-page') !== -1) return 'strategy_hub';
        if (cls.indexOf('post-type-archive-credit_cards') !== -1) return 'strategy_hub';
        if (cls.indexOf('funna-points-finder-page') !== -1) return 'points_finder';
        if (cls.indexOf('single-accommodations') !== -1) return 'stay';
        if (cls.indexOf('single-destinations') !== -1) return 'destination';
        if (cls.indexOf('single-dining') !== -1) return 'dining';
        if (cls.indexOf('single-activities') !== -1) return 'activity';
        if (cls.indexOf('single-flight_routes') !== -1) return 'flight_route';
        if (cls.indexOf('single-credit_cards') !== -1) return 'strategy_hub';
        if (cls.indexOf('tax-travel_style') !== -1) return 'travel_style';
        if (cls.indexOf('tax-activity_type') !== -1) return 'activity_type';
        if (cls.indexOf('post-type-archive') !== -1) return 'archive';
        if (cls.indexOf('tax-') !== -1) return 'taxonomy';
        if (cls.indexOf('home') !== -1 || cls.indexOf('front-page') !== -1) return 'home';
        return 'page';
    }

    function tagClarityPageType() {
        if (typeof window.clarity !== 'function') {
            return;
        }
        try {
            window.clarity('set', 'page_type', getPageType());
        } catch (err) {
            // Ignore Clarity tagging errors if blocked by client extensions
        }
    }
    tagClarityPageType();

    function getPagePath() {
        return (window.location && window.location.pathname) ? window.location.pathname : '/';
    }

    function cleanText(el) {
        return ((el && (el.innerText || el.textContent)) || '').replace(/\s+/g, ' ').trim();
    }

    // Click delegation for CTAs and map filter pills
    document.addEventListener('click', function (evt) {
        var target = evt.target;
        if (!target || typeof target.closest !== 'function') {
            return;
        }

        // 1. Credit card referral CTA click
        var cardLink = target.closest('a[data-ga-event="credit_card_cta_click"], #funna-best-card-box a[rel*="sponsored"]');
        if (cardLink) {
            var cardName = cardLink.getAttribute('data-card-name') || cleanText(cardLink);
            var pageType = cardLink.getAttribute('data-page-type') || getPageType();
            sendEvent('credit_card_cta_click', {
                card_name: cardName,
                page_type: pageType,
                page_path: getPagePath()
            });
            return;
        }

        // 2. Stay22 Allez booking click (stays & activities)
        var stay22Link = target.closest('a[data-ga-event="stay22_booking_click"], a[href*="stay22.com/allez/"]');
        if (stay22Link) {
            var href = stay22Link.getAttribute('href') || '';
            var bookingType = stay22Link.getAttribute('data-booking-type')
                || (href.indexOf('/allez/getyourguide') !== -1 ? 'activity' : 'stay');
            sendEvent('stay22_booking_click', {
                booking_type: bookingType,
                link_text: cleanText(stay22Link),
                page_path: getPagePath()
            });
            return;
        }

        // 3. Google Flights outbound click
        var flightsLink = target.closest('a[href*="google.com/travel/flights"]');
        if (flightsLink) {
            sendEvent('google_flights_click', {
                link_text: cleanText(flightsLink),
                page_path: getPagePath()
            });
            return;
        }

        // 4. Interactive Concierge Map category filter click
        var mapBtn = target.closest('button[data-map-filter]');
        if (mapBtn) {
            sendEvent('concierge_map_filter', {
                filter_category: mapBtn.getAttribute('data-map-filter') || 'all',
                page_path: getPagePath()
            });
            return;
        }

        // 5. Transfer Partner Hub -> Points Finder deep-link click
        var tpPfLink = target.closest('a[data-tp-pf-link]');
        if (tpPfLink) {
            sendEvent('transfer_partner_to_pf_click', {
                partner_id: tpPfLink.getAttribute('data-tp-pf-link') || '',
                page_path: getPagePath()
            });
            return;
        }

        // 6. Points-to-Reality Calculator button clicks (+/- nights, rate tier toggle)
        var calcBtn = target.closest('[data-points-calc] button[data-calc-nights-dec], [data-points-calc] button[data-calc-nights-inc], [data-points-calc] button[data-calc-tier]');
        if (calcBtn) {
            scheduleCalculatorEvent();
        }
    });

    // Debounced (~800ms) Points-to-Reality Calculator interaction tracking
    var calcTimer = null;
    function scheduleCalculatorEvent() {
        if (calcTimer) {
            window.clearTimeout(calcTimer);
        }
        calcTimer = window.setTimeout(function () {
            calcTimer = null;
            sendEvent('calculator_interaction', {
                page_path: getPagePath()
            });
        }, 800);
    }

    document.addEventListener('input', function (evt) {
        var target = evt.target;
        if (target && typeof target.closest === 'function' && target.closest('[data-points-calc]')) {
            scheduleCalculatorEvent();
        }
    });
})();
