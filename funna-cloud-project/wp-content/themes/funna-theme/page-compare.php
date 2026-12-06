<?php
/**
 * Template Name: Compare Hotels
 * Description: Interactive Side-by-Side Hotel Comparison matrix (/compare/) integrated with Points Finder, Stay22, live referral cards, and the My Trip drawer.
 */
get_header();

$cmp_data     = function_exists('funna_get_hotel_comparison_dataset') ? funna_get_hotel_comparison_dataset() : array('hotels' => array(), 'cards' => array(), 'presets' => array());
$total_hotels = isset($cmp_data['hotels']) ? count($cmp_data['hotels']) : 0;
$presets      = isset($cmp_data['presets']) ? $cmp_data['presets'] : array();
$cmp_json     = str_replace('</', '<\/', wp_json_encode($cmp_data, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE));

$schema = array(
    '@context' => 'https://schema.org',
    '@graph'   => array(
        array(
            '@type'               => 'WebApplication',
            '@id'                 => home_url('/compare/#webapp'),
            'name'                => 'Fun-na Travel Side-by-Side Hotel Comparison Tool',
            'url'                 => home_url('/compare/'),
            'applicationCategory' => 'TravelApplication',
            'operatingSystem'     => 'Web',
            'description'         => 'Compare luxury points resorts and boutique hotels head-to-head across nightly points, cash rates, waived resort fees, real cents-per-point value, family logistics, and elite perks.',
            'offers'              => array(
                '@type'         => 'Offer',
                'price'         => '0',
                'priceCurrency' => 'USD',
            ),
        ),
        array(
            '@type'           => 'BreadcrumbList',
            '@id'             => home_url('/compare/#breadcrumb'),
            'itemListElement' => array(
                array('@type' => 'ListItem', 'position' => 1, 'name' => 'Home', 'item' => home_url('/')),
                array('@type' => 'ListItem', 'position' => 2, 'name' => 'Compare Hotels', 'item' => home_url('/compare/')),
            ),
        ),
    ),
);
?>

<script type="application/ld+json"><?php echo str_replace('</', '<\/', wp_json_encode($schema, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE)); ?></script>
<script id="funna-compare-data" type="application/json"><?php echo $cmp_json; ?></script>

