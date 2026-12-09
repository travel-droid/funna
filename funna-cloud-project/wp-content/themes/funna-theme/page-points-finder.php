<?php
/**
 * Template Name: Points Finder
 * Description: Interactive reverse-search tool ("Where Can My Points Take Me?") for fun-na.com.
 */
get_header();

$pf_data   = funna_get_points_finder_dataset();
$airports  = isset($pf_data['airports']) ? $pf_data['airports'] : array();
$regions   = isset($pf_data['regions']) ? $pf_data['regions'] : array();
$total_stays_catalog = isset($pf_data['stays']) ? count($pf_data['stays']) : 0;
$total_routes_catalog = isset($pf_data['routes']) ? count($pf_data['routes']) : 0;

$schema = array(
    '@context'            => 'https://schema.org',
    '@type'               => 'WebApplication',
    'name'                => 'Fun-na Travel Points Finder',
    'url'                 => home_url('/points-finder/'),
    'applicationCategory' => 'TravelApplication',
    'operatingSystem'     => 'Web',
    'description'         => 'Reverse-search points-bookable luxury hotels and award flight routes by points currency, balance, stay length, and home airport.',
    'offers'              => array(
        '@type'         => 'Offer',
        'price'         => '0',
        'priceCurrency' => 'USD',
    ),
);
?>

<script type="application/ld+json"><?php echo str_replace('</', '<\/', wp_json_encode($schema, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE)); ?></script>

