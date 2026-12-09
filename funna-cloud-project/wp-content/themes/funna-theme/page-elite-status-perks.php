<?php
/**
 * Template Name: Elite Status Perks
 * Description: Interactive Hotel Elite Status & Credit Card Perks Guide wired to live accommodations, Trip Drawer, Stay22, and active referral cards.
 */
get_header();

$perks_bundle  = function_exists('funna_get_elite_perks_dataset') ? funna_get_elite_perks_dataset() : array('stays' => array(), 'card_urls' => array(), 'cards' => array());
$perks_stays   = isset($perks_bundle['stays']) ? $perks_bundle['stays'] : array();
$card_urls     = isset($perks_bundle['card_urls']) ? $perks_bundle['card_urls'] : array();
$matched_cards = isset($perks_bundle['cards']) ? $perks_bundle['cards'] : array();

$hilton_url   = !empty($card_urls['card_hilton_honors_aspire']) ? $card_urls['card_hilton_honors_aspire'] : (!empty($card_urls['card_hilton_honors_amex']) ? $card_urls['card_hilton_honors_amex'] : '');
$platinum_url = !empty($card_urls['card_amex_platinum']) ? $card_urls['card_amex_platinum'] : '';
$sapphire_url = !empty($card_urls['card_chase_sapphire_preferred']) ? $card_urls['card_chase_sapphire_preferred'] : (!empty($card_urls['card_chase_sapphire_reserve']) ? $card_urls['card_chase_sapphire_reserve'] : '');
$csr_url      = !empty($card_urls['card_chase_sapphire_reserve']) ? $card_urls['card_chase_sapphire_reserve'] : $sapphire_url;
$bilt_url     = !empty($card_urls['card_bilt_blue']) ? $card_urls['card_bilt_blue'] : '';

$faq_items = array(
    array(
        'q' => 'How can I get free hotel breakfast and room upgrades without staying 50+ nights a year?',
        'a' => 'Two shortcuts unlock elite-level perks immediately: holding a hotel status card (such as Hilton Honors Gold via The Platinum Card® from American Express or top-tier Hilton Diamond via the Hilton Honors American Express Aspire Card, both of which include daily breakfast or food-and-beverage credits and space-available upgrades) or booking luxury portals like Amex Fine Hotels + Resorts® and The Edit℠ by Chase Travel.',
    ),
    array(
        'q' => 'Which hotel loyalty programs waive resort and destination fees on points stays?',
        'a' => 'World of Hyatt and Hilton Honors waive mandatory daily resort and destination fees on eligible all-points award stays—saving $45 to $120+ per night at resorts in Hawaii, Bora Bora, Cabo, and Manhattan. Marriott Bonvoy and IHG One Rewards generally still collect resort fees on award stays.',
    ),
    array(
        'q' => 'How does the 5th Night Free perk work on Hilton Honors and Marriott Bonvoy?',
        'a' => 'Hilton Honors members with Silver status or higher (unlocked automatically with even the $0-fee Hilton Honors American Express Card or Amex Platinum enrollment) receive every 5th night free on standard room reward stays of 5+ consecutive nights. All Marriott Bonvoy members receive Stay for 5, Pay for 4 on 5-night point redemptions.',
    ),
);