<main class="bg-funna-cream/40 min-h-screen">
    <!-- Hero Header -->
    <section class="relative bg-funna-navy text-white pt-32 md:pt-36 pb-20 md:pb-24 px-6 lg:px-10 overflow-hidden">
        <div class="absolute inset-0 opacity-20 pointer-events-none" aria-hidden="true"
             style="background-image: radial-gradient(circle at 20% 22%, #6bb1a6 0%, transparent 45%), radial-gradient(circle at 85% 28%, #d82823 0%, transparent 42%);"></div>

        <div class="relative z-10 max-w-7xl mx-auto">
            <div class="max-w-3xl">
                <span class="eyebrow !text-funna-teal">SIDE-BY-SIDE COMPARISON</span>
                <h1 class="text-4xl sm:text-5xl md:text-6xl font-black font-heading leading-tight mb-3 text-white">
                    Compare Points &amp; Luxury Stays Head-to-Head
                </h1>
                <p class="text-white/80 text-base md:text-lg leading-relaxed max-w-2xl mb-6">
                    Stack any 2 or 3 properties across <?php echo esc_html(number_format($total_hotels)); ?>+ vetted stays to compare real cents-per-point value, waived resort fees, room occupancy, elite status perks, and the best card to book.
                </p>

                <div class="flex flex-wrap gap-2.5 text-xs font-black">
                    <a href="<?php echo esc_url(home_url('/points-finder/')); ?>"
                       class="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-white/10 border border-white/20 text-white hover:bg-white/20 transition-colors">
                        <i data-lucide="compass" class="w-3.5 h-3.5 text-funna-teal"></i>
                        Reverse-Search in Points Finder &rarr;
                    </a>
                    <a href="<?php echo esc_url(home_url('/accommodations/')); ?>"
                       class="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-funna-teal/20 border border-funna-teal/40 text-funna-teal hover:bg-funna-teal hover:text-funna-navy transition-colors">
                        <i data-lucide="building-2" class="w-3.5 h-3.5"></i>
                        Browse All Stays &rarr;
                    </a>
                </div>
            </div>
        </div>
    </section>

    <!-- Interactive Control Bar -->
    <section class="max-w-7xl mx-auto px-6 lg:px-10 -mt-12 md:-mt-14 relative z-30 mb-8" aria-label="Hotel comparison controls">
        <div id="cmp-controls" class="bg-white rounded-2xl border border-funna-navy/10 shadow-lg shadow-funna-navy/5 p-5 md:p-6 space-y-5">

            <!-- (a) 3 Searchable Typeahead Hotel Selector Slots -->
            <div>
                <div class="flex flex-wrap items-center justify-between gap-2 mb-2.5">
                    <span class="text-[10px] font-black uppercase tracking-[0.18em] text-funna-navy/70">
                        Select 2–3 Stays to Compare (Search by Hotel, City, or Loyalty Program)
                    </span>
                    <button type="button"
                            id="cmp-load-trip"
                            class="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-funna-cream border border-funna-navy/15 text-[11px] font-black text-funna-navy hover:bg-funna-navy hover:text-white transition-colors cursor-pointer">
                        <i data-lucide="bookmark" class="w-3.5 h-3.5 text-funna-red"></i>
                        <span id="cmp-load-trip-label">Load Saved Stays From My Trip</span>
                    </button>
                </div>

                <div class="grid grid-cols-1 md:grid-cols-3 gap-3">
                    <?php for ($slot = 0; $slot < 3; $slot++) : ?>
                        <div class="relative" data-cmp-slot="<?php echo esc_attr($slot); ?>">
                            <label for="cmp-input-<?php echo esc_attr($slot); ?>" class="block text-[9px] font-black uppercase tracking-wider text-gray-400 mb-1">
                                <?php echo $slot === 2 ? 'Property 3 (Optional)' : 'Property ' . ($slot + 1); ?>
                            </label>
                            <div class="relative flex items-center">
                                <i data-lucide="search" class="w-3.5 h-3.5 text-funna-teal absolute left-3.5 pointer-events-none"></i>
                                <input id="cmp-input-<?php echo esc_attr($slot); ?>"
                                       type="text"
                                       autocomplete="off"
                                       spellcheck="false"
                                       data-cmp-input="<?php echo esc_attr($slot); ?>"
                                       placeholder="Type city, hotel, or Hyatt / Hilton..."
                                       class="w-full rounded-xl border border-funna-navy/15 bg-funna-cream/65 pl-9 pr-8 py-2.5 text-xs sm:text-sm font-extrabold text-funna-navy placeholder:text-gray-400 placeholder:font-semibold focus:outline-none focus:border-funna-teal focus:bg-white transition-colors">
                                <button type="button"
                                        data-cmp-clear-slot="<?php echo esc_attr($slot); ?>"
                                        aria-label="Clear property <?php echo esc_attr($slot + 1); ?>"
                                        class="hidden absolute right-2 p-1 rounded-full text-gray-400 hover:text-funna-red hover:bg-funna-cream transition-colors cursor-pointer">
                                    <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18"/><path d="m6 6 12 12"/></svg>
                                </button>
                            </div>
                            <div data-cmp-dropdown="<?php echo esc_attr($slot); ?>"
                                 role="listbox"
                                 class="hidden absolute left-0 right-0 top-full mt-1.5 bg-white rounded-xl border border-funna-navy/15 shadow-2xl max-h-64 overflow-y-auto z-50 divide-y divide-gray-100"></div>
                        </div>
                    <?php endfor; ?>
                </div>
            </div>

            <!-- (b) Quick-Compare Presets + (c) Nights, Season & Share Link -->
            <div class="pt-4 border-t border-gray-100 flex flex-col xl:flex-row xl:items-center justify-between gap-4">

                <!-- Curated Quick-Compare Presets -->
                <div class="flex flex-wrap items-center gap-1.5">
                    <span class="text-[10px] font-black uppercase tracking-[0.16em] text-funna-navy/60 mr-1">
                        Quick Matchups:
                    </span>
                    <?php foreach ($presets as $p_idx => $pr) : ?>
                        <button type="button"
                                data-cmp-preset="<?php echo esc_attr(implode(',', $pr['ids'])); ?>"
                                class="px-3 py-1.5 rounded-full text-[11px] font-black border bg-funna-cream text-funna-navy border-funna-navy/10 hover:border-funna-teal hover:text-funna-teal transition-colors cursor-pointer">
                            <?php echo esc_html($pr['label']); ?>
                        </button>
                    <?php endforeach; ?>
                </div>

                <!-- Nights Stepper + Season Toggle + Share Link -->
                <div class="flex flex-wrap items-center gap-3">
                    <!-- Nights (1-10) -->
                    <div class="inline-flex items-center gap-2 bg-funna-cream rounded-full px-3 py-1.5 border border-funna-navy/10">
                        <span class="text-[10px] font-black uppercase tracking-wider text-funna-navy/65">Stay:</span>
                        <button type="button" id="cmp-nights-dec" aria-label="Decrease nights"
                                class="w-6 h-6 rounded-full bg-white border border-funna-navy/15 text-funna-navy hover:bg-funna-navy hover:text-white font-black text-xs flex items-center justify-center transition-colors cursor-pointer">&minus;</button>
                        <span id="cmp-nights-label" class="text-xs font-black text-funna-navy min-w-[4rem] text-center">3 Nights</span>
                        <button type="button" id="cmp-nights-inc" aria-label="Increase nights"
                                class="w-6 h-6 rounded-full bg-white border border-funna-navy/15 text-funna-navy hover:bg-funna-navy hover:text-white font-black text-xs flex items-center justify-center transition-colors cursor-pointer">+</button>
                    </div>

                    <!-- Season Toggle -->
                    <div class="inline-flex rounded-full bg-funna-cream p-1 border border-funna-navy/10" role="group" aria-label="Pricing season">
                        <button type="button"
                                data-cmp-season="low"
                                aria-pressed="true"
                                class="px-3 py-1 rounded-full text-[11px] font-black transition-all cursor-pointer bg-funna-navy text-white shadow-sm">
                            Off-Peak / Low
                        </button>
                        <button type="button"
                                data-cmp-season="high"
                                aria-pressed="false"
                                class="px-3 py-1 rounded-full text-[11px] font-black transition-all cursor-pointer text-funna-navy/75 hover:text-funna-navy">
                            Peak / High
                        </button>
                    </div>

                    <!-- Copy Shareable Link -->
                    <button type="button"
                            id="cmp-copy-link"
                            class="inline-flex items-center gap-1.5 px-4 py-2 rounded-full bg-funna-red text-white text-[11px] font-black uppercase tracking-wider hover:bg-funna-navy transition-colors shadow-sm cursor-pointer">
                        <i data-lucide="link-2" class="w-3.5 h-3.5"></i>
                        <span id="cmp-copy-label">Copy Shareable Link</span>
                    </button>
                </div>
            </div>

            <!-- Inline Toast Feedback -->
            <div id="cmp-toast" role="status" aria-live="polite" class="hidden text-xs font-black text-funna-teal"></div>
        </div>
    </section>

    <!-- Side-by-Side Comparison Matrix -->
    <section class="max-w-7xl mx-auto px-6 lg:px-10 pb-16">
        <div id="cmp-matrix-wrap" class="bg-white rounded-2xl border border-funna-navy/10 shadow-sm overflow-hidden">
            <div class="overflow-x-auto">
                <div id="cmp-matrix-table"></div>
            </div>
        </div>

        <!-- Empty State (only shown if user removes all 3 slots) -->
        <div id="cmp-empty" class="hidden bg-white rounded-2xl border border-funna-navy/10 p-10 text-center shadow-sm space-y-4">
            <div class="w-12 h-12 mx-auto rounded-full bg-funna-cream flex items-center justify-center text-funna-teal">
                <i data-lucide="git-compare" class="w-6 h-6"></i>
            </div>
            <h2 class="text-2xl font-black text-funna-navy font-heading">Pick at least one stay above to start comparing</h2>
            <p class="text-sm text-gray-500 max-w-md mx-auto">Use any of the 3 search boxes above, load saved stays from My Trip, or click one of the Quick Matchups to populate the matrix.</p>
        </div>
    </section>
</main>

<?php get_footer(); ?>
