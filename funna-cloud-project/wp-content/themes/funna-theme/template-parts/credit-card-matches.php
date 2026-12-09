<?php
/**
 * Adaptive 2-to-3 High-Intent Credit Card Recommendations + $0-Fee Companion Toggle
 *
 * Args:
 * - cards (array of primary WP_Post, max 3)
 * - companion_cards (array of $0-fee companion WP_Post, max 2)
 * - context ('destination' | 'accommodation' | 'dining' | 'activity')
 * - layout ('grid' | 'stack')
 * - subject_name (string)
 */
$filter_valid_cards = function ($list) {
    if (!is_array($list)) {
        return array();
    }
    return array_values(array_filter($list, function ($c) {
        if (!($c instanceof WP_Post)) {
            return false;
        }
        return funna_meta_bool($c->ID, 'is_active') && funna_is_external_referral_url(get_post_meta($c->ID, 'referral_url', true));
    }));
};

$cards           = array_slice($filter_valid_cards($args['cards'] ?? array()), 0, 3);
$companion_cards = array_slice($filter_valid_cards($args['companion_cards'] ?? array()), 0, 2);
$context         = isset($args['context']) ? (string) $args['context'] : 'destination';
$layout          = isset($args['layout']) && $args['layout'] === 'stack' ? 'stack' : 'grid';
$subject_name    = isset($args['subject_name']) ? trim((string) $args['subject_name']) : '';

$count           = count($cards);
$companion_count = count($companion_cards);
if ($count === 0) {
    return;
}

$noun = ($count === 1) ? 'Best Card' : 'Best Cards';
if ($context === 'accommodation') {
    $heading = $subject_name !== '' ? "{$noun} for This Stay" : "{$noun} for Award Stays";
    $eyebrow = 'Maximize Hotel Points';
} elseif ($context === 'dining') {
    $heading = $subject_name !== '' ? "{$noun} for Dining Here" : "{$noun} for Dining Rewards";
    $eyebrow = 'Earn More on Every Table';
} elseif ($context === 'activity') {
    $heading = $subject_name !== '' ? "{$noun} for Booking Experiences" : "{$noun} for Travel & Experiences";
    $eyebrow = 'Travel Spend Strategy';
} else {
    $heading = $subject_name !== '' ? "{$noun} for {$subject_name}" : "{$noun} for This Trip";
    $eyebrow = 'Points & Card Strategy';
}

// Find newest verified timestamp across matched cards for the shared badge
$latest_verified = '';
$latest_ts = 0;
foreach (array_merge($cards, $companion_cards) as $c) {
    $raw_ts = (string) get_post_meta($c->ID, 'last_verified_timestamp', true);
    $ts = $raw_ts !== '' ? strtotime($raw_ts) : false;
    if ($ts !== false && $ts > $latest_ts) {
        $latest_ts = $ts;
        $latest_verified = funna_format_verified_date($raw_ts);
    }
}

