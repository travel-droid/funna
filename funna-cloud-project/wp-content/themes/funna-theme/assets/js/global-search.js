/**
 * Fun-na Travel — Instant Typeahead Global Search Engine
 * Lazy-loads /wp-json/funna/v1/search-index on first open/hover and caches in sessionStorage (30m TTL).
 */
(function () {
    'use strict';

    var modal = document.getElementById('funna-search-modal');
    if (!modal) {
        return;
    }

    var indexUrl = modal.getAttribute('data-index-url') || '/wp-json/funna/v1/search-index';
    var input = document.getElementById('funna-search-input');
    var clearBtn = document.getElementById('funna-search-clear');
    var emptyQueryEl = document.getElementById('funna-search-empty-query');
    var loadingEl = document.getElementById('funna-search-loading');
    var resultsEl = document.getElementById('funna-search-results');
    var zeroEl = document.getElementById('funna-search-zero');
    var zeroTermEl = document.getElementById('funna-search-zero-term');
    var countEl = document.getElementById('funna-search-count');

    var STORAGE_KEY = 'funna_search_idx_v1';
    var STORAGE_TTL_MS = 30 * 60 * 1000; // 30 minutes

    var indexItems = null;
    var fetchPromise = null;
    var isOpen = false;
    var activeIdx = -1;
    var flatRendered = [];
    var lastTrigger = null;
    var noResultsTimer = null;

    var SILO_CONFIG = [
        { key: 'destination', label: 'Destinations', icon: 'compass', archive: '/destinations/' },
        { key: 'stay',        label: 'Luxury Stays', icon: 'bed-double', archive: '/accommodations/' },
        { key: 'dining',      label: 'Curated Dining', icon: 'utensils', archive: '/dining/' },
        { key: 'activity',    label: 'Activities', icon: 'sparkles', archive: '/activities/' }
    ];

    // Adapt shortcut hint on Windows/Linux
    var isMac = /Mac|iPhone|iPad|iPod/i.test((navigator && navigator.platform) || '');
    document.querySelectorAll('[data-search-kbd]').forEach(function (el) {
        el.textContent = isMac ? '⌘K' : 'Ctrl K';
    });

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

    function prepareItems(rawList) {
        if (!Array.isArray(rawList)) return [];
        return rawList.map(function (it) {
            var title = String(it.t || '');
            var loc = String(it.loc || '');
            var badge = String(it.b || '');
            var kw = String(it.k || '');
            return {
                t: title,
                u: String(it.u || '/'),
                s: String(it.s || 'page'),
                loc: loc,
                b: badge,
                _tf: foldAccents(title),
                _lf: foldAccents(loc),
                _bf: foldAccents(badge),
                _kf: foldAccents(kw)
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
            var inT = item._tf.indexOf(tok);
            var inL = item._lf.indexOf(tok);
            var inB = item._bf.indexOf(tok);
            var inK = item._kf.indexOf(tok);

            if (inT === -1 && inL === -1 && inB === -1 && inK === -1) {
                return 0; // Every token must match somewhere
            }

            if (item._tf === tok) {
                score += 150;
            } else if (inT === 0) {
                score += 110;
            } else if (inT > 0 && /[\s\-(\/]/.test(item._tf.charAt(inT - 1))) {
                score += 85;
            } else if (inT > 0) {
                score += 60;
            }

            if (inL !== -1) {
                score += (inL === 0 ? 50 : 38);
            }
            if (inB !== -1) {
                score += 42;
            }
            if (inK !== -1 && inT === -1 && inL === -1) {
                score += 26;
            }
        }

        if (item._tf === fullQuery) {
            score += 90;
        } else if (item._tf.indexOf(fullQuery) === 0) {
            score += 45;
        }
        if (item.s === 'destination' && item._tf.indexOf(tokens[0]) !== -1) {
            score += 55;
        }
        return score;
    }

    function highlightText(text, tokens) {
        if (!tokens.length || !text) {
            return esc(text);
        }
        var folded = foldAccents(text);
        if (folded.length !== text.length) {
            return esc(text);
        }
        var ranges = [];
        tokens.forEach(function (tok) {
            if (!tok) return;
            var pos = folded.indexOf(tok);
            if (pos !== -1) {
                ranges.push([pos, pos + tok.length]);
            }
        });
        if (!ranges.length) {
            return esc(text);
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
        var out = '';
        var cursor = 0;
        merged.forEach(function (rg) {
            out += esc(text.slice(cursor, rg[0]));
            out += '<mark class="bg-funna-teal/20 text-funna-navy font-black rounded px-0.5">' + esc(text.slice(rg[0], rg[1])) + '</mark>';
            cursor = rg[1];
        });
        out += esc(text.slice(cursor));
        return out;
    }

    function badgeClasses(badge, silo) {
        var low = String(badge || '').toLowerCase();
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

        var buckets = { destination: [], stay: [], dining: [], activity: [] };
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
            zeroEl.classList.remove('hidden');
            if (zeroTermEl) zeroTermEl.textContent = rawQuery;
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

        SILO_CONFIG.forEach(function (cfg) {
            var arr = buckets[cfg.key];
            if (!arr || !arr.length) return;
            arr.sort(function (a, b) {
                return b.score - a.score || a.item.t.localeCompare(b.item.t);
            });
            var topSlice = arr.slice(0, 4);

            var groupHtml =
                '<div>' +
                    '<div class="flex items-center justify-between px-2 mb-1.5">' +
                        '<span class="text-[10px] font-black uppercase tracking-[0.18em] text-funna-navy/55">' + esc(cfg.label) + ' (' + arr.length + ')</span>' +
                        (arr.length > 4 ? '<a href="' + esc(cfg.archive) + '" class="text-[10px] font-black text-funna-teal hover:text-funna-red transition-colors">Browse all ' + arr.length + ' &rarr;</a>' : '') +
                    '</div>' +
                    '<div class="space-y-1">';

            topSlice.forEach(function (entry) {
                var item = entry.item;
                var idx = flatRendered.length;
                flatRendered.push(item);
                groupHtml +=
                    '<a href="' + esc(item.u) + '" role="option" aria-selected="false" data-search-idx="' + idx + '" class="flex items-center justify-between gap-3 px-3 py-2.5 rounded-xl border border-transparent hover:bg-funna-cream transition-colors group">' +
                        '<div class="flex items-center gap-3 min-w-0">' +
                            '<div class="w-8 h-8 rounded-lg bg-funna-cream border border-funna-navy/10 flex items-center justify-center text-funna-navy group-hover:border-funna-teal group-hover:text-funna-teal transition-colors shrink-0">' +
                                '<i data-lucide="' + cfg.icon + '" class="w-4 h-4"></i>' +
                            '</div>' +
                            '<div class="min-w-0">' +
                                '<p class="text-sm font-black text-funna-navy truncate leading-snug">' + highlightText(item.t, tokens) + '</p>' +
                                (item.loc ? '<p class="text-[11px] font-semibold text-gray-500 truncate">' + esc(item.loc) + '</p>' : '') +
                            '</div>' +
                        '</div>' +
                        (item.b ? '<span class="shrink-0 px-2.5 py-0.5 rounded-full text-[10px] font-black border ' + badgeClasses(item.b, item.s) + '">' + esc(item.b) + '</span>' : '') +
                    '</a>';
            });

            groupHtml += '</div></div>';
            htmlParts.push(groupHtml);
        });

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

    // Trigger bindings + polite hover/focus prefetch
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

    // Global keyboard shortcuts (Cmd/Ctrl+K, '/', ArrowDown/Up, Enter, Escape)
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
            }
        }
    });
})();
