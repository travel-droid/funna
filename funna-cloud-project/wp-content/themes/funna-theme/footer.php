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
                    <li><a href="<?php echo esc_url(home_url('/accommodations/')); ?>" class="hover:text-funna-teal transition-colors">Points Stays</a></li>
                    <li><a href="<?php echo esc_url(home_url('/dining/')); ?>" class="hover:text-funna-teal transition-colors">Dining</a></li>
                    <li><a href="<?php echo esc_url(home_url('/activities/')); ?>" class="hover:text-funna-teal transition-colors">Activities</a></li>
                    <li><a href="<?php echo esc_url(home_url('/contact/')); ?>" class="hover:text-funna-teal transition-colors">Contact</a></li>
                </ul>
            </div>

            <div class="md:col-span-3 space-y-3">
                <h4 class="text-[11px] font-black uppercase tracking-[0.18em] text-funna-navy">Points Strategy</h4>
                <ul class="space-y-2 text-xs font-bold text-gray-500 uppercase tracking-wider">
                    <li><a href="<?php echo esc_url(home_url('/credit_cards/')); ?>" class="hover:text-funna-red transition-colors">Credit Card Offers</a></li>
                    <li><a href="<?php echo esc_url(home_url('/destinations/')); ?>" class="hover:text-funna-red transition-colors">Transfer Partners</a></li>
                    <li><a href="<?php echo esc_url(home_url('/accommodations/')); ?>" class="hover:text-funna-red transition-colors">Elite Status Perks</a></li>
                </ul>
            </div>

            <div class="md:col-span-3 space-y-3">
                <h4 class="text-[11px] font-black uppercase tracking-[0.18em] text-funna-navy">Join the Club</h4>
                <p class="text-xs text-gray-500">Questions, partnerships, or points strategy updates—reach our editorial desk anytime.</p>
                <a href="<?php echo esc_url(home_url('/contact/')); ?>"
                   class="inline-flex items-center justify-center px-5 py-2.5 bg-funna-navy text-white rounded-full text-[11px] font-black tracking-brand hover:bg-funna-red transition-colors">
                    Contact Editorial Team
                </a>
            </div>

        </div>

        <div id="footer-disclosure" class="scroll-mt-24 mb-8 p-5 md:p-6 bg-funna-cream/50 rounded-2xl border border-gray-100 reveal">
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
                        This means we may earn compensation when you click on links to <strong>credit cards, travel activities, booking platforms (including Booking.com), and recommended gear or products</strong>, or when an account is opened with our partners. This compensation may impact how or where these products appear on our site, including the order in which they are listed. 
                    </p>
                    <p>
                        While we strive to feature the best options, our site does not cover every credit card, travel service, or product available on the market. All analysis and reviews are created and maintained by our editorial team and are not influenced, reviewed, or endorsed by any bank, partner, or third party prior to or after publication. Your support through these links helps keep our content free for all travelers.
                    </p>
                </div>
            </div>
        </div>

        <div class="border-t border-gray-100 pt-6 flex flex-col md:flex-row justify-between items-center gap-4">
            <p class="text-[11px] text-gray-400 font-bold tracking-brand">
                &copy; <?php echo date('Y'); ?> Fun-na Travel. All rights reserved.
            </p>
            <div class="flex gap-6 text-[10px] text-gray-400 font-black uppercase tracking-[0.18em]">
                <a href="<?php echo esc_url(home_url('/contact/')); ?>" class="hover:text-funna-navy transition-colors">Contact &amp; Inquiries</a>
                <a href="mailto:travel@fun-na.com" class="hover:text-funna-navy transition-colors">Editorial Desk</a>
                <a href="#footer-disclosure" class="hover:text-funna-navy transition-colors">Advertising Policy</a>
            </div>
        </div>

    </div>
</footer>

