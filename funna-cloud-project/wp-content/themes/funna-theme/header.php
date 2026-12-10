<!DOCTYPE html>
<html <?php language_attributes(); ?>>
<head>
    <meta charset="<?php bloginfo( 'charset' ); ?>">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <?php wp_head(); ?>

    <link rel="icon" type="image/png" href="<?php echo get_template_directory_uri(); ?>/images/favicon.png">

    <script src="https://cdn.tailwindcss.com"></script>
    <script src="https://unpkg.com/lucide@0.469.0/dist/umd/lucide.min.js"></script>
    <script>
        tailwind.config = {
            theme: { 
                extend: { 
                    colors: { funna: { navy: '#0b3252', teal: '#6bb1a6', red: '#d82823', cream: '#f9f8f4' }},
                    fontFamily: { heading: ['"Playfair Display"', 'serif'], sans: ['Nunito', 'sans-serif'] }
                }
            }
        }
    </script>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Nunito:wght@400;700;800&family=Playfair+Display:wght@700;900&display=swap');
        html { scroll-behavior: smooth; }
        html, body { font-family: 'Nunito', sans-serif; overflow-x: hidden; }
        .tracking-brand { letter-spacing: 0.3em; text-transform: uppercase; }
        .scrollbar-hide, .no-scrollbar { -ms-overflow-style: none; scrollbar-width: none; }
        .scrollbar-hide::-webkit-scrollbar, .no-scrollbar::-webkit-scrollbar { display: none; }
        .eyebrow {
            display: inline-block;
            font-size: 0.68rem;
            font-weight: 800;
            letter-spacing: 0.24em;
            text-transform: uppercase;
            color: #6bb1a6;
            margin-bottom: 0.35rem;
        }
        .reveal {
            opacity: 0;
            transform: translateY(10px);
            transition: opacity 0.3s ease-out, transform 0.3s ease-out;
        }
        .reveal.is-visible,
        .reveal.active {
            opacity: 1;
            transform: translateY(0);
        }
        .reveal-delay-1 { transition-delay: 0.04s; }
        .reveal-delay-2 { transition-delay: 0.08s; }
        .reveal-delay-3 { transition-delay: 0.12s; }
    </style>
</head>

