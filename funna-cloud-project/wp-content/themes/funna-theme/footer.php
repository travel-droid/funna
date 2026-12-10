<footer class="bg-white border-t border-gray-100 pt-12 pb-8">
    <div class="max-w-7xl mx-auto px-6 lg:px-8">
        
        <div class="grid grid-cols-1 md:grid-cols-12 gap-8 md:gap-10 mb-10">
            
            <div class="md:col-span-4 space-y-4">
                <a href="<?php echo home_url(); ?>">
                    <img src="<?php echo get_template_directory_uri(); ?>/images/fun-na logo.png" 
                         alt="Fun-na Travel" class="h-10 w-auto brightness-100">
                </a>
                <p class="text-gray-500 text-sm leading-relaxed max-w-sm">
                    Navigating the world of premium travel through points strategy, luxury redemptions, and local discovery.
                </p>
                <div class="flex items-center gap-3">
                    <a href="mailto:travel@fun-na.com" aria-label="Email Fun-na Travel" class="inline-flex items-center gap-2 px-4 py-2 bg-funna-cream rounded-full text-xs font-bold text-funna-navy hover:bg-funna-red hover:text-white transition-all">
                        <i data-lucide="mail" class="w-3.5 h-3.5"></i>
                        travel@fun-na.com
                    </a>
                </div>
            </div>

            <div class="md:col-span-2 space-y-3">
                <h4 class="text-[11px] font-black uppercase tracking-[0.18em] text-funna-navy">Explore</h4>
                <ul class="space-y-2 text-xs font-bold text-gray-500 uppercase tracking-wider">
                    <li><a href="<?php echo esc_url(home_url('/destinations/')); ?>" class="hover:text-funna-teal transition-colors">Destinations</a></li>
                    <li><a href="<?php echo esc_url(home_url('/accommodations/')); ?>" class="hover:text-funna-teal transition-colors">Stays</a></li>
                    <li><a href="<?php echo esc_url(home_url('/dining/')); ?>" class="hover:text-funna-teal transition-colors">Dining</a></li>
                    <li><a href="<?php echo esc_url(home_url('/activities/')); ?>" class="hover:text-funna-teal transition-colors">Activities</a></li>
                    <li><a href="<?php echo esc_url(home_url('/about/')); ?>" class="hover:text-funna-teal transition-colors">About</a></li>
                    <li><a href="<?php echo esc_url(home_url('/contact/')); ?>" class="hover:text-funna-teal transition-colors">Contact</a></li>
                </ul>
            </div>

            <div class="md:col-span-3 space-y-3">
                <h4 class="text-[11px] font-black uppercase tracking-[0.18em] text-funna-navy">Points Strategy</h4>
                <ul class="space-y-2 text-xs font-bold text-gray-500 uppercase tracking-wider">
                    <li><a href="<?php echo esc_url(home_url('/points-finder/')); ?>" class="hover:text-funna-red transition-colors">Points Finder</a></li>
                    <li><a href="<?php echo esc_url(home_url('/compare/')); ?>" class="hover:text-funna-red transition-colors">Compare</a></li>
                    <li><a href="<?php echo esc_url(home_url('/transfer-partners/')); ?>" class="hover:text-funna-red transition-colors">Transfer Partners</a></li>
                    <li><a href="<?php echo esc_url(home_url('/elite-status-perks/')); ?>" class="hover:text-funna-red transition-colors">Elite Status Perks</a></li>
                    <li><a href="<?php echo esc_url(home_url('/credit-cards/')); ?>" class="hover:text-funna-red transition-colors">Credit Card Offers</a></li>
                </ul>
            </div>

            <div class="md:col-span-3 space-y-3" data-nosnippet>
                <h4 class="text-[11px] font-black uppercase tracking-[0.18em] text-funna-navy">Join the Club</h4>
                <p class="text-xs text-gray-500 leading-relaxed">Get high-value hotel &amp; airline award sweet spots, transfer-bonus alerts, and new destination guides.</p>
                <form id="funna-footer-lead-form" data-clarity-mask="true" class="space-y-2" novalidate>
                    <input type="text" name="hp_field" tabindex="-1" autocomplete="off" class="hidden" aria-hidden="true">
                    <div class="flex flex-col sm:flex-row md:flex-col lg:flex-row gap-2">
                        <label for="funna-footer-lead-email" class="sr-only">Email address</label>
                        <input type="email"
                               id="funna-footer-lead-email"
                               name="email"
                               required
                               placeholder="you@example.com"
                               class="w-full min-w-0 flex-1 px-3.5 py-2 rounded-full bg-funna-cream border border-funna-navy/15 text-xs font-bold text-funna-navy placeholder:text-gray-400 focus:outline-none focus:border-funna-teal">
                        <button type="submit"
                                id="funna-footer-lead-btn"
                                class="inline-flex items-center justify-center px-4 py-2 bg-funna-navy text-white rounded-full text-[11px] font-black uppercase tracking-wider hover:bg-funna-teal transition-colors whitespace-nowrap cursor-pointer shrink-0">
                            Subscribe &rarr;
                        </button>
                    </div>
                    <p id="funna-footer-lead-msg" role="status" aria-live="polite" class="hidden text-[11px] font-bold leading-snug"></p>
                    <p class="text-[10px] text-gray-400 leading-snug">
                        Zero spam. Unsubscribe anytime. See our <a href="<?php echo esc_url(home_url('/privacy-policy/')); ?>" class="underline hover:text-funna-navy">Privacy Policy</a>.
                    </p>
                </form>
            </div>

        </div>

        <!-- SEO Hub Links: Travel Styles & Activity Categories -->
        <div class="mb-8 pt-6 border-t border-gray-100 grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div>
                <h5 class="text-[10px] font-black uppercase tracking-[0.2em] text-funna-navy mb-2.5">Travel Styles on Points</h5>
                <div class="flex flex-wrap gap-1.5 text-[11px] font-bold">
                    <?php
                    $footer_styles = array(
                        'beach-tropical'        => 'Beach & Tropical',
                        'family-vacations'      => 'Family Vacations',
                        'all-inclusive-cruises' => 'All-Inclusive & Cruises',
                        'city-breaks'           => 'City Breaks',
                        'outdoors-adventure'    => 'Outdoors & Adventure',
                        'ski-winter-sports'     => 'Ski & Winter Sports',
                        'romantic-getaways'     => 'Romantic Getaways',
                        'wellness-retreats'     => 'Wellness & Retreats',
                        'cultural-historical'   => 'Cultural & Historical',
                    );
                    foreach ($footer_styles as $fs_slug => $fs_lbl) :
                    ?>
                        <a href="<?php echo esc_url(home_url('/travel-style/' . $fs_slug . '/')); ?>"
                           class="px-2.5 py-1 rounded-full bg-funna-cream border border-funna-navy/10 text-funna-navy hover:border-funna-teal hover:text-funna-teal transition-colors">
                            <?php echo esc_html($fs_lbl); ?>
                        </a>
                    <?php endforeach; ?>
                </div>
            </div>

            <div>
                <h5 class="text-[10px] font-black uppercase tracking-[0.2em] text-funna-navy mb-2.5">Experiences by Category</h5>
                <div class="flex flex-wrap gap-1.5 text-[11px] font-bold">
                    <?php
                    $footer_acts = array(
                        'active-adventure'    => 'Active & Adventure',
                        'kids-family'         => 'Kids & Family',
                        'culture-history'     => 'Culture & History',
                        'food-nightlife'      => 'Food & Nightlife',
                        'wellness-relaxation' => 'Wellness & Relaxation',
                        'classes-lessons'     => 'Classes & Lessons',
                    );
                    foreach ($footer_acts as $fa_slug => $fa_lbl) :
                    ?>
                        <a href="<?php echo esc_url(home_url('/activity-type/' . $fa_slug . '/')); ?>"
                           class="px-2.5 py-1 rounded-full bg-funna-cream border border-funna-navy/10 text-funna-navy hover:border-funna-teal hover:text-funna-teal transition-colors">
                            <?php echo esc_html($fa_lbl); ?>
                        </a>
                    <?php endforeach; ?>
                </div>
            </div>
        </div>

        <div id="footer-disclosure" data-nosnippet class="scroll-mt-24 mb-8 p-5 md:p-6 bg-funna-cream/50 rounded-2xl border border-gray-100 reveal">
            <div class="max-w-5xl">
                <h5 class="text-[10px] font-black uppercase tracking-[0.2em] text-funna-navy mb-2.5 flex items-center gap-2">
                    <i data-lucide="info" class="w-3.5 h-3.5 text-funna-teal"></i>
                    Advertiser Disclosure
                </h5>
                <div class="space-y-2.5 text-[11px] text-gray-500 leading-relaxed italic">
                    <p>
                        Fun-na Travel believes that strategic travel—whether through points, curated stays, or local discovery—has the power to transform lives by opening doors to experiences that might otherwise be out of reach. To support our mission of providing high-quality guides and independent analysis, we participate in various affiliate marketing programs.
                    </p>
                    <p>
                        This means we may earn compensation when you click on links to <strong>credit cards, hotels, tours, travel activities, travel booking partners (including Booking.com, Expedia, Viator, GetYourGuide, and Stay22), and recommended gear or products (Amazon Associates)</strong>, or when a reservation or account is completed with our partners. This compensation may impact how or where these products appear on our site, including the order in which they are listed.
                    </p>
                    <p>
                        While we strive to feature the best options, our site does not cover every credit card, travel service, or product available on the market. All analysis and reviews are created and maintained by our editorial team and are not influenced, reviewed, or endorsed by any bank, partner, or third party prior to or after publication. Your support through these links helps keep our content free for all travelers.
                    </p>
                    <p class="not-italic pt-1">
                        <a href="<?php echo esc_url(home_url('/advertising-policy/')); ?>" class="inline-flex items-center gap-1 font-black text-funna-navy hover:text-funna-red underline decoration-funna-teal underline-offset-4 transition-colors">
                            Read our full Advertising Policy &amp; CPP Methodology &rarr;
                        </a>
                    </p>
                </div>
            </div>
        </div>

        <div class="border-t border-gray-100 pt-6 flex flex-col md:flex-row justify-between items-center gap-4">
            <p class="text-[11px] text-gray-400 font-bold tracking-brand">
                &copy; <?php echo date('Y'); ?> Fun-na Travel. All rights reserved.
            </p>
            <div class="flex flex-wrap justify-center gap-x-6 gap-y-2 text-[10px] text-gray-400 font-black uppercase tracking-[0.18em]">
                <a href="<?php echo esc_url(home_url('/privacy-policy/')); ?>" class="hover:text-funna-navy transition-colors">Privacy Policy</a>
                <a href="<?php echo esc_url(home_url('/terms-of-service/')); ?>" class="hover:text-funna-navy transition-colors">Terms of Service</a>
                <a href="<?php echo esc_url(home_url('/advertising-policy/')); ?>" class="hover:text-funna-navy transition-colors">Advertising Policy</a>
                <a href="<?php echo esc_url(home_url('/contact/')); ?>" class="hover:text-funna-navy transition-colors">Contact</a>
            </div>
        </div>

    </div>
