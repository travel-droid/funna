<?php
/**
 * Template Name: Transfer Partners
 * Description: Interactive Credit Card Transfer Partners Matrix wired to live synced stays, award routes, Points Finder, and active referral cards.
 */
get_header();

$hub_data       = function_exists('funna_get_transfer_partners_dataset') ? funna_get_transfer_partners_dataset() : array('partners' => array(), 'cards' => array(), 'totals' => array());
$totals         = isset($hub_data['totals']) ? $hub_data['totals'] : array();
$hotel_count    = isset($totals['hotel_partners']) ? (int) $totals['hotel_partners'] : 7;
$airline_count  = isset($totals['airline_partners']) ? (int) $totals['airline_partners'] : 18;
$stays_count    = isset($totals['bookable_stays']) ? (int) $totals['bookable_stays'] : 0;
$routes_count   = isset($totals['bookable_routes']) ? (int) $totals['bookable_routes'] : 0;

$hub_json = str_replace('</', '<\/', wp_json_encode($hub_data, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE));

$hyatt_rules = function_exists('funna_get_hyatt_transfer_rules') ? funna_get_hyatt_transfer_rules() : array('is_post_2027' => false);
$hyatt_faq_copy = !empty($hyatt_rules['is_post_2027'])
    ? 'Transfers to World of Hyatt—1:1 from Chase Sapphire Reserve®, and 4:3 from Chase Sapphire Preferred® and Bilt Rewards—consistently deliver 2.0¢ to 4.0¢+ per point on luxury resorts and city hotels, with resort fees waived on standard award nights.'
    : 'Transfers to World of Hyatt—1:1 from Chase Sapphire Reserve® (4:3 from Chase Sapphire Preferred®) and 1:1 from Bilt Rewards through Dec 31, 2026 (4:3 starting Jan 1, 2027)—consistently deliver 2.0¢ to 4.0¢+ per point on luxury resorts and city hotels, with resort fees waived on standard award nights.';

$faq_items = array(
    array(
        'q' => 'Which credit card transfer partners give the highest cents-per-point value?',
        'a' => $hyatt_faq_copy . ' For international business class flights, Air Canada Aeroplan, Air France-KLM Flying Blue, ANA Mileage Club, Atmos Rewards (Alaska & Hawaiian via Bilt), and Virgin Atlantic Flying Club offer top sweet spots.',
    ),
    array(
        'q' => 'Are credit card point transfers to airlines and hotels reversible?',
        'a' => 'No—once you transfer Chase, Amex, Bilt, Capital One, or Citi points into a hotel or airline loyalty account, the transfer is final. Always verify live award night or award seat availability before initiating a transfer.',
    ),
    array(
        'q' => 'How fast do points transfer from Chase, Amex, and Bilt?',
        'a' => 'Most flagship transfers—including Chase and Bilt to World of Hyatt, United, Aeroplan, and Flying Blue, plus Amex to Hilton Honors and Delta—process instantly once your loyalty number is linked. Select international airlines such as ANA Mileage Club and Singapore KrisFlyer can take 1 to 2 business days.',
    ),
);

$schema = array(
    '@context' => 'https://schema.org',
    '@graph'   => array(
        array(
            '@type'       => 'CollectionPage',
            '@id'         => home_url('/transfer-partners/#webpage'),
            'name'        => 'Credit Card Transfer Partners Matrix – Fun-na Travel',
            'url'         => home_url('/transfer-partners/'),
            'description' => 'Interactive matrix of Chase Ultimate Rewards, Amex Membership Rewards, Bilt Rewards, Capital One Miles, and Citi ThankYou hotel and airline transfer partners, ratios, speeds, and bookable stays.',
            'isPartOf'    => array('@id' => home_url('/#website')),
        ),
        array(
            '@type'           => 'BreadcrumbList',
            '@id'             => home_url('/transfer-partners/#breadcrumb'),
            'itemListElement' => array(
                array('@type' => 'ListItem', 'position' => 1, 'name' => 'Home', 'item' => home_url('/')),
                array('@type' => 'ListItem', 'position' => 2, 'name' => 'Transfer Partners', 'item' => home_url('/transfer-partners/')),
            ),
        ),
        array(
            '@type'      => 'FAQPage',
            '@id'        => home_url('/transfer-partners/#faq'),
            'mainEntity' => array_map(function ($f) {
                return array(
                    '@type'          => 'Question',
                    'name'           => $f['q'],
                    'acceptedAnswer' => array('@type' => 'Answer', 'text' => $f['a']),
                );
            }, $faq_items),
        ),
    ),
);
?>