<main class="bg-funna-cream/40 min-h-screen">
    <!-- Hero Header -->
    <section class="relative bg-funna-navy text-white pt-32 md:pt-36 pb-20 md:pb-24 px-6 lg:px-10 overflow-hidden">
        <div class="absolute inset-0 opacity-20 pointer-events-none" aria-hidden="true"
             style="background-image: radial-gradient(circle at 20% 20%, #6bb1a6 0%, transparent 45%), radial-gradient(circle at 85% 30%, #d82823 0%, transparent 40%);"></div>

        <div class="relative z-10 max-w-7xl mx-auto">
            <div class="max-w-3xl">
                <span class="eyebrow !text-funna-teal">Points Reverse-Search</span>
                <h1 class="text-4xl sm:text-5xl md:text-6xl font-black font-heading leading-tight mb-3 text-white">
                    Where Can My Points Take Me?
                </h1>
                <p class="text-white/80 text-base md:text-lg leading-relaxed max-w-2xl">
                    Enter your points currency, balance, and trip length to instantly unlock <?php echo esc_html(number_format($total_stays_catalog)); ?>+ synced luxury stays, <?php echo esc_html(number_format($total_routes_catalog)); ?> award flight routes, and your highest cents-per-point sweet spots.
                </p>
            </div>
        </div>
    </section>

    <!-- Interactive Control Panel -->
    <section class="max-w-7xl mx-auto px-6 lg:px-10 -mt-12 md:-mt-14 relative z-20 mb-8" aria-label="Points Finder controls">
        <div id="pf-controls" class="bg-white rounded-2xl border border-funna-navy/10 shadow-lg shadow-funna-navy/5 p-5 md:p-6 space-y-5">

            <!-- Primary Row: Currency, Balance Slider, Nights -->
            <div class="grid grid-cols-1 lg:grid-cols-12 gap-5 items-end">

                <!-- Currency / Program -->
                <div class="lg:col-span-4">
                    <label for="pf-currency" class="block text-[10px] font-black uppercase tracking-[0.18em] text-funna-navy/70 mb-1.5">
                        Points Currency or Hotel Program
                    </label>
                    <div class="relative">
                        <select id="pf-currency"
                                class="w-full appearance-none rounded-xl border border-funna-navy/15 bg-funna-cream/70 px-4 py-3 pr-10 text-sm font-black text-funna-navy focus:outline-none focus:border-funna-teal cursor-pointer">
                            <option value="all">All Programs &amp; Currencies</option>
                            <optgroup label="Flexible Bank Points">
                                <option value="chase">Chase Ultimate Rewards</option>
                                <option value="amex">Amex Membership Rewards</option>
                                <option value="capital_one">Capital One Miles</option>
                                <option value="citi">Citi ThankYou Points</option>
                                <option value="bilt">Bilt Rewards</option>
                            </optgroup>
                            <optgroup label="Hotel Loyalty Programs">
                                <option value="hyatt">World of Hyatt</option>
                                <option value="marriott">Marriott Bonvoy</option>
                                <option value="hilton">Hilton Honors</option>
                                <option value="ihg">IHG One Rewards</option>
                                <option value="accor">Accor Live Limitless</option>
                                <option value="choice">Choice Privileges</option>
                                <option value="wyndham">Wyndham Rewards</option>
                            </optgroup>
                        </select>
                        <i data-lucide="chevron-down" class="w-4 h-4 text-funna-navy/60 absolute right-3.5 top-1/2 -translate-y-1/2 pointer-events-none"></i>
                    </div>
                </div>

                <!-- Points Balance Slider + Input + Presets -->
                <div class="lg:col-span-5">
                    <div class="flex items-center justify-between gap-2 mb-1.5">
                        <label for="pf-points-input" class="text-[10px] font-black uppercase tracking-[0.18em] text-funna-navy/70">
                            Your Points Balance
                        </label>
                        <div class="flex items-center gap-1" aria-label="Quick balance presets">
                            <?php foreach (array(50000 => '50k', 100000 => '100k', 150000 => '150k', 250000 => '250k') as $val => $lbl) : ?>
                                <button type="button"
                                        data-pf-preset="<?php echo esc_attr($val); ?>"
                                        class="px-2 py-0.5 text-[10px] font-black rounded-full border border-funna-navy/15 bg-funna-cream text-funna-navy hover:bg-funna-navy hover:text-white transition-colors cursor-pointer">
                                    <?php echo esc_html($lbl); ?>
                                </button>
                            <?php endforeach; ?>
                        </div>
                    </div>

                    <div class="flex items-center gap-3">
                        <input id="pf-points-slider"
                               type="range"
                               min="10000"
                               max="500000"
                               step="5000"
                               value="100000"
                               aria-label="Points balance slider"
                               class="w-full accent-funna-red cursor-pointer h-2 bg-funna-cream rounded-lg">
                        <input id="pf-points-input"
                               type="number"
                               min="10000"
                               max="500000"
                               step="5000"
                               value="100000"
                               class="w-28 shrink-0 rounded-xl border border-funna-navy/15 bg-funna-cream/70 px-3 py-2 text-sm font-black text-funna-navy text-right focus:outline-none focus:border-funna-teal">
                    </div>
                </div>

                <!-- Number of Nights (1-7) -->
                <div class="lg:col-span-3">
                    <span class="block text-[10px] font-black uppercase tracking-[0.18em] text-funna-navy/70 mb-1.5">
                        Stay Length
                    </span>
                    <div class="flex items-center justify-between rounded-xl border border-funna-navy/15 bg-funna-cream/70 px-2 py-1.5">
                        <button type="button" id="pf-nights-dec" aria-label="Decrease nights"
                                class="w-8 h-8 rounded-lg bg-white border border-funna-navy/10 text-funna-navy font-black hover:bg-funna-navy hover:text-white transition-colors flex items-center justify-center cursor-pointer">
                            &minus;
                        </button>
                        <span id="pf-nights-label" class="text-sm font-black text-funna-navy">3 Nights</span>
                        <button type="button" id="pf-nights-inc" aria-label="Increase nights"
                                class="w-8 h-8 rounded-lg bg-white border border-funna-navy/10 text-funna-navy font-black hover:bg-funna-navy hover:text-white transition-colors flex items-center justify-center cursor-pointer">
                            +
                        </button>
                    </div>
                </div>
            </div>

            <!-- Secondary Row: Optional Filters & Sort -->
            <div class="pt-4 border-t border-funna-navy/10 flex flex-wrap items-center gap-3">
                <!-- Home Airport -->
                <div class="flex items-center gap-1.5">
                    <label for="pf-airport" class="text-[10px] font-black uppercase tracking-wider text-funna-navy/60">Airport</label>
                    <select id="pf-airport"
                            class="px-3 py-1.5 text-xs font-bold rounded-full border border-funna-navy/15 bg-funna-cream text-funna-navy hover:border-funna-teal focus:outline-none focus:border-funna-teal cursor-pointer">
                        <option value="any">Any Airport</option>
                        <?php foreach ($airports as $ap) : ?>
                            <option value="<?php echo esc_attr($ap['code']); ?>"><?php echo esc_html($ap['label']); ?></option>
                        <?php endforeach; ?>
                    </select>
                </div>

                <!-- Region -->
                <div class="flex items-center gap-1.5">
                    <label for="pf-region" class="text-[10px] font-black uppercase tracking-wider text-funna-navy/60">Region</label>
                    <select id="pf-region"
                            class="px-3 py-1.5 text-xs font-bold rounded-full border border-funna-navy/15 bg-funna-cream text-funna-navy hover:border-funna-teal focus:outline-none focus:border-funna-teal cursor-pointer">
                        <option value="all">All Regions</option>
                        <?php foreach ($regions as $reg) : ?>
                            <option value="<?php echo esc_attr(sanitize_title($reg)); ?>"><?php echo esc_html($reg); ?></option>
                        <?php endforeach; ?>
                    </select>
                </div>

                <!-- Family-Friendly Toggle -->
                <button type="button"
                        id="pf-family-toggle"
                        aria-pressed="false"
                        class="px-3.5 py-1.5 text-xs font-bold rounded-full border border-funna-navy/15 bg-funna-cream text-funna-navy hover:border-funna-teal transition-all cursor-pointer inline-flex items-center gap-1.5">
                    <i data-lucide="users" class="w-3.5 h-3.5"></i>
                    Family-Friendly Only
                </button>

                <!-- Sort By + Reset -->
                <div class="flex items-center gap-2.5 sm:ml-auto">
                    <label for="pf-sort" class="text-[10px] font-black uppercase tracking-wider text-funna-navy/60">Sort</label>
                    <select id="pf-sort"
                            class="px-3 py-1.5 text-xs font-bold rounded-full border border-funna-navy/15 bg-funna-cream text-funna-navy hover:border-funna-teal focus:outline-none focus:border-funna-teal cursor-pointer">
                        <option value="cpp">Best Value (CPP)</option>
                        <option value="points">Fewest Points</option>
                        <option value="cash">Highest Cash Savings</option>
                    </select>
                    <button type="button" id="pf-reset"
                            class="text-xs font-black text-funna-teal hover:text-funna-red underline underline-offset-2 transition-colors cursor-pointer">
                        Reset
                    </button>
                </div>
            </div>
        </div>
    </section>

    <!-- Live Summary Banner -->
    <section class="max-w-7xl mx-auto px-6 lg:px-10 mb-8" aria-live="polite">
        <div class="bg-funna-navy text-white rounded-2xl p-4 md:p-5 shadow-md flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div class="flex items-center gap-3">
                <div class="w-10 h-10 rounded-xl bg-white/10 flex items-center justify-center text-funna-teal shrink-0">
                    <i data-lucide="sparkles" class="w-5 h-5"></i>
                </div>
                <div>
                    <p id="pf-summary-headline" class="text-base md:text-lg font-black font-heading leading-snug">
                        Loading your affordable stays...
                    </p>
                    <p id="pf-summary-subline" class="text-xs text-white/75 font-semibold">
                        Calculating real-time CPP value across our synced points portfolio.
                    </p>
                    <?php $pf_hyatt_rules = function_exists('funna_get_hyatt_transfer_rules') ? funna_get_hyatt_transfer_rules() : array('is_post_2027' => false, 'chase_ratio' => '1:1 (Reserve) / 4:3 (Preferred)', 'bilt_ratio' => '1:1 through Dec 31, 2026 (4:3 starting Jan 1, 2027)'); ?>
                    <p class="text-[11px] text-funna-teal font-bold mt-1">
                        World of Hyatt transfer ratios: Chase <?php echo esc_html($pf_hyatt_rules['chase_ratio']); ?> &bull; Bilt <?php echo esc_html($pf_hyatt_rules['bilt_ratio']); ?>
                    </p>
                </div>
            </div>

            <div class="grid grid-cols-3 gap-3 md:gap-5 border-t md:border-t-0 md:border-l border-white/15 pt-3 md:pt-0 md:pl-5 shrink-0">
                <div>
                    <span class="block text-[9px] font-black uppercase tracking-wider text-funna-teal">Top Value</span>
                    <span id="pf-stat-cpp" class="text-base md:text-lg font-black text-white">&mdash;</span>
                </div>
                <div>
                    <span class="block text-[9px] font-black uppercase tracking-wider text-funna-teal">Best Cash Saved</span>
                    <span id="pf-stat-cash" class="text-base md:text-lg font-black text-white">&mdash;</span>
                </div>
                <div>
                    <span class="block text-[9px] font-black uppercase tracking-wider text-funna-teal">Flight Routes</span>
                    <span id="pf-stat-routes" class="text-base md:text-lg font-black text-white">&mdash;</span>
                </div>
            </div>
        </div>
    </section>

    <!-- Primary Results: Affordable Stays Right Now -->
    <section class="max-w-7xl mx-auto px-6 lg:px-10 mb-12" aria-labelledby="pf-affordable-heading">
        <div class="flex flex-wrap items-end justify-between gap-3 mb-5">
            <div>
                <span class="eyebrow">Bookable Today</span>
                <h2 id="pf-affordable-heading" class="text-2xl md:text-3xl font-black text-funna-navy font-heading leading-tight">
                    Affordable Stays Right Now
                </h2>
            </div>
            <span id="pf-showing-count" class="text-xs font-bold text-funna-navy/65"></span>
        </div>

        <div id="pf-stays-grid" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5 md:gap-6"></div>

        <div id="pf-stays-empty" class="hidden bg-white rounded-2xl border border-funna-navy/10 p-8 text-center shadow-sm">
            <div class="w-12 h-12 mx-auto mb-3 rounded-full bg-funna-cream flex items-center justify-center text-funna-navy">
                <i data-lucide="compass" class="w-5 h-5 text-funna-teal"></i>
            </div>
            <h3 class="text-xl font-black text-funna-navy font-heading mb-1.5">No Stays Match That Exact Filter Yet</h3>
            <p class="text-gray-500 text-sm max-w-md mx-auto mb-4">
                Try increasing your points balance, reducing your stay length, or check the aspirational stays below you can unlock with a single welcome bonus.
            </p>
            <button type="button" id="pf-empty-reset"
                    class="px-6 py-2.5 bg-funna-red text-white text-[10px] font-black tracking-brand rounded-full hover:bg-funna-navy transition-colors cursor-pointer">
                Reset Filters
            </button>
        </div>

        <div id="pf-load-more-wrap" class="hidden text-center mt-8">
            <button type="button" id="pf-load-more"
                    class="px-7 py-3 rounded-full bg-white border border-funna-navy/20 text-funna-navy text-xs font-black tracking-brand hover:bg-funna-navy hover:text-white transition-colors shadow-sm cursor-pointer">
                Show More Stays
            </button>
        </div>
    </section>

    <!-- Matching Award Flight Routes -->
    <section id="pf-routes-section" class="max-w-7xl mx-auto px-6 lg:px-10 mb-12 hidden" aria-labelledby="pf-routes-heading">
        <div class="flex flex-wrap items-end justify-between gap-3 mb-5">
            <div>
                <span class="eyebrow">Pair Your Flight</span>
                <h2 id="pf-routes-heading" class="text-2xl md:text-3xl font-black text-funna-navy font-heading leading-tight">
                    Matching Award Flight Routes
                </h2>
            </div>
            <span id="pf-routes-count" class="text-xs font-bold text-funna-navy/65"></span>
        </div>
        <div id="pf-routes-grid" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4"></div>
    </section>

    <!-- Secondary Section: Almost There + Matching Top-Up Credit Cards -->
    <section id="pf-almost-section" class="max-w-7xl mx-auto px-6 lg:px-10 pb-16 space-y-8" aria-labelledby="pf-almost-heading">
        <div id="pf-almost-wrap" class="hidden">
            <div class="mb-5">
                <span class="eyebrow !text-funna-red">Almost There</span>
                <h2 id="pf-almost-heading" class="text-2xl md:text-3xl font-black text-funna-navy font-heading leading-tight">
                    Unlock These Stays With 1 Welcome Bonus
                </h2>
                <p class="text-gray-500 text-sm mt-1">
                    Aspirational properties just 50k&ndash;100k points above your current balance.
                </p>
            </div>
            <div id="pf-almost-grid" class="grid grid-cols-1 md:grid-cols-3 gap-5"></div>
        </div>

        <!-- Dynamic Top-Up Credit Cards -->
        <div id="funna-best-card-box" class="bg-white rounded-2xl border border-funna-navy/10 p-5 md:p-7 shadow-sm">
            <div class="flex flex-wrap items-end justify-between gap-2 mb-5">
                <div>
                    <span class="block text-[10px] font-black uppercase tracking-[0.18em] text-funna-teal mb-1">
                        Top Up Your Balance
                    </span>
                    <h3 id="pf-cards-heading" class="text-2xl md:text-3xl font-black text-funna-navy font-heading leading-tight">
                        Best Cards to Boost Your Points
                    </h3>
                </div>
                <a href="#footer-disclosure" class="text-[11px] font-bold text-funna-navy/60 hover:text-funna-teal underline underline-offset-2">
                    Advertiser Disclosure
                </a>
            </div>
            <div id="pf-cards-grid" class="grid grid-cols-1 md:grid-cols-3 gap-4"></div>
        </div>
    </section>
</main>

<script type="application/json" id="funna-pf-data"><?php echo str_replace('</', '<\/', wp_json_encode($pf_data, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE)); ?></script>

<?php get_footer(); ?>
