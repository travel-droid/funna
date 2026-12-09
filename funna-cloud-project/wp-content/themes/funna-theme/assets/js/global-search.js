/**
 * Fun-na Travel — Instant Typeahead Global Search Engine (v1.2)
 * Lazy-loads /wp-json/funna/v1/search-index on first open/hover and caches in sessionStorage (30m TTL).
 */
(function () {
    'use strict';

    var modal = document.getElementById('funna-search-modal');
    if (!modal) {
        return;
    }

    var indexUrl = modal.getAttribute('data-index-url') || '/wp-json/funna/v1/search-index';
    var destinationsUrl = modal.getAttribute('data-destinations-url') || '/destinations/';
    var pointsFinderUrl = modal.getAttribute('data-points-finder-url') || '/points-finder/';
    var input = document.getElementById('funna-search-input');
    var clearBtn = document.getElementById('funna-search-clear');
    var emptyQueryEl = document.getElementById('funna-search-empty-query');
    var loadingEl = document.getElementById('funna-search-loading');
    var resultsEl = document.getElementById('funna-search-results');
    var zeroEl = document.getElementById('funna-search-zero');
    var zeroTermEl = null;
    var countEl = document.getElementById('funna-search-count');

    function ensureLoadingRendered() {
        if (loadingEl && !loadingEl.getAttribute('data-hydrated')) {
            loadingEl.textContent = 'Loading instant search index\u2026';
            loadingEl.setAttribute('data-hydrated', '1');
        }
    }

    function ensureZeroStateRendered(termText) {
        if (!zeroEl) return;
        if (!zeroEl.getAttribute('data-hydrated')) {
            zeroEl.innerHTML =
                '<div class="w-11 h-11 mx-auto rounded-full bg-funna-cream flex items-center justify-center text-funna-navy">' +
                    '<i data-lucide="search-x" class="w-5 h-5 text-funna-teal"></i>' +
                '</div>' +
                '<div>' +
                    '<p class="text-base font-black text-funna-navy font-heading">' +
                        'No matches found for &ldquo;<span id="funna-search-zero-term"></span>&rdquo;' +
                    '</p>' +
                    '<p class="text-xs text-gray-500 mt-1">' +
                        'Try searching by country, city, hotel brand (Hyatt, Marriott, Hilton), cuisine, or &ldquo;Michelin&rdquo;.' +
                    '</p>' +
                '</div>' +
                '<div class="flex flex-wrap items-center justify-center gap-2.5 pt-1">' +
                    '<a href="' + esc(destinationsUrl) + '" class="px-4 py-2 rounded-full bg-funna-cream border border-funna-navy/15 text-funna-navy text-[10px] font-black tracking-brand hover:bg-funna-navy hover:text-white transition-colors">' +
                        'Explore Destinations' +
                    '</a>' +
                    '<a href="' + esc(pointsFinderUrl) + '" class="px-4 py-2 rounded-full bg-funna-red text-white text-[10px] font-black tracking-brand hover:bg-funna-navy transition-colors">' +
                        'Points Finder &rarr;' +
                    '</a>' +
                '</div>';
            zeroEl.setAttribute('data-hydrated', '1');
            if (window.lucide && typeof window.lucide.createIcons === 'function') {
                window.lucide.createIcons();
            }
        }
        zeroTermEl = document.getElementById('funna-search-zero-term');
        if (zeroTermEl) {
            zeroTermEl.textContent = termText || '';
        }
    }

    var STORAGE_KEY = 'funna_search_idx_v7';
    var STORAGE_TTL_MS = 30 * 60 * 1000;

    var indexItems = null;
    var fetchPromise = null;
    var isOpen = false;
    var activeIdx = -1;
    var flatRendered = [];
    var lastTrigger = null;
    var noResultsTimer = null;

    var SILO_CONFIG = [
        { key: 'hub',         label: 'Regions, Countries & Hubs', icon: 'globe',       archive: '/destinations/' },
        { key: 'destination', label: 'Destinations',              icon: 'compass',     archive: '/destinations/' },
        { key: 'stay',        label: 'Stays',                     icon: 'bed-double',  archive: '/accommodations/' },
        { key: 'card',        label: 'Credit Card Offers',        icon: 'credit-card', archive: '/credit-cards/' },
        { key: 'dining',      label: 'Dining',                    icon: 'utensils',    archive: '/dining/' },
        { key: 'activity',    label: 'Activities',                icon: 'sparkles',    archive: '/activities/' }
    ];

    var isMac = /Mac|iPhone|iPad|iPod/i.test((navigator && navigator.platform) || '');
    document.querySelectorAll('[data-search-kbd]').forEach(function (el) {
        el.textContent = isMac ? '⌘K' : 'Ctrl K';
    });

    function foldChar(ch) {
        var s = String(ch || '').toLowerCase();
        if (typeof s.normalize === 'function') {
            s = s.normalize('NFD').replace(/[\u0300-\u036f]/g, '');
        }
        return s;
    }

    function foldAccents(str) {
        var s = String(str || '').toLowerCase();
        if (typeof s.normalize === 'function') {
            s = s.normalize('NFD').replace(/[\u0300-\u036f]/g, '');
        }
        return s;
    }

    function esc(str) {
        return String(str == null ? '' : str)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    function isWordSep(ch) {
        return !ch || /[^a-z0-9]/.test(ch);
    }

    // Returns best match tier for token inside folded haystack:
    // 3 = exact whole-word match, 2 = word-prefix match, 1 = mid-word match (only allowed when token length >= 4), 0 = no match
    function findBestTokenTier(hay, tok) {
        if (!hay || !tok) return { tier: 0, pos: -1 };
        var bestTier = 0;
        var bestPos = -1;
        var idx = hay.indexOf(tok);
        while (idx !== -1) {
            var beforeOk = (idx === 0) || isWordSep(hay.charAt(idx - 1));
            var afterOk = (idx + tok.length >= hay.length) || isWordSep(hay.charAt(idx + tok.length));
            var tier = 0;
            if (beforeOk && afterOk) {
                tier = 3;
            } else if (beforeOk) {
                tier = 2;
            } else if (tok.length >= 4) {
                tier = 1;
            }
            if (tier > bestTier) {
                bestTier = tier;
                bestPos = idx;
                if (bestTier === 3 && idx === 0) break;
            }
            idx = hay.indexOf(tok, idx + 1);
        }
        return { tier: bestTier, pos: bestPos };
    }

    function prepareItems(rawList) {
        if (!Array.isArray(rawList)) return [];
        return rawList.map(function (it) {
            var title = String(it.t || '');
            var loc = String(it.loc || '');
            var badge = String(it.b || '');
            var kw = String(it.k || '');
            var al = String(it.al || '');
            return {
                t: title,
                u: String(it.u || '/'),
                s: String(it.s || 'page'),
                kind: String(it.kind || ''),
                loc: loc,
                b: badge,
                img: String(it.img || ''),
                dest: String(it.dest || ''),
                reg: String(it.reg || ''),
                cnt: String(it.cnt || ''),
                ch: Array.isArray(it.ch) ? it.ch : [],
                act: Array.isArray(it.act) ? it.act : [],
                _tf: foldAccents(title),
                _lf: foldAccents(loc),
                _bf: foldAccents(badge),
                _kf: foldAccents(kw),
                _af: foldAccents(al)
            };
        });
    }

    function loadIndex() {
        if (indexItems) {
            return Promise.resolve(indexItems);
        }
        try {
            var raw = window.sessionStorage.getItem(STORAGE_KEY);
            if (raw) {
                var parsed = JSON.parse(raw);
                if (parsed && parsed.ts && (Date.now() - parsed.ts < STORAGE_TTL_MS) && Array.isArray(parsed.items)) {
                    indexItems = prepareItems(parsed.items);
                    return Promise.resolve(indexItems);
                }
            }
        } catch (e) {}

        if (fetchPromise) {
            return fetchPromise;
        }

        fetchPromise = window.fetch(indexUrl, { credentials: 'same-origin' })
            .then(function (res) {
                if (!res.ok) throw new Error('HTTP ' + res.status);
                return res.json();
            })
            .then(function (data) {
                indexItems = prepareItems(data);
                try {
                    window.sessionStorage.setItem(STORAGE_KEY, JSON.stringify({
                        ts: Date.now(),
                        items: data
                    }));
                } catch (e) {}
                fetchPromise = null;
                return indexItems;
            })
            .catch(function () {
                fetchPromise = null;
                indexItems = [];
                return indexItems;
            });

        return fetchPromise;
    }

    function scoreItem(item, fullQuery, tokens) {
        var score = 0;
        for (var i = 0; i < tokens.length; i++) {
            var tok = tokens[i];
            var mT = findBestTokenTier(item._tf, tok);
            var mA = findBestTokenTier(item._af, tok);
            var mL = findBestTokenTier(item._lf, tok);
            var mB = findBestTokenTier(item._bf, tok);
            var mK = findBestTokenTier(item._kf, tok);

            var minTier = tok.length <= 3 ? 2 : 1;
            var aliasExact = (mA.tier === 3);
            if (!aliasExact && mT.tier < minTier && mL.tier < minTier && mB.tier < minTier && mK.tier < minTier && mA.tier < minTier) {
                return 0;
            }

            if (item._tf === tok) {
                score += 210;
            } else if (mT.tier === 3) {
                score += (mT.pos === 0 ? 155 : 120);
            } else if (aliasExact) {
                score += 185;
            } else if (mT.tier === 2) {
                score += (mT.pos === 0 ? 85 : 65);
            } else if (mA.tier === 2 && tok.length >= 3) {
                score += 70;
            } else if (mT.tier === 1 && tok.length > 3) {
                score += 22;
            }

            if (mL.tier >= 2) {
                score += (mL.tier === 3 ? 58 : 42);
            } else if (mL.tier === 1 && tok.length > 3) {
                score += 15;
            }

            if (mB.tier >= 2) {
                score += (mB.tier === 3 ? 95 : 68);
            }

            if (mK.tier >= 2 && mT.tier === 0 && mL.tier === 0 && mA.tier === 0) {
                score += (mK.tier === 3 ? 30 : 20);
            }
        }

        if (item._tf === fullQuery) {
            score += 120;
        } else if (item._tf.indexOf(fullQuery) === 0) {
            score += 65;
        }
        if (item.s === 'hub') {
            var hubTitleTier = findBestTokenTier(item._tf, tokens[0]).tier;
            var hubAliasTier = findBestTokenTier(item._af, tokens[0]).tier;
            if (item._tf === fullQuery || (tokens.length === 1 && hubAliasTier === 3)) {
                score += 115;
            } else if (hubTitleTier >= 2 || hubAliasTier >= 2) {
                score += 85;
            }
        } else if (item.s === 'destination' && findBestTokenTier(item._tf, tokens[0]).tier >= 2) {
            score += 65;
        }
        return score;
    }

    function highlightText(text, tokens, markCls) {
        var raw = String(text || '');
        if (!tokens.length || !raw) {
            return esc(raw);
        }
        // Build folded string alongside original char index mapping so accented strings highlight accurately
        var foldedChars = [];
        var origMap = [];
        for (var c = 0; c < raw.length; c++) {
            var fc = foldChar(raw.charAt(c));
            for (var k = 0; k < fc.length; k++) {
                foldedChars.push(fc.charAt(k));
                origMap.push(c);
            }
        }
        var folded = foldedChars.join('');
        var ranges = [];

        tokens.forEach(function (tok) {
            if (!tok) return;
            var idx = folded.indexOf(tok);
            while (idx !== -1) {
                var beforeOk = (idx === 0) || isWordSep(folded.charAt(idx - 1));
                if (beforeOk || tok.length >= 4) {
                    var startOrig = origMap[idx];
                    var endOrig = origMap[idx + tok.length - 1] + 1;
                    ranges.push([startOrig, endOrig]);
                    break;
                }
                idx = folded.indexOf(tok, idx + 1);
            }
        });

        if (!ranges.length) {
            return esc(raw);
        }
        ranges.sort(function (a, b) { return a[0] - b[0]; });
        var merged = [ranges[0]];
        for (var i = 1; i < ranges.length; i++) {
            var prev = merged[merged.length - 1];
            if (ranges[i][0] <= prev[1]) {
                prev[1] = Math.max(prev[1], ranges[i][1]);
            } else {
                merged.push(ranges[i]);
            }
        }
        var cls = markCls || 'bg-funna-teal/25 text-funna-navy font-black rounded px-0.5';
        var out = '';
        var cursor = 0;
        merged.forEach(function (rg) {
            out += esc(raw.slice(cursor, rg[0]));
            out += '<mark class="' + cls + '">' + esc(raw.slice(rg[0], rg[1])) + '</mark>';
            cursor = rg[1];
        });
        out += esc(raw.slice(cursor));
        return out;
    }

    function dominantProp(entries, key, minRatio) {
        if (!entries || !entries.length) return '';
        var counts = {};
        var bestVal = '';
        var bestCount = 0;
        for (var i = 0; i < entries.length; i++) {
            var v = entries[i].item[key];
            if (!v) continue;
            counts[v] = (counts[v] || 0) + 1;
            if (counts[v] > bestCount) {
                bestCount = counts[v];
                bestVal = v;
            }
        }
        var threshold = typeof minRatio === 'number' ? minRatio : 1.0;
        return (bestVal && (bestCount / entries.length) >= threshold) ? bestVal : '';
    }

    function buildBrowseAllUrl(cfg, entries, rawQuery, topGeoHub) {
        var base = cfg.archive;
        var qClean = String(rawQuery || '').trim();
        if (!qClean) return base;
        if (cfg.key === 'hub') {
            return '/?s=' + encodeURIComponent(qClean);
        }

        // If the user explicitly searched for a Country or Region hub (e.g., Japan, UK, NZ, Asia, Europe),
        // deep-link Stays / Dining / Activities directly to that Country or Region archive filter!
        if (topGeoHub && cfg.key !== 'card') {
            if (topGeoHub.kind === 'country' && topGeoHub.cnt) {
                var cParams = [];
                if (topGeoHub.reg) cParams.push('region=' + encodeURIComponent(topGeoHub.reg));
                cParams.push('country=' + encodeURIComponent(topGeoHub.cnt));
                return base + '?' + cParams.join('&');
            }
            if (topGeoHub.kind === 'region' && topGeoHub.reg) {
                return base + '?region=' + encodeURIComponent(topGeoHub.reg);
            }
        }

        var sharedDest = dominantProp(entries, 'dest', 1.0);
        var sharedCnt = dominantProp(entries, 'cnt', 0.75);
        var sharedReg = dominantProp(entries, 'reg', 0.75);
        var qFold = foldAccents(qClean).replace(/-/g, ' ').trim();
        var params = [];

        if (sharedDest && cfg.key !== 'destination') {
            if (sharedReg) params.push('region=' + encodeURIComponent(sharedReg));
            if (sharedCnt) params.push('country=' + encodeURIComponent(sharedCnt));
            params.push('dest=' + encodeURIComponent(sharedDest));
            var destFold = sharedDest.replace(/-/g, ' ');
            if (qFold !== destFold && destFold.indexOf(qFold) === -1) {
                params.push('q=' + encodeURIComponent(qClean));
            }
        } else if (sharedCnt && cfg.key !== 'card') {
            if (sharedReg) params.push('region=' + encodeURIComponent(sharedReg));
            params.push('country=' + encodeURIComponent(sharedCnt));
            var cntFold = sharedCnt.replace(/-/g, ' ');
            if (qFold !== cntFold && cntFold.indexOf(qFold) === -1 && ['uk', 'nz', 'uae', 'usa', 'korea', 'holland', 'tahiti'].indexOf(qFold) === -1) {
                params.push('q=' + encodeURIComponent(qClean));
            }
        } else if (sharedReg && cfg.key !== 'card') {
            params.push('region=' + encodeURIComponent(sharedReg));
            var regFold = sharedReg.replace(/-/g, ' ');
            if (qFold !== regFold && regFold.indexOf(qFold) === -1 && qFold !== 'oceania') {
                params.push('q=' + encodeURIComponent(qClean));
            }
        } else {
            params.push('q=' + encodeURIComponent(qClean));
        }
        return base + (params.length ? '?' + params.join('&') : '');
    }

    function badgeClasses(badge, silo) {
        var low = String(badge || '').toLowerCase();
        if (silo === 'hub') {
            return 'bg-funna-teal/20 text-funna-navy border-funna-teal/40';
        }
        if (silo === 'card') {
            return 'bg-funna-red/10 text-funna-red border-funna-red/25';
        }
        if (low.indexOf('michelin') !== -1 || low.indexOf('bib gourmand') !== -1) {
            return 'bg-amber-100 text-funna-navy border-amber-300';
        }
        if (low.indexOf('critic') !== -1 || low === 'free') {
            return 'bg-funna-teal/15 text-funna-navy border-funna-teal/35';
        }
        if (silo === 'stay') {
            return 'bg-funna-navy/10 text-funna-navy border-funna-navy/15';
        }
        return 'bg-funna-cream text-funna-navy/80 border-funna-navy/10';
    }

    function fireGaSelect(item) {
        if (typeof window.gtag !== 'function' || !item) return;
        try {
            window.gtag('event', 'global_search_select', {
                search_term: (input.value || '').trim(),
                result_title: item.t,
                result_silo: item.s,
                result_url: item.u
            });
        } catch (e) {}
    }

    function scheduleGaNoResults(term) {
        if (noResultsTimer) {
            window.clearTimeout(noResultsTimer);
            noResultsTimer = null;
        }
        if (!term || term.length < 3 || typeof window.gtag !== 'function') {
            return;
        }
        noResultsTimer = window.setTimeout(function () {
            noResultsTimer = null;
            try {
                window.gtag('event', 'global_search_no_results', {
                    search_term: term
                });
            } catch (e) {}
        }, 1200);
    }

    function setActiveIndex(nextIdx) {
        var rows = resultsEl.querySelectorAll('[data-search-idx]');
        if (!rows.length) {
            activeIdx = -1;
            return;
        }
        if (nextIdx < 0) nextIdx = rows.length - 1;
        if (nextIdx >= rows.length) nextIdx = 0;
        activeIdx = nextIdx;

        rows.forEach(function (row, idx) {
            var isAct = idx === activeIdx;
            row.setAttribute('aria-selected', isAct ? 'true' : 'false');
            if (isAct) {
                row.classList.add('bg-funna-cream', 'border-funna-teal/40');
                row.classList.remove('border-transparent');
                if (typeof row.scrollIntoView === 'function') {
                    row.scrollIntoView({ block: 'nearest' });
                }
            } else {
                row.classList.remove('bg-funna-cream', 'border-funna-teal/40');
                row.classList.add('border-transparent');
            }
        });
    }

    function runSearch() {
        var rawQuery = (input.value || '').trim();
        clearBtn.classList.toggle('hidden', rawQuery.length === 0);

        if (noResultsTimer) {
            window.clearTimeout(noResultsTimer);
            noResultsTimer = null;
        }

        if (!rawQuery) {
            emptyQueryEl.classList.remove('hidden');
            loadingEl.classList.add('hidden');
            resultsEl.classList.add('hidden');
            zeroEl.classList.add('hidden');
            flatRendered = [];
            activeIdx = -1;
            if (countEl) countEl.textContent = indexItems ? (indexItems.length + ' indexed guides') : '';
            return;
        }

        emptyQueryEl.classList.add('hidden');

        if (!indexItems) {
            ensureLoadingRendered();
            loadingEl.classList.remove('hidden');
            resultsEl.classList.add('hidden');
            zeroEl.classList.add('hidden');
            loadIndex().then(function () {
                if (isOpen) runSearch();
            });
            return;
        }

        loadingEl.classList.add('hidden');
        var fullFolded = foldAccents(rawQuery);
        var tokens = fullFolded.split(/\s+/).filter(Boolean);

        var buckets = { hub: [], destination: [], stay: [], card: [], dining: [], activity: [] };
        var totalMatches = 0;

        for (var i = 0; i < indexItems.length; i++) {
            var it = indexItems[i];
            if (!buckets[it.s]) continue;
            var sc = scoreItem(it, fullFolded, tokens);
            if (sc > 0) {
                buckets[it.s].push({ item: it, score: sc });
                totalMatches++;
            }
        }

        if (totalMatches === 0) {
            resultsEl.classList.add('hidden');
            ensureZeroStateRendered(rawQuery);
            zeroEl.classList.remove('hidden');
            if (countEl) countEl.textContent = '0 matches';
            flatRendered = [];
            activeIdx = -1;
            scheduleGaNoResults(rawQuery);
            return;
        }

        zeroEl.classList.add('hidden');
        resultsEl.classList.remove('hidden');
        if (countEl) countEl.textContent = totalMatches + (totalMatches === 1 ? ' match' : ' matches');

        flatRendered = [];
        var htmlParts = [];

        var orderedSilos = SILO_CONFIG.filter(function (cfg) {
            var arr = buckets[cfg.key];
            if (!arr || !arr.length) return false;
            arr.sort(function (a, b) {
                return b.score - a.score || a.item.t.localeCompare(b.item.t);
            });
            return true;
        });
        orderedSilos.sort(function (a, b) {
            var topA = buckets[a.key][0].score;
            var topB = buckets[b.key][0].score;
            if (topB !== topA) return topB - topA;
            return SILO_CONFIG.indexOf(a) - SILO_CONFIG.indexOf(b);
        });

        var topGeoHub = null;
        if (buckets.hub && buckets.hub.length > 0 && buckets.hub[0].score >= 280) {
            var candidateHub = buckets.hub[0].item;
            if (candidateHub.kind === 'country' || candidateHub.kind === 'region') {
                topGeoHub = candidateHub;
            }
        }

        orderedSilos.forEach(function (cfg) {
            var arr = buckets[cfg.key];
            var topSlice = arr.slice(0, 4);
            var browseUrl = buildBrowseAllUrl(cfg, arr, rawQuery, topGeoHub);

            var groupHtml =
                '<div>' +
                    '<div class="flex items-center justify-between px-2 mb-1.5">' +
                        '<span class="text-[10px] font-black uppercase tracking-[0.18em] text-funna-navy/55">' + esc(cfg.label) + ' (' + arr.length + ')</span>' +
                        (arr.length > 4 ? '<a href="' + esc(browseUrl) + '" class="text-[10px] font-black text-funna-teal hover:text-funna-red transition-colors">Browse all ' + arr.length + ' &rarr;</a>' : '') +
                    '</div>' +
                    '<div class="space-y-1">';

            topSlice.forEach(function (entry) {
                var item = entry.item;
                var idx = flatRendered.length;
                flatRendered.push(item);

                var rowIcon = cfg.icon;
                if (item.s === 'hub') {
                    if (item.kind === 'country' || item.kind === 'state') rowIcon = 'map';
                    else if (item.kind === 'collection') rowIcon = 'palmtree';
                    else if (item.kind === 'loyalty') rowIcon = 'award';
                    else if (item.kind === 'tool') rowIcon = 'compass';
                }

                var thumbHtml = item.img
                    ? '<div class="w-10 h-10 rounded-xl overflow-hidden bg-funna-navy/10 border border-funna-navy/10 shrink-0 relative">' +
                          '<img src="' + esc(item.img) + '" alt="' + esc(item.t) + '" loading="lazy" class="w-full h-full object-cover" onerror="this.style.display=\'none\';if(this.nextElementSibling)this.nextElementSibling.classList.remove(\'hidden\');">' +
                          '<div class="hidden w-full h-full flex items-center justify-center bg-funna-cream text-funna-navy"><i data-lucide="' + rowIcon + '" class="w-4 h-4"></i></div>' +
                      '</div>'
                    : '<div class="w-10 h-10 rounded-xl bg-funna-cream border border-funna-navy/10 flex items-center justify-center text-funna-navy group-hover:border-funna-teal group-hover:text-funna-teal transition-colors shrink-0">' +
                          '<i data-lucide="' + rowIcon + '" class="w-4 h-4"></i>' +
                      '</div>';

                var hasSubLinks = item.s === 'hub' && ((item.ch && item.ch.length > 0) || (item.act && item.act.length > 0));
                var mainAnchorHtml =
                    '<a href="' + esc(item.u) + '" role="option" aria-selected="false" data-search-idx="' + idx + '" class="flex items-center justify-between gap-3 px-2.5 sm:px-3 py-2 rounded-xl border border-transparent hover:bg-funna-cream transition-colors group">' +
                        '<div class="flex items-center gap-3 min-w-0 flex-1">' +
                            thumbHtml +
                            '<div class="min-w-0 flex-1">' +
                                '<p class="text-xs sm:text-sm font-black text-funna-navy line-clamp-1 leading-snug">' + highlightText(item.t, tokens) + '</p>' +
                                (item.loc ? '<p class="text-[11px] font-semibold text-gray-500 truncate">' + highlightText(item.loc, tokens) + '</p>' : '') +
                            '</div>' +
                        '</div>' +
                        (item.b ? '<span class="shrink-0 px-2 sm:px-2.5 py-0.5 rounded-full text-[10px] font-black border max-w-[165px] truncate ' + badgeClasses(item.b, item.s) + '">' + highlightText(item.b, tokens, 'bg-funna-teal/30 text-funna-navy font-black rounded px-0.5') + '</span>' : '') +
                    '</a>';

                if (hasSubLinks) {
                    var chipsHtml = '';
                    (item.ch || []).forEach(function (c) {
                        chipsHtml +=
                            '<a href="' + esc(c.u) + '" class="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-white border border-funna-navy/15 text-[10px] font-black text-funna-navy hover:border-funna-red hover:text-funna-red transition-colors">' +
                                '<span>' + esc(c.l) + '</span>' +
                                '<span aria-hidden="true">&rarr;</span>' +
                            '</a>';
                    });
                    (item.act || []).forEach(function (ac) {
                        chipsHtml +=
                            '<a href="' + esc(ac.u) + '" class="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-funna-teal/15 border border-funna-teal/35 text-[10px] font-black text-funna-navy hover:bg-funna-navy hover:text-white transition-colors">' +
                                '<span>' + esc(ac.l) + '</span>' +
                                '<span aria-hidden="true">&rarr;</span>' +
                            '</a>';
                    });
                    groupHtml +=
                        '<div class="rounded-xl border border-funna-navy/10 bg-funna-cream/40 overflow-hidden">' +
                            mainAnchorHtml +
                            '<div class="px-3 pb-2.5 pt-1.5 border-t border-funna-navy/8 flex flex-wrap items-center gap-1.5">' +
                                '<span class="text-[9px] font-black uppercase tracking-wider text-funna-navy/50 mr-0.5">Drill down:</span>' +
                                chipsHtml +
                            '</div>' +
                        '</div>';
                } else {
                    groupHtml += mainAnchorHtml;
                }
            });

            groupHtml += '</div></div>';
            htmlParts.push(groupHtml);
        });

        htmlParts.push(
            '<div class="pt-2 border-t border-funna-navy/10">' +
                '<a href="/?s=' + encodeURIComponent(rawQuery) + '" class="flex items-center justify-between gap-2 px-3 py-2 rounded-xl bg-funna-cream/75 hover:bg-funna-navy text-funna-navy hover:text-white text-xs font-black transition-colors">' +
                    '<span>View Full Search Directory &amp; Category Filters for &ldquo;' + esc(rawQuery) + '&rdquo;</span>' +
                    '<span aria-hidden="true">&rarr;</span>' +
                '</a>' +
            '</div>'
        );

        resultsEl.innerHTML = htmlParts.join('');
        if (window.lucide && typeof window.lucide.createIcons === 'function') {
            window.lucide.createIcons();
        }
        setActiveIndex(0);
    }

    function openModal(triggerEl) {
        if (isOpen) return;
        isOpen = true;
        lastTrigger = triggerEl || document.activeElement;
        modal.classList.remove('hidden');
        modal.classList.add('flex');
        modal.setAttribute('aria-hidden', 'false');
        document.body.style.overflow = 'hidden';

        loadIndex().then(function () {
            if (isOpen && !(input.value || '').trim() && countEl && indexItems) {
                countEl.textContent = indexItems.length + ' indexed guides';
            }
        });

        runSearch();
        window.setTimeout(function () {
            input.focus();
            input.select();
        }, 15);
    }

    function closeModal() {
        if (!isOpen) return;
        isOpen = false;
        modal.classList.add('hidden');
        modal.classList.remove('flex');
        modal.setAttribute('aria-hidden', 'true');
        document.body.style.overflow = '';
        if (lastTrigger && typeof lastTrigger.focus === 'function') {
            lastTrigger.focus();
        }
    }

    document.querySelectorAll('[data-search-open]').forEach(function (btn) {
        btn.addEventListener('mouseenter', loadIndex, { once: true });
        btn.addEventListener('focus', loadIndex, { once: true });
        btn.addEventListener('click', function (e) {
            e.preventDefault();
            openModal(btn);
        });
    });

    document.querySelectorAll('[data-search-close]').forEach(function (btn) {
        btn.addEventListener('click', closeModal);
    });

    modal.addEventListener('click', function (e) {
        if (e.target === modal) {
            closeModal();
        }
    });

    document.querySelectorAll('[data-search-suggest]').forEach(function (chip) {
        chip.addEventListener('click', function () {
            input.value = chip.getAttribute('data-search-suggest') || '';
            input.focus();
            runSearch();
        });
    });

    clearBtn.addEventListener('click', function () {
        input.value = '';
        input.focus();
        runSearch();
    });

    input.addEventListener('input', runSearch);

    resultsEl.addEventListener('click', function (e) {
        var row = e.target.closest('[data-search-idx]');
        if (!row) return;
        var idx = parseInt(row.getAttribute('data-search-idx') || '-1', 10);
        if (idx >= 0 && flatRendered[idx]) {
            fireGaSelect(flatRendered[idx]);
        }
    });

    document.addEventListener('keydown', function (e) {
        var key = e.key;
        if ((e.metaKey || e.ctrlKey) && key && key.toLowerCase() === 'k') {
            e.preventDefault();
            if (isOpen) {
                closeModal();
            } else {
                openModal(document.activeElement);
            }
            return;
        }

        if (!isOpen && key === '/' && !e.metaKey && !e.ctrlKey && !e.altKey) {
            var active = document.activeElement;
            var tag = active && active.tagName ? active.tagName.toUpperCase() : '';
            var isTyping = tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || (active && active.isContentEditable);
            if (!isTyping) {
                e.preventDefault();
                openModal(active);
            }
            return;
        }

        if (!isOpen) return;

        if (key === 'Escape') {
            e.preventDefault();
            closeModal();
        } else if (key === 'ArrowDown') {
            if (flatRendered.length > 0) {
                e.preventDefault();
                setActiveIndex(activeIdx + 1);
            }
        } else if (key === 'ArrowUp') {
            if (flatRendered.length > 0) {
                e.preventDefault();
                setActiveIndex(activeIdx - 1);
            }
        } else if (key === 'Enter') {
            if (activeIdx >= 0 && flatRendered[activeIdx]) {
                e.preventDefault();
                var chosen = flatRendered[activeIdx];
                fireGaSelect(chosen);
                window.location.href = chosen.u;
            } else if ((input.value || '').trim().length > 0) {
                e.preventDefault();
                window.location.href = '/?s=' + encodeURIComponent((input.value || '').trim());
            }
        }
    });
})();