$is_stack = ($layout === 'stack');
$grid_cls = 'grid grid-cols-1';
if (!$is_stack) {
    if ($count === 2) {
        $grid_cls = 'grid grid-cols-1 md:grid-cols-2 gap-4';
    } elseif ($count >= 3) {
        $grid_cls = 'grid grid-cols-1 md:grid-cols-3 gap-4';
    }
}
?>
<section id="funna-best-card-box"
         data-nosnippet
         data-card-matches-count="<?php echo esc_attr($count); ?>"
         data-companion-cards-count="<?php echo esc_attr($companion_count); ?>"
         data-card-matches-layout="<?php echo esc_attr($layout); ?>"
         class="scroll-mt-28 <?php echo $is_stack ? 'space-y-3' : 'bg-white rounded-2xl border border-funna-navy/10 p-5 md:p-7 shadow-sm'; ?> reveal">

    <div class="flex flex-wrap items-end justify-between gap-2 <?php echo $is_stack ? 'mb-1' : 'mb-5'; ?>">
        <div>
            <span class="block text-[10px] font-black uppercase tracking-[0.18em] text-funna-teal mb-1">
                <?php echo esc_html($eyebrow); ?>
            </span>
            <h3 class="<?php echo $is_stack ? 'text-xl font-black text-funna-navy' : 'text-2xl md:text-3xl font-black text-funna-navy'; ?> font-heading leading-tight">
                <?php echo esc_html($heading); ?>
            </h3>
        </div>
        <?php if ($latest_verified !== '') : ?>
            <span class="inline-flex items-center gap-1.5 text-[10px] font-bold text-funna-navy/65 bg-funna-cream px-2.5 py-1 rounded-full border border-funna-navy/10">
                <i data-lucide="check-circle" class="w-3 h-3 text-funna-teal flex-shrink-0"></i>
                <?php echo esc_html($latest_verified); ?>
            </span>
        <?php endif; ?>
    </div>

    <div data-primary-card-matches class="<?php echo $is_stack ? 'space-y-3' : esc_attr($grid_cls); ?>">
        <?php foreach ($cards as $idx => $card) :
            $cid          = $card->ID;
            $card_name    = get_post_meta($cid, 'card_name', true) ?: get_the_title($cid);
            $issuer       = get_post_meta($cid, 'issuer', true);
            $best_for     = get_post_meta($cid, 'best_for_tag', true) ?: 'Top Points Pick';
            $bonus        = get_post_meta($cid, 'current_bonus', true);
            $spend        = get_post_meta($cid, 'spend_requirement', true);
            $annual_fee   = get_post_meta($cid, 'annual_fee', true);
            $perk         = get_post_meta($cid, 'highlight_perk', true);
            $referral_url = trim((string) get_post_meta($cid, 'referral_url', true));
            $is_amex      = funna_is_amex_card($issuer, $card_name);
            $fee_label    = is_numeric($annual_fee) ? '$' . number_format((float) $annual_fee) . '/yr' : 'See Terms';
            $is_single_grid = (!$is_stack && $count === 1);
        ?>
            <div data-primary-card-item
                 class="bg-funna-navy text-white rounded-2xl <?php echo $is_stack ? 'p-4' : 'p-5'; ?> shadow-md border border-white/10 flex flex-col <?php echo $is_single_grid ? 'md:flex-row md:items-center md:justify-between gap-5' : 'justify-between gap-3'; ?>">

                <div class="<?php echo $is_single_grid ? 'md:max-w-xl space-y-2.5' : 'space-y-2.5'; ?>">
                    <div class="flex flex-wrap items-center justify-between gap-2">
                        <span class="inline-flex items-center gap-1 <?php echo $idx === 0 ? 'bg-funna-red text-white' : 'bg-white/15 text-white'; ?> text-[10px] font-black uppercase tracking-wider px-2.5 py-0.5 rounded-full">
                            <i data-lucide="sparkles" class="w-3 h-3 text-funna-teal"></i>
                            <?php echo esc_html($idx === 0 ? '#1 Match • ' . $best_for : $best_for); ?>
                        </span>
                        <?php if (!empty($issuer)) : ?>
                            <span class="text-[10px] font-black uppercase tracking-widest text-funna-teal">
                                <?php echo esc_html($issuer); ?>
                            </span>
                        <?php endif; ?>
                    </div>

                    <h4 class="font-black <?php echo $is_stack ? 'text-lg' : 'text-xl'; ?> text-white font-heading leading-snug">
                        <?php echo esc_html($card_name); ?>
                    </h4>

                    <div class="grid grid-cols-2 gap-2">
                        <?php if (!empty($bonus)) : ?>
                            <div class="bg-white/10 rounded-xl p-2.5 border border-white/10">
                                <span class="block text-[9px] font-black uppercase tracking-wider text-funna-teal mb-0.5">Welcome Offer</span>
                                <span class="text-xs font-black text-white leading-snug block"><?php echo esc_html($bonus); ?></span>
                                <?php if (!empty($spend)) : ?>
                                    <span class="text-[10px] text-white/70 block mt-0.5 leading-tight"><?php echo esc_html($spend); ?></span>
                                <?php endif; ?>
                            </div>
                        <?php endif; ?>

                        <div class="bg-white/10 rounded-xl p-2.5 border border-white/10 flex flex-col justify-center">
                            <span class="block text-[9px] font-black uppercase tracking-wider text-white/60 mb-0.5">Annual Fee</span>
                            <span class="text-sm font-black text-white"><?php echo esc_html($fee_label); ?></span>
                        </div>
                    </div>

                    <?php if (!empty($perk)) : ?>
                        <p class="text-white/85 text-xs leading-relaxed">
                            <?php echo esc_html($perk); ?>
                        </p>
                    <?php endif; ?>
                </div>

                <div class="<?php echo $is_single_grid ? 'md:w-56 shrink-0 flex flex-col items-stretch justify-center' : 'mt-auto pt-1'; ?>">
                    <a href="<?php echo esc_url($referral_url); ?>"
                       target="_blank"
                       rel="nofollow sponsored noopener"
                       data-ga-event="credit_card_cta_click"
                       data-card-name="<?php echo esc_attr($card_name); ?>"
                       data-page-type="<?php echo esc_attr($context); ?>"
                       class="inline-flex items-center justify-center w-full bg-funna-red text-white py-2.5 px-4 rounded-full font-black text-[10px] tracking-brand hover:bg-white hover:text-funna-navy transition-all shadow-md">
                        View Offer
                        <i data-lucide="arrow-right" class="w-3.5 h-3.5 ml-1.5"></i>
                    </a>
                    <p class="text-[10px] text-white/60 text-center mt-1.5 leading-tight">
                        <?php echo $is_amex ? 'Welcome offers vary and you may not be eligible for an offer &bull; ' : ''; ?>Rates &amp; Fees &bull; Terms Apply
                    </p>
                </div>
            </div>
        <?php endforeach; ?>
    </div>

    <?php if ($companion_count > 0) :
        $companion_label = ($companion_count === 1)
            ? 'Show 1 no-annual-fee companion card'
            : 'Show ' . $companion_count . ' no-annual-fee companion cards';
        $comp_grid_cls = (!$is_stack && $companion_count === 2) ? 'grid grid-cols-1 md:grid-cols-2 gap-3' : 'space-y-3';
    ?>
        <details data-companion-cards
                 class="group <?php echo $is_stack ? 'mt-2.5' : 'mt-4'; ?> rounded-2xl border border-funna-navy/15 bg-funna-cream/75 overflow-hidden">
            <summary class="flex items-center justify-between gap-2 px-4 py-2.5 cursor-pointer list-none select-none text-xs font-black text-funna-navy hover:text-funna-teal transition-colors">
                <span class="inline-flex items-center gap-2">
                    <span class="px-2 py-0.5 rounded-full bg-funna-teal/20 border border-funna-teal/40 text-funna-navy text-[10px] font-black uppercase tracking-wider">$0/yr</span>
                    <span><?php echo esc_html($companion_label); ?></span>
                </span>
                <i data-lucide="chevron-down" class="w-4 h-4 text-funna-teal shrink-0 transition-transform duration-200 group-open:rotate-180"></i>
            </summary>

            <div class="px-3.5 pb-3.5 pt-1 <?php echo esc_attr($comp_grid_cls); ?>">
                <?php foreach ($companion_cards as $cc) :
                    $cc_id        = $cc->ID;
                    $cc_name      = get_post_meta($cc_id, 'card_name', true) ?: get_the_title($cc_id);
                    $cc_issuer    = get_post_meta($cc_id, 'issuer', true);
                    $cc_best      = get_post_meta($cc_id, 'best_for_tag', true) ?: '$0-Fee Companion';
                    $cc_bonus     = get_post_meta($cc_id, 'current_bonus', true);
                    $cc_spend     = get_post_meta($cc_id, 'spend_requirement', true);
                    $cc_fee       = get_post_meta($cc_id, 'annual_fee', true);
                    $cc_perk      = get_post_meta($cc_id, 'highlight_perk', true);
                    $cc_ref       = trim((string) get_post_meta($cc_id, 'referral_url', true));
                    $cc_is_amex   = funna_is_amex_card($cc_issuer, $cc_name);
                    $cc_fee_label = is_numeric($cc_fee) ? '$' . number_format((float) $cc_fee) . '/yr' : '$0/yr';
                ?>
                    <div data-companion-card-item
                         class="bg-white rounded-xl p-3.5 border border-funna-navy/10 shadow-sm flex flex-col justify-between gap-2.5">
                        <div class="space-y-1.5">
                            <div class="flex flex-wrap items-center justify-between gap-1.5">
                                <span class="text-[9px] font-black uppercase tracking-wider px-2 py-0.5 rounded-full bg-funna-cream text-funna-navy border border-funna-navy/10">
                                    <?php echo esc_html($cc_best); ?>
                                </span>
                                <span class="text-[10px] font-black text-funna-teal"><?php echo esc_html($cc_fee_label); ?></span>
                            </div>

                            <h4 class="text-sm sm:text-base font-black text-funna-navy font-heading leading-snug">
                                <?php echo esc_html($cc_name); ?>
                            </h4>

                            <?php if (!empty($cc_bonus)) : ?>
                                <p class="text-xs font-extrabold text-funna-navy">
                                    <?php echo esc_html($cc_bonus); ?>
                                    <?php if (!empty($cc_spend)) : ?>
                                        <span class="font-semibold text-gray-500">&bull; <?php echo esc_html($cc_spend); ?></span>
                                    <?php endif; ?>
                                </p>
                            <?php endif; ?>

                            <?php if (!empty($cc_perk)) : ?>
                                <p class="text-[11px] text-gray-600 leading-relaxed line-clamp-2">
                                    <?php echo esc_html($cc_perk); ?>
                                </p>
                            <?php endif; ?>
                        </div>

                        <div class="pt-1">
                            <a href="<?php echo esc_url($cc_ref); ?>"
                               target="_blank"
                               rel="nofollow sponsored noopener"
                               data-ga-event="credit_card_cta_click"
                               data-card-name="<?php echo esc_attr($cc_name); ?>"
                               data-page-type="<?php echo esc_attr($context); ?>"
                               class="inline-flex items-center justify-center w-full bg-funna-navy text-white py-2 px-3.5 rounded-full font-black text-[10px] tracking-brand hover:bg-funna-red transition-colors">
                                View $0-Fee Offer
                                <i data-lucide="arrow-right" class="w-3 h-3 ml-1.5"></i>
                            </a>
                            <p class="text-[9px] text-gray-400 text-center mt-1 leading-tight">
                                <?php echo $cc_is_amex ? 'Welcome offers vary and you may not be eligible for an offer &bull; ' : ''; ?>Rates &amp; Fees &bull; Terms Apply
                            </p>
                        </div>
                    </div>
                <?php endforeach; ?>
            </div>
        </details>
    <?php endif; ?>

    <p class="text-[11px] text-funna-navy/60 <?php echo $is_stack ? 'text-center pt-1' : 'mt-4 pt-3 border-t border-funna-navy/10 flex flex-wrap items-center justify-between gap-2'; ?>">
        <span>Offers and eligibility are subject to issuer terms.</span>
        <a href="#footer-disclosure" class="underline font-bold text-funna-teal hover:text-funna-navy transition-colors">
            Advertiser Disclosure
        </a>
    </p>
</section>