<script type="application/ld+json"><?php echo str_replace('</', '<\/', wp_json_encode($schema, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE)); ?></script>
<script id="funna-tp-data" type="application/json"><?php echo $hub_json; ?></script>

<main class="bg-funna-cream/40 min-h-screen">
    <!-- Hero Header -->
    <section class="relative bg-funna-navy text-white pt-32 md:pt-36 pb-20 md:pb-24 px-6 lg:px-10 overflow-hidden">
        <div class="absolute inset-0 opacity-20 pointer-events-none" aria-hidden="true"
             style="background-image: radial-gradient(circle at 18% 22%, #6bb1a6 0%, transparent 45%), radial-gradient(circle at 84% 28%, #d82823 0%, transparent 42%);"></div>

        <div class="relative z-10 max-w-7xl mx-auto">
            <div class="max-w-3xl">
                <span class="eyebrow !text-funna-teal">POINTS STRATEGY</span>
                <h1 class="text-4xl sm:text-5xl md:text-6xl font-black font-heading leading-tight mb-3 text-white">
                    Credit Card Transfer Partners Matrix
                </h1>
                <p class="text-white/80 text-base md:text-lg leading-relaxed max-w-2xl mb-6">
                    Compare verified transfer ratios, transfer speeds, and sweet spots across <?php echo esc_html($hotel_count); ?> hotel chains and <?php echo esc_html($airline_count); ?> airline programs—wired directly into <?php echo esc_html(number_format($stays_count)); ?>+ bookable stays and <?php echo esc_html(number_format($routes_count)); ?> award flight routes on Fun-na Travel.
                </p>

                <div class="flex flex-wrap gap-2.5 text-xs font-black">
                    <span class="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-white/10 border border-white/20 text-white">
                        <i data-lucide="building-2" class="w-3.5 h-3.5 text-funna-teal"></i>
                        <?php echo esc_html($hotel_count); ?> Hotel Loyalty Chains
                    </span>
                    <span class="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-white/10 border border-white/20 text-white">
                        <i data-lucide="plane" class="w-3.5 h-3.5 text-funna-teal"></i>
                        <?php echo esc_html($airline_count); ?> Airline Programs
                    </span>
                    <a href="<?php echo esc_url(home_url('/elite-status-perks/')); ?>"
                       class="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-funna-teal/20 border border-funna-teal/40 text-funna-teal hover:bg-funna-teal hover:text-funna-navy transition-colors">
                        <i data-lucide="award" class="w-3.5 h-3.5"></i>
                        Elite Status &amp; Perks Guide &rarr;
                    </a>
                </div>
            </div>
        </div>
    </section>

    <!-- Interactive Filter Matrix Bar -->
    <section class="max-w-7xl mx-auto px-6 lg:px-10 -mt-12 md:-mt-14 relative z-20 mb-8" aria-label="Transfer partner filters">
        <div id="tp-controls" class="bg-white rounded-2xl border border-funna-navy/10 shadow-lg shadow-funna-navy/5 p-5 md:p-6 space-y-4">

            <!-- Row 1: Ecosystem Pills -->
            <div>
                <span class="block text-[10px] font-black uppercase tracking-[0.18em] text-funna-navy/65 mb-2">
                    Filter by Bank Points Ecosystem
                </span>
                <div id="tp-eco-group" class="flex flex-wrap gap-2" role="group" aria-label="Bank points ecosystems">
                    <?php
                    $eco_pills = array(
                        'all'         => 'All Ecosystems',
                        'chase'       => 'Chase',
                        'amex'        => 'Amex',
                        'bilt'        => 'Bilt',
                        'capital_one' => 'Capital One',
                        'citi'        => 'Citi',
                    );
                    foreach ($eco_pills as $eco_key => $eco_label) :
                        $is_default = ($eco_key === 'all');
                    ?>
                        <button type="button"
                                data-tp-eco="<?php echo esc_attr($eco_key); ?>"
                                aria-pressed="<?php echo $is_default ? 'true' : 'false'; ?>"
                                class="px-4 py-2 rounded-full text-xs font-black border transition-all cursor-pointer <?php echo $is_default ? 'bg-funna-red text-white border-funna-red shadow-sm' : 'bg-funna-cream text-funna-navy border-funna-navy/15 hover:border-funna-teal hover:text-funna-teal'; ?>">
                            <?php echo esc_html($eco_label); ?>
                        </button>
                    <?php endforeach; ?>
                </div>
            </div>

            <!-- Row 2: Partner Type Toggle + Instant Search + Reset -->
            <div class="pt-3 border-t border-gray-100 flex flex-col md:flex-row md:items-center justify-between gap-3">
                <div class="flex flex-wrap items-center gap-2">
                    <span class="text-[10px] font-black uppercase tracking-[0.18em] text-funna-navy/65 mr-1">
                        Partner Type:
                    </span>
                    <div id="tp-type-group" class="inline-flex rounded-full bg-funna-cream p-1 border border-funna-navy/10" role="group" aria-label="Partner type toggle">
                        <?php
                        foreach (array('all' => 'All', 'hotels' => 'Hotels', 'airlines' => 'Airlines') as $t_key => $t_lbl) :
                            $t_def = ($t_key === 'all');
                        ?>
                            <button type="button"
                                    data-tp-type="<?php echo esc_attr($t_key); ?>"
                                    aria-pressed="<?php echo $t_def ? 'true' : 'false'; ?>"
                                    class="px-3.5 py-1.5 rounded-full text-xs font-black transition-all cursor-pointer <?php echo $t_def ? 'bg-funna-navy text-white shadow-sm' : 'text-funna-navy/75 hover:text-funna-navy'; ?>">
                                <?php echo esc_html($t_lbl); ?>
                            </button>
                        <?php endforeach; ?>
                    </div>
                </div>

                <div class="flex flex-1 md:max-w-md items-center gap-2.5">
                    <div class="relative flex-1">
                        <i data-lucide="search" class="w-4 h-4 text-funna-teal absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none"></i>
                        <label for="tp-search" class="sr-only">Search hotel or airline transfer partner</label>
                        <input id="tp-search"
                               type="search"
                               autocomplete="off"
                               placeholder="Search Hyatt, Aeroplan, Flying Blue, Tokyo..."
                               class="w-full rounded-full border border-funna-navy/15 bg-funna-cream/70 pl-9 pr-4 py-2 text-xs sm:text-sm font-bold text-funna-navy placeholder:text-gray-400 focus:outline-none focus:border-funna-teal">
                    </div>
                    <button type="button"
                            id="tp-reset"
                            class="px-3.5 py-2 rounded-full border border-funna-navy/15 bg-white text-[11px] font-black uppercase tracking-wider text-funna-navy/75 hover:border-funna-red hover:text-funna-red transition-colors cursor-pointer shrink-0">
                        Reset
                    </button>
                </div>
            </div>

            <!-- Live Status Bar -->
            <div class="flex flex-wrap items-center justify-between gap-2 pt-1 text-xs font-bold text-funna-navy/70">
                <span id="tp-showing-count">Loading transfer partners&hellip;</span>
                <span class="inline-flex items-center gap-1.5 text-[11px] font-black text-funna-teal">
                    <span class="w-2 h-2 rounded-full bg-funna-teal inline-block"></span>
                    Teal ratio badges highlight top cents-per-point sweet spots
                </span>
            </div>
        </div>
    </section>

    <div class="max-w-7xl mx-auto px-6 lg:px-10 pb-16 space-y-12">

        <!-- Partner Cards Grid -->
        <section aria-label="Transfer partner directory">
            <div id="tp-partners-grid" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5 md:gap-6"></div>

            <!-- Empty State -->
            <div id="tp-empty" class="hidden bg-white rounded-2xl border border-funna-navy/10 p-8 md:p-10 text-center shadow-sm space-y-3">
                <div class="w-12 h-12 mx-auto rounded-full bg-funna-cream flex items-center justify-center text-funna-teal">
                    <i data-lucide="search-x" class="w-6 h-6"></i>
                </div>
                <h2 class="text-xl font-black text-funna-navy font-heading">No transfer partners match those filters</h2>
                <p class="text-sm text-gray-500 max-w-md mx-auto">Try switching back to All Ecosystems or clearing your search query to see all hotel and airline transfer options.</p>
                <button type="button"
                        id="tp-empty-reset"
                        class="inline-flex items-center gap-1.5 px-5 py-2.5 rounded-full bg-funna-red text-white text-xs font-black uppercase tracking-wider hover:bg-funna-navy transition-colors cursor-pointer">
                    Reset All Filters
                </button>
            </div>
        </section>

        <!-- Dynamic Top Cards to Earn Transferable Points -->
        <section id="tp-cards-section" data-nosnippet class="bg-white rounded-2xl border border-funna-navy/10 p-6 md:p-8 shadow-sm space-y-5">
            <div class="flex flex-wrap items-end justify-between gap-3">
                <div>
                    <span class="block text-[10px] font-black uppercase tracking-[0.18em] text-funna-teal mb-1">
                        Points Strategy &amp; Welcome Offers
                    </span>
                    <h2 id="tp-cards-heading" class="text-2xl md:text-3xl font-black text-funna-navy font-heading leading-tight">
                        Top Cards to Earn Transferable Points
                    </h2>
                </div>
                <a href="<?php echo esc_url(home_url('/credit-cards/')); ?>"
                   class="text-xs font-black text-funna-teal hover:text-funna-navy transition-colors">
                    Compare All Cards &rarr;
                </a>
            </div>

            <div id="tp-cards-grid" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 md:gap-5"></div>

            <p class="text-[11px] text-funna-navy/60 pt-3 border-t border-funna-navy/10 flex flex-wrap items-center justify-between gap-2">
                <span>Offers, transfer ratios, and eligibility are subject to issuer terms.</span>
                <a href="#footer-disclosure" class="underline font-bold text-funna-teal hover:text-funna-navy transition-colors">
                    Advertiser Disclosure
                </a>
            </p>
        </section>

        <!-- Editorial FAQ Section -->
        <section class="bg-white rounded-2xl border border-gray-100 p-6 md:p-8 shadow-sm reveal" aria-labelledby="tp-faq-heading">
            <h2 id="tp-faq-heading" class="text-2xl md:text-3xl font-black text-funna-navy mb-5 flex items-center gap-2.5 font-heading">
                <i data-lucide="help-circle" class="w-6 h-6 text-funna-teal"></i>
                Transfer Partner Strategy FAQs
            </h2>
            <div class="divide-y divide-gray-100">
                <?php foreach ($faq_items as $faq) : ?>
                    <div class="py-4 first:pt-0 last:pb-0">
                        <h3 class="text-base md:text-lg font-black text-funna-navy mb-1.5"><?php echo esc_html($faq['q']); ?></h3>
                        <p class="text-gray-600 text-sm md:text-base leading-relaxed"><?php echo esc_html($faq['a']); ?></p>
                    </div>
                <?php endforeach; ?>
            </div>
        </section>

    </div>
</main>

<?php get_footer(); ?>