</footer>

<?php wp_footer(); ?>
<script>
    // Global image safety & broken-image fallback net
    (function () {
        var FALLBACK_IMGS = [
            'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1000&q=80',
            'https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=1000&q=80',
            'https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=1000&q=80',
            'https://images.unsplash.com/photo-1469474968028-56623f02e42e?auto=format&fit=crop&w=1000&q=80'
        ];
        var BLOCKED_RE = /nudist|nude|naked|terra_cotta|toilet|unisex|restroom|pool_time|nikcyclist|lighting_storm|indian_brunch|king_power_group|thumbnail\.jpg/i;
        function applyFallback(el, src) {
            el.setAttribute('data-fallback-applied', '1');
            var seed = 0;
            for (var i = 0; i < src.length; i++) seed = (seed + src.charCodeAt(i)) % FALLBACK_IMGS.length;
            el.src = FALLBACK_IMGS[seed];
        }
        function scrubImages() {
            var imgs = document.querySelectorAll('img[src]');
            for (var j = 0; j < imgs.length; j++) {
                var rawSrc = imgs[j].getAttribute('src') || '';
                if (!rawSrc) continue;
                var dec = rawSrc;
                try { dec = decodeURIComponent(rawSrc); } catch (e) {}
                if (BLOCKED_RE.test(dec)) {
                    applyFallback(imgs[j], rawSrc);
                }
            }
        }
        scrubImages();
        document.addEventListener('DOMContentLoaded', scrubImages);
        window.addEventListener('error', function (ev) {
            var el = ev && ev.target;
            if (!el || el.tagName !== 'IMG') return;
            var src = el.getAttribute('src') || '';
            if (!src || el.getAttribute('data-fallback-applied') === '1' || el.hasAttribute('onerror')) return;
            applyFallback(el, src);
        }, true);
    })();

    if (window.lucide) {
        lucide.createIcons();
    } else {
        document.addEventListener('DOMContentLoaded', function () {
            if (window.lucide) {
                lucide.createIcons();
            }
        });
    }

    (function () {
        const bar = document.querySelector('[data-filter-bar]');
        const grid = document.querySelector('[data-filter-grid]');
        if (!bar || !grid) return;

        const cards = Array.from(grid.querySelectorAll('[data-filter-card]'));
        cards.forEach((card, idx) => {
            if (!card.dataset.index) {
                card.dataset.index = String(idx + 1);
            }
        });

        const counter = bar.querySelector('[data-filter-count]');
        const emptyState = document.querySelector('[data-filter-empty]');
        const resetButtons = document.querySelectorAll('[data-filter-reset]');
        const sortSelect = bar.querySelector('[data-filter-sort]');
        const filterSelects = Array.from(bar.querySelectorAll('[data-filter-select]'));
        const regionSelect = bar.querySelector('[data-geo-select="region"]');
        const countrySelect = bar.querySelector('[data-geo-select="country"]');
        const destSelect = bar.querySelector('[data-geo-select="dest"]');
        const queryInput = bar.querySelector('[data-filter-query]');
        const viewButtons = Array.from(bar.querySelectorAll('[data-view-toggle]'));
        const groupedContainer = document.querySelector('[data-grouped-container]');

        const ACTIVE_CLASSES = ['bg-funna-red', 'text-white', 'border-funna-red', 'shadow-sm', 'shadow-funna-red/20'];
        const INACTIVE_CLASSES = ['bg-funna-cream', 'text-funna-navy', 'border-funna-navy/10', 'hover:border-funna-teal', 'hover:text-funna-teal'];
        const VIEW_ACTIVE = ['bg-funna-navy', 'text-white'];
        const VIEW_INACTIVE = ['text-funna-navy', 'hover:text-funna-teal'];

        const groupState = {};
        const toggleState = {};
        const selectState = {};
        const geoState = { region: 'all', country: 'all', dest: 'all' };
        let queryText = '';

        function foldSearchText(s) {
            let out = String(s || '').toLowerCase();
            if (typeof out.normalize === 'function') {
                out = out.normalize('NFD').replace(/[\u0300-\u036f]/g, '');
            }
            return out;
        }

        cards.forEach((card) => {
            if (!card.dataset.searchBlob) {
                const dsVals = Object.keys(card.dataset).map((k) => card.dataset[k]).join(' ');
                card.dataset.searchBlob = foldSearchText((card.textContent || '') + ' ' + dsVals);
            }
        });
        let viewMode = (groupedContainer && bar.dataset.defaultView === 'region') ? 'region' : 'grid';

        bar.querySelectorAll('[data-filter-group]').forEach((group) => {
            groupState[group.dataset.filterGroup] = 'all';
        });
        bar.querySelectorAll('[data-filter-toggle]').forEach((btn) => {
            toggleState[btn.dataset.filterToggle] = false;
        });
        filterSelects.forEach((sel) => {
            selectState[sel.dataset.filterSelect] = sel.value || 'all';
        });

        function setPillVisual(btn, isActive) {
            btn.setAttribute('aria-pressed', isActive ? 'true' : 'false');
            if (isActive) {
                btn.classList.remove(...INACTIVE_CLASSES);
                btn.classList.add(...ACTIVE_CLASSES);
            } else {
                btn.classList.remove(...ACTIVE_CLASSES);
                btn.classList.add(...INACTIVE_CLASSES);
            }
        }

        function setViewVisual() {
            viewButtons.forEach((btn) => {
                const isActive = btn.dataset.viewToggle === viewMode;
                btn.setAttribute('aria-pressed', isActive ? 'true' : 'false');
                if (isActive) {
                    btn.classList.remove(...VIEW_INACTIVE);
                    btn.classList.add(...VIEW_ACTIVE);
                } else {
                    btn.classList.remove(...VIEW_ACTIVE);
                    btn.classList.add(...VIEW_INACTIVE);
                }
            });
        }

        function rebuildSelectOptions(sel, itemsMap, defaultLabel, currentVal) {
            if (!sel) return 'all';
            const entries = Array.from(itemsMap.entries()).sort((a, b) => a[1].localeCompare(b[1]));
            sel.innerHTML = '';
            const allOpt = document.createElement('option');
            allOpt.value = 'all';
            allOpt.textContent = defaultLabel;
            sel.appendChild(allOpt);
            entries.forEach(([slug, label]) => {
                const opt = document.createElement('option');
                opt.value = slug;
                opt.textContent = label;
                sel.appendChild(opt);
            });
            const nextVal = itemsMap.has(currentVal) ? currentVal : 'all';
            sel.value = nextVal;
            return nextVal;
        }

        function updateGeoDropdowns() {
            if (!regionSelect && !countrySelect && !destSelect) return;
            const countryMap = new Map();
            const destMap = new Map();

            cards.forEach((card) => {
                const r = card.dataset.region || '';
                const c = card.dataset.country || '';
                const cLabel = card.dataset.countryLabel || c;
                const d = card.dataset.dest || '';
                const dLabel = card.dataset.destLabel || d;

                const regionOk = geoState.region === 'all' || r === geoState.region;
                if (regionOk && c) {
                    countryMap.set(c, cLabel);
                }
            });

            geoState.country = rebuildSelectOptions(countrySelect, countryMap, 'All Countries', geoState.country);

            cards.forEach((card) => {
                const r = card.dataset.region || '';
                const c = card.dataset.country || '';
                const d = card.dataset.dest || '';
                const dLabel = card.dataset.destLabel || d;

                const regionOk = geoState.region === 'all' || r === geoState.region;
                const countryOk = geoState.country === 'all' || c === geoState.country;
                if (regionOk && countryOk && d) {
                    destMap.set(d, dLabel);
                }
            });

            geoState.dest = rebuildSelectOptions(destSelect, destMap, 'All Destinations', geoState.dest);
        }

        function syncUrlParams() {
            if (!window.history || !window.history.replaceState) return;
            const url = new URL(window.location.href);
            const pairs = [
                ['region', geoState.region],
                ['country', geoState.country],
                ['dest', geoState.dest],
                ['type', groupState.type || 'all'],
                ['duration', groupState.duration || selectState.duration || 'all'],
                ['price', groupState.price || selectState.price || 'all'],
                ['intensity', groupState.intensity || selectState.intensity || 'all'],
            ];
            pairs.forEach(([k, v]) => {
                if (v && v !== 'all') {
                    url.searchParams.set(k, v);
                } else {
                    url.searchParams.delete(k);
                }
            });
            if (queryText && queryText.trim()) {
                url.searchParams.set('q', queryText.trim());
            } else {
                url.searchParams.delete('q');
            }
            window.history.replaceState({}, '', url.pathname + (url.search ? url.search : '') + url.hash);
        }

        function hydrateFromUrl() {
            const params = new URLSearchParams(window.location.search);
            const r = (params.get('region') || '').trim().toLowerCase();
            const c = (params.get('country') || '').trim().toLowerCase();
            const d = (params.get('dest') || '').trim().toLowerCase();
            const t = (params.get('type') || '').trim().toLowerCase();
            const qParam = (params.get('q') || '').trim();

            if (qParam) {
                queryText = qParam;
                if (queryInput) queryInput.value = qParam;
                if (groupedContainer) {
                    viewMode = 'grid';
                    setViewVisual();
                }
            }

            if (r && regionSelect && Array.from(regionSelect.options).some((o) => o.value === r)) {
                geoState.region = r;
                regionSelect.value = r;
            }
            if (c) geoState.country = c;
            if (d) geoState.dest = d;
            updateGeoDropdowns();

            if (t && Object.prototype.hasOwnProperty.call(groupState, 'type')) {
                const typeGroup = bar.querySelector('[data-filter-group="type"]');
                const matchBtn = typeGroup ? typeGroup.querySelector(`[data-filter-value="${t}"]`) : null;
                if (matchBtn) {
                    groupState.type = t;
                    typeGroup.querySelectorAll('[data-filter-value]').forEach((b) => setPillVisual(b, b === matchBtn));
                }
            }

            ['duration', 'price', 'intensity'].forEach((paramKey) => {
                const pv = (params.get(paramKey) || '').trim().toLowerCase();
                if (!pv) return;
                if (Object.prototype.hasOwnProperty.call(groupState, paramKey)) {
                    const grp = bar.querySelector(`[data-filter-group="${paramKey}"]`);
                    const btn = grp ? grp.querySelector(`[data-filter-value="${pv}"]`) : null;
                    if (btn) {
                        groupState[paramKey] = pv;
                        grp.querySelectorAll('[data-filter-value]').forEach((b) => setPillVisual(b, b === btn));
                    }
                }
                const sel = bar.querySelector(`[data-filter-select="${paramKey}"]`);
                if (sel && Array.from(sel.options).some((o) => o.value === pv)) {
                    selectState[paramKey] = pv;
                    sel.value = pv;
                }
            });
        }

        function cardMatches(card) {
            if (geoState.region !== 'all' && (card.dataset.region || '') !== geoState.region) return false;
            if (geoState.country !== 'all' && (card.dataset.country || '') !== geoState.country) return false;
            if (geoState.dest !== 'all' && (card.dataset.dest || '') !== geoState.dest) return false;
            if (queryText && queryText.trim()) {
                const qTokens = foldSearchText(queryText.trim()).split(/\s+/).filter(Boolean);
                const blob = card.dataset.searchBlob || '';
                for (let qi = 0; qi < qTokens.length; qi++) {
                    if (!blob.includes(qTokens[qi])) return false;
                }
            }

            if (groupState.type && groupState.type !== 'all') {
                const cardTypes = (card.dataset.types || '').split('|').filter(Boolean);
                if (!cardTypes.includes(groupState.type)) return false;
            }

            if (groupState.loyalty && groupState.loyalty !== 'all') {
                if ((card.dataset.loyalty || '') !== groupState.loyalty) return false;
            }
            if (groupState.points && groupState.points !== 'all') {
                const pts = parseFloat(card.dataset.pointsLow);
                if (Number.isNaN(pts)) return false;
                if (groupState.points === 'under-30k' && !(pts < 30000)) return false;
                if (groupState.points === '30k-45k' && !(pts >= 30000 && pts <= 45000)) return false;
                if (groupState.points === '45k-plus' && !(pts > 45000)) return false;
            }
            if (selectState.partner && selectState.partner !== 'all') {
                const partners = (card.dataset.transferPartners || '').toLowerCase();
                if (!partners.includes(selectState.partner)) return false;
            }
            if (toggleState['fees-waived'] && card.dataset.feesWaived !== 'true') return false;

            if (groupState.price && groupState.price !== 'all') {
                if ((card.dataset.price || '') !== groupState.price) return false;
            }
            if (toggleState.family && card.dataset.family !== 'true') return false;
            if (toggleState['kids-menu'] && card.dataset.kidsMenu !== 'true') return false;
            if (toggleState.accolade && card.dataset.accolade !== 'true') return false;

            if (groupState.intensity && groupState.intensity !== 'all') {
                if ((card.dataset.intensity || '') !== groupState.intensity) return false;
            }
            if (selectState.intensity && selectState.intensity !== 'all') {
                if ((card.dataset.intensity || '') !== selectState.intensity) return false;
            }
            if (selectState.price && selectState.price !== 'all') {
                if ((card.dataset.price || '') !== selectState.price) return false;
            }
            const activeDur = (groupState.duration && groupState.duration !== 'all') ? groupState.duration : (selectState.duration || 'all');
            if (activeDur && activeDur !== 'all') {
                const dur = parseFloat(card.dataset.duration);
                if (Number.isNaN(dur)) return false;
                if (activeDur === 'quick' && !(dur < 2)) return false;
                if (activeDur === 'half-day' && !(dur >= 2 && dur <= 4)) return false;
                if (activeDur === 'full-day' && !(dur > 4)) return false;
                if (activeDur === 'under-3' && !(dur < 3)) return false;
                if (activeDur === '3-plus' && !(dur >= 3)) return false;
            }
            if (toggleState.stroller && card.dataset.stroller !== 'true') return false;

            return true;
        }

        function sortCards() {
            if (!sortSelect) return;
            const mode = sortSelect.value || 'featured';
            const sorted = cards.slice().sort((a, b) => {
                const idxA = parseInt(a.dataset.index || '0', 10);
                const idxB = parseInt(b.dataset.index || '0', 10);
                if (mode === 'points-asc') {
                    const pA = parseFloat(a.dataset.pointsLow);
                    const pB = parseFloat(b.dataset.pointsLow);
                    const vA = Number.isNaN(pA) ? Number.POSITIVE_INFINITY : pA;
                    const vB = Number.isNaN(pB) ? Number.POSITIVE_INFINITY : pB;
                    return vA !== vB ? vA - vB : idxA - idxB;
                }
                if (mode === 'cash-desc') {
                    const cA = parseFloat(a.dataset.cashLow);
                    const cB = parseFloat(b.dataset.cashLow);
                    const vA = Number.isNaN(cA) ? Number.NEGATIVE_INFINITY : cA;
                    const vB = Number.isNaN(cB) ? Number.NEGATIVE_INFINITY : cB;
                    return vB !== vA ? vB - vA : idxA - idxB;
                }
                if (mode === 'cpp-desc') {
                    const rA = parseFloat(a.dataset.cpp);
                    const rB = parseFloat(b.dataset.cpp);
                    const vA = Number.isNaN(rA) ? Number.NEGATIVE_INFINITY : rA;
                    const vB = Number.isNaN(rB) ? Number.NEGATIVE_INFINITY : rB;
                    return vB !== vA ? vB - vA : idxA - idxB;
                }
                return idxA - idxB;
            });
            sorted.forEach((card) => grid.appendChild(card));
        }

        function renderRegionGroups(visibleCards) {
            if (!groupedContainer) return;
            if (viewMode !== 'region') {
                groupedContainer.classList.add('hidden');
                grid.classList.remove('hidden');
                cards.forEach((c) => grid.appendChild(c));
                return;
            }

            const buckets = new Map();
            visibleCards.forEach((card) => {
                const rSlug = card.dataset.region || 'other';
                const rLabel = card.dataset.regionLabel || 'Other Destinations';
                const rUrl = card.dataset.regionUrl || '';
                const cLabel = card.dataset.countryLabel || '';
                if (!buckets.has(rSlug)) {
                    buckets.set(rSlug, { label: rLabel, url: rUrl, countries: new Set(), items: [] });
                }
                const bucket = buckets.get(rSlug);
                if (cLabel) bucket.countries.add(cLabel);
                bucket.items.push(card);
            });

            groupedContainer.innerHTML = '';
            const orderedKeys = Array.from(buckets.keys()).sort((a, b) =>
                buckets.get(a).label.localeCompare(buckets.get(b).label)
            );

            orderedKeys.forEach((key) => {
                const b = buckets.get(key);
                const section = document.createElement('section');
                section.className = 'space-y-4';

                const header = document.createElement('div');
                header.className = 'flex flex-wrap items-center justify-between gap-2 border-b border-funna-navy/10 pb-2.5';

                const left = document.createElement('div');
                left.className = 'flex flex-wrap items-center gap-2';

                const h2 = document.createElement('h2');
                h2.className = 'text-xl md:text-2xl font-black text-funna-navy font-heading';
                if (b.url) {
                    const a = document.createElement('a');
                    a.href = b.url;
                    a.className = 'hover:text-funna-teal transition-colors';
                    a.textContent = b.label;
                    h2.appendChild(a);
                } else {
                    h2.textContent = b.label;
                }
                left.appendChild(h2);

                Array.from(b.countries).sort().forEach((countryName) => {
                    const badge = document.createElement('span');
                    badge.className = 'text-[10px] font-bold bg-funna-cream text-funna-navy/75 border border-funna-navy/10 px-2.5 py-0.5 rounded-full';
                    badge.textContent = countryName;
                    left.appendChild(badge);
                });
                header.appendChild(left);

                if (b.url) {
                    const hubLink = document.createElement('a');
                    hubLink.href = b.url;
                    hubLink.className = 'text-xs font-black text-funna-teal hover:text-funna-red transition-colors whitespace-nowrap';
                    hubLink.textContent = `Explore ${b.label} (${b.items.length}) →`;
                    header.appendChild(hubLink);
                }

                const subGrid = document.createElement('div');
                subGrid.className = 'grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5 md:gap-6';
                b.items.forEach((card) => subGrid.appendChild(card));

                section.appendChild(header);
                section.appendChild(subGrid);
                groupedContainer.appendChild(section);
            });

            grid.classList.add('hidden');
            groupedContainer.classList.toggle('hidden', visibleCards.length === 0);
        }

        function applyFilters(updateUrl) {
            if (!groupedContainer || viewMode === 'grid') {
                sortCards();
            }
            const visibleCards = [];
            cards.forEach((card) => {
                if (cardMatches(card)) {
                    card.classList.remove('hidden');
                    if (card.classList.contains('reveal')) {
                        card.classList.add('is-visible', 'active');
                    }
                    visibleCards.push(card);
                } else {
                    card.classList.add('hidden');
                }
            });

            if (groupedContainer) {
                renderRegionGroups(visibleCards);
            }

            if (counter) {
                counter.textContent = `Showing ${visibleCards.length} of ${cards.length}`;
            }
            if (emptyState) {
                emptyState.classList.toggle('hidden', visibleCards.length > 0 || cards.length === 0);
            }
            if (updateUrl) {
                syncUrlParams();
            }
        }

        if (regionSelect) {
            regionSelect.addEventListener('change', () => {
                geoState.region = regionSelect.value || 'all';
                updateGeoDropdowns();
                applyFilters(true);
            });
        }
        if (countrySelect) {
            countrySelect.addEventListener('change', () => {
                geoState.country = countrySelect.value || 'all';
                updateGeoDropdowns();
                applyFilters(true);
            });
        }
        if (destSelect) {
            destSelect.addEventListener('change', () => {
                geoState.dest = destSelect.value || 'all';
                applyFilters(true);
            });
        }
        if (queryInput) {
            queryInput.addEventListener('input', () => {
                queryText = queryInput.value || '';
                if (queryText.trim() && groupedContainer && viewMode === 'region') {
                    viewMode = 'grid';
                    setViewVisual();
                }
                applyFilters(true);
            });
        }

        viewButtons.forEach((btn) => {
            btn.addEventListener('click', () => {
                viewMode = btn.dataset.viewToggle || 'grid';
                setViewVisual();
                applyFilters(false);
            });
        });

        bar.querySelectorAll('[data-filter-group]').forEach((group) => {
            const key = group.dataset.filterGroup;
            const buttons = Array.from(group.querySelectorAll('[data-filter-value]'));
            buttons.forEach((btn) => {
                btn.addEventListener('click', () => {
                    groupState[key] = btn.dataset.filterValue;
                    buttons.forEach((b) => setPillVisual(b, b === btn));
                    applyFilters(key === 'type');
                });
            });
        });

        bar.querySelectorAll('[data-filter-toggle]').forEach((btn) => {
            const key = btn.dataset.filterToggle;
            btn.addEventListener('click', () => {
                toggleState[key] = !toggleState[key];
                setPillVisual(btn, toggleState[key]);
                applyFilters(false);
            });
        });

        filterSelects.forEach((sel) => {
            sel.addEventListener('change', () => {
                selectState[sel.dataset.filterSelect] = sel.value || 'all';
                applyFilters(true);
            });
        });

        if (sortSelect) {
            sortSelect.addEventListener('change', () => applyFilters(false));
        }

        resetButtons.forEach((btn) => {
            btn.addEventListener('click', () => {
                Object.keys(groupState).forEach((key) => { groupState[key] = 'all'; });
                Object.keys(toggleState).forEach((key) => { toggleState[key] = false; });
                Object.keys(selectState).forEach((key) => { selectState[key] = 'all'; });
                geoState.region = 'all';
                geoState.country = 'all';
                geoState.dest = 'all';
                queryText = '';
                if (queryInput) queryInput.value = '';
                if (regionSelect) regionSelect.value = 'all';
                updateGeoDropdowns();

                bar.querySelectorAll('[data-filter-group]').forEach((group) => {
                    group.querySelectorAll('[data-filter-value]').forEach((pill) => {
                        setPillVisual(pill, pill.dataset.filterValue === 'all');
                    });
                });
                bar.querySelectorAll('[data-filter-toggle]').forEach((pill) => {
                    setPillVisual(pill, false);
                });
                filterSelects.forEach((sel) => { sel.value = 'all'; });
                if (sortSelect) { sortSelect.value = 'featured'; }
                applyFilters(true);
            });
        });

        setViewVisual();
        hydrateFromUrl();
        applyFilters(false);
    })();

    // Sidebar "Show all N matching cards" toggle (template-parts/credit-card-matches.php)
    document.querySelectorAll('[data-toggle-extra-cards]').forEach((btn) => {
        btn.addEventListener('click', () => {
            const groupId = btn.dataset.toggleExtraCards;
            const total = btn.dataset.totalCount || '';
            const extras = document.querySelectorAll(`[data-extra-card="${groupId}"]`);
            const expanded = btn.getAttribute('aria-expanded') === 'true';
            extras.forEach((el) => el.classList.toggle('hidden', expanded));
            btn.setAttribute('aria-expanded', expanded ? 'false' : 'true');
            btn.textContent = expanded ? `Show all ${total} matching cards` : 'Show fewer cards';
        });
    });

    // Interactive "Points-to-Reality" Calculator (single-accommodations.php)
    (function () {
        const calc = document.querySelector('[data-points-calc]');
        if (!calc) return;

        const ptsLow = parseFloat(calc.dataset.pointsLow || '0');
        const ptsHigh = parseFloat(calc.dataset.pointsHigh || '0') || ptsLow;
        const ptsStd = parseFloat(calc.dataset.pointsStandard || '0') || Math.round((ptsLow + ptsHigh) / 2);
        const cashLow = parseFloat(calc.dataset.cashLow || '0');
        const cashHigh = parseFloat(calc.dataset.cashHigh || '0') || cashLow;
        const cashStd = parseFloat(calc.dataset.cashStandard || '0') || Math.round((cashLow + cashHigh) / 2);
        const resortFee = parseFloat(calc.dataset.resortFee || '0') || 0;
        const waivesFees = calc.dataset.waivesFees === 'true';

        if (!(ptsLow > 0 && cashLow > 0)) return;

        const nightsRange = calc.querySelector('[data-calc-nights]');
        const nightsDec = calc.querySelector('[data-calc-nights-dec]');
        const nightsInc = calc.querySelector('[data-calc-nights-inc]');
        const nightsLabel = calc.querySelector('[data-calc-nights-label]');
        const tierButtons = Array.from(calc.querySelectorAll('[data-calc-tier]'));
        const balanceInput = calc.querySelector('[data-calc-balance]');

        const totalPointsEl = calc.querySelector('[data-calc-total-points]');
        const nightlyPointsEl = calc.querySelector('[data-calc-nightly-points]');
        const totalCashEl = calc.querySelector('[data-calc-total-cash]');
        const cashNoteEl = calc.querySelector('[data-calc-cash-note]');
        const feeBadgeTextEl = calc.querySelector('[data-calc-fee-badge-text]');
        const cppEl = calc.querySelector('[data-calc-cpp]');
        const cppPillEl = calc.querySelector('[data-calc-cpp-pill]');
        const coverageTextEl = calc.querySelector('[data-calc-coverage-text]');
        const gapLinkEl = calc.querySelector('[data-calc-gap-link]');

        let currentTier = tierButtons.some((b) => b.dataset.calcTier === 'standard') ? 'standard' : 'off-peak';

        function fmtInt(n) {
            return Math.round(n).toLocaleString('en-US');
        }

        function updateCalculator() {
            let nights = parseInt(nightsRange ? nightsRange.value : '3', 10);
            if (Number.isNaN(nights) || nights < 1) nights = 1;
            if (nights > 10) nights = 10;
            if (nightsRange && String(nights) !== nightsRange.value) {
                nightsRange.value = String(nights);
            }

            const rawBal = parseFloat(balanceInput ? balanceInput.value : '0');
            const balance = Number.isNaN(rawBal) || rawBal < 0 ? 0 : rawBal;

            const nightlyPts = currentTier === 'peak' ? ptsHigh : (currentTier === 'standard' ? ptsStd : ptsLow);
            const nightlyCash = currentTier === 'peak' ? cashHigh : (currentTier === 'standard' ? cashStd : cashLow);

            const totalPts = nightlyPts * nights;
            const feeTotal = resortFee * nights;
            const totalCash = (nightlyCash * nights) + (waivesFees ? feeTotal : 0);
            const cpp = (totalCash / totalPts) * 100;

            if (nightsLabel) {
                nightsLabel.textContent = `${nights} ${nights === 1 ? 'Night' : 'Nights'}`;
            }
            if (totalPointsEl) {
                totalPointsEl.textContent = `${fmtInt(totalPts)} pts`;
            }
            if (nightlyPointsEl) {
                nightlyPointsEl.textContent = `${fmtInt(nightlyPts)} pts / night`;
            }
            if (totalCashEl) {
                totalCashEl.textContent = `$${fmtInt(totalCash)}`;
            }
            if (cashNoteEl) {
                cashNoteEl.textContent = (waivesFees && feeTotal > 0)
                    ? `Incl. $${fmtInt(feeTotal)} waived fees`
                    : `$${fmtInt(nightlyCash)} / night`;
            }
            if (waivesFees && feeBadgeTextEl) {
                feeBadgeTextEl.textContent = feeTotal > 0
                    ? `Includes $${fmtInt(feeTotal)} waived resort fees`
                    : 'Resort fees waived on award stays ($0 fees)';
            }

            if (cppEl) {
                cppEl.textContent = `${cpp.toFixed(2)}\u00A2 / pt`;
            }
            if (cppPillEl) {
                cppPillEl.className = 'text-[10px] font-black uppercase tracking-wider px-2.5 py-1 rounded-full border ';
                if (cpp >= 2.0) {
                    cppPillEl.textContent = 'High Value Redemption';
                    cppPillEl.className += 'bg-funna-teal/15 text-funna-navy border-funna-teal/30';
                } else if (cpp >= 1.2) {
                    cppPillEl.textContent = 'Solid Points Value';
                    cppPillEl.className += 'bg-amber-100/80 text-funna-navy border-amber-300/60';
                } else {
                    cppPillEl.textContent = 'Consider Paying Cash';
                    cppPillEl.className += 'bg-gray-100 text-gray-600 border-gray-200';
                }
            }

            const gap = Math.ceil(totalPts - balance);
            if (gap <= 0) {
                if (coverageTextEl) {
                    coverageTextEl.textContent = `You have enough points for this entire ${nights}-night stay!`;
                }
                if (gapLinkEl) {
                    gapLinkEl.classList.add('hidden');
                }
            } else {
                const coveredNights = Math.min(nights, Math.floor(balance / nightlyPts));
                if (coverageTextEl) {
                    coverageTextEl.textContent = `Your balance covers ${coveredNights} of ${nights} ${nights === 1 ? 'night' : 'nights'} \u2022 You need ${fmtInt(gap)} more points`;
                }
                if (gapLinkEl) {
                    gapLinkEl.classList.remove('hidden');
                }
            }
        }

        if (nightsRange) {
            nightsRange.addEventListener('input', updateCalculator);
            nightsRange.addEventListener('change', updateCalculator);
        }
        if (nightsDec && nightsRange) {
            nightsDec.addEventListener('click', () => {
                const v = Math.max(1, (parseInt(nightsRange.value, 10) || 3) - 1);
                nightsRange.value = String(v);
                updateCalculator();
            });
        }
        if (nightsInc && nightsRange) {
            nightsInc.addEventListener('click', () => {
                const v = Math.min(10, (parseInt(nightsRange.value, 10) || 3) + 1);
                nightsRange.value = String(v);
                updateCalculator();
            });
        }
        tierButtons.forEach((btn) => {
            btn.addEventListener('click', () => {
                currentTier = btn.dataset.calcTier || 'off-peak';
                tierButtons.forEach((b) => {
                    const active = b === btn;
                    b.setAttribute('aria-pressed', active ? 'true' : 'false');
                    if (active) {
                        b.className = 'px-2.5 py-1 text-[11px] font-black rounded-full transition-all bg-funna-red text-white shadow-sm';
                    } else {
                        b.className = 'px-2.5 py-1 text-[11px] font-black rounded-full transition-all text-funna-navy/75 hover:text-funna-navy';
                    }
                });
                updateCalculator();
            });
        });
        if (balanceInput) {
            balanceInput.addEventListener('input', updateCalculator);
            balanceInput.addEventListener('change', updateCalculator);
        }

        updateCalculator();
    })();

    // Interactive "How to Fly Here" Widget (single-destinations.php)
    (function () {
        const widget = document.querySelector('[data-fly-widget]');
        if (!widget) return;

        let routes = [];
        try {
            routes = JSON.parse(widget.dataset.routes || '[]');
            if (!Array.isArray(routes)) routes = [];
        } catch (e) {
            routes = [];
        }

        const primaryDestCode = (widget.dataset.destCode || '').trim().toUpperCase();
        const destFallback = (widget.dataset.destFallback || '').trim();
        const destShort = (widget.dataset.destShort || destFallback).trim();

        const originInput = widget.querySelector('[data-fly-origin]');
        const hubButtons = Array.from(widget.querySelectorAll('[data-fly-hub]'));
        const departInput = widget.querySelector('[data-fly-depart]');
        const returnInput = widget.querySelector('[data-fly-return]');
        const cabinButtons = Array.from(widget.querySelectorAll('[data-fly-cabin]'));
        const directBtn = widget.querySelector('[data-fly-direct]');
        const ctaLink = widget.querySelector('[data-fly-cta]');
        const ctaLabel = widget.querySelector('[data-fly-cta-label]');
        const resultsEl = widget.querySelector('[data-fly-results]');

        let cabin = 'economy';
        let directOnly = false;

        const HUB_ACTIVE = 'px-3 py-1.5 text-[11px] font-black rounded-full border transition-all cursor-pointer shrink-0 bg-funna-red text-white border-funna-red shadow-sm inline-flex items-center gap-1';
        const HUB_INACTIVE = 'px-3 py-1.5 text-[11px] font-black rounded-full border transition-all cursor-pointer shrink-0 bg-funna-cream text-funna-navy border-funna-navy/10 hover:border-funna-teal hover:text-funna-teal inline-flex items-center gap-1';

        function escapeHtml(str) {
            return String(str || '')
                .replace(/&/g, '&amp;')
                .replace(/</g, '&lt;')
                .replace(/>/g, '&gt;')
                .replace(/"/g, '&quot;')
                .replace(/'/g, '&#39;');
        }

        function syncHubPills(originVal) {
            hubButtons.forEach((btn) => {
                const hub = (btn.dataset.flyHub || '').toUpperCase();
                const isActive = hub === originVal;
                btn.setAttribute('aria-pressed', isActive ? 'true' : 'false');
                btn.className = isActive ? HUB_ACTIVE : HUB_INACTIVE;
            });
        }

        function buildGoogleFlightsUrl(originVal, destOverride) {
            const codeCandidate = (destOverride || primaryDestCode || '').trim().toUpperCase();
            const destTarget = /^[A-Z]{3}$/.test(codeCandidate) ? codeCandidate : destFallback;
            let q = originVal ? `Flights from ${originVal} to ${destTarget}` : `Flights to ${destTarget}`;
            const dep = departInput && departInput.value ? departInput.value.trim() : '';
            const ret = returnInput && returnInput.value ? returnInput.value.trim() : '';
            if (dep) q += ` on ${dep}`;
            if (ret) q += ` returning ${ret}`;
            if (directOnly) q += ' nonstop';
            if (cabin === 'business') q += ' business class';
            return `https://www.google.com/travel/flights?q=${encodeURIComponent(q)}&hl=en&gl=us&curr=USD`;
        }

        function shortPartnerLabel(name) {
            const low = String(name || '').toLowerCase();
            if (low.includes('chase')) return 'Chase UR';
            if (low.includes('amex') || low.includes('american express')) return 'Amex MR';
            if (low.includes('capital one')) return 'Capital One';
            if (low.includes('citi')) return 'Citi ThankYou';
            if (low.includes('bilt')) return 'Bilt Rewards';
            return name;
        }

        function renderFlyWidget() {
            const rawOrigin = originInput ? originInput.value : '';
            const origin = rawOrigin.toUpperCase().replace(/[^A-Z]/g, '').slice(0, 3);
            if (originInput && originInput.value !== origin) {
                originInput.value = origin;
            }

            syncHubPills(origin);

            const gfUrl = buildGoogleFlightsUrl(origin);
            const displayDest = primaryDestCode || destShort;
            if (ctaLink) {
                ctaLink.href = gfUrl;
            }
            if (ctaLabel) {
                const routeText = origin ? `${origin} \u2192 ${displayDest}` : `To ${displayDest}`;
                const cabinTag = cabin === 'business' ? ' \u2022 Biz' : '';
                const nonstopTag = directOnly ? ' \u2022 Nonstop' : '';
                ctaLabel.textContent = `Google Flights (${routeText}${cabinTag}${nonstopTag})`;
            }

            if (!resultsEl) return;

            const matched = routes.filter((r) => {
                if (origin && (r.origin_code || '').toUpperCase() !== origin) return false;
                if (directOnly && !r.is_direct) return false;
                return true;
            });

            if (matched.length > 0) {
                resultsEl.innerHTML = matched.map((r) => {
                    const partners = Array.isArray(r.transfer_partners) ? r.transfer_partners : [];
                    const partnerHtml = partners.length > 0
                        ? `<div class="flex flex-wrap items-center gap-1.5 mt-3">
                            <span class="text-[9px] font-black uppercase tracking-wider text-funna-navy/50 mr-0.5">Transfer 1:1:</span>
                            ${partners.map((p) => `<span class="text-[10px] font-black bg-funna-cream text-funna-navy px-2.5 py-0.5 rounded-full border border-funna-navy/10">${escapeHtml(shortPartnerLabel(p))}</span>`).join('')}
                           </div>`
                        : '';
                    const stopBadge = r.is_direct
                        ? '<span class="px-2 py-0.5 rounded-full text-[10px] font-black uppercase tracking-wider bg-funna-teal/15 text-funna-navy border border-funna-teal/35">Nonstop</span>'
                        : '<span class="px-2 py-0.5 rounded-full text-[10px] font-black uppercase tracking-wider bg-amber-50 text-amber-900 border border-amber-200">1-Stop</span>';
                    const durNum = parseFloat(r.duration_hours || '');
                    const durHtml = !Number.isNaN(durNum) && durNum > 0
                        ? `<span class="text-[11px] font-extrabold text-funna-navy/60">${escapeHtml(String(durNum).replace(/\.0$/, ''))}h</span>`
                        : '';
                    const origCode = (r.origin_code || '').toUpperCase();
                    const destCode = (r.dest_code || '').toUpperCase();
                    const origCity = (r.origin_city || origCode).replace(/\s*\/.*$/, '');
                    const destCity = (r.dest_city || destCode).replace(/\s*\(.*$/, '');
                    const airCodeBadge = r.airline_code
                        ? `<span class="inline-flex items-center justify-center w-6 h-6 rounded-md bg-funna-navy text-white font-mono text-[10px] font-black shrink-0">${escapeHtml(r.airline_code)}</span>`
                        : '';
                    const programText = r.program_name ? ` <span class="text-funna-navy/45">&bull;</span> <span class="text-funna-teal">${escapeHtml(r.program_name)}</span>` : '';
                    const allianceVal = (r.alliance || '').trim();
                    const allianceHtml = (allianceVal && allianceVal !== 'None' && allianceVal !== 'Non-Alliance')
                        ? `<span class="px-2 py-0.5 rounded text-[9px] font-black uppercase tracking-wider bg-funna-navy/5 text-funna-navy/70 border border-funna-navy/10">${escapeHtml(allianceVal)}</span>`
                        : '';
                    const seasonVal = (r.seasonality || '').trim();
                    const seasonHtml = (seasonVal && seasonVal.toLowerCase() !== 'year-round')
                        ? `<span class="px-2 py-0.5 rounded text-[9px] font-black uppercase tracking-wider bg-amber-50 text-amber-800 border border-amber-200">${escapeHtml(seasonVal)}</span>`
                        : '';
                    const routeGfUrl = buildGoogleFlightsUrl(origCode, destCode);
                    const guideLinkHtml = r.permalink
                        ? `<a href="${escapeHtml(r.permalink)}" class="inline-flex items-center gap-1 text-[10px] font-black uppercase tracking-wider text-funna-navy hover:text-funna-teal transition-colors">Route Guide &rarr;</a>`
                        : '<span></span>';

                    return `
                        <article class="bg-white rounded-2xl border border-funna-navy/10 hover:border-funna-teal/50 hover:shadow-md transition-all p-4 sm:p-5 flex flex-col justify-between">
                            <div>
                                <!-- Boarding-Pass Route Header -->
                                <div class="flex items-center justify-between gap-2 pb-3 mb-3 border-b border-gray-100">
                                    <div class="min-w-0">
                                        <span class="inline-block font-mono text-sm sm:text-base font-black tracking-wider px-2 py-0.5 rounded-lg bg-funna-navy text-white">${escapeHtml(origCode)}</span>
                                        <span class="block text-[11px] font-bold text-gray-500 truncate mt-1">${escapeHtml(origCity)}</span>
                                    </div>

                                    <div class="flex-1 flex flex-col items-center px-2 min-w-[95px]">
                                        <div class="flex items-center gap-1.5 mb-1">${stopBadge}${durHtml}</div>
                                        <div class="w-full flex items-center gap-1 text-funna-teal">
                                            <span class="h-px flex-1 bg-funna-navy/15"></span>
                                            <svg class="w-3.5 h-3.5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M17.8 19.2 16 11l3.5-3.5C21 6 21.5 4 21 3c-1-.5-3 0-4.5 1.5L13 8 4.8 6.2c-.5-.1-.9.1-1.1.5l-.3.5c-.2.5-.1 1 .3 1.3L9 12l-2 3H4l-1 1 3 2 2 3 1-1v-3l3-2 3.5 5.3c.3.4.8.5 1.3.3l.5-.2c.4-.3.6-.7.5-1.2z"/></svg>
                                            <span class="h-px flex-1 bg-funna-navy/15"></span>
                                        </div>
                                    </div>

                                    <div class="min-w-0 text-right">
                                        <span class="inline-block font-mono text-sm sm:text-base font-black tracking-wider px-2 py-0.5 rounded-lg bg-funna-teal/20 text-funna-navy border border-funna-teal/40">${escapeHtml(destCode)}</span>
                                        <span class="block text-[11px] font-bold text-gray-500 truncate mt-1">${escapeHtml(destCity)}</span>
                                    </div>
                                </div>

                                <!-- Airline & Program Strip -->
                                <div class="flex flex-wrap items-center justify-between gap-2 mb-2">
                                    <div class="flex items-center gap-2 min-w-0">
                                        ${airCodeBadge}
                                        <p class="text-xs font-black text-funna-navy truncate">${escapeHtml(r.airline_name)}${programText}</p>
                                    </div>
                                    <div class="flex items-center gap-1.5 shrink-0">${allianceHtml}${seasonHtml}</div>
                                </div>

                                ${r.sweet_spot_notes ? `<p class="text-xs text-gray-600 leading-relaxed">${escapeHtml(r.sweet_spot_notes)}</p>` : ''}
                                ${partnerHtml}
                            </div>

                            <div class="flex items-center justify-between gap-3 mt-3.5 pt-3 border-t border-gray-100">
                                ${guideLinkHtml}
                                <a href="${escapeHtml(routeGfUrl)}"
                                   target="_blank"
                                   rel="noopener noreferrer"
                                   class="inline-flex items-center gap-1 px-3 py-1 rounded-full bg-funna-cream hover:bg-funna-navy text-funna-navy hover:text-white border border-funna-navy/15 text-[10px] font-black uppercase tracking-wider transition-colors whitespace-nowrap">
                                    Live Fares (${escapeHtml(origCode)} &rarr; ${escapeHtml(destCode)}) &nearr;
                                </a>
                            </div>
                        </article>
                    `;
                }).join('');
            } else {
                const availableOrigins = Array.from(new Set(
                    routes
                        .filter((r) => !directOnly || r.is_direct)
                        .map((r) => (r.origin_code || '').toUpperCase())
                        .filter(Boolean)
                ));
                const originChipsHtml = availableOrigins.length > 0
                    ? `<div class="flex flex-wrap items-center gap-1.5 mt-2.5">
                        <span class="text-[10px] font-black uppercase tracking-wider text-funna-navy/60">Curated gateways for ${escapeHtml(destShort)}:</span>
                        <button type="button" data-fly-origin-jump="" class="px-2.5 py-0.5 text-[11px] font-black rounded-full bg-funna-navy text-white cursor-pointer">Show All (${routes.length})</button>
                        ${availableOrigins.map((code) => `<button type="button" data-fly-origin-jump="${escapeHtml(code)}" class="px-2.5 py-0.5 font-mono text-[11px] font-black rounded-full bg-white text-funna-navy border border-funna-teal/35 hover:bg-funna-red hover:text-white hover:border-funna-red transition-colors cursor-pointer">${escapeHtml(code)}</button>`).join('')}
                       </div>`
                    : '';
                const originNote = origin
                    ? `No pre-curated points sweet spot is listed directly out of <strong class="font-mono">${escapeHtml(origin)}</strong>${directOnly ? ' with Nonstop Only active' : ''}.`
                    : `No curated points routes match the current filter.`;

                resultsEl.innerHTML = `
                    <div class="col-span-full bg-funna-cream/60 rounded-xl border border-funna-navy/10 p-4 sm:p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                        <div class="text-xs text-gray-600 leading-relaxed">
                            <p class="text-funna-navy font-semibold">${originNote} Click <strong>Google Flights (${escapeHtml(origin ? origin + ' \u2192 ' + displayDest : 'To ' + displayDest)})</strong> above to check live schedules from your home airport, or pick a gateway below:</p>
                            ${originChipsHtml}
                        </div>
                    </div>
                `;

                resultsEl.querySelectorAll('[data-fly-origin-jump]').forEach((jumpBtn) => {
                    jumpBtn.addEventListener('click', () => {
                        if (originInput) {
                            originInput.value = jumpBtn.dataset.flyOriginJump || '';
                            if (directOnly && !jumpBtn.dataset.flyOriginJump) {
                                directOnly = false;
                                if (directBtn) {
                                    directBtn.setAttribute('aria-pressed', 'false');
                                    directBtn.className = 'px-3 py-1.5 text-[11px] font-black rounded-full border transition-all cursor-pointer inline-flex items-center gap-1.5 bg-white text-funna-navy border-funna-navy/15 hover:border-funna-teal hover:text-funna-teal';
                                }
                            }
                            renderFlyWidget();
                        }
                    });
                });
            }
        }

        if (originInput) {
            originInput.addEventListener('input', renderFlyWidget);
            originInput.addEventListener('change', renderFlyWidget);
        }
        hubButtons.forEach((btn) => {
            btn.addEventListener('click', () => {
                if (originInput) {
                    originInput.value = btn.dataset.flyHub || '';
                }
                renderFlyWidget();
            });
        });
        if (departInput) {
            departInput.addEventListener('change', renderFlyWidget);
        }
        if (returnInput) {
            returnInput.addEventListener('change', renderFlyWidget);
        }
        cabinButtons.forEach((btn) => {
            btn.addEventListener('click', () => {
                cabin = btn.dataset.flyCabin || 'economy';
                cabinButtons.forEach((b) => {
                    const active = b === btn;
                    b.setAttribute('aria-pressed', active ? 'true' : 'false');
                    b.className = active
                        ? 'px-3 py-1 text-[11px] font-black rounded-full transition-all bg-funna-navy text-white shadow-sm'
                        : 'px-3 py-1 text-[11px] font-black rounded-full transition-all text-funna-navy/70 hover:text-funna-navy';
                });
                renderFlyWidget();
            });
        });
        if (directBtn) {
            directBtn.addEventListener('click', () => {
                directOnly = !directOnly;
                directBtn.setAttribute('aria-pressed', directOnly ? 'true' : 'false');
                directBtn.className = directOnly
                    ? 'px-3 py-1.5 text-[11px] font-black rounded-full border transition-all cursor-pointer inline-flex items-center gap-1.5 bg-funna-red text-white border-funna-red shadow-sm'
                    : 'px-3 py-1.5 text-[11px] font-black rounded-full border transition-all cursor-pointer inline-flex items-center gap-1.5 bg-funna-cream text-funna-navy border-funna-navy/10 hover:border-funna-teal hover:text-funna-teal';
                renderFlyWidget();
            });
        }

        renderFlyWidget();
    })();

    // Stateless Footer Award Alerts & Newsletter Lead Form -> POST /wp-json/funna/v1/subscribe-trip
    (function () {
        const form = document.getElementById('funna-footer-lead-form');
        const emailInput = document.getElementById('funna-footer-lead-email');
        const btn = document.getElementById('funna-footer-lead-btn');
        const msg = document.getElementById('funna-footer-lead-msg');
        if (!form || !emailInput || !btn || !msg) return;

        function setMsg(text, isErr) {
            msg.textContent = text;
            msg.className = 'text-[11px] font-bold leading-snug ' + (isErr ? 'text-funna-red' : 'text-funna-teal');
        }

        form.addEventListener('submit', function (evt) {
            evt.preventDefault();
            const email = (emailInput.value || '').trim();
            if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
                setMsg('Please enter a valid email address.', true);
                return;
            }
            const hpInput = form.querySelector('input[name="hp_field"]');
            const hpVal = hpInput ? (hpInput.value || '') : '';

            btn.disabled = true;
            const origText = btn.innerHTML;
            btn.textContent = 'Saving…';

            window.fetch('<?php echo esc_url_raw(rest_url('funna/v1/subscribe-trip')); ?>', {
                method: 'POST',
                credentials: 'omit',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    email: email,
                    source: 'footer',
                    trip_ids: [],
                    nights: 0,
                    guests: 0,
                    share_url: window.location ? window.location.href : '',
                    destination_summary: '',
                    total_points: 0,
                    total_cash: 0,
                    hp_field: hpVal
                })
            })
                .then(function (resp) {
                    return resp.json().then(function (body) { return { status: resp.status, body: body }; });
                })
                .then(function (res) {
                    btn.disabled = false;
                    btn.innerHTML = origText;
                    if (res.status >= 200 && res.status < 300 && res.body && res.body.ok) {
                        emailInput.value = '';
                        setMsg(res.body.message || 'Subscribed! Watch your inbox for points sweet spots & award alerts.', false);
                        if (typeof window.gtag === 'function') {
                            try {
                                window.gtag('event', 'generate_lead', {
                                    lead_source: 'footer',
                                    saved_count: 0,
                                    total_points: 0
                                });
                            } catch (e) {}
                        }
                    } else {
                        setMsg((res.body && res.body.message) || 'Could not subscribe right now. Please try again.', true);
                    }
                })
                .catch(function () {
                    btn.disabled = false;
                    btn.innerHTML = origText;
                    setMsg('Network error. Please try again shortly.', true);
                });
        });
    })();
</script>
</body>
</html>