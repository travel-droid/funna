<!DOCTYPE html>
<html <?php language_attributes(); ?>>
<head>
    <meta charset="<?php bloginfo( 'charset' ); ?>">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <?php wp_head(); ?>

    <link rel="icon" type="image/png" href="<?php echo get_template_directory_uri(); ?>/images/favicon.png">

    <script src="https://cdn.tailwindcss.com"></script>
    <script src="https://unpkg.com/lucide@latest"></script>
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
        body { font-family: 'Nunito', sans-serif; overflow-x: hidden; }
        .tracking-brand { letter-spacing: 0.3em; text-transform: uppercase; }
        .scrollbar-hide::-webkit-scrollbar { display: none; }
    </style>
</head>

<body <?php body_class(); ?>>
    <?php wp_body_open(); ?>

    <div class="bg-funna-navy text-white/70 text-[9px] py-2.5 px-6 text-center border-b border-white/5 uppercase tracking-widest font-black relative z-[60]">
        Advertiser Disclosure: We may receive compensation from the offers on this page. 
        <a href="#footer-disclosure" class="text-funna-teal underline hover:text-white transition-colors ml-1">Learn More</a>
    </div>
    <?php 
        $has_hero = is_singular(array('destinations', 'accommodations', 'activities')); 
    ?>

    <header>
        <nav id="main-nav" class="fixed top-0 left-0 w-full z-50 transition-all duration-500 h-24 flex items-center px-6 lg:px-12 border-b <?php echo $has_hero ? 'bg-transparent border-transparent text-white' : 'bg-white/95 backdrop-blur-md border-gray-200 shadow-sm text-funna-navy'; ?>">
            
            <div class="flex-1 lg:flex hidden">
                <?php
                wp_nav_menu( array(
                    'theme_location' => 'menu-1',
                    'container'      => false,
                    'menu_class'     => 'flex gap-10 text-[10px] font-black uppercase tracking-[0.2em]',
                    'fallback_cb'    => false,
                ) );
                ?>
            </div>

            <div class="flex-shrink-0">
                <a href="<?php echo home_url(); ?>" class="flex items-center">
                    <img id="nav-logo" src="<?php echo get_template_directory_uri(); ?>/images/fun-na logo.png" 
                         alt="Fun-na Travel" class="h-16 w-auto transition-all duration-500 <?php echo $has_hero ? 'brightness-0 invert' : ''; ?>">
                </a>
            </div>

            <div class="flex-1 flex justify-end items-center gap-6">
                <button class="lg:hidden text-current" onclick="toggleMobileMenu()">
                    <i data-lucide="menu" class="w-8 h-8"></i>
                </button>
                <div class="hidden lg:flex items-center gap-6">
                    <a href="#" class="text-[10px] font-black uppercase tracking-widest hover:text-funna-teal transition-colors">Search</a>
                    <a href="#" class="bg-funna-red text-white px-8 py-3 rounded-full text-[10px] font-black tracking-brand hover:bg-funna-navy transition-all transform hover:scale-105 shadow-lg shadow-funna-red/20">
                        Join Club
                    </a>
                </div>
            </div>
        </nav>

        <div id="mobile-menu-overlay" class="fixed inset-0 bg-funna-navy z-[100] translate-x-full transition-transform duration-500 flex flex-col p-12">
            <div class="flex justify-between items-center mb-12">
                <img src="<?php echo get_template_directory_uri(); ?>/images/fun-na logo.png" class="h-12 w-auto brightness-0 invert" alt="Logo">
                <button class="text-white" onclick="toggleMobileMenu()">
                    <i data-lucide="x" class="w-10 h-10"></i>
                </button>
            </div>
            <div class="flex-grow flex flex-col justify-center gap-8">
                <?php
                wp_nav_menu( array(
                    'theme_location' => 'menu-1',
                    'container'      => false,
                    'menu_class'     => 'flex flex-col gap-8 text-2xl font-black text-white uppercase tracking-widest',
                ) );
                ?>
            </div>
        </div>
    </header>

    <script>
        function toggleMobileMenu() {
            const overlay = document.getElementById('mobile-menu-overlay');
            overlay.classList.toggle('translate-x-full');
            document.body.style.overflow = overlay.classList.contains('translate-x-full') ? 'auto' : 'hidden';
        }

        window.addEventListener('scroll', function() {
            const nav = document.getElementById('main-nav');
            const logo = document.getElementById('nav-logo');
            const disclosureHeight = 40; // Approx height of the top bar
            const hasHero = <?php echo $has_hero ? 'true' : 'false'; ?>;
            
            // Adjust Nav position if top bar is present
            if (window.scrollY > 10) {
                nav.style.top = '0px';
            } else {
                nav.style.top = disclosureHeight + 'px';
            }

            if (window.scrollY > 50 || !hasHero) {
                nav.classList.remove('bg-transparent', 'border-transparent', 'text-white');
                nav.classList.add('bg-white/95', 'backdrop-blur-md', 'border-gray-200', 'shadow-sm', 'text-funna-navy');
                logo.classList.remove('brightness-0', 'invert');
            } else {
                nav.classList.add('bg-transparent', 'border-transparent', 'text-white');
                nav.classList.remove('bg-white/95', 'backdrop-blur-md', 'border-gray-200', 'shadow-sm', 'text-funna-navy');
                logo.classList.add('brightness-0', 'invert');
            }
        });

        document.addEventListener('DOMContentLoaded', () => { 
            lucide.createIcons();
            window.dispatchEvent(new Event('scroll'));
        });
    </script>