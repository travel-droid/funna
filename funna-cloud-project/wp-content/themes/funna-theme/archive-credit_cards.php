<?php get_header(); ?>

<main class="max-w-7xl mx-auto px-6 sm:px-8 lg:px-10 pt-24 md:pt-28 pb-12">
    <header class="mb-6 max-w-3xl reveal">
        <span class="eyebrow">Points Strategy</span>
        <h1 class="text-3xl md:text-5xl font-black text-funna-navy mb-2 font-heading leading-tight">
            Travel &amp; Hotel Rewards Cards
        </h1>
        <p class="text-gray-500 text-sm md:text-base leading-relaxed">
            Grounded comparisons of flagship transferable-points, everyday companion, and hotel cards to unlock high-value flights and luxury award stays.
        </p>
    </header>

    <?php
    $cards_q = new WP_Query(array(
        'post_type'      => 'credit_cards',
        'post_status'    => 'publish',
        'posts_per_page' => 50,
        'no_found_rows'  => true,
    ));

    $rank_order = array(
        'card_chase_sapphire_preferred' => 1,
        'card_chase_sapphire_reserve'   => 2,
        'card_amex_platinum'            => 3,
        'card_amex_gold'                => 4,
        'card_bilt_blue'                => 5,
        'card_hilton_honors_aspire'     => 6,
        'card_hilton_honors_amex'       => 7,
        'card_chase_freedom_unlimited'  => 8,
        'card_chase_freedom_flex'       => 9,
    );

    $active_cards = array();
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
            $sid = strtolower(trim((string) get_post_meta($cid, 'bq_sync_id', true)));
            $active_cards[] = array(
                'post' => $cp,
                'rank' => isset($rank_order[$sid]) ? $rank_order[$sid] : 99,
            );
        }
    }

    usort($active_cards, function ($a, $b) {
        if ($a['rank'] !== $b['rank']) {
            return $a['rank'] <=> $b['rank'];
        }
        return strcmp($a['post']->post_title, $b['post']->post_title);
    });
    ?>

    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5 md:gap-6">
        <?php
        $i = 1;
        if ( !empty($active_cards) ) :
            foreach ( $active_cards as $entry ) :
                $cid          = (int) $entry['post']->ID;
                $card_name    = get_post_meta($cid, 'card_name', true) ?: get_the_title($cid);
                $issuer       = get_post_meta($cid, 'issuer', true);
                $ecosystem    = get_post_meta($cid, 'points_ecosystem', true);
                $best_for     = get_post_meta($cid, 'best_for_tag', true) ?: 'Points Pick';
                $bonus        = get_post_meta($cid, 'current_bonus', true);
                $spend        = get_post_meta($cid, 'spend_requirement', true);
                $annual_fee   = get_post_meta($cid, 'annual_fee', true);
                $perk         = get_post_meta($cid, 'highlight_perk', true);
                $referral_url = trim((string) get_post_meta($cid, 'referral_url', true));
                $is_amex      = funna_is_amex_card($issuer, $card_name);
                $verified_str = funna_format_verified_date(get_post_meta($cid, 'last_verified_timestamp', true));
                $fee_label    = is_numeric($annual_fee) ? '$' . number_format((float) $annual_fee) . '/yr' : 'See Terms';
                $delay_class  = 'reveal-delay-' . (($i % 3 == 0) ? 3 : ($i % 3));
        ?>
            <article class="reveal <?php echo esc_attr($delay_class); ?> bg-white rounded-2xl border border-gray-100 shadow-sm hover:shadow-xl hover:shadow-funna-navy/10 transition-all duration-300 p-6 flex flex-col">
                <div class="flex items-center justify-between gap-2 mb-3">
                    <span class="inline-flex items-center gap-1 bg-funna-red text-white text-[10px] font-black uppercase tracking-wider px-3 py-1 rounded-full">
                        <i data-lucide="sparkles" class="w-3 h-3"></i>
                        <?php echo esc_html($best_for); ?>
                    </span>
                    <?php if (!empty($issuer)) : ?>
                        <span class="text-[10px] font-black uppercase tracking-widest text-funna-teal">
                            <?php echo esc_html($issuer); ?>
                        </span>
                    <?php endif; ?>
                </div>

                <h2 class="text-xl md:text-2xl font-black text-funna-navy font-heading leading-snug mb-1.5">
                    <?php echo esc_html($card_name); ?>
                </h2>
                <?php if (!empty($ecosystem)) : ?>
                    <p class="text-[11px] font-bold text-gray-400 uppercase tracking-wider mb-4"><?php echo esc_html($ecosystem); ?></p>
                <?php endif; ?>

                <div class="grid grid-cols-2 gap-2.5 mb-4">
                    <div class="bg-funna-cream/70 rounded-xl p-3 border border-funna-teal/15">
                        <span class="block text-[9px] font-black uppercase tracking-wider text-gray-400 mb-0.5">Welcome Offer</span>
                        <span class="text-xs font-black text-funna-navy block"><?php echo esc_html($bonus ?: 'See current offer'); ?></span>
                        <?php if (!empty($spend)) : ?>
                            <span class="text-[10px] text-gray-500 block mt-0.5 leading-tight"><?php echo esc_html($spend); ?></span>
                        <?php endif; ?>
                    </div>
                    <div class="bg-funna-cream/70 rounded-xl p-3 border border-gray-100 flex flex-col justify-center">
                        <span class="block text-[9px] font-black uppercase tracking-wider text-gray-400 mb-0.5">Annual Fee</span>
                        <span class="text-sm font-black text-funna-navy"><?php echo esc_html($fee_label); ?></span>
                    </div>
                </div>

                <?php if (!empty($perk)) : ?>
                    <p class="text-gray-600 text-xs md:text-sm leading-relaxed mb-4">
                        <?php echo esc_html($perk); ?>
                    </p>
                <?php endif; ?>

                <div class="mt-auto pt-3 border-t border-gray-100 space-y-2.5">
                    <?php if (!empty($verified_str)) : ?>
                        <p class="text-[10px] font-bold text-funna-teal flex items-center gap-1">
                            <i data-lucide="check-circle" class="w-3 h-3"></i>
                            <?php echo esc_html($verified_str); ?>
                        </p>
                    <?php endif; ?>

                    <a href="<?php echo esc_url($referral_url); ?>"
                       target="_blank"
                       rel="nofollow sponsored noopener"
                       data-ga-event="credit_card_cta_click"
                       data-card-name="<?php echo esc_attr($card_name); ?>"
                       data-page-type="credit_cards_archive"
                       class="inline-flex items-center justify-center w-full py-2.5 px-4 bg-funna-red text-white text-[10px] font-black tracking-brand rounded-full hover:bg-funna-navy transition-colors">
                        View Offer
                        <i data-lucide="arrow-up-right" class="w-3.5 h-3.5 ml-1.5"></i>
                    </a>
                    <p class="text-[10px] text-gray-400 text-center leading-tight">
                        <?php if ($is_amex) : ?>
                            Welcome offers vary and you may not be eligible for an offer.
                        <?php endif; ?>
                        Rates &amp; Fees &bull; Terms Apply. <a href="#footer-disclosure" class="underline text-funna-navy hover:text-funna-red">Advertiser Disclosure.</a>
                    </p>
                </div>
            </article>
        <?php
                $i++;
            endforeach;
        else :
        ?>
            <div class="col-span-full bg-white rounded-2xl p-8 text-center border border-gray-100 text-gray-500">
                Card guides are syncing soon. Reach us at <a href="mailto:travel@fun-na.com" class="text-funna-teal font-bold underline">travel@fun-na.com</a> for personalized recommendations.
            </div>
        <?php endif; ?>
    </div>
</main>

<?php get_footer(); ?>