<body <?php body_class(); ?>>
    <?php wp_body_open(); ?>

    <div id="disclosure-bar" data-nosnippet class="bg-funna-navy text-white/75 text-[9px] py-1.5 px-4 text-center border-b border-white/5 uppercase tracking-widest font-black relative z-[60]">
        Advertiser Disclosure: We may receive compensation from the offers on this page. 
        <a href="#footer-disclosure" class="text-funna-teal underline hover:text-white transition-colors ml-1">Learn More</a>
    </div>
    <?php 
        $is_cream_legal_page = (function_exists('funna_is_privacy_policy') && funna_is_privacy_policy())
            || (function_exists('funna_is_terms_of_service') && funna_is_terms_of_service())
            || (function_exists('funna_is_advertising_policy') && funna_is_advertising_policy());
        $has_hero = !$is_cream_legal_page && (
            is_front_page()
            || is_post_type_archive('credit_cards')
            || is_tax(array('geo_region', 'travel_style', 'activity_type'))
            || is_singular(array('destinations', 'accommodations', 'activities', 'dining', 'flight_routes'))
            || is_page(array('about', 'contact', 'points-finder', 'transfer-partners', 'elite-status-perks', 'compare'))
            || is_page_template(array('page-about.php', 'page-contact.php', 'page-points-finder.php', 'page-transfer-partners.php', 'page-elite-status-perks.php', 'page-compare.php'))
            || (function_exists('funna_is_points_finder') && funna_is_points_finder())
            || (function_exists('funna_is_transfer_partners') && funna_is_transfer_partners())
            || (function_exists('funna_is_elite_status_perks') && funna_is_elite_status_perks())
            || (function_exists('funna_is_compare') && funna_is_compare())
        ); 
    ?>

    <header>
        <nav id="main-nav" class="fixed top-7 left-0 w-full z-50 transition-all duration-300 h-16 md:h-20 flex items-center px-5 lg:px-10 border-b <?php echo $has_hero ? 'bg-transparent border-transparent text-white' : 'bg-white/95 backdrop-blur-md border-gray-200 shadow-sm text-funna-navy'; ?>">
            
            <div class="flex-1 lg:flex hidden">
                <?php
                wp_nav_menu( array(
                    'theme_location' => 'menu-1',
                    'container'      => false,
                    'menu_class'     => 'flex gap-3 xl:gap-4 text-[10px] font-black uppercase tracking-[0.13em] whitespace-nowrap',
                    'fallback_cb'    => 'funna_primary_menu_fallback',
                ) );
                ?>
            </div>

            <div class="flex-shrink-0">
                <a href="<?php echo home_url(); ?>" class="flex items-center">
                    <img id="nav-logo" src="<?php echo get_template_directory_uri(); ?>/images/fun-na logo.png" 
                         alt="Fun-na Travel" class="h-10 md:h-12 w-auto transition-all duration-300 <?php echo $has_hero ? 'brightness-0 invert' : ''; ?>">
                </a>
            </div>

            <div class="flex-1 flex justify-end items-center gap-2 sm:gap-3.5">
                <button type="button"
                        data-trip-open
                        aria-label="Open My Trip saved itinerary"
                        class="lg:hidden relative text-current p-2 rounded-full hover:opacity-80 transition-opacity cursor-pointer">
                    <i data-lucide="bookmark" class="w-5 h-5"></i>
                    <span data-trip-badge class="hidden absolute -top-0.5 -right-0.5 min-w-[17px] h-[17px] px-1 rounded-full bg-funna-red text-white text-[9px] font-black leading-none items-center justify-center shadow-sm">0</span>
                </button>
                <button type="button"
                        data-search-open
                        aria-label="Search cities, hotels, dining, and activities"
                        class="lg:hidden text-current p-2 rounded-full hover:opacity-80 transition-opacity cursor-pointer">
                    <i data-lucide="search" class="w-5 h-5"></i>
                </button>
                <button type="button" aria-label="Open menu" class="lg:hidden text-current p-1.5 cursor-pointer" onclick="toggleMobileMenu()">
                    <i data-lucide="menu" class="w-6 h-6"></i>
                </button>

                <div class="hidden lg:flex items-center gap-2.5">
                    <button type="button"
                            id="global-search-trigger"
                            data-search-open
                            aria-label="Open search (Command+K)"
                            class="inline-flex items-center gap-2 px-3 py-2 rounded-full border transition-all cursor-pointer <?php echo $has_hero ? 'bg-white/15 border-white/25 text-white hover:bg-white/25' : 'bg-funna-cream border-funna-navy/15 text-funna-navy hover:border-funna-teal'; ?>">
                        <i data-lucide="search" class="w-3.5 h-3.5 shrink-0 opacity-85"></i>
                        <span class="hidden xl:inline text-[11px] font-bold opacity-85 whitespace-nowrap">Search countries, cities, stays...</span>
                        <span class="xl:hidden text-[11px] font-bold opacity-85 whitespace-nowrap">Search...</span>
                        <kbd data-search-kbd class="ml-0.5 px-1.5 py-0.5 text-[9px] font-black rounded border border-current/25 opacity-75 leading-none">⌘K</kbd>
                    </button>

                    <button type="button"
                            id="trip-drawer-trigger"
                            data-trip-open
                            aria-label="Open My Trip saved itinerary"
                            class="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-full border transition-all cursor-pointer whitespace-nowrap <?php echo $has_hero ? 'bg-white/15 border-white/25 text-white hover:bg-white/25' : 'bg-funna-cream border-funna-navy/15 text-funna-navy hover:border-funna-teal'; ?>">
                        <i data-lucide="bookmark" class="w-3.5 h-3.5 shrink-0 text-funna-teal"></i>
                        <span class="text-[11px] font-black tracking-wide">My Trip</span>
                        <span data-trip-badge class="hidden min-w-[18px] h-[18px] px-1.5 rounded-full bg-funna-red text-white text-[10px] font-black leading-none items-center justify-center shadow-sm">0</span>
                    </button>
                </div>
            </div>
        </nav>

        <div id="mobile-menu-overlay" data-nosnippet class="fixed inset-0 w-full h-full bg-funna-navy z-[100] hidden flex-col p-6 sm:p-10 overflow-y-auto">
            <div class="flex justify-between items-center mb-10">
                <img src="<?php echo get_template_directory_uri(); ?>/images/fun-na logo.png" class="h-12 w-auto brightness-0 invert" alt="Fun-na Travel">
                <button type="button" aria-label="Close menu" class="text-white p-2" onclick="toggleMobileMenu()">
                    <i data-lucide="x" class="w-8 h-8"></i>
                </button>
            </div>
            <div id="mobile-menu-links" class="flex-grow flex flex-col justify-center gap-6"></div>
        </div>
    </header>

    <script>
        function ensureMobileMenuHydrated() {
            const target = document.getElementById('mobile-menu-links');
            if (!target || target.getAttribute('data-hydrated') === '1') return;
            const desktopUl = document.querySelector('#main-nav ul');
            if (!desktopUl) return;
            const mobileUl = desktopUl.cloneNode(true);
            mobileUl.className = 'flex flex-col gap-6 text-2xl font-black text-white uppercase tracking-widest';
            mobileUl.querySelectorAll('a').forEach((a) => {
                a.className = 'hover:text-funna-teal transition-colors';
            });
            target.innerHTML = '';
            target.appendChild(mobileUl);
            target.setAttribute('data-hydrated', '1');
        }

        function toggleMobileMenu() {
            const overlay = document.getElementById('mobile-menu-overlay');
            if (!overlay) return;
            ensureMobileMenuHydrated();
            const isHidden = overlay.classList.contains('hidden');
            if (isHidden) {
                overlay.classList.remove('hidden');
                overlay.classList.add('flex');
                document.body.style.overflow = 'hidden';
            } else {
                overlay.classList.add('hidden');
                overlay.classList.remove('flex');
                document.body.style.overflow = '';
            }
        }

        function funnaScrollCarousel(carouselId, direction) {
            const track = document.getElementById(carouselId);
            if (!track) return;
            const step = Math.min(420, track.clientWidth * 0.85);
            track.scrollBy({ left: direction * step, behavior: 'smooth' });
        }

        function updateNavState() {
            const nav = document.getElementById('main-nav');
            const logo = document.getElementById('nav-logo');
            const searchTrigger = document.getElementById('global-search-trigger');
            const tripTrigger = document.getElementById('trip-drawer-trigger');
            const disclosure = document.getElementById('disclosure-bar');
            const hasHero = <?php echo $has_hero ? 'true' : 'false'; ?>;
            if (!nav || !logo) return;

            const topOffset = disclosure ? Math.max(0, disclosure.getBoundingClientRect().bottom) : 0;
            nav.style.top = topOffset + 'px';

            if (window.scrollY > 24 || !hasHero) {
                nav.classList.remove('bg-transparent', 'border-transparent', 'text-white');
                nav.classList.add('bg-white/95', 'backdrop-blur-md', 'border-gray-200', 'shadow-sm', 'text-funna-navy');
                logo.classList.remove('brightness-0', 'invert');
                [searchTrigger, tripTrigger].forEach(function (btn) {
                    if (!btn) return;
                    btn.classList.remove('bg-white/15', 'border-white/25', 'text-white', 'hover:bg-white/25');
                    btn.classList.add('bg-funna-cream', 'border-funna-navy/15', 'text-funna-navy', 'hover:border-funna-teal');
                });
            } else {
                nav.classList.add('bg-transparent', 'border-transparent', 'text-white');
                nav.classList.remove('bg-white/95', 'backdrop-blur-md', 'border-gray-200', 'shadow-sm', 'text-funna-navy');
                logo.classList.add('brightness-0', 'invert');
                [searchTrigger, tripTrigger].forEach(function (btn) {
                    if (!btn) return;
                    btn.classList.add('bg-white/15', 'border-white/25', 'text-white', 'hover:bg-white/25');
                    btn.classList.remove('bg-funna-cream', 'border-funna-navy/15', 'text-funna-navy', 'hover:border-funna-teal');
                });
            }
        }

        window.addEventListener('scroll', updateNavState, { passive: true });
        window.addEventListener('resize', updateNavState, { passive: true });

        document.addEventListener('DOMContentLoaded', () => {
            ensureMobileMenuHydrated();
            if (window.lucide) {
                lucide.createIcons();
            }
            updateNavState();

            const revealEls = Array.from(document.querySelectorAll('.reveal'));
            const revealVisible = () => {
                const cutoff = window.innerHeight + 120;
                revealEls.forEach((el) => {
                    if (!el.classList.contains('is-visible') && el.getBoundingClientRect().top <= cutoff) {
                        el.classList.add('is-visible');
                    }
                });
            };
            revealVisible();
            window.addEventListener('scroll', revealVisible, { passive: true });
            if ('IntersectionObserver' in window) {
                const io = new IntersectionObserver((entries) => {
                    entries.forEach((entry) => {
                        if (entry.isIntersecting) {
                            entry.target.classList.add('is-visible');
                            io.unobserve(entry.target);
                        }
                    });
                }, { threshold: 0.01, rootMargin: '120px 0px' });
                revealEls.forEach((el) => io.observe(el));
            } else {
                revealEls.forEach((el) => el.classList.add('is-visible'));
            }
        });
    </script>