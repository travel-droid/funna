<?php
/**
 * Credit Card Offers & Points Value Comparison Hub (/credit-cards/)
 *
 * Pulls 100% of official card terms (card_name, issuer, points_ecosystem, current_bonus,
 * spend_requirement, annual_fee, highlight_perk, best_for_tag, referral_url, last_verified_timestamp)
 * dynamically from live synced WordPress/BigQuery post meta and pairs them with transparent
 * Year-1 points value & net-effective-fee analysis.
 */
get_header();

$cards_q = new WP_Query(array(
    'post_type'      => 'credit_cards',
    'post_status'    => 'publish',
    'posts_per_page' => 50,
    'no_found_rows'  => true,
));

$active_cards = array();
$cards_by_sid = array();
$latest_ts    = 0;
$latest_verified_str = '';

if ($cards_q->have_posts()) {
    foreach ($cards_q->posts as $cp) {
        $cid = (int) $cp->ID;
        if (!funna_meta_bool($cid, 'is_active')) {
            continue;
        }
        $ref_url = trim((string) get_post_meta($cid, 'referral_url', true));
        if (!funna_is_external_referral_url($ref_url)) {
            continue;
        }

        $sid          = strtolower(trim((string) get_post_meta($cid, 'bq_sync_id', true)));
        $card_name    = (string) (get_post_meta($cid, 'card_name', true) ?: get_the_title($cid));
        $issuer       = (string) get_post_meta($cid, 'issuer', true);
        $ecosystem    = (string) get_post_meta($cid, 'points_ecosystem', true);
        $best_for     = (string) (get_post_meta($cid, 'best_for_tag', true) ?: 'Points Pick');
        $bonus        = (string) get_post_meta($cid, 'current_bonus', true);
        $spend        = (string) get_post_meta($cid, 'spend_requirement', true);
        $fee_raw      = get_post_meta($cid, 'annual_fee', true);
        $fee_num      = is_numeric($fee_raw) ? (int) $fee_raw : 0;
        $fee_label    = is_numeric($fee_raw) ? ($fee_num === 0 ? '$0/yr' : '$' . number_format((float) $fee_raw) . '/yr') : 'See Terms';
        $perk         = (string) get_post_meta($cid, 'highlight_perk', true);
        $raw_ts       = (string) get_post_meta($cid, 'last_verified_timestamp', true);
        $verified_str = funna_format_verified_date($raw_ts);
        $ts_parsed    = $raw_ts !== '' ? strtotime($raw_ts) : false;
        if ($ts_parsed !== false && $ts_parsed > $latest_ts) {
            $latest_ts = $ts_parsed;
            $latest_verified_str = $verified_str;
        }

        $vprof = function_exists('funna_get_credit_card_value_profile')
            ? funna_get_credit_card_value_profile($sid, $fee_num)
            : array(
                'rank'            => 99,
                'podium_slot'     => 0,
                'podium_eyebrow'  => 'Verified Pick',
                'podium_headline' => $best_for,
                'tier_badge'      => $best_for,
                'tier_tone'       => 'strong',
                'est_value_num'   => 500,
                'est_value_label' => 'See Offer',
                'valuation_basis' => 'Conservative partner valuation',
                'credits_num'     => 0,
                'credits_label'   => $fee_num === 0 ? '$0 annual fee' : 'See card perks',
                'net_fee_num'     => $fee_num,
                'net_fee_label'   => $fee_label,
                'min_spend_num'   => 3000,
                'multipliers'     => 'Travel & dining rewards',
                'sweet_spot'      => 'Hotel & airline redemptions',
                'value_verdict'   => $perk,
                'tradeoff'        => 'Compare annual fee against your yearly travel spend.',
                'categories'      => $fee_num === 0 ? array('no-fee') : array('transferable'),
                'pf_currency'     => 'chase-ur',
                'eco_slug'        => 'other',
            );

        $anchor_id = $sid !== '' ? $sid : 'card-' . $cid;
        $fee_tier  = $fee_num === 0 ? 'zero' : ($fee_num <= 100 ? 'under-100' : 'premium');

        $entry = array(
            'id'           => $cid,
            'sid'          => $sid,
            'anchor_id'    => $anchor_id,
            'card_name'    => $card_name,
            'issuer'       => $issuer,
            'ecosystem'    => $ecosystem,
            'best_for'     => $best_for,
            'bonus'        => $bonus,
            'spend'        => $spend,
            'fee_num'      => $fee_num,
            'fee_label'    => $fee_label,
            'fee_tier'     => $fee_tier,
            'perk'         => $perk,
            'referral_url' => $ref_url,
            'is_amex'      => funna_is_amex_card($issuer, $card_name),
            'verified_str' => $verified_str,
            'vprof'        => $vprof,
        );

        $active_cards[] = $entry;
        if ($sid !== '') {
            $cards_by_sid[$sid] = $entry;
        }
    }
}

usort($active_cards, function ($a, $b) {
    if ($a['vprof']['rank'] !== $b['vprof']['rank']) {
        return $a['vprof']['rank'] <=> $b['vprof']['rank'];
    }
    return strcmp($a['card_name'], $b['card_name']);
});

$podium_cards = array_values(array_filter($active_cards, function ($c) {
    return !empty($c['vprof']['podium_slot']);
}));
usort($podium_cards, function ($a, $b) {
    return $a['vprof']['podium_slot'] <=> $b['vprof']['podium_slot'];
});

$total_count         = count($active_cards);
$zero_fee_count      = count(array_filter($active_cards, function ($c) { return $c['fee_num'] === 0; }));
$best_value_count    = count(array_filter($active_cards, function ($c) { return in_array('best-value', $c['vprof']['categories'], true); }));
$rent_mortgage_count = count(array_filter($active_cards, function ($c) { return in_array('rent-mortgage', $c['vprof']['categories'], true); }));
$hotel_cards_count   = count(array_filter($active_cards, function ($c) { return in_array('hotel-cards', $c['vprof']['categories'], true); }));
$transferable_count  = count(array_filter($active_cards, function ($c) { return in_array('transferable', $c['vprof']['categories'], true); }));
$lounge_count        = count(array_filter($active_cards, function ($c) { return in_array('lounges-status', $c['vprof']['categories'], true); }));
$dining_count        = count(array_filter($active_cards, function ($c) { return in_array('dining-everyday', $c['vprof']['categories'], true); }));

$bilt_tiers = array();
foreach (array('card_bilt_blue', 'card_bilt_obsidian', 'card_bilt_palladium') as $bsid) {
    if (isset($cards_by_sid[$bsid])) {
        $bilt_tiers[$bsid] = $cards_by_sid[$bsid];
    }
}

$hyatt_rules = function_exists('funna_get_hyatt_transfer_rules')
    ? funna_get_hyatt_transfer_rules()
    : array('is_post_2027' => false);

$hyatt_faq_note = !empty($hyatt_rules['is_post_2027'])
    ? 'Chase Sapphire Reserve® transfers 1:1 to World of Hyatt, while Chase Sapphire Preferred® and Bilt Rewards transfer at 4:3.'
    : 'Chase Sapphire Reserve® transfers 1:1 to World of Hyatt (Chase Sapphire Preferred® transfers at 4:3), and Bilt Rewards transfers 1:1 through December 31, 2026 (4:3 starting January 1, 2027).';

$cc_faqs = array(
    array(
        'q' => 'Which travel credit card gives the best overall value for beginners?',
        'a' => 'For most travelers starting out, Chase Sapphire Preferred® ($95/yr) delivers the strongest pound-for-pound value: its $100 Annual Chase Travel℠ Hotel Credit offsets the $95 annual fee when used, while its 75,000-point welcome offer unlocks ~$1,350+ in travel across 1:1 airline partners (United, Aeroplan, Flying Blue) and World of Hyatt.',
    ),
    array(
        'q' => 'How do Bilt’s 3 card tiers (Blue, Obsidian, and Palladium) earn points on both rent and mortgage payments?',
        'a' => 'All three Bilt cards—Bilt Blue ($0/yr), Bilt Obsidian ($95/yr with a $100 annual Bilt Cash credit), and Bilt Palladium ($495/yr with 50,000 bonus points, Gold Status, Priority Pass, and flat 2x everyday earning)—let both renters and homeowners earn up to 1.25x transferable points on monthly rent and mortgage payments with $0 transaction fees. Housing payments auto-draft from your linked bank account within 24 hours so they do not tie up your credit line, scaling from 0.5x (at 25% everyday card spend relative to housing) to 0.75x (50%), 1.0x (75%), and 1.25x (100%+).',
    ),
    array(
        'q' => 'Which Marriott Bonvoy credit card offers the best value?',
        'a' => 'For most travelers, Marriott Bonvoy Boundless® ($95/yr) is the clear value sweet spot: 3 Free Night Awards (up to 50,000 points each) on $3,000 spend in Year 1 plus an automatic 35,000-point Anniversary Free Night every year that outvalues the $95 fee. Frequent luxury travelers who want complimentary daily breakfast, lounge access, and guaranteed 4pm late checkout step up to Marriott Bonvoy Brilliant® ($650/yr), which offsets its fee with $300 in annual dining credits ($25/mo), instant Platinum Elite status, and an 85,000-point Annual Free Night Award.',
    ),
    array(
        'q' => 'Why is a 75,000-point bank bonus often worth more than a 150,000-point hotel bonus?',
        'a' => 'Not all points currencies carry the same purchasing power. Transferable bank currencies—Chase Ultimate Rewards, Amex Membership Rewards, Bilt Rewards, Capital One Miles, and Citi ThankYou—routinely redeem for 1.8¢ to 2.5¢+ per point via airline and World of Hyatt partners, whereas dynamic hotel currencies like Marriott Bonvoy (~0.8¢/pt), IHG One Rewards (~0.6¢/pt), and Hilton Honors (~0.5¢/pt) require more points per night (compensating instead with annual Free Night certificates and 4th- or 5th-Night-Free award perks).',
    ),
    array(
        'q' => 'When is a high-annual-fee luxury card ($395–$895/yr) actually better value than a $95 card?',
        'a' => 'A premium card wins when built-in credits naturally replace cash you already spend: Capital One Venture X ($395/yr) offsets its fee via a $300 travel credit + 10,000 anniversary miles; Bilt Palladium ($495/yr) pairs mortgage/rent rewards and 2x catch-all spend with up to $600 in annual credits and Priority Pass; Hilton Honors Aspire ($550/yr) provides $600 in resort + flight credits plus an uncapped Free Night; and Chase Sapphire Reserve® ($795/yr) pairs a $300 travel credit and Sapphire Lounges with full 1:1 World of Hyatt transfers. ' . $hyatt_faq_note,
    ),
);