<?php wp_footer(); ?>
<script>
    if (window.lucide) {
        lucide.createIcons();
    }

    (function () {
        const bar = document.querySelector('[data-filter-bar]');
        const grid = document.querySelector('[data-filter-grid]');
        if (!bar || !grid) return;

        const cards = Array.from(grid.querySelectorAll('[data-filter-card]'));
        const counter = bar.querySelector('[data-filter-count]');
        const emptyState = document.querySelector('[data-filter-empty]');
        const resetButtons = document.querySelectorAll('[data-filter-reset]');

        const ACTIVE_CLASSES = ['bg-funna-red', 'text-white', 'border-funna-red', 'shadow-sm', 'shadow-funna-red/20'];
        const INACTIVE_CLASSES = ['bg-funna-cream', 'text-funna-navy', 'border-funna-navy/10', 'hover:border-funna-teal', 'hover:text-funna-teal'];

        const groupState = {};
        const toggleState = {};

        bar.querySelectorAll('[data-filter-group]').forEach((group) => {
            groupState[group.dataset.filterGroup] = 'all';
        });
        bar.querySelectorAll('[data-filter-toggle]').forEach((btn) => {
            toggleState[btn.dataset.filterToggle] = false;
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

        function cardMatches(card) {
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
            if (toggleState['fees-waived'] && card.dataset.feesWaived !== 'true') return false;

            if (groupState.price && groupState.price !== 'all') {
                if ((card.dataset.price || '') !== groupState.price) return false;
            }
            if (toggleState.family && card.dataset.family !== 'true') return false;
            if (toggleState['kids-menu'] && card.dataset.kidsMenu !== 'true') return false;

            if (groupState.intensity && groupState.intensity !== 'all') {
                if ((card.dataset.intensity || '') !== groupState.intensity) return false;
            }
            if (groupState.duration && groupState.duration !== 'all') {
                const dur = parseFloat(card.dataset.duration);
                if (Number.isNaN(dur)) return false;
                if (groupState.duration === 'under-3' && !(dur < 3)) return false;
                if (groupState.duration === '3-plus' && !(dur >= 3)) return false;
            }
            if (toggleState.stroller && card.dataset.stroller !== 'true') return false;

            return true;
        }

        function applyFilters() {
            let visible = 0;
            cards.forEach((card) => {
                if (cardMatches(card)) {
                    card.classList.remove('hidden');
                    if (card.classList.contains('reveal')) {
                        card.classList.add('is-visible', 'active');
                    }
                    visible += 1;
                } else {
                    card.classList.add('hidden');
                }
            });

            if (counter) {
                counter.textContent = `Showing ${visible} of ${cards.length}`;
            }
            if (emptyState) {
                emptyState.classList.toggle('hidden', visible > 0 || cards.length === 0);
            }
        }

        bar.querySelectorAll('[data-filter-group]').forEach((group) => {
            const key = group.dataset.filterGroup;
            const buttons = Array.from(group.querySelectorAll('[data-filter-value]'));
            buttons.forEach((btn) => {
                btn.addEventListener('click', () => {
                    groupState[key] = btn.dataset.filterValue;
                    buttons.forEach((b) => setPillVisual(b, b === btn));
                    applyFilters();
                });
            });
        });

        bar.querySelectorAll('[data-filter-toggle]').forEach((btn) => {
            const key = btn.dataset.filterToggle;
            btn.addEventListener('click', () => {
                toggleState[key] = !toggleState[key];
                setPillVisual(btn, toggleState[key]);
                applyFilters();
            });
        });

        resetButtons.forEach((btn) => {
            btn.addEventListener('click', () => {
                Object.keys(groupState).forEach((key) => { groupState[key] = 'all'; });
                Object.keys(toggleState).forEach((key) => { toggleState[key] = false; });

                bar.querySelectorAll('[data-filter-group]').forEach((group) => {
                    group.querySelectorAll('[data-filter-value]').forEach((pill) => {
                        setPillVisual(pill, pill.dataset.filterValue === 'all');
                    });
                });
                bar.querySelectorAll('[data-filter-toggle]').forEach((pill) => {
                    setPillVisual(pill, false);
                });
                applyFilters();
            });
        });
    })();
</script>
</body>
</html>