$schema = array(
    '@context' => 'https://schema.org',
    '@graph'   => array(
        array(
            '@type'       => 'CollectionPage',
            '@id'         => home_url('/elite-status-perks/#webpage'),
            'name'        => 'Hotel Elite Status & Credit Card Perks Guide – Fun-na Travel',
            'url'         => home_url('/elite-status-perks/'),
            'description' => 'Compare automatic hotel elite status, free breakfast, room upgrades, 5th-night-free awards, and waived resort fees across World of Hyatt, Hilton Honors, Marriott Bonvoy, and IHG One Rewards.',
            'isPartOf'    => array('@id' => home_url('/#website')),
        ),
        array(
            '@type'           => 'BreadcrumbList',
            '@id'             => home_url('/elite-status-perks/#breadcrumb'),
            'itemListElement' => array(
                array('@type' => 'ListItem', 'position' => 1, 'name' => 'Home', 'item' => home_url('/')),
                array('@type' => 'ListItem', 'position' => 2, 'name' => 'Elite Status & Perks', 'item' => home_url('/elite-status-perks/')),
            ),
        ),
        array(
            '@type'      => 'FAQPage',
            '@id'        => home_url('/elite-status-perks/#faq'),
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

<main class="bg-funna-cream/40 min-h-screen">
    <!-- Hero Header -->
    <section class="relative bg-funna-navy text-white pt-32 md:pt-36 pb-20 md:pb-24 px-6 lg:px-10 overflow-hidden">
        <div class="absolute inset-0 opacity-20 pointer-events-none" aria-hidden="true"
             style="background-image: radial-gradient(circle at 22% 20%, #6bb1a6 0%, transparent 45%), radial-gradient(circle at 82% 32%, #d82823 0%, transparent 40%);"></div>

        <div class="relative z-10 max-w-7xl mx-auto">
            <div class="max-w-3xl">
                <span class="eyebrow !text-funna-teal">LOYALTY &amp; PERKS</span>
                <h1 class="text-4xl sm:text-5xl md:text-6xl font-black font-heading leading-tight mb-3 text-white">
                    Hotel Elite Status &amp; Credit Card Perks Guide
                </h1>
                <p class="text-white/80 text-base md:text-lg leading-relaxed max-w-2xl mb-6">
                    Skip 50+ nights in hotel beds: see how the right travel cards and 1:1 point transfers unlock automatic daily breakfast, suite upgrades, 4:00 PM late checkout, 5th-night-free awards, and waived resort fees across <?php echo esc_html(number_format(count($perks_stays))); ?>+ vetted stays.
                </p>

                <div class="flex flex-wrap gap-2.5 text-xs font-black">
                    <a href="<?php echo esc_url(home_url('/transfer-partners/')); ?>"
                       class="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-white/10 border border-white/20 text-white hover:bg-white/20 transition-colors">
                        <i data-lucide="arrow-left-right" class="w-3.5 h-3.5 text-funna-teal"></i>
                        Transfer Partners Matrix &rarr;
                    </a>
                    <a href="<?php echo esc_url(home_url('/points-finder/')); ?>"
                       class="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-funna-teal/20 border border-funna-teal/40 text-funna-teal hover:bg-funna-teal hover:text-funna-navy transition-colors">
                        <i data-lucide="compass" class="w-3.5 h-3.5"></i>
                        Search Stays in Points Finder &rarr;
                    </a>
                </div>
            </div>
        </div>
    </section>

    <!-- Interactive Program Filter Bar -->
    <section class="max-w-7xl mx-auto px-6 lg:px-10 -mt-12 md:-mt-14 relative z-20 mb-8" aria-label="Hotel loyalty program filter">
        <div id="esp-controls" class="bg-white rounded-2xl border border-funna-navy/10 shadow-lg shadow-funna-navy/5 p-5 md:p-6 space-y-4">
            <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                <div>
                    <span class="block text-[10px] font-black uppercase tracking-[0.18em] text-funna-navy/65 mb-2">
                        Filter Status Shortcuts &amp; Properties by Loyalty Program
                    </span>
                    <div id="esp-program-group" class="flex flex-wrap gap-2" role="group" aria-label="Hotel loyalty programs">
                        <?php
                        $programs = array(
                            'all'             => 'All Programs',
                            'world-of-hyatt'  => 'World of Hyatt',
                            'hilton-honors'   => 'Hilton Honors',
                            'marriott-bonvoy' => 'Marriott Bonvoy',
                            'ihg-one-rewards' => 'IHG One Rewards',
                        );
                        foreach ($programs as $p_slug => $p_label) :
                            $is_def = ($p_slug === 'all');
                        ?>
                            <button type="button"
                                    data-esp-program="<?php echo esc_attr($p_slug); ?>"
                                    aria-pressed="<?php echo $is_def ? 'true' : 'false'; ?>"
                                    class="px-4 py-2 rounded-full text-xs font-black border transition-all cursor-pointer <?php echo $is_def ? 'bg-funna-red text-white border-funna-red shadow-sm' : 'bg-funna-cream text-funna-navy border-funna-navy/15 hover:border-funna-teal hover:text-funna-teal'; ?>">
                                <?php echo esc_html($p_label); ?>
                            </button>
                        <?php endforeach; ?>
                    </div>
                </div>

                <div class="flex flex-wrap items-center gap-2.5">
                    <button type="button"
                            id="esp-waived-toggle"
                            aria-pressed="false"
                            class="inline-flex items-center gap-1.5 px-4 py-2 rounded-full text-xs font-black border bg-funna-cream text-funna-navy border-funna-navy/15 hover:border-funna-teal transition-all cursor-pointer">
                        <i data-lucide="shield-check" class="w-3.5 h-3.5 text-funna-teal"></i>
                        Waived Resort Fees Only
                    </button>
                    <button type="button"
                            id="esp-reset"
                            class="px-3.5 py-2 rounded-full border border-funna-navy/15 bg-white text-[11px] font-black uppercase tracking-wider text-funna-navy/75 hover:border-funna-red hover:text-funna-red transition-colors cursor-pointer">
                        Reset
                    </button>
                </div>
            </div>
        </div>
    </section>

    <div class="max-w-7xl mx-auto px-6 lg:px-10 pb-16 space-y-12">

        <!-- (b) Instant Status via Credit Cards Comparison Matrix -->
        <section aria-labelledby="esp-matrix-heading" class="space-y-5">
            <div class="flex flex-wrap items-end justify-between gap-2">
                <div>
                    <span class="eyebrow">Skip the 50-Night Treadmill</span>
                    <h2 id="esp-matrix-heading" class="text-2xl md:text-4xl font-black text-funna-navy font-heading leading-tight">
                        Instant Status &amp; Award Perks via Credit Cards
                    </h2>
                </div>
                <a href="#footer-disclosure" class="text-[11px] font-bold text-funna-navy/60 underline hover:text-funna-red">
                    Advertiser Disclosure
                </a>
            </div>

            <div id="esp-matrix-grid" class="grid grid-cols-1 md:grid-cols-2 gap-5">

                <!-- 1. Hilton Honors Silver / Gold / Diamond -->
                <article data-esp-matrix-card="hilton-honors"
                         class="bg-white rounded-2xl border border-funna-navy/10 p-6 shadow-sm flex flex-col justify-between gap-4">
                    <div class="space-y-3">
                        <div class="flex flex-wrap items-center justify-between gap-2">
                            <span class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-funna-navy text-white text-[10px] font-black uppercase tracking-wider">
                                <i data-lucide="crown" class="w-3 h-3 text-funna-teal"></i>
                                Hilton Honors
                            </span>
                            <span class="px-3 py-1 rounded-full bg-funna-teal/15 text-funna-navy border border-funna-teal/35 text-[10px] font-black uppercase tracking-wider">
                                Silver, Gold &amp; Top-Tier Diamond
                            </span>
                        </div>

                        <h3 class="text-xl md:text-2xl font-black text-funna-navy font-heading leading-snug">
                            Automatic Breakfast, Suite Upgrades &amp; 5th Night Free
                        </h3>

                        <ul class="space-y-2 text-xs md:text-sm text-gray-600">
                            <li class="flex items-start gap-2">
                                <i data-lucide="check-circle-2" class="w-4 h-4 text-funna-teal shrink-0 mt-0.5"></i>
                                <span><strong>Top-Tier Diamond ($550/yr Aspire):</strong> Complimentary continental breakfast (or daily U.S. food &amp; beverage credit), executive lounge access, space-available suite upgrades, $400 Hilton Resort credit, and an uncapped annual Free Night Reward.</span>
                            </li>
                            <li class="flex items-start gap-2">
                                <i data-lucide="check-circle-2" class="w-4 h-4 text-funna-teal shrink-0 mt-0.5"></i>
                                <span><strong>Automatic Silver ($0/yr Hilton Amex):</strong> Unlocks <strong>5th Night Free</strong> on standard point stays plus <strong>$0 resort fees</strong> on all-points bookings.</span>
                            </li>
                        </ul>
                    </div>

                    <?php if ($hilton_url !== '') : ?>
                        <div data-nosnippet class="pt-3 border-t border-gray-100 space-y-1.5">
                            <a href="<?php echo esc_url($hilton_url); ?>"
                               target="_blank"
                               rel="nofollow sponsored noopener"
                               data-ga-event="credit_card_cta_click"
                               data-card-name="Hilton Honors American Express Cards"
                               data-page-type="elite_status_hub"
                               class="inline-flex items-center justify-center w-full py-2.5 px-4 rounded-full bg-funna-red text-white text-[11px] font-black uppercase tracking-wider hover:bg-funna-navy transition-colors shadow-sm">
                                Compare Hilton Honors Amex Offers &rarr;
                            </a>
                            <p class="text-[10px] text-gray-400 text-center">Welcome offers vary &bull; Rates &amp; Fees &bull; Terms Apply</p>
                        </div>
                    <?php endif; ?>
                </article>

                <!-- 2. Marriott Gold + Hilton Gold + Amex FHR -->
                <article data-esp-matrix-card="marriott-bonvoy|hilton-honors"
                         class="bg-white rounded-2xl border border-funna-navy/10 p-6 shadow-sm flex flex-col justify-between gap-4">
                    <div class="space-y-3">
                        <div class="flex flex-wrap items-center justify-between gap-2">
                            <span class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-funna-navy text-white text-[10px] font-black uppercase tracking-wider">
                                <i data-lucide="sparkles" class="w-3 h-3 text-funna-teal"></i>
                                Marriott Bonvoy + Hilton + FHR
                            </span>
                            <span class="px-3 py-1 rounded-full bg-funna-teal/15 text-funna-navy border border-funna-teal/35 text-[10px] font-black uppercase tracking-wider">
                                Dual Gold Status + Guaranteed 4pm Checkout
                            </span>
                        </div>

                        <h3 class="text-xl md:text-2xl font-black text-funna-navy font-heading leading-snug">
                            Marriott Gold, Hilton Gold &amp; Fine Hotels + Resorts®
                        </h3>

                        <ul class="space-y-2 text-xs md:text-sm text-gray-600">
                            <li class="flex items-start gap-2">
                                <i data-lucide="check-circle-2" class="w-4 h-4 text-funna-teal shrink-0 mt-0.5"></i>
                                <span><strong>Dual Hotel Gold Status (Enrollment Required):</strong> Instant <strong>Marriott Bonvoy Gold Elite</strong> (2:00 PM late checkout, enhanced room upgrades, 25% bonus points) and <strong>Hilton Honors Gold</strong> (daily breakfast / F&amp;B credit + 5th Night Free).</span>
                            </li>
                            <li class="flex items-start gap-2">
                                <i data-lucide="check-circle-2" class="w-4 h-4 text-funna-teal shrink-0 mt-0.5"></i>
                                <span><strong>Fine Hotels + Resorts® (FHR):</strong> Daily breakfast for two, <strong>guaranteed 4:00 PM late checkout</strong>, $100+ property credit, and noon check-in / room upgrade when available across 1,500+ luxury hotels.</span>
                            </li>
                        </ul>
                    </div>

                    <?php if ($platinum_url !== '') : ?>
                        <div data-nosnippet class="pt-3 border-t border-gray-100 space-y-1.5">
                            <a href="<?php echo esc_url($platinum_url); ?>"
                               target="_blank"
                               rel="nofollow sponsored noopener"
                               data-ga-event="credit_card_cta_click"
                               data-card-name="The Platinum Card from American Express"
                               data-page-type="elite_status_hub"
                               class="inline-flex items-center justify-center w-full py-2.5 px-4 rounded-full bg-funna-red text-white text-[11px] font-black uppercase tracking-wider hover:bg-funna-navy transition-colors shadow-sm">
                                View The Platinum Card® Offer &rarr;
                            </a>
                            <p class="text-[10px] text-gray-400 text-center">Welcome offers vary &bull; Enrollment required &bull; Rates &amp; Fees &bull; Terms Apply</p>
                        </div>
                    <?php endif; ?>
                </article>

                <!-- 3. World of Hyatt Waived Resort Fees via Chase & Bilt -->
                <article data-esp-matrix-card="world-of-hyatt"
                         class="bg-white rounded-2xl border border-funna-navy/10 p-6 shadow-sm flex flex-col justify-between gap-4">
                    <div class="space-y-3">
                        <div class="flex flex-wrap items-center justify-between gap-2">
                            <span class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-funna-navy text-white text-[10px] font-black uppercase tracking-wider">
                                <i data-lucide="gem" class="w-3 h-3 text-funna-teal"></i>
                                World of Hyatt
                            </span>
                            <span class="px-3 py-1 rounded-full bg-funna-teal text-funna-navy text-[10px] font-black uppercase tracking-wider">
                                $0 Resort Fees on All Award Stays
                            </span>
                        </div>

                        <?php
                        $esp_hyatt = function_exists('funna_get_hyatt_transfer_rules') ? funna_get_hyatt_transfer_rules() : array('is_post_2027' => false);
                        $esp_bilt_lbl = !empty($esp_hyatt['is_post_2027']) ? 'Bilt Rewards (4:3)' : 'Bilt Rewards — 1:1 through Dec 31, 2026 (4:3 starting Jan 1, 2027)';
                        ?>
                        <h3 class="text-xl md:text-2xl font-black text-funna-navy font-heading leading-snug">
                            Waived Resort Fees &amp; High-Value Transfers via Chase &amp; Bilt
                        </h3>

                        <ul class="space-y-2 text-xs md:text-sm text-gray-600">
                            <li class="flex items-start gap-2">
                                <i data-lucide="check-circle-2" class="w-4 h-4 text-funna-teal shrink-0 mt-0.5"></i>
                                <span><strong>Automatic Resort-Fee Waiver:</strong> Every traveler booking a World of Hyatt award night via <strong>Chase Sapphire Reserve® (1:1)</strong>, <strong>Chase Sapphire Preferred® (4:3)</strong>, or <strong><?php echo esc_html($esp_bilt_lbl); ?></strong> pays <strong>$0 resort or destination fees</strong>—no elite tier required.</span>
                            </li>
                            <li class="flex items-start gap-2">
                                <i data-lucide="check-circle-2" class="w-4 h-4 text-funna-teal shrink-0 mt-0.5"></i>
                                <span><strong>Chase The Edit℠ Portal Perks:</strong> Chase Sapphire Reserve® cardmembers also unlock daily breakfast for two, a $100 property credit, and space-available upgrades on luxury portal bookings.</span>
                            </li>
                        </ul>
                    </div>

                    <div data-nosnippet class="pt-3 border-t border-gray-100 space-y-2">
                        <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
                            <?php if ($sapphire_url !== '') : ?>
                                <a href="<?php echo esc_url($sapphire_url); ?>"
                                   target="_blank"
                                   rel="nofollow sponsored noopener"
                                   data-ga-event="credit_card_cta_click"
                                   data-card-name="Chase Sapphire Preferred / Reserve"
                                   data-page-type="elite_status_hub"
                                   class="inline-flex items-center justify-center py-2.5 px-3 rounded-full bg-funna-red text-white text-[10px] font-black uppercase tracking-wider hover:bg-funna-navy transition-colors shadow-sm">
                                    Chase Sapphire Offers &rarr;
                                </a>
                            <?php endif; ?>
                            <?php if ($bilt_url !== '') : ?>
                                <a href="<?php echo esc_url($bilt_url); ?>"
                                   target="_blank"
                                   rel="nofollow sponsored noopener"
                                   data-ga-event="credit_card_cta_click"
                                   data-card-name="Bilt Blue Card"
                                   data-page-type="elite_status_hub"
                                   class="inline-flex items-center justify-center py-2.5 px-3 rounded-full bg-funna-navy text-white text-[10px] font-black uppercase tracking-wider hover:bg-funna-teal hover:text-funna-navy transition-colors shadow-sm">
                                    Bilt Blue ($0/yr) &rarr;
                                </a>
                            <?php endif; ?>
                        </div>
                        <p class="text-[10px] text-gray-400 text-center">Rates &amp; Fees &bull; Terms Apply</p>
                    </div>
                </article>

                <!-- 4. IHG One Rewards & Luxury Flagships -->
                <article data-esp-matrix-card="ihg-one-rewards"
                         class="bg-white rounded-2xl border border-funna-navy/10 p-6 shadow-sm flex flex-col justify-between gap-4">
                    <div class="space-y-3">
                        <div class="flex flex-wrap items-center justify-between gap-2">
                            <span class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-funna-navy text-white text-[10px] font-black uppercase tracking-wider">
                                <i data-lucide="award" class="w-3 h-3 text-funna-teal"></i>
                                IHG One Rewards
                            </span>
                            <span class="px-3 py-1 rounded-full bg-funna-cream border border-funna-navy/15 text-funna-navy text-[10px] font-black uppercase tracking-wider">
                                Six Senses, Regent &amp; Kimpton Perks
                            </span>
                        </div>

                        <h3 class="text-xl md:text-2xl font-black text-funna-navy font-heading leading-snug">
                            1:1 Flexible Transfers + Milestone Lounge &amp; Suite Rewards
                        </h3>

                        <ul class="space-y-2 text-xs md:text-sm text-gray-600">
                            <li class="flex items-start gap-2">
                                <i data-lucide="check-circle-2" class="w-4 h-4 text-funna-teal shrink-0 mt-0.5"></i>
                                <span><strong>Kimpton, Regent &amp; InterContinental:</strong> Unlock boutique social hours at Kimpton, luxury suite inventory at Regent, and 1:1 point top-ups from Chase Ultimate Rewards and Bilt Rewards.</span>
                            </li>
                            <li class="flex items-start gap-2">
                                <i data-lucide="check-circle-2" class="w-4 h-4 text-funna-teal shrink-0 mt-0.5"></i>
                                <span><strong>Portal Stacking:</strong> Compare 1:1 point redemptions against $300 flexible travel credits on Chase Sapphire Reserve® for cash boutique deals when point pricing spikes.</span>
                            </li>
                        </ul>
                    </div>

                    <?php if ($csr_url !== '') : ?>
                        <div data-nosnippet class="pt-3 border-t border-gray-100 space-y-1.5">
                            <a href="<?php echo esc_url($csr_url); ?>"
                               target="_blank"
                               rel="nofollow sponsored noopener"
                               data-ga-event="credit_card_cta_click"
                               data-card-name="Chase Sapphire Reserve"
                               data-page-type="elite_status_hub"
                               class="inline-flex items-center justify-center w-full py-2.5 px-4 rounded-full bg-funna-red text-white text-[11px] font-black uppercase tracking-wider hover:bg-funna-navy transition-colors shadow-sm">
                                Explore Chase Sapphire Reserve® &rarr;
                            </a>
                            <p class="text-[10px] text-gray-400 text-center">Rates &amp; Fees &bull; Terms Apply</p>
                        </div>
                    <?php endif; ?>
                </article>

            </div>
        </section>

        <!-- (c) Live Filterable "Properties Where Perks Shine Most" Grid -->
        <section aria-labelledby="esp-stays-heading" class="space-y-5">
            <div class="flex flex-wrap items-end justify-between gap-2">
                <div>
                    <span class="eyebrow">Live Synced Hotel Catalog</span>
                    <h2 id="esp-stays-heading" class="text-2xl md:text-4xl font-black text-funna-navy font-heading leading-tight">
                        Properties Where Perks Shine Most
                    </h2>
                </div>
                <span id="esp-stays-count" class="text-xs font-black text-funna-navy/65">
                    Showing <?php echo esc_html(min(18, count($perks_stays))); ?> of <?php echo esc_html(count($perks_stays)); ?> properties
                </span>
            </div>

            <div id="esp-stays-grid" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5 md:gap-6">
                <?php foreach ($perks_stays as $idx => $s) :
                    $initial_hidden = ($idx >= 18);
                ?>
                    <article data-esp-stay
                             data-program="<?php echo esc_attr($s['loyalty_slug']); ?>"
                             data-waives="<?php echo $s['waives_fees'] ? 'true' : 'false'; ?>"
                             class="<?php echo $initial_hidden ? 'hidden ' : ''; ?>bg-white rounded-2xl border border-gray-100 shadow-sm hover:shadow-xl hover:shadow-funna-navy/10 transition-all duration-300 overflow-hidden flex flex-col">

                        <div class="relative h-52 bg-funna-navy overflow-hidden">
                            <a href="<?php echo esc_url($s['url']); ?>" class="block w-full h-full">
                                <img src="<?php echo esc_url($s['image']); ?>"
                                     alt="<?php echo esc_attr($s['title']); ?>"
                                     loading="lazy"
                                     class="w-full h-full object-cover hover:scale-105 transition-transform duration-500">
                            </a>

                            <div class="absolute top-3 left-3 flex flex-wrap gap-1.5 max-w-[calc(100%-5.75rem)] pointer-events-none">
                                <span class="px-2.5 py-1 rounded-full bg-funna-navy/90 backdrop-blur-sm text-white text-[10px] font-black uppercase tracking-wider border border-white/15 truncate">
                                    <?php echo esc_html($s['loyalty_label']); ?>
                                </span>
                                <?php if ($s['waives_fees']) : ?>
                                    <span class="px-2.5 py-1 rounded-full bg-funna-teal text-funna-navy text-[10px] font-black uppercase tracking-wider shadow-sm">
                                        <?php echo esc_html($s['waiver_label']); ?>
                                    </span>
                                <?php endif; ?>
                            </div>

                            <div class="absolute top-3 right-3 z-10">
                                <?php echo funna_render_save_button($s['id'], 'card'); ?>
                            </div>
                            <?php if (function_exists('funna_render_compare_button')) : ?>
                                <?php echo funna_render_compare_button($s['id'], 'card', 'absolute bottom-3 right-3 z-10'); ?>
                            <?php endif; ?>
                        </div>

                        <div class="p-5 flex-1 flex flex-col justify-between gap-4">
                            <div class="space-y-2.5">
                                <?php if ($s['loc'] !== '') : ?>
                                    <span class="block text-[10px] font-black uppercase tracking-[0.16em] text-funna-teal">
                                        <?php echo esc_html($s['loc']); ?>
                                    </span>
                                <?php endif; ?>

                                <h3 class="text-lg md:text-xl font-black text-funna-navy font-heading leading-snug">
                                    <a href="<?php echo esc_url($s['url']); ?>" class="hover:text-funna-teal transition-colors">
                                        <?php echo esc_html($s['title']); ?>
                                    </a>
                                </h3>

                                <div class="flex flex-wrap items-center gap-x-2.5 gap-y-1 text-xs font-black text-funna-navy">
                                    <?php if ($s['points_label'] !== '') : ?>
                                        <span class="text-funna-red"><?php echo esc_html($s['points_label']); ?></span>
                                    <?php endif; ?>
                                    <?php if ($s['cash_label'] !== '') : ?>
                                        <span class="text-gray-400 font-bold">&bull; <?php echo esc_html($s['cash_label']); ?></span>
                                    <?php endif; ?>
                                </div>

                                <div class="bg-funna-cream/75 rounded-xl p-3 border border-funna-teal/20">
                                    <span class="block text-[9px] font-black uppercase tracking-wider text-funna-navy/60 mb-0.5">
                                        Elite Status &amp; Award Perks
                                    </span>
                                    <p class="text-xs text-funna-navy/90 leading-relaxed line-clamp-3">
                                        <?php echo esc_html($s['perks_text']); ?>
                                    </p>
                                </div>
                            </div>

                            <div class="pt-3 border-t border-gray-100 flex flex-wrap items-center justify-between gap-2">
                                <?php echo funna_render_save_button($s['id'], 'inline'); ?>
                                <div class="flex items-center gap-2 ml-auto">
                                    <a href="<?php echo esc_url($s['url']); ?>"
                                       class="text-xs font-black text-funna-navy hover:text-funna-teal transition-colors whitespace-nowrap">
                                        Hotel Guide &rarr;
                                    </a>
                                    <a href="<?php echo esc_url($s['stay22_url']); ?>"
                                       target="_blank"
                                       rel="nofollow sponsored noopener"
                                       data-ga-event="stay22_booking_click"
                                       data-booking-type="stay"
                                       class="inline-flex items-center gap-1 px-3 py-1.5 rounded-full bg-funna-cream border border-funna-navy/15 text-[10px] font-black uppercase tracking-wider text-funna-navy hover:bg-funna-navy hover:text-white transition-colors whitespace-nowrap">
                                        Cash Rates &rarr;
                                    </a>
                                </div>
                            </div>
                        </div>
                    </article>
                <?php endforeach; ?>
            </div>

            <!-- Show More Button -->
            <div id="esp-load-more-wrap" class="<?php echo count($perks_stays) > 18 ? '' : 'hidden '; ?>text-center pt-2">
                <button type="button"
                        id="esp-load-more"
                        class="inline-flex items-center gap-2 px-6 py-3 rounded-full bg-white border border-funna-navy/15 text-xs font-black uppercase tracking-wider text-funna-navy hover:border-funna-teal hover:text-funna-teal shadow-sm transition-all cursor-pointer">
                    Show More Properties
                </button>
            </div>

            <!-- Empty State -->
            <div id="esp-stays-empty" class="hidden bg-white rounded-2xl border border-funna-navy/10 p-8 text-center shadow-sm space-y-3">
                <p class="text-lg font-black text-funna-navy font-heading">No properties match that exact filter combination</p>
                <p class="text-xs sm:text-sm text-gray-500">Note that Marriott Bonvoy and IHG One Rewards generally collect resort fees on award stays—toggle off &ldquo;Waived Resort Fees Only&rdquo; to view all elite-perk properties.</p>
                <button type="button"
                        id="esp-empty-reset"
                        class="inline-flex items-center px-5 py-2 rounded-full bg-funna-red text-white text-xs font-black uppercase tracking-wider hover:bg-funna-navy transition-colors cursor-pointer">
                    Reset Filters
                </button>
            </div>
        </section>

        <!-- Compliant Credit Card Matches Block -->
        <?php
        if (!empty($matched_cards)) {
            get_template_part('template-parts/credit-card-matches', null, array(
                'cards'        => $matched_cards,
                'context'      => 'accommodation',
                'layout'       => 'grid',
                'subject_name' => 'Hotel Elite Status & Award Stays',
            ));
        }
        ?>

        <!-- Editorial FAQ Section -->
        <section class="bg-white rounded-2xl border border-gray-100 p-6 md:p-8 shadow-sm reveal" aria-labelledby="esp-faq-heading">
            <h2 id="esp-faq-heading" class="text-2xl md:text-3xl font-black text-funna-navy mb-5 flex items-center gap-2.5 font-heading">
                <i data-lucide="help-circle" class="w-6 h-6 text-funna-teal"></i>
                Hotel Elite Status &amp; Resort Fee FAQs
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

<script>
(function () {
    'use strict';

    var PAGE_STEP = 18;
    var progBtns = Array.prototype.slice.call(document.querySelectorAll('[data-esp-program]'));
    var waivedBtn = document.getElementById('esp-waived-toggle');
    var resetBtn = document.getElementById('esp-reset');
    var emptyResetBtn = document.getElementById('esp-empty-reset');
    var matrixCards = Array.prototype.slice.call(document.querySelectorAll('[data-esp-matrix-card]'));
    var stayCards = Array.prototype.slice.call(document.querySelectorAll('[data-esp-stay]'));
    var countEl = document.getElementById('esp-stays-count');
    var emptyEl = document.getElementById('esp-stays-empty');
    var moreWrapEl = document.getElementById('esp-load-more-wrap');
    var moreBtnEl = document.getElementById('esp-load-more');

    var VALID_PROGS = ['all', 'world-of-hyatt', 'hilton-honors', 'marriott-bonvoy', 'ihg-one-rewards'];
    var state = { program: 'all', waivedOnly: false, limit: PAGE_STEP };

    function sendGa(name, params) {
        if (typeof window.gtag !== 'function') return;
        try { window.gtag('event', name, params || {}); } catch (e) {}
    }

    function hydrate() {
        try {
            var p = new URLSearchParams(window.location.search || '');
            var prog = (p.get('program') || '').trim().toLowerCase();
            if (VALID_PROGS.indexOf(prog) !== -1) state.program = prog;
            if (p.get('waived') === '1') state.waivedOnly = true;
        } catch (e) {}
    }

    function syncUrl() {
        if (!window.history || !window.history.replaceState) return;
        try {
            var url = new URL(window.location.href);
            if (state.program !== 'all') url.searchParams.set('program', state.program);
            else url.searchParams.delete('program');
            if (state.waivedOnly) url.searchParams.set('waived', '1');
            else url.searchParams.delete('waived');
            window.history.replaceState({}, '', url.pathname + (url.search ? url.search : '') + url.hash);
        } catch (e) {}
    }

    function apply(pushUrl) {
        progBtns.forEach(function (b) {
            var active = b.getAttribute('data-esp-program') === state.program;
            b.setAttribute('aria-pressed', active ? 'true' : 'false');
            b.className = active
                ? 'px-4 py-2 rounded-full text-xs font-black border transition-all cursor-pointer bg-funna-red text-white border-funna-red shadow-sm'
                : 'px-4 py-2 rounded-full text-xs font-black border transition-all cursor-pointer bg-funna-cream text-funna-navy border-funna-navy/15 hover:border-funna-teal hover:text-funna-teal';
        });

        if (waivedBtn) {
            waivedBtn.setAttribute('aria-pressed', state.waivedOnly ? 'true' : 'false');
            waivedBtn.className = state.waivedOnly
                ? 'inline-flex items-center gap-1.5 px-4 py-2 rounded-full text-xs font-black border bg-funna-navy text-white border-funna-navy shadow-sm transition-all cursor-pointer'
                : 'inline-flex items-center gap-1.5 px-4 py-2 rounded-full text-xs font-black border bg-funna-cream text-funna-navy border-funna-navy/15 hover:border-funna-teal transition-all cursor-pointer';
        }

        matrixCards.forEach(function (mc) {
            var tags = (mc.getAttribute('data-esp-matrix-card') || '').split('|');
            var show = (state.program === 'all') || (tags.indexOf(state.program) !== -1);
            mc.classList.toggle('hidden', !show);
        });

        var matched = [];
        stayCards.forEach(function (sc) {
            var prog = sc.getAttribute('data-program') || '';
            var waives = sc.getAttribute('data-waives') === 'true';
            var ok = (state.program === 'all' || prog === state.program) && (!state.waivedOnly || waives);
            if (ok) matched.push(sc);
            sc.classList.add('hidden');
        });

        var shown = matched.slice(0, state.limit);
        shown.forEach(function (sc) { sc.classList.remove('hidden'); });

        if (countEl) {
            countEl.textContent = 'Showing ' + shown.length + ' of ' + matched.length + (matched.length === 1 ? ' property' : ' properties');
        }
        if (emptyEl) {
            emptyEl.classList.toggle('hidden', matched.length > 0);
        }
        if (moreWrapEl && moreBtnEl) {
            if (matched.length > shown.length) {
                moreWrapEl.classList.remove('hidden');
                moreBtnEl.textContent = 'Show More Properties (' + (matched.length - shown.length) + ' remaining)';
            } else {
                moreWrapEl.classList.add('hidden');
            }
        }

        if (window.FunnaTrip && typeof window.FunnaTrip.syncButtons === 'function') {
            window.FunnaTrip.syncButtons();
        }
        if (pushUrl) syncUrl();
    }

    progBtns.forEach(function (btn) {
        btn.addEventListener('click', function () {
            state.program = btn.getAttribute('data-esp-program') || 'all';
            state.limit = PAGE_STEP;
            apply(true);
            sendGa('elite_perks_filter', { program: state.program, waived_only: state.waivedOnly });
        });
    });

    if (waivedBtn) {
        waivedBtn.addEventListener('click', function () {
            state.waivedOnly = !state.waivedOnly;
            state.limit = PAGE_STEP;
            apply(true);
            sendGa('elite_perks_filter', { program: state.program, waived_only: state.waivedOnly });
        });
    }

    if (moreBtnEl) {
        moreBtnEl.addEventListener('click', function () {
            state.limit += PAGE_STEP;
            apply(false);
        });
    }

    function resetAll() {
        state.program = 'all';
        state.waivedOnly = false;
        state.limit = PAGE_STEP;
        apply(true);
    }

    if (resetBtn) resetBtn.addEventListener('click', resetAll);
    if (emptyResetBtn) emptyResetBtn.addEventListener('click', resetAll);

    hydrate();
    apply(false);
})();
</script>

<?php get_footer(); ?>