$faq_schema = array(
    '@context'   => 'https://schema.org',
    '@type'      => 'FAQPage',
    '@id'        => home_url('/credit-cards/#faq'),
    'mainEntity' => array_map(function ($f) {
        return array(
            '@type'          => 'Question',
            'name'           => $f['q'],
            'acceptedAnswer' => array(
                '@type' => 'Answer',
                'text'  => $f['a'],
            ),
        );
    }, $cc_faqs),
);
?>
<script type="application/ld+json"><?php echo str_replace('</', '<\/', wp_json_encode($faq_schema, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE)); ?></script>

<main class="bg-funna-cream/40 min-h-screen">
    <!-- Full-Bleed Navy Hero -->
    <section class="relative bg-funna-navy text-white pt-32 md:pt-36 pb-20 md:pb-24 px-6 lg:px-10 overflow-hidden">
        <div class="absolute inset-0 opacity-20 pointer-events-none" aria-hidden="true"
             style="background-image: radial-gradient(circle at 15% 20%, #6bb1a6 0%, transparent 45%), radial-gradient(circle at 85% 25%, #d82823 0%, transparent 42%);"></div>

        <div class="relative z-10 max-w-7xl mx-auto">
            <div class="max-w-4xl">
                <div class="flex flex-wrap items-center gap-2.5 mb-2">
                    <span class="eyebrow !text-funna-teal !mb-0">POINTS STRATEGY &bull; VERIFIED VALUE RANKINGS</span>
                    <?php if ($latest_verified_str !== '') : ?>
                        <span class="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-white/10 border border-white/15 text-[10px] font-bold text-white/85">
                            <i data-lucide="check-circle-2" class="w-3 h-3 text-funna-teal"></i>
                            <?php echo esc_html($latest_verified_str); ?>
                        </span>
                    <?php endif; ?>
                </div>

                <h1 class="text-3xl sm:text-5xl md:text-6xl font-black font-heading leading-tight mb-3.5 text-white">
                    Best Travel &amp; Hotel Credit Card Offers
                </h1>
                <p class="text-white/85 text-sm sm:text-base md:text-lg leading-relaxed max-w-3xl mb-6">
                    Headline point numbers don&rsquo;t tell the whole story—75,000 transferable bank points can book nearly triple the travel of 75,000 hotel points, and a $95 card with a $100 hotel credit costs less than $0 net. Compare every verified offer below by <strong>real Year-1 travel value</strong>, <strong>net effective annual fee</strong>, and <strong>what those points actually unlock</strong>.
                </p>

                <div class="flex flex-wrap items-center gap-2.5 text-xs font-black">
                    <a href="#card-offers-explorer"
                       class="inline-flex items-center gap-1.5 px-4 py-2 rounded-full bg-funna-red text-white hover:bg-white hover:text-funna-navy transition-colors shadow-md">
                        <i data-lucide="sparkles" class="w-3.5 h-3.5"></i>
                        Explore All <?php echo esc_html($total_count); ?> Verified Offers
                    </a>
                    <a href="#bilt-housing-spotlight"
                       class="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-full bg-white/15 border border-funna-teal/50 text-white hover:bg-funna-teal hover:text-funna-navy transition-colors">
                        <i data-lucide="home" class="w-3.5 h-3.5 text-funna-teal"></i>
                        Rent &amp; Mortgage Points (Bilt 3 Tiers)
                    </a>
                    <a href="#card-offers-explorer"
                       data-cc-jump-goal="hotel-cards"
                       class="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-full bg-white/10 border border-white/20 text-white hover:bg-white/20 transition-colors">
                        <i data-lucide="bed-double" class="w-3.5 h-3.5 text-funna-teal"></i>
                        Marriott, Hyatt, Hilton &amp; IHG Cards
                    </a>
                    <a href="#value-comparison-table"
                       class="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-full bg-white/10 border border-white/20 text-white hover:bg-white/20 transition-colors">
                        <i data-lucide="table-2" class="w-3.5 h-3.5 text-funna-teal"></i>
                        Side-by-Side Value Matrix
                    </a>
                    <a href="<?php echo esc_url(home_url('/transfer-partners/')); ?>"
                       class="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-full bg-funna-teal/20 border border-funna-teal/40 text-funna-teal hover:bg-funna-teal hover:text-funna-navy transition-colors">
                        <i data-lucide="arrow-left-right" class="w-3.5 h-3.5"></i>
                        Transfer Partners Matrix &rarr;
                    </a>
                </div>
            </div>
        </div>
    </section>

    <div class="max-w-7xl mx-auto px-6 sm:px-8 lg:px-10 pb-16 space-y-12">

        <?php if (!empty($podium_cards)) : ?>
        <!-- Section 1: Editor's Best Value Winners at a Glance -->
        <section class="-mt-12 md:-mt-14 relative z-20" aria-labelledby="podium-heading">
            <div class="bg-white rounded-2xl border border-funna-navy/10 shadow-xl shadow-funna-navy/5 p-5 md:p-7">
                <div class="flex flex-col md:flex-row md:items-end justify-between gap-3 mb-5">
                    <div>
                        <span class="eyebrow !text-funna-red !mb-0.5">QUICK ANSWER &bull; BEST VALUE AT A GLANCE</span>
                        <h2 id="podium-heading" class="text-2xl md:text-3xl font-black text-funna-navy font-heading leading-tight">
                            4 Standout Value Winners Right Now
                        </h2>
                        <p class="text-xs md:text-sm text-gray-500 mt-0.5">
                            Short on time? These four offers deliver the strongest Year-1 travel value relative to their net annual cost.
                        </p>
                    </div>
                    <a href="#value-methodology"
                       class="inline-flex items-center gap-1 text-[11px] font-extrabold text-funna-navy/70 hover:text-funna-teal underline underline-offset-2 shrink-0">
                        <i data-lucide="calculator" class="w-3.5 h-3.5 text-funna-teal"></i>
                        How we calculate Est. Value &amp; Net Fee
                    </a>
                </div>

                <div class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
                    <?php foreach ($podium_cards as $pc) :
                        $pv = $pc['vprof'];
                        $net_positive = ($pv['net_fee_num'] <= 0);
                    ?>
                        <div class="rounded-2xl border border-funna-navy/12 bg-funna-cream/55 hover:bg-white hover:border-funna-teal hover:shadow-lg transition-all p-4 flex flex-col justify-between gap-3">
                            <div class="space-y-2">
                                <div class="flex items-center justify-between gap-1.5">
                                    <span class="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-funna-red text-white text-[9px] font-black uppercase tracking-wider">
                                        <i data-lucide="trophy" class="w-2.5 h-2.5"></i>
                                        <?php echo esc_html($pv['podium_eyebrow']); ?>
                                    </span>
                                </div>

                                <div>
                                    <p class="text-[10px] font-black uppercase tracking-widest text-funna-teal"><?php echo esc_html($pc['issuer']); ?></p>
                                    <h3 class="text-base md:text-lg font-black text-funna-navy font-heading leading-snug">
                                        <a href="#<?php echo esc_attr($pc['anchor_id']); ?>" class="hover:text-funna-red transition-colors">
                                            <?php echo esc_html($pc['card_name']); ?>
                                        </a>
                                    </h3>
                                </div>

                                <div class="rounded-xl bg-white border border-funna-navy/10 p-2.5 space-y-1">
                                    <div class="flex items-baseline justify-between gap-2">
                                        <span class="text-[10px] font-black uppercase tracking-wider text-gray-400">Est. Yr-1 Value</span>
                                        <span class="text-sm font-black text-funna-navy"><?php echo esc_html($pv['est_value_label']); ?></span>
                                    </div>
                                    <div class="flex items-baseline justify-between gap-2">
                                        <span class="text-[10px] font-black uppercase tracking-wider text-gray-400">Annual Fee</span>
                                        <span class="text-xs font-black text-funna-navy"><?php echo esc_html($pc['fee_label']); ?></span>
                                    </div>
                                    <p class="text-[11px] font-extrabold pt-1 border-t border-gray-100 <?php echo $net_positive ? 'text-funna-teal' : 'text-funna-navy/80'; ?>">
                                        <?php echo esc_html($pv['net_fee_label']); ?>
                                    </p>
                                </div>

                                <p class="text-xs text-gray-600 font-semibold leading-snug">
                                    <strong class="text-funna-navy">Offer:</strong> <?php echo esc_html($pc['bonus']); ?>
                                </p>
                            </div>

                            <div data-nosnippet class="pt-2 border-t border-funna-navy/10 space-y-1.5">
                                <div class="flex items-center gap-1.5">
                                    <a href="<?php echo esc_url($pc['referral_url']); ?>"
                                       target="_blank"
                                       rel="nofollow sponsored noopener"
                                       data-ga-event="credit_card_cta_click"
                                       data-card-name="<?php echo esc_attr($pc['card_name']); ?>"
                                       data-page-type="credit_cards_podium"
                                       class="flex-1 inline-flex items-center justify-center gap-1 py-2 px-3 rounded-full bg-funna-red text-white text-[10px] font-black uppercase tracking-wider hover:bg-funna-navy transition-colors">
                                        View Offer
                                        <i data-lucide="arrow-up-right" class="w-3 h-3"></i>
                                    </a>
                                    <a href="#<?php echo esc_attr($pc['anchor_id']); ?>"
                                       class="inline-flex items-center justify-center py-2 px-2.5 rounded-full bg-white border border-funna-navy/15 text-funna-navy text-[10px] font-black uppercase tracking-wider hover:border-funna-teal hover:text-funna-teal transition-colors shrink-0"
                                       title="Jump to full value breakdown">
                                        Math &darr;
                                    </a>
                                </div>
                                <p class="text-[9px] text-gray-400 text-center leading-tight">
                                    <?php echo $pc['is_amex'] ? 'Offers vary &bull; ' : ''; ?>Rates &amp; Fees &bull; Terms Apply
                                </p>
                            </div>
                        </div>
                    <?php endforeach; ?>
                </div>
            </div>
        </section>
        <?php endif; ?>

        <?php if (count($bilt_tiers) === 3) :
            $bilt_hyatt_pill = !empty($hyatt_rules['is_post_2027'])
                ? 'World of Hyatt (4:3)'
                : 'World of Hyatt (1:1 through Dec 31, 2026; 4:3 Jan 1, 2027)';
            $bilt_level_meta = array(
                'card_bilt_blue' => array(
                    'level'    => 'Level 1 • $0 Starter Tier',
                    'headline' => 'Zero-Fee Entry to Rent & Mortgage Points',
                    'everyday' => '1x everyday • Up to 4x Bilt partner dining • Up to 3x Bilt Travel & Lyft',
                    'best_fit' => 'Best if you want $0 annual fee forever while turning monthly rent or mortgage into transferable points.',
                    'accent'   => 'border-funna-navy/12 bg-funna-cream/55',
                    'pill_cls' => 'bg-funna-navy text-white',
                ),
                'card_bilt_obsidian' => array(
                    'level'    => 'Level 2 • $95 Sweet-Spot Tier',
                    'headline' => '$100 Annual Credit Offsets the $95 Fee (-$5 Net)',
                    'everyday' => '3x choice of Dining OR Groceries (to $25k/yr) • Up to 6x Bilt dining • 2x travel',
                    'best_fit' => 'Best for food & grocery spenders hitting the 75%–100% housing multiplier with -$5 net annual cost.',
                    'accent'   => 'border-funna-teal/45 bg-funna-teal/[0.06] ring-1 ring-funna-teal/20',
                    'pill_cls' => 'bg-funna-teal text-funna-navy',
                ),
                'card_bilt_palladium' => array(
                    'level'    => 'Level 3 • $495 Luxury & 2x Flagship',
                    'headline' => '50k Bonus + Gold Status + Flat 2x Everywhere',
                    'everyday' => 'Flat 2x on ALL everyday spend • Priority Pass lounges • Up to $600/yr credits',
                    'best_fit' => 'Best for homeowners & higher spenders who want a 50k signup bonus, lounges, and effortless 2x catch-all spend to unlock 1.0x–1.25x mortgage points.',
                    'accent'   => 'border-funna-red/35 bg-white ring-1 ring-funna-red/15',
                    'pill_cls' => 'bg-funna-red text-white',
                ),
            );
        ?>
        <!-- Section 1B: Unique Advantage — Bilt 3-Tier Rent & Mortgage Rewards Spotlight -->
        <section id="bilt-housing-spotlight" class="scroll-mt-24 bg-white rounded-2xl border border-funna-navy/12 shadow-sm overflow-hidden" aria-labelledby="bilt-spotlight-heading">
            <div class="bg-funna-navy text-white p-5 md:p-7">
                <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                    <div class="max-w-3xl">
                        <span class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-funna-teal/20 border border-funna-teal/40 text-funna-teal text-[10px] font-black uppercase tracking-wider mb-2">
                            <i data-lucide="home" class="w-3 h-3"></i>
                            Unique Industry Advantage &bull; Renters &amp; Homeowners
                        </span>
                        <h2 id="bilt-spotlight-heading" class="text-2xl md:text-3xl font-black font-heading leading-tight text-white">
                            Earn Transferable Points on Rent &amp; Mortgage Payments: Bilt&rsquo;s 3 Card Levels
                        </h2>
                        <p class="text-xs sm:text-sm text-white/85 leading-relaxed mt-1.5">
                            No other major travel rewards program lets you earn transferable airline and hotel points on <strong>both monthly rent and home mortgage payments with $0 transaction fees</strong>. Housing payments auto-draft from your linked bank account within 24 hours—so they <strong>never tie up your credit limit</strong>—and transfer to <strong>Atmos Rewards (Alaska &amp; Hawaiian 1:1)</strong>, <strong><?php echo esc_html($bilt_hyatt_pill); ?></strong>, <strong>JAL</strong>, <strong>United</strong>, <strong>Aeroplan</strong>, and <strong>Flying Blue</strong>.
                        </p>
                    </div>

                    <div class="bg-white/10 border border-white/15 rounded-2xl p-4 shrink-0 lg:w-72">
                        <span class="block text-[10px] font-black uppercase tracking-wider text-funna-teal mb-1">Example Housing Math</span>
                        <p class="text-lg font-black text-white leading-snug">$2,500/mo Rent or Mortgage</p>
                        <p class="text-xs text-white/85 mt-1 leading-snug">
                            = <strong class="text-funna-teal">30,000–37,500 Bilt Points / yr</strong> at 1.0x–1.25x (<strong class="text-white">~$540–$675+/yr</strong> in partner travel for $0 processing fees).
                        </p>
                    </div>
                </div>

                <!-- 4-Bracket Housing Multiplier Bar -->
                <div class="mt-5 pt-4 border-t border-white/15">
                    <span class="block text-[10px] font-black uppercase tracking-[0.18em] text-white/70 mb-2">
                        How Your Monthly Everyday Card Spend Unlocks Rent &amp; Mortgage Multipliers (Identical Across All 3 Tiers)
                    </span>
                    <div class="grid grid-cols-2 md:grid-cols-4 gap-2.5 text-xs">
                        <div class="rounded-xl bg-white/10 border border-white/10 px-3 py-2">
                            <span class="block text-[10px] font-bold text-white/70">25% of Housing in Spend</span>
                            <span class="font-black text-funna-teal text-sm">0.5x Points</span>
                            <span class="text-[10px] text-white/65 block">on rent &amp; mortgage</span>
                        </div>
                        <div class="rounded-xl bg-white/10 border border-white/10 px-3 py-2">
                            <span class="block text-[10px] font-bold text-white/70">50% of Housing in Spend</span>
                            <span class="font-black text-funna-teal text-sm">0.75x Points</span>
                            <span class="text-[10px] text-white/65 block">on rent &amp; mortgage</span>
                        </div>
                        <div class="rounded-xl bg-white/10 border border-funna-teal/35 px-3 py-2">
                            <span class="block text-[10px] font-bold text-white/80">75% of Housing in Spend</span>
                            <span class="font-black text-funna-teal text-sm">1.0x Points</span>
                            <span class="text-[10px] text-white/75 block">full 1pt/$1 on housing</span>
                        </div>
                        <div class="rounded-xl bg-funna-teal/20 border border-funna-teal/50 px-3 py-2">
                            <span class="block text-[10px] font-black text-funna-teal">100%+ of Housing in Spend</span>
                            <span class="font-black text-white text-sm">1.25x Max Points</span>
                            <span class="text-[10px] text-white/85 block">25% bonus on housing</span>
                        </div>
                    </div>
                </div>
            </div>

            <!-- 3 Bilt Card Levels Comparison -->
            <div class="p-5 md:p-7 grid grid-cols-1 lg:grid-cols-3 gap-4">
                <?php foreach ($bilt_level_meta as $bsid => $bmeta) :
                    $bc = $bilt_tiers[$bsid];
                    $bv = $bc['vprof'];
                ?>
                    <div class="rounded-2xl border p-5 flex flex-col justify-between gap-4 <?php echo esc_attr($bmeta['accent']); ?>">
                        <div class="space-y-3">
                            <div class="flex items-center justify-between gap-2">
                                <span class="px-2.5 py-1 rounded-full text-[10px] font-black uppercase tracking-wider <?php echo esc_attr($bmeta['pill_cls']); ?>">
                                    <?php echo esc_html($bmeta['level']); ?>
                                </span>
                                <span class="text-sm font-black text-funna-navy"><?php echo esc_html($bc['fee_label']); ?></span>
                            </div>

                            <div>
                                <h3 class="text-xl font-black text-funna-navy font-heading leading-snug">
                                    <a href="#<?php echo esc_attr($bc['anchor_id']); ?>" class="hover:text-funna-red transition-colors">
                                        <?php echo esc_html($bc['card_name']); ?>
                                    </a>
                                </h3>
                                <p class="text-xs font-extrabold text-funna-teal mt-0.5"><?php echo esc_html($bmeta['headline']); ?></p>
                            </div>

                            <div class="rounded-xl bg-white border border-funna-navy/10 p-3 space-y-1.5 text-xs">
                                <div>
                                    <span class="text-[9px] font-black uppercase tracking-wider text-gray-400 block">Welcome Offer</span>
                                    <span class="font-black text-funna-navy block leading-snug"><?php echo esc_html($bc['bonus']); ?></span>
                                    <span class="text-[10px] text-gray-500 block"><?php echo esc_html($bc['spend']); ?></span>
                                </div>
                                <div class="pt-1.5 border-t border-gray-100 flex items-center justify-between gap-2">
                                    <span class="text-[10px] font-bold text-gray-400">Net Fee Math</span>
                                    <span class="text-[11px] font-extrabold text-funna-teal"><?php echo esc_html($bv['net_fee_label']); ?></span>
                                </div>
                            </div>

                            <p class="text-xs text-funna-navy font-bold leading-snug">
                                <?php echo esc_html($bmeta['everyday']); ?>
                            </p>
                            <p class="text-xs text-gray-600 leading-relaxed">
                                <?php echo esc_html($bmeta['best_fit']); ?>
                            </p>
                        </div>

                        <div data-nosnippet class="pt-3 border-t border-funna-navy/10 space-y-1.5">
                            <div class="flex items-center gap-2">
                                <a href="<?php echo esc_url($bc['referral_url']); ?>"
                                   target="_blank"
                                   rel="nofollow sponsored noopener"
                                   data-ga-event="credit_card_cta_click"
                                   data-card-name="<?php echo esc_attr($bc['card_name']); ?>"
                                   data-page-type="credit_cards_bilt_tiers"
                                   class="flex-1 inline-flex items-center justify-center gap-1 py-2.5 px-3 rounded-full bg-funna-red text-white text-[10px] font-black uppercase tracking-wider hover:bg-funna-navy transition-colors">
                                    Compare &amp; Apply on Bilt
                                    <i data-lucide="arrow-up-right" class="w-3 h-3"></i>
                                </a>
                                <a href="#<?php echo esc_attr($bc['anchor_id']); ?>"
                                   class="py-2.5 px-3 rounded-full bg-white border border-funna-navy/15 text-funna-navy text-[10px] font-black uppercase tracking-wider hover:border-funna-teal hover:text-funna-teal transition-colors shrink-0">
                                    Details &darr;
                                </a>
                            </div>
                            <p class="text-[9px] text-gray-400 text-center">Rates &amp; Fees &bull; Terms Apply</p>
                        </div>
                    </div>
                <?php endforeach; ?>
            </div>
        </section>
        <?php endif; ?>

        <!-- Section 2: Interactive Offer Finder & Value Sorter -->
        <section id="card-offers-explorer" class="scroll-mt-24 space-y-6" aria-labelledby="explorer-heading">
            <div class="bg-white rounded-2xl border border-funna-navy/10 shadow-sm p-5 md:p-6 space-y-4">
                <div class="flex flex-col lg:flex-row lg:items-end justify-between gap-3">
                    <div>
                        <span class="eyebrow !mb-0.5">FILTER &amp; RANK OFFERS</span>
                        <h2 id="explorer-heading" class="text-2xl md:text-3xl font-black text-funna-navy font-heading leading-tight">
                            Match an Offer to Your Travel Goal
                        </h2>
                    </div>

                    <div class="flex flex-wrap items-center gap-2">
                        <span id="cc-results-count" class="text-xs font-extrabold text-funna-navy/70">
                            Showing <?php echo esc_html($total_count); ?> of <?php echo esc_html($total_count); ?> verified offers
                        </span>
                        <button type="button"
                                id="cc-reset-btn"
                                class="hidden px-3 py-1 rounded-full bg-funna-cream border border-funna-navy/15 text-[11px] font-black text-funna-red hover:bg-funna-navy hover:text-white transition-colors cursor-pointer">
                            Reset Filters
                        </button>
                    </div>
                </div>

                <!-- Goal Filter Pills -->
                <div>
                    <span class="block text-[10px] font-black uppercase tracking-[0.18em] text-funna-navy/55 mb-2">
                        1. What matters most to you?
                    </span>
                    <div class="flex items-center gap-2 overflow-x-auto no-scrollbar pb-1" role="group" aria-label="Filter credit cards by goal">
                        <?php
                        $goal_tabs = array(
                            array('id' => 'all',             'label' => 'All Verified Offers',        'count' => $total_count),
                            array('id' => 'best-value',      'label' => 'Best Value-to-Fee Ratio',    'count' => $best_value_count),
                            array('id' => 'rent-mortgage',   'label' => 'Rent & Mortgage Points',     'count' => $rent_mortgage_count),
                            array('id' => 'hotel-cards',     'label' => 'Marriott & Hotel Cards',     'count' => $hotel_cards_count),
                            array('id' => 'no-fee',          'label' => '$0 Annual Fee',              'count' => $zero_fee_count),
                            array('id' => 'transferable',    'label' => 'Transferable Bank Points',   'count' => $transferable_count),
                            array('id' => 'lounges-status',  'label' => 'Lounges & Elite Status',     'count' => $lounge_count),
                            array('id' => 'dining-everyday', 'label' => 'Dining & Everyday Spend',    'count' => $dining_count),
                        );
                        foreach ($goal_tabs as $gt) :
                            $is_act = ($gt['id'] === 'all');
                        ?>
                            <button type="button"
                                    data-cc-goal="<?php echo esc_attr($gt['id']); ?>"
                                    aria-pressed="<?php echo $is_act ? 'true' : 'false'; ?>"
                                    class="px-3.5 py-1.5 rounded-full text-xs font-black border transition-all cursor-pointer shrink-0 inline-flex items-center gap-1.5 <?php echo $is_act ? 'bg-funna-red text-white border-funna-red shadow-sm' : 'bg-funna-cream text-funna-navy border-funna-navy/12 hover:border-funna-teal hover:text-funna-teal'; ?>">
                                <span><?php echo esc_html($gt['label']); ?></span>
                                <span class="text-[10px] px-1.5 py-0.2 rounded-full bg-white/85 text-funna-navy font-black"><?php echo esc_html($gt['count']); ?></span>
                            </button>
                        <?php endforeach; ?>
                    </div>
                </div>

                <!-- Ecosystem, Annual Fee Tier, Keyword & Sort Controls -->
                <div class="pt-3 border-t border-gray-100 flex flex-wrap items-center justify-between gap-3">
                    <div class="flex flex-wrap items-center gap-2">
                        <label for="cc-eco-select" class="sr-only">Points Ecosystem</label>
                        <select id="cc-eco-select"
                                class="px-3 py-1.5 text-xs font-extrabold rounded-full border border-funna-navy/15 bg-funna-cream text-funna-navy hover:border-funna-teal focus:outline-none focus:border-funna-teal cursor-pointer">
                            <option value="all">All Points &amp; Hotel Ecosystems</option>
                            <option value="chase">Chase Ultimate Rewards (4)</option>
                            <option value="bilt">Bilt Rewards • Rent &amp; Mortgage (3)</option>
                            <option value="amex">Amex Membership Rewards (2)</option>
                            <option value="marriott">Marriott Bonvoy (4)</option>
                            <option value="hilton">Hilton Honors (2)</option>
                            <option value="hyatt">World of Hyatt (1)</option>
                            <option value="ihg">IHG One Rewards (1)</option>
                            <option value="capital_one">Capital One Miles (1)</option>
                            <option value="citi">Citi ThankYou (1)</option>
                        </select>

                        <label for="cc-fee-select" class="sr-only">Annual Fee Tier</label>
                        <select id="cc-fee-select"
                                class="px-3 py-1.5 text-xs font-extrabold rounded-full border border-funna-navy/15 bg-funna-cream text-funna-navy hover:border-funna-teal focus:outline-none focus:border-funna-teal cursor-pointer">
                            <option value="all">Any Annual Fee</option>
                            <option value="zero">$0 Annual Fee Only</option>
                            <option value="under-100">$150 or Less / yr</option>
                            <option value="premium">Premium Perks ($250+)</option>
                        </select>

                        <div class="relative inline-flex items-center">
                            <i data-lucide="search" class="w-3.5 h-3.5 text-funna-teal absolute left-3 pointer-events-none"></i>
                            <label for="cc-query-input" class="sr-only">Search card name, perk, or partner</label>
                            <input id="cc-query-input"
                                   type="search"
                                   autocomplete="off"
                                   placeholder="Search Marriott, mortgage, Hyatt, lounge..."
                                   class="pl-8 pr-3 py-1.5 text-xs font-bold rounded-full border border-funna-navy/15 bg-funna-cream text-funna-navy placeholder:text-funna-navy/45 hover:border-funna-teal focus:outline-none focus:border-funna-teal focus:bg-white w-52 sm:w-64 transition-colors">
                        </div>
                    </div>

                    <div class="flex items-center gap-2 ml-auto">
                        <label for="cc-sort-select" class="text-[10px] font-black uppercase tracking-wider text-funna-navy/55 shrink-0">Sort By</label>
                        <select id="cc-sort-select"
                                class="px-3 py-1.5 text-xs font-black rounded-full border border-funna-navy/20 bg-white text-funna-navy hover:border-funna-teal focus:outline-none focus:border-funna-teal cursor-pointer">
                            <option value="rank">Recommended Value Rank</option>
                            <option value="value-desc">Highest Est. Year-1 Value</option>
                            <option value="net-asc">Lowest Net Effective Fee</option>
                            <option value="fee-asc">Lowest Annual Fee ($0 First)</option>
                            <option value="spend-asc">Lowest Minimum Spend</option>
                        </select>
                    </div>
                </div>
            </div>

            <!-- Section 3: Enhanced 2-Column Offer Value Cards -->
            <div id="cc-cards-grid" class="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <?php if (!empty($active_cards)) :
                    foreach ($active_cards as $idx => $card) :
                        $vp           = $card['vprof'];
                        $cats_attr    = implode(',', $vp['categories']);
                        $net_good     = ($vp['net_fee_num'] <= 0);
                        $is_top_pick  = ($vp['tier_tone'] === 'winner');
                        $search_blob  = strtolower(implode(' ', array(
                            $card['card_name'],
                            $card['issuer'],
                            $card['ecosystem'],
                            $card['best_for'],
                            $card['bonus'],
                            $card['spend'],
                            $card['perk'],
                            $vp['tier_badge'],
                            $vp['multipliers'],
                            $vp['sweet_spot'],
                            $vp['value_verdict'],
                            $card['fee_num'] === 0 ? '$0 no annual fee free' : '',
                        )));
                        $pf_args = array('currency' => $vp['pf_currency']);
                        if (!empty($vp['pf_points'])) {
                            $pf_args['points'] = (int) $vp['pf_points'];
                        }
                        $pf_url = add_query_arg($pf_args, home_url('/points-finder/'));
                ?>
                    <article id="<?php echo esc_attr($card['anchor_id']); ?>"
                             data-cc-card
                             data-rank="<?php echo esc_attr($vp['rank']); ?>"
                             data-value="<?php echo esc_attr($vp['est_value_num']); ?>"
                             data-net-fee="<?php echo esc_attr($vp['net_fee_num']); ?>"
                             data-fee="<?php echo esc_attr($card['fee_num']); ?>"
                             data-fee-tier="<?php echo esc_attr($card['fee_tier']); ?>"
                             data-spend="<?php echo esc_attr($vp['min_spend_num']); ?>"
                             data-eco="<?php echo esc_attr($vp['eco_slug']); ?>"
                             data-goals="<?php echo esc_attr($cats_attr); ?>"
                             data-search="<?php echo esc_attr($search_blob); ?>"
                             class="scroll-mt-28 bg-white rounded-2xl border <?php echo $is_top_pick ? 'border-funna-teal/45 ring-1 ring-funna-teal/20' : 'border-funna-navy/10'; ?> shadow-sm hover:shadow-xl hover:shadow-funna-navy/10 transition-all duration-300 p-5 md:p-6 flex flex-col justify-between gap-4">

                        <div class="space-y-4">
                            <!-- Card Header Badges & Title -->
                            <div>
                                <div class="flex flex-wrap items-center justify-between gap-2 mb-2.5">
                                    <div class="flex flex-wrap items-center gap-1.5">
                                        <span class="inline-flex items-center gap-1 px-3 py-1 rounded-full text-[10px] font-black uppercase tracking-wider <?php echo $is_top_pick ? 'bg-funna-red text-white shadow-xs' : ($vp['tier_tone'] === 'premium' ? 'bg-funna-navy text-white' : 'bg-funna-teal/20 text-funna-navy'); ?>">
                                            <i data-lucide="<?php echo $is_top_pick ? 'award' : 'sparkles'; ?>" class="w-3 h-3"></i>
                                            <?php echo esc_html($vp['tier_badge']); ?>
                                        </span>
                                        <span class="inline-flex items-center px-2.5 py-1 rounded-full bg-funna-cream border border-funna-navy/10 text-[10px] font-extrabold text-funna-navy/80">
                                            <?php echo esc_html($card['best_for']); ?>
                                        </span>
                                    </div>
                                    <span class="text-[10px] font-black uppercase tracking-widest text-funna-teal">
                                        <?php echo esc_html($card['issuer']); ?>
                                    </span>
                                </div>

                                <h3 class="text-xl md:text-2xl font-black text-funna-navy font-heading leading-snug">
                                    <?php echo esc_html($card['card_name']); ?>
                                </h3>
                                <?php if ($card['ecosystem'] !== '') : ?>
                                    <p class="text-[11px] font-extrabold uppercase tracking-wider text-gray-400 mt-0.5">
                                        <?php echo esc_html($card['ecosystem']); ?>
                                    </p>
                                <?php endif; ?>
                            </div>

                            <!-- 3-Box Offer vs. Real Value vs. Net-Fee Dashboard -->
                            <div class="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
                                <div class="bg-funna-cream/75 rounded-xl p-3 border border-funna-navy/10">
                                    <span class="block text-[9px] font-black uppercase tracking-wider text-gray-400 mb-0.5">Welcome Offer</span>
                                    <span class="text-xs md:text-sm font-black text-funna-navy leading-snug block">
                                        <?php echo esc_html($card['bonus'] ?: 'See current offer'); ?>
                                    </span>
                                    <?php if ($card['spend'] !== '') : ?>
                                        <span class="text-[10px] text-gray-500 font-semibold block mt-1 leading-tight">
                                            <?php echo esc_html($card['spend']); ?>
                                        </span>
                                    <?php endif; ?>
                                </div>

                                <div class="bg-funna-teal/10 rounded-xl p-3 border border-funna-teal/30">
                                    <span class="block text-[9px] font-black uppercase tracking-wider text-funna-navy/65 mb-0.5">Est. Year-1 Value</span>
                                    <span class="text-sm md:text-base font-black text-funna-navy leading-snug block">
                                        <?php echo esc_html($vp['est_value_label']); ?>
                                    </span>
                                    <span class="text-[10px] text-funna-navy/70 font-semibold block mt-1 leading-tight">
                                        <?php echo esc_html($vp['valuation_basis']); ?>
                                    </span>
                                </div>

                                <div class="bg-funna-cream/75 rounded-xl p-3 border border-funna-navy/10">
                                    <span class="block text-[9px] font-black uppercase tracking-wider text-gray-400 mb-0.5">Annual Fee &amp; Net Cost</span>
                                    <span class="text-sm md:text-base font-black text-funna-navy leading-snug block">
                                        <?php echo esc_html($card['fee_label']); ?>
                                    </span>
                                    <span class="text-[10px] font-extrabold block mt-1 leading-tight <?php echo $net_good ? 'text-funna-teal' : 'text-funna-navy/75'; ?>">
                                        <?php echo esc_html($vp['net_fee_label']); ?>
                                    </span>
                                </div>
                            </div>

                            <!-- Why It's Worth It + Key Specs -->
                            <div class="rounded-xl bg-funna-navy/[0.03] border border-funna-navy/10 p-3.5 space-y-2">
                                <p class="text-xs md:text-sm text-funna-navy font-bold leading-relaxed">
                                    <span class="text-funna-red font-black uppercase text-[10px] tracking-wider mr-1">Value Verdict:</span>
                                    <?php echo esc_html($vp['value_verdict']); ?>
                                </p>
                                <?php if ($card['perk'] !== '') : ?>
                                    <p class="text-xs text-gray-600 leading-relaxed">
                                        <?php echo esc_html($card['perk']); ?>
                                    </p>
                                <?php endif; ?>
                            </div>

                            <div class="space-y-1.5 text-xs">
                                <div class="flex items-start gap-2">
                                    <i data-lucide="zap" class="w-3.5 h-3.5 text-funna-teal shrink-0 mt-0.5"></i>
                                    <p class="text-gray-700 leading-snug">
                                        <strong class="text-funna-navy">Earning &amp; Key Perks:</strong> <?php echo esc_html($vp['multipliers']); ?>
                                    </p>
                                </div>
                                <div class="flex items-start gap-2">
                                    <i data-lucide="plane-takeoff" class="w-3.5 h-3.5 text-funna-teal shrink-0 mt-0.5"></i>
                                    <p class="text-gray-700 leading-snug">
                                        <strong class="text-funna-navy">Best Fun-na Sweet Spots:</strong> <?php echo esc_html($vp['sweet_spot']); ?>
                                    </p>
                                </div>
                                <div class="flex items-start gap-2">
                                    <i data-lucide="scale" class="w-3.5 h-3.5 text-gray-400 shrink-0 mt-0.5"></i>
                                    <p class="text-gray-500 leading-snug">
                                        <strong class="text-funna-navy/80">Keep in Mind:</strong> <?php echo esc_html($vp['tradeoff']); ?>
                                    </p>
                                </div>
                            </div>
                        </div>

                        <!-- Footer Actions & Compliance -->
                        <div data-nosnippet class="pt-3.5 border-t border-gray-100 space-y-2.5">
                            <div class="flex flex-wrap items-center justify-between gap-2 text-[10px] font-bold">
                                <?php if ($card['verified_str'] !== '') : ?>
                                    <span class="text-funna-teal inline-flex items-center gap-1">
                                        <i data-lucide="check-circle" class="w-3 h-3"></i>
                                        <?php echo esc_html($card['verified_str']); ?>
                                    </span>
                                <?php endif; ?>
                                <a href="<?php echo esc_url($pf_url); ?>"
                                   class="text-funna-navy/75 hover:text-funna-red underline underline-offset-2 inline-flex items-center gap-1 ml-auto">
                                    <span>See Stays Bookable With These Points</span>
                                    <span aria-hidden="true">&rarr;</span>
                                </a>
                            </div>

                            <a href="<?php echo esc_url($card['referral_url']); ?>"
                               target="_blank"
                               rel="nofollow sponsored noopener"
                               data-ga-event="credit_card_cta_click"
                               data-card-name="<?php echo esc_attr($card['card_name']); ?>"
                               data-page-type="credit_cards_archive"
                               class="inline-flex items-center justify-center w-full py-3 px-5 bg-funna-red text-white text-[11px] font-black tracking-brand rounded-full hover:bg-funna-navy transition-colors shadow-sm">
                                View Current Offer
                                <i data-lucide="arrow-up-right" class="w-3.5 h-3.5 ml-1.5"></i>
                            </a>

                            <p class="text-[10px] text-gray-400 text-center leading-tight">
                                <?php if ($card['is_amex']) : ?>
                                    Welcome offers vary and you may not be eligible for an offer.
                                <?php endif; ?>
                                Rates &amp; Fees &bull; Terms Apply &bull;
                                <a href="#footer-disclosure" class="underline text-funna-navy/75 hover:text-funna-red">Advertiser Disclosure</a>
                            </p>
                        </div>
                    </article>
                <?php endforeach; else : ?>
                    <div class="col-span-full bg-white rounded-2xl p-8 text-center border border-gray-100 text-gray-500">
                        Card guides are syncing soon. Reach us at <a href="mailto:travel@fun-na.com" class="text-funna-teal font-bold underline">travel@fun-na.com</a> for personalized recommendations.
                    </div>
                <?php endif; ?>
            </div>

            <!-- Empty Filter State -->
            <div id="cc-empty-state" class="hidden bg-white rounded-2xl border border-funna-navy/10 p-8 text-center shadow-sm space-y-3">
                <div class="w-11 h-11 mx-auto rounded-full bg-funna-cream flex items-center justify-center text-funna-navy">
                    <i data-lucide="credit-card" class="w-5 h-5 text-funna-teal"></i>
                </div>
                <h3 class="text-xl font-black text-funna-navy font-heading">No Card Offers Match That Filter Combination</h3>
                <p class="text-xs sm:text-sm text-gray-500">Try resetting your annual-fee or points-ecosystem filter to compare all verified offers.</p>
                <button type="button"
                        id="cc-empty-reset"
                        class="inline-flex items-center px-5 py-2.5 rounded-full bg-funna-red text-white text-xs font-black uppercase tracking-wider hover:bg-funna-navy transition-colors cursor-pointer">
                    Show All Verified Offers
                </button>
            </div>
        </section>

        <?php if (!empty($active_cards)) : ?>
        <!-- Section 4: Side-by-Side Value & Net-Fee Comparison Matrix -->
        <section id="value-comparison-table" class="scroll-mt-24 bg-white rounded-2xl border border-funna-navy/10 shadow-sm p-5 md:p-7" aria-labelledby="matrix-heading">
            <div class="flex flex-col md:flex-row md:items-end justify-between gap-3 mb-5">
                <div>
                    <span class="eyebrow !mb-0.5">AT-A-GLANCE MATH</span>
                    <h2 id="matrix-heading" class="text-2xl md:text-3xl font-black text-funna-navy font-heading leading-tight">
                        Side-by-Side Offer Value &amp; Net-Fee Comparison
                    </h2>
                    <p class="text-xs md:text-sm text-gray-500 mt-0.5">
                        Compare headline welcome bonuses against real transfer-partner value and what you actually pay out of pocket after annual statement credits.
                    </p>
                </div>
                <span class="text-[11px] font-bold text-gray-400 shrink-0">Swipe horizontally on mobile &rarr;</span>
            </div>

            <div class="overflow-x-auto -mx-2 px-2">
                <table class="w-full min-w-[780px] text-left border-collapse">
                    <thead>
                        <tr class="border-b-2 border-funna-navy/10 text-[10px] font-black uppercase tracking-wider text-funna-navy/60">
                            <th class="py-3 pr-3">Card &amp; Best Role</th>
                            <th class="py-3 px-3">Welcome Offer &amp; Spend</th>
                            <th class="py-3 px-3">Est. Yr-1 Value</th>
                            <th class="py-3 px-3">Annual Fee</th>
                            <th class="py-3 px-3">Credits &amp; Net Math</th>
                            <th class="py-3 pl-3 text-right" data-nosnippet>Offer</th>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-gray-100 text-xs">
                        <?php foreach ($active_cards as $row) :
                            $rv = $row['vprof'];
                            $row_net_good = ($rv['net_fee_num'] <= 0);
                        ?>
                            <tr class="hover:bg-funna-cream/55 transition-colors">
                                <td class="py-3.5 pr-3 align-top">
                                    <a href="#<?php echo esc_attr($row['anchor_id']); ?>" class="font-black text-sm text-funna-navy hover:text-funna-red transition-colors block leading-snug">
                                        <?php echo esc_html($row['card_name']); ?>
                                    </a>
                                    <span class="inline-block mt-1 px-2 py-0.5 rounded-full bg-funna-cream border border-funna-navy/10 text-[10px] font-extrabold text-funna-navy/80">
                                        <?php echo esc_html($rv['tier_badge']); ?>
                                    </span>
                                </td>
                                <td class="py-3.5 px-3 align-top max-w-[230px]">
                                    <span class="font-black text-funna-navy block leading-snug"><?php echo esc_html($row['bonus']); ?></span>
                                    <?php if ($row['spend'] !== '') : ?>
                                        <span class="text-[11px] text-gray-500 block mt-0.5 leading-snug"><?php echo esc_html($row['spend']); ?></span>
                                    <?php endif; ?>
                                </td>
                                <td class="py-3.5 px-3 align-top whitespace-nowrap">
                                    <span class="inline-flex items-center px-2.5 py-1 rounded-full bg-funna-teal/15 border border-funna-teal/30 font-black text-funna-navy">
                                        <?php echo esc_html($rv['est_value_label']); ?>
                                    </span>
                                </td>
                                <td class="py-3.5 px-3 align-top font-black text-funna-navy whitespace-nowrap">
                                    <?php echo esc_html($row['fee_label']); ?>
                                </td>
                                <td class="py-3.5 px-3 align-top max-w-[220px]">
                                    <span class="font-extrabold block <?php echo $row_net_good ? 'text-funna-teal' : 'text-funna-navy'; ?>">
                                        <?php echo esc_html($rv['net_fee_label']); ?>
                                    </span>
                                    <span class="text-[11px] text-gray-500 block mt-0.5 leading-snug">
                                        <?php echo esc_html($rv['credits_label']); ?>
                                    </span>
                                </td>
                                <td class="py-3.5 pl-3 align-top text-right whitespace-nowrap" data-nosnippet>
                                    <a href="<?php echo esc_url($row['referral_url']); ?>"
                                       target="_blank"
                                       rel="nofollow sponsored noopener"
                                       data-ga-event="credit_card_cta_click"
                                       data-card-name="<?php echo esc_attr($row['card_name']); ?>"
                                       data-page-type="credit_cards_table"
                                       class="inline-flex items-center gap-1 px-3.5 py-1.5 rounded-full bg-funna-red text-white text-[10px] font-black uppercase tracking-wider hover:bg-funna-navy transition-colors">
                                        View Offer
                                        <i data-lucide="arrow-up-right" class="w-3 h-3"></i>
                                    </a>
                                </td>
                            </tr>
                        <?php endforeach; ?>
                    </tbody>
                </table>
            </div>
        </section>
        <?php endif; ?>

        <!-- Section 5: Smart 2- & 3-Card Pairings -->
        <section id="smart-card-pairings" class="scroll-mt-24 space-y-5" aria-labelledby="pairings-heading">
            <div>
                <span class="eyebrow !mb-0.5">MULTIPLY YOUR POINTS</span>
                <h2 id="pairings-heading" class="text-2xl md:text-3xl font-black text-funna-navy font-heading leading-tight">
                    3 High-Value Card Pairings That Outperform Any Single Card
                </h2>
                <p class="text-xs md:text-sm text-gray-500 mt-1 max-w-3xl">
                    Experienced points travelers rarely put every purchase on one high-fee card. Pairing one transferable anchor card with $0-fee category boosters maximizes points while keeping annual fees near zero.
                </p>
            </div>

            <div class="grid grid-cols-1 md:grid-cols-3 gap-5">
                <!-- Combo 1: The $95 Chase Trifecta -->
                <div class="bg-white rounded-2xl border border-funna-navy/10 p-5 md:p-6 shadow-sm flex flex-col justify-between gap-4">
                    <div class="space-y-3">
                        <div class="flex items-center justify-between gap-2">
                            <span class="px-3 py-1 rounded-full bg-funna-red text-white text-[10px] font-black uppercase tracking-wider">
                                Best Starter Setup
                            </span>
                            <span class="text-xs font-black text-funna-teal">$95 Total Fees (-$5 Net)</span>
                        </div>
                        <h3 class="text-xl font-black text-funna-navy font-heading leading-snug">
                            The $95 Chase Trifecta
                        </h3>
                        <p class="text-xs md:text-sm text-gray-600 leading-relaxed">
                            Combine <strong>Chase Sapphire Preferred®</strong> ($95/yr, offset by its $100 hotel credit) with both $0-fee <strong>Chase Freedom Unlimited®</strong> (1.5x catch-all) and <strong>Chase Freedom Flex®</strong> (5x quarterly categories). Their $200 cash bonuses convert into 40,000 extra Ultimate Rewards points—totaling <strong>115,000+ points (~$2,070+ travel value)</strong> across all three welcome offers.
                        </p>
                    </div>
                    <div class="pt-3 border-t border-gray-100 flex flex-wrap gap-1.5">
                        <?php foreach (array('card_chase_sapphire_preferred' => 'Sapphire Preferred', 'card_chase_freedom_unlimited' => 'Freedom Unlimited', 'card_chase_freedom_flex' => 'Freedom Flex') as $psid => $plbl) :
                            if (isset($cards_by_sid[$psid])) : ?>
                                <a href="#<?php echo esc_attr($psid); ?>"
                                   class="px-2.5 py-1 rounded-full bg-funna-cream border border-funna-navy/15 text-[10px] font-black text-funna-navy hover:border-funna-red hover:text-funna-red transition-colors">
                                    <?php echo esc_html($plbl); ?> &uarr;
                                </a>
                        <?php endif; endforeach; ?>
                    </div>
                </div>

                <!-- Combo 2: Rent/Mortgage + Annual Hotel Free-Night Keeper Duo -->
                <div class="bg-white rounded-2xl border border-funna-navy/10 p-5 md:p-6 shadow-sm flex flex-col justify-between gap-4">
                    <div class="space-y-3">
                        <div class="flex items-center justify-between gap-2">
                            <span class="px-3 py-1 rounded-full bg-funna-teal text-funna-navy text-[10px] font-black uppercase tracking-wider">
                                Renters &amp; Homeowners
                            </span>
                            <span class="text-xs font-black text-funna-teal">Housing Pts + Annual Free Nights</span>
                        </div>
                        <h3 class="text-xl font-black text-funna-navy font-heading leading-snug">
                            Bilt Rent/Mortgage + Hotel Free-Night Stack
                        </h3>
                        <p class="text-xs md:text-sm text-gray-600 leading-relaxed">
                            Use <strong>Bilt Blue ($0)</strong>, <strong>Obsidian ($95)</strong>, or <strong>Palladium ($495)</strong> to earn fee-free points on monthly rent or mortgage payments (unlocking Atmos, Hyatt &amp; JAL), then stack an annual Free-Night keeper like <strong>Marriott Bonvoy Boundless®</strong> ($95), <strong>World of Hyatt</strong> ($95), or <strong>Hilton Honors Amex</strong> ($0) for guaranteed resort nights every year.
                        </p>
                    </div>
                    <div class="pt-3 border-t border-gray-100 flex flex-wrap gap-1.5">
                        <?php foreach (array('card_bilt_obsidian' => 'Bilt Obsidian', 'card_marriott_bonvoy_boundless' => 'Marriott Boundless', 'card_world_of_hyatt' => 'World of Hyatt', 'card_hilton_honors_amex' => 'Hilton ($0)') as $psid => $plbl) :
                            if (isset($cards_by_sid[$psid])) : ?>
                                <a href="#<?php echo esc_attr($psid); ?>"
                                   class="px-2.5 py-1 rounded-full bg-funna-cream border border-funna-navy/15 text-[10px] font-black text-funna-navy hover:border-funna-red hover:text-funna-red transition-colors">
                                    <?php echo esc_html($plbl); ?> &uarr;
                                </a>
                        <?php endif; endforeach; ?>
                    </div>
                </div>

                <!-- Combo 3: Food & Luxury Lounge Powerhouse -->
                <div class="bg-white rounded-2xl border border-funna-navy/10 p-5 md:p-6 shadow-sm flex flex-col justify-between gap-4">
                    <div class="space-y-3">
                        <div class="flex items-center justify-between gap-2">
                            <span class="px-3 py-1 rounded-full bg-funna-navy text-white text-[10px] font-black uppercase tracking-wider">
                                Maximum Luxury &amp; Lounges
                            </span>
                            <span class="text-xs font-black text-funna-teal">4x Food + 1:1 Hyatt / Lounges</span>
                        </div>
                        <h3 class="text-xl font-black text-funna-navy font-heading leading-snug">
                            4x Dining + Airport Lounge Duo
                        </h3>
                        <p class="text-xs md:text-sm text-gray-600 leading-relaxed">
                            Use <strong>American Express® Gold Card</strong> as your daily 4x restaurant and U.S. supermarket earner, then pair it with either <strong>Chase Sapphire Reserve®</strong> (for Sapphire Lounges + 1:1 World of Hyatt resorts) or <strong>The Platinum Card®</strong> (for 5x flights, Centurion Lounges &amp; Fine Hotels + Resorts®).
                        </p>
                    </div>
                    <div class="pt-3 border-t border-gray-100 flex flex-wrap gap-1.5">
                        <?php foreach (array('card_amex_gold' => 'Amex Gold', 'card_chase_sapphire_reserve' => 'Sapphire Reserve', 'card_amex_platinum' => 'Amex Platinum') as $psid => $plbl) :
                            if (isset($cards_by_sid[$psid])) : ?>
                                <a href="#<?php echo esc_attr($psid); ?>"
                                   class="px-2.5 py-1 rounded-full bg-funna-cream border border-funna-navy/15 text-[10px] font-black text-funna-navy hover:border-funna-red hover:text-funna-red transition-colors">
                                    <?php echo esc_html($plbl); ?> &uarr;
                                </a>
                        <?php endif; endforeach; ?>
                    </div>
                </div>
            </div>
        </section>

        <!-- Section 6: Transparent Valuation Methodology & FAQs -->
        <section id="value-methodology" class="scroll-mt-24 grid grid-cols-1 lg:grid-cols-12 gap-6" aria-labelledby="methodology-heading">
            <div class="lg:col-span-5 bg-funna-navy text-white rounded-2xl p-6 md:p-7 shadow-sm flex flex-col justify-between gap-5">
                <div class="space-y-3.5">
                    <span class="eyebrow !text-funna-teal !mb-0">TRANSPARENT MATH</span>
                    <h2 id="methodology-heading" class="text-2xl font-black font-heading leading-snug text-white">
                        How Fun-na Calculates Card Value
                    </h2>
                    <p class="text-xs md:text-sm text-white/80 leading-relaxed">
                        We never use inflated first-class brochure prices to exaggerate welcome bonuses. Every estimated Year-1 value on this page uses conservative, repeatable cents-per-point benchmarks across the 350+ stays and award flight routes tracked on Fun-na Travel:
                    </p>
                    <ul class="space-y-2 text-xs text-white/90">
                        <li class="flex items-center justify-between py-1.5 border-b border-white/10">
                            <span class="font-bold">Chase Ultimate Rewards® (Reserve 1:1 Hyatt)</span>
                            <span class="font-black text-funna-teal">~2.0&cent; / pt</span>
                        </li>
                        <li class="flex items-center justify-between py-1.5 border-b border-white/10">
                            <span class="font-bold">Chase Ultimate Rewards® (Preferred)</span>
                            <span class="font-black text-funna-teal">~1.8&cent; / pt</span>
                        </li>
                        <li class="flex items-center justify-between py-1.5 border-b border-white/10">
                            <span class="font-bold">Amex Membership Rewards®</span>
                            <span class="font-black text-funna-teal">~1.8&cent; / pt</span>
                        </li>
                        <li class="flex items-center justify-between py-1.5 border-b border-white/10">
                            <span class="font-bold">Bilt / Capital One / Citi Transferable Points</span>
                            <span class="font-black text-funna-teal">~1.8&cent; / pt</span>
                        </li>
                        <li class="flex items-center justify-between py-1.5 border-b border-white/10">
                            <span class="font-bold">Marriott Bonvoy® Points</span>
                            <span class="font-black text-funna-teal">~0.8&cent; / pt</span>
                        </li>
                        <li class="flex items-center justify-between py-1.5 border-b border-white/10">
                            <span class="font-bold">IHG One Rewards (w/ 4th Night Free)</span>
                            <span class="font-black text-funna-teal">~0.6&cent; / pt</span>
                        </li>
                        <li class="flex items-center justify-between py-1.5 border-b border-white/10">
                            <span class="font-bold">Hilton Honors Points</span>
                            <span class="font-black text-funna-teal">~0.5&cent; / pt</span>
                        </li>
                        <li class="flex items-center justify-between py-1.5">
                            <span class="font-bold">Uncapped / 85k Luxury Free Night Awards</span>
                            <span class="font-black text-funna-teal">~$650–$850+</span>
                        </li>
                    </ul>
                </div>

                <div class="pt-3 border-t border-white/15 flex flex-wrap gap-2">
                    <a href="<?php echo esc_url(home_url('/points-finder/')); ?>"
                       class="inline-flex items-center gap-1.5 px-4 py-2 rounded-full bg-funna-red text-white text-[10px] font-black uppercase tracking-wider hover:bg-white hover:text-funna-navy transition-colors">
                        <i data-lucide="compass" class="w-3.5 h-3.5"></i>
                        Test Real Stays in Points Finder &rarr;
                    </a>
                    <a href="<?php echo esc_url(home_url('/elite-status-perks/')); ?>"
                       class="inline-flex items-center gap-1.5 px-4 py-2 rounded-full bg-white/10 border border-white/20 text-white text-[10px] font-black uppercase tracking-wider hover:bg-white/20 transition-colors">
                        Elite Perks Guide &rarr;
                    </a>
                </div>
            </div>

            <div class="lg:col-span-7 bg-white rounded-2xl border border-gray-100 p-6 md:p-7 shadow-sm">
                <h2 class="text-2xl font-black text-funna-navy mb-4 flex items-center gap-2 font-heading">
                    <i data-lucide="help-circle" class="w-5 h-5 text-funna-teal"></i>
                    Credit Card Value &amp; Strategy FAQs
                </h2>
                <div class="divide-y divide-gray-100">
                    <?php foreach ($cc_faqs as $faq) : ?>
                        <div class="py-3.5 first:pt-0 last:pb-0">
                            <h3 class="text-sm md:text-base font-black text-funna-navy mb-1 leading-snug">
                                <?php echo esc_html($faq['q']); ?>
                            </h3>
                            <p class="text-xs md:text-sm text-gray-600 leading-relaxed">
                                <?php echo esc_html($faq['a']); ?>
                            </p>
                        </div>
                    <?php endforeach; ?>
                </div>
            </div>
        </section>

    </div>
