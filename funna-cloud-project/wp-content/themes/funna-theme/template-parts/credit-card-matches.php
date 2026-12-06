<?php
/**
 * Adaptive 1-to-Many Credit Card Recommendations Component
 *
 * Args:
 * - cards (array of WP_Post)
 * - context ('destination' | 'accommodation' | 'dining' | 'activity')
 * - layout ('grid' | 'stack')
 * - subject_name (string)
 */
$raw_cards    = isset($args['cards']) && is_array($args['cards']) ? array_values($args['cards']) : array();
$cards        = array_values(array_filter($raw_cards, function ($c) {
    if (!($c instanceof WP_Post)) {
        return false;
    }
    return funna_meta_bool($c->ID, 'is_active') && funna_is_external_referral_url(get_post_meta($c->ID, 'referral_url', true));
}));
$context      = isset($args['context']) ? (string) $args['context'] : 'destination';
$layout       = isset($args['layout']) && $args['layout'] === 'stack' ? 'stack' : 'grid';
$subject_name = isset($args['subject_name']) ? trim((string) $args['subject_name']) : '';

$count = count($cards);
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
foreach ($cards as $c) {
    $raw_ts = (string) get_post_meta($c->ID, 'last_verified_timestamp', true);
    $ts = $raw_ts !== '' ? strtotime($raw_ts) : false;
    if ($ts !== false && $ts > $latest_ts) {
        $latest_ts = $ts;
        $latest_verified = funna_format_verified_date($raw_ts);
    }
}

$toggle_id = function_exists('wp_unique_id') ? wp_unique_id('funna-cards-more-') : 'funna-cards-more-' . rand(100, 999);
$is_stack  = ($layout === 'stack');

if (!$is_stack) {
    if ($count === 1) {
        $grid_cls = 'grid grid-cols-1';
    } elseif ($count === 2) {
        $grid_cls = 'grid grid-cols-1 md:grid-cols-2 gap-4';
    } elseif ($count === 3) {
        $grid_cls = 'grid grid-cols-1 md:grid-cols-3 gap-4';
    } else {
        $grid_cls = 'grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4';
    }
}
?>
<section id="funna-best-card-box"
         data-nosnippet
         data-card-matches-count="<?php echo esc_attr($count); ?>"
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

    <div class="<?php echo $is_stack ? 'space-y-3' : esc_attr($grid_cls); ?>">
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
            $is_overflow  = ($is_stack && $idx >= 3);
            $is_single_grid = (!$is_stack && $count === 1);
        ?>
            <div <?php echo $is_overflow ? 'data-extra-card="' . esc_attr($toggle_id) . '"' : ''; ?>
                 class="<?php echo $is_overflow ? 'hidden ' : ''; ?>bg-funna-navy text-white rounded-2xl <?php echo $is_stack ? 'p-4' : 'p-5'; ?> shadow-md border border-white/10 flex flex-col <?php echo $is_single_grid ? 'md:flex-row md:items-center md:justify-between gap-5' : 'justify-between gap-3'; ?>">

                <div class="<?php echo $is_single_grid ? 'md:max-w-xl space-y-2.5' : 'space-y-2.5'; ?>">
                    <div class="flex flex-wrap items-center justify-between gap-2">
                        <span class="inline-flex items-center gap-1 bg-funna-red text-white text-[10px] font-black uppercase tracking-wider px-2.5 py-0.5 rounded-full">
                            <i data-lucide="sparkles" class="w-3 h-3"></i>
                            <?php echo esc_html($best_for); ?>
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
                        <?php echo $is_amex ? 'Welcome offers vary &bull; ' : ''; ?>Rates &amp; Fees &bull; Terms Apply
                    </p>
                </div>
            </div>
        <?php endforeach; ?>
    </div>

    <?php if ($is_stack && $count > 3) : ?>
        <button type="button"
                data-toggle-extra-cards="<?php echo esc_attr($toggle_id); ?>"
                data-total-count="<?php echo esc_attr($count); ?>"
                aria-expanded="false"
                class="w-full py-2 px-4 rounded-full border border-funna-navy/15 bg-funna-cream text-funna-navy text-xs font-black hover:border-funna-teal hover:text-funna-teal transition-colors cursor-pointer">
            Show all <?php echo esc_html($count); ?> matching cards
        </button>
    <?php endif; ?>

    <p class="text-[11px] text-funna-navy/60 <?php echo $is_stack ? 'text-center pt-1' : 'mt-4 pt-3 border-t border-funna-navy/10 flex flex-wrap items-center justify-between gap-2'; ?>">
        <span>Offers and eligibility are subject to issuer terms.</span>
        <a href="#footer-disclosure" class="underline font-bold text-funna-teal hover:text-funna-navy transition-colors">
            Advertiser Disclosure
        </a>
    </p>
</section>