</main>

<script>
(function () {
    'use strict';

    var grid = document.getElementById('cc-cards-grid');
    if (!grid) return;

    var cards = Array.prototype.slice.call(grid.querySelectorAll('[data-cc-card]'));
    if (!cards.length) return;

    var goalBtns = Array.prototype.slice.call(document.querySelectorAll('[data-cc-goal]'));
    var ecoSelect = document.getElementById('cc-eco-select');
    var feeSelect = document.getElementById('cc-fee-select');
    var queryInput = document.getElementById('cc-query-input');
    var sortSelect = document.getElementById('cc-sort-select');
    var countEl = document.getElementById('cc-results-count');
    var resetBtn = document.getElementById('cc-reset-btn');
    var emptyEl = document.getElementById('cc-empty-state');
    var emptyResetBtn = document.getElementById('cc-empty-reset');

    var VALID_GOALS = ['all', 'best-value', 'rent-mortgage', 'hotel-cards', 'no-fee', 'transferable', 'lounges-status', 'dining-everyday'];
    var VALID_ECOS = ['all', 'chase', 'amex', 'bilt', 'marriott', 'hilton', 'hyatt', 'ihg', 'capital_one', 'citi'];
    var VALID_FEES = ['all', 'zero', 'under-100', 'premium'];
    var VALID_SORTS = ['rank', 'value-desc', 'net-asc', 'fee-asc', 'spend-asc'];

    var state = {
        goal: 'all',
        eco: 'all',
        fee: 'all',
        q: '',
        sort: 'rank'
    };

    function hydrateFromUrl() {
        try {
            var p = new URLSearchParams(window.location.search || '');
            var g = (p.get('goal') || '').trim().toLowerCase();
            var e = (p.get('eco') || '').trim().toLowerCase();
            var f = (p.get('fee') || '').trim().toLowerCase();
            var s = (p.get('sort') || '').trim().toLowerCase();
            var q = (p.get('q') || '').trim();
            if (VALID_GOALS.indexOf(g) !== -1) state.goal = g;
            if (VALID_ECOS.indexOf(e) !== -1) state.eco = e;
            if (VALID_FEES.indexOf(f) !== -1) state.fee = f;
            if (VALID_SORTS.indexOf(s) !== -1) state.sort = s;
            if (q) state.q = q;
        } catch (err) {}

        if (ecoSelect) ecoSelect.value = state.eco;
        if (feeSelect) feeSelect.value = state.fee;
        if (sortSelect) sortSelect.value = state.sort;
        if (queryInput) queryInput.value = state.q;
    }

    function syncUrl() {
        if (!window.history || !window.history.replaceState) return;
        try {
            var url = new URL(window.location.href);
            if (state.goal !== 'all') url.searchParams.set('goal', state.goal); else url.searchParams.delete('goal');
            if (state.eco !== 'all') url.searchParams.set('eco', state.eco); else url.searchParams.delete('eco');
            if (state.fee !== 'all') url.searchParams.set('fee', state.fee); else url.searchParams.delete('fee');
            if (state.sort !== 'rank') url.searchParams.set('sort', state.sort); else url.searchParams.delete('sort');
            if (state.q) url.searchParams.set('q', state.q); else url.searchParams.delete('q');
            window.history.replaceState({}, '', url.pathname + (url.search ? url.search : '') + url.hash);
        } catch (err) {}
    }

    function numAttr(el, name) {
        var v = parseFloat(el.getAttribute(name) || '0');
        return isNaN(v) ? 0 : v;
    }

    function apply(pushUrl) {
        goalBtns.forEach(function (btn) {
            var active = btn.getAttribute('data-cc-goal') === state.goal;
            btn.setAttribute('aria-pressed', active ? 'true' : 'false');
            btn.className = active
                ? 'px-3.5 py-1.5 rounded-full text-xs font-black border transition-all cursor-pointer shrink-0 inline-flex items-center gap-1.5 bg-funna-red text-white border-funna-red shadow-sm'
                : 'px-3.5 py-1.5 rounded-full text-xs font-black border transition-all cursor-pointer shrink-0 inline-flex items-center gap-1.5 bg-funna-cream text-funna-navy border-funna-navy/12 hover:border-funna-teal hover:text-funna-teal';
        });

        var qTokens = state.q.toLowerCase().split(/\s+/).filter(Boolean);

        var sorted = cards.slice().sort(function (a, b) {
            if (state.sort === 'value-desc') {
                return numAttr(b, 'data-value') - numAttr(a, 'data-value') || numAttr(a, 'data-rank') - numAttr(b, 'data-rank');
            }
            if (state.sort === 'net-asc') {
                return numAttr(a, 'data-net-fee') - numAttr(b, 'data-net-fee') || numAttr(b, 'data-value') - numAttr(a, 'data-value');
            }
            if (state.sort === 'fee-asc') {
                return numAttr(a, 'data-fee') - numAttr(b, 'data-fee') || numAttr(b, 'data-value') - numAttr(a, 'data-value');
            }
            if (state.sort === 'spend-asc') {
                return numAttr(a, 'data-spend') - numAttr(b, 'data-spend') || numAttr(b, 'data-value') - numAttr(a, 'data-value');
            }
            return numAttr(a, 'data-rank') - numAttr(b, 'data-rank');
        });

        var shownCount = 0;
        sorted.forEach(function (card) {
            grid.appendChild(card);
            var goals = (card.getAttribute('data-goals') || '').split(',');
            var eco = card.getAttribute('data-eco') || '';
            var feeNum = numAttr(card, 'data-fee');
            var blob = card.getAttribute('data-search') || '';

            var goalOk = (state.goal === 'all') || (goals.indexOf(state.goal) !== -1);
            var ecoOk = (state.eco === 'all') || (eco === state.eco);
            var feeOk = true;
            if (state.fee === 'zero') feeOk = (feeNum === 0);
            else if (state.fee === 'under-100') feeOk = (feeNum <= 150);
            else if (state.fee === 'premium') feeOk = (feeNum >= 250);

            var qOk = true;
            for (var i = 0; i < qTokens.length; i++) {
                if (blob.indexOf(qTokens[i]) === -1) {
                    qOk = false;
                    break;
                }
            }

            var match = goalOk && ecoOk && feeOk && qOk;
            card.classList.toggle('hidden', !match);
            if (match) shownCount++;
        });

        if (countEl) {
            countEl.textContent = 'Showing ' + shownCount + ' of ' + cards.length + ' verified offers';
        }
        var isFiltered = state.goal !== 'all' || state.eco !== 'all' || state.fee !== 'all' || state.q !== '' || state.sort !== 'rank';
        if (resetBtn) resetBtn.classList.toggle('hidden', !isFiltered);
        if (emptyEl) emptyEl.classList.toggle('hidden', shownCount > 0);
        grid.classList.toggle('hidden', shownCount === 0);

        if (pushUrl) syncUrl();
    }

    function resetAll() {
        state.goal = 'all';
        state.eco = 'all';
        state.fee = 'all';
        state.q = '';
        state.sort = 'rank';
        if (ecoSelect) ecoSelect.value = 'all';
        if (feeSelect) feeSelect.value = 'all';
        if (sortSelect) sortSelect.value = 'rank';
        if (queryInput) queryInput.value = '';
        apply(true);
    }

    goalBtns.forEach(function (btn) {
        btn.addEventListener('click', function () {
            state.goal = btn.getAttribute('data-cc-goal') || 'all';
            apply(true);
        });
    });
    Array.prototype.slice.call(document.querySelectorAll('[data-cc-jump-goal]')).forEach(function (el) {
        el.addEventListener('click', function () {
            var g = el.getAttribute('data-cc-jump-goal') || 'all';
            if (VALID_GOALS.indexOf(g) !== -1) {
                state.goal = g;
                state.eco = 'all';
                state.fee = 'all';
                state.q = '';
                if (ecoSelect) ecoSelect.value = 'all';
                if (feeSelect) feeSelect.value = 'all';
                if (queryInput) queryInput.value = '';
                apply(true);
            }
        });
    });
    if (ecoSelect) ecoSelect.addEventListener('change', function () { state.eco = ecoSelect.value || 'all'; apply(true); });
    if (feeSelect) feeSelect.addEventListener('change', function () { state.fee = feeSelect.value || 'all'; apply(true); });
    if (sortSelect) sortSelect.addEventListener('change', function () { state.sort = sortSelect.value || 'rank'; apply(true); });
    if (queryInput) queryInput.addEventListener('input', function () { state.q = (queryInput.value || '').trim(); apply(true); });
    if (resetBtn) resetBtn.addEventListener('click', resetAll);
    if (emptyResetBtn) emptyResetBtn.addEventListener('click', resetAll);

    function highlightHashTarget() {
        var h = (window.location.hash || '').replace(/^#/, '');
        if (!h) return;
        var target = document.getElementById(h);
        if (!target || !target.hasAttribute('data-cc-card')) return;
        if (target.classList.contains('hidden')) {
            resetAll();
        }
        target.classList.add('ring-2', 'ring-funna-red');
        window.setTimeout(function () {
            target.classList.remove('ring-2', 'ring-funna-red');
        }, 2600);
    }

    window.addEventListener('hashchange', highlightHashTarget);
    hydrateFromUrl();
    apply(false);
    highlightHashTarget();
})();
</script>

<?php get_footer(); ?>
