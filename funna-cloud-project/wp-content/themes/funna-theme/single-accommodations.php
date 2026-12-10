<?php get_header(); ?>

<?php if ( have_posts() ) : while ( have_posts() ) : the_post();
    $pid = get_the_ID();
    $hero_url = funna_image_or_fallback(
        get_post_meta($pid, 'hero_image_url', true),
        'https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=1600&q=80'
    );
    $city             = get_post_meta($pid, 'city', true);
    $loyalty_slug_raw = strtolower(trim((string) get_post_meta($pid, 'loyalty_program_slug', true)));
    $loyalty          = funna_format_slug($loyalty_slug_raw);
    $tier             = get_post_meta($pid, 'category_tier', true);
    $points_low       = get_post_meta($pid, 'points_cost_low', true);
    $points_high      = get_post_meta($pid, 'points_cost_high', true);
    $cash_low         = get_post_meta($pid, 'cash_rate_low', true);
    $cash_high        = get_post_meta($pid, 'cash_rate_high', true);
    $resort_fee       = get_post_meta($pid, 'resort_fee_cash', true);
    $perks            = get_post_meta($pid, 'elite_status_perks', true);
    $vibe             = get_post_meta($pid, 'content_intro_vibe', true);
    $room_rec         = trim((string) get_post_meta($pid, 'content_room_recommendation', true));
    $pros_cons        = trim((string) get_post_meta($pid, 'content_pros_cons', true));
    $on_prop_dining   = trim((string) get_post_meta($pid, 'on_property_dining', true));
    $amenities_raw    = get_post_meta($pid, 'amenity_highlights', true);
    $amenities_list   = is_array($amenities_raw)
        ? array_values(array_filter(array_map('trim', array_map('strval', $amenities_raw))))
        : array();
    $verified_str     = funna_format_verified_date(get_post_meta($pid, 'last_verified_timestamp', true));

    $has_lounge  = funna_meta_bool($pid, 'has_club_lounge');
    $has_spa     = funna_meta_bool($pid, 'has_dedicated_spa');
    $waives_fees = funna_meta_bool($pid, 'waives_resort_fees_on_award');

    $pts_low_num    = is_numeric($points_low) ? (float) $points_low : 0;
    $cash_low_num   = is_numeric($cash_low) ? (float) $cash_low : 0;
    $pts_high_num   = (is_numeric($points_high) && (float) $points_high > 0) ? (float) $points_high : $pts_low_num;
    $cash_high_num  = (is_numeric($cash_high) && (float) $cash_high > 0) ? (float) $cash_high : $cash_low_num;
    $resort_fee_num = (is_numeric($resort_fee) && (float) $resort_fee > 0) ? (float) $resort_fee : 0;
    $is_independent = ($loyalty_slug_raw === 'independent-cash' || $loyalty_slug_raw === 'independent-luxury' || $pts_low_num <= 0);
    $show_calc      = (!$is_independent && $pts_low_num > 0 && $cash_low_num > 0);

    $cash_booking_url = funna_build_stay22_booking_url($pid, 'stay');
?>

<main class="bg-funna-cream/30">
<article>
    <section class="relative min-h-[44vh] md:min-h-[52vh] flex items-end pt-28 md:pt-32 pb-10 md:pb-12 px-6 lg:px-10 bg-funna-navy overflow-hidden">
        <div class="absolute inset-0 z-0 pointer-events-none">
            <img <?php echo funna_responsive_image_attrs($hero_url, 'hero'); ?>
                 alt="<?php echo esc_attr(get_the_title()); ?>"
                 class="absolute inset-0 w-full h-full object-cover opacity-80">
            <div class="absolute inset-0 bg-gradient-to-t from-funna-navy via-funna-navy/45 to-transparent pointer-events-none"></div>
        </div>

        <div class="relative z-10 max-w-7xl mx-auto w-full">
            <div class="max-w-4xl reveal">
                <?php funna_render_geo_breadcrumbs($pid, 'Stays', 'accommodations', true); ?>
                <?php if ($is_independent) : ?>
                    <span class="inline-block bg-funna-navy text-white font-black uppercase tracking-[0.18em] text-[11px] px-3.5 py-1 rounded-full border border-white/20 mb-2.5">
                        Boutique / Cash &amp; Portal Stay
                    </span>
                <?php else :
                    $tier_label = '';
                    if (!empty($tier)) {
                        $tier_label = (stripos($tier, 'category') === 0) ? $tier : 'Category ' . $tier;
                    }
                    $eyebrow_bits = array_filter(array($tier_label, $loyalty));
                    if (!empty($eyebrow_bits)) : ?>
                        <span class="inline-block bg-funna-navy/75 backdrop-blur-sm text-funna-teal font-black uppercase tracking-[0.18em] text-[11px] px-3 py-1 rounded-full border border-white/15 mb-2.5">
                            <?php echo esc_html(implode(' • ', $eyebrow_bits)); ?>
                        </span>
                    <?php endif;
                endif; ?>

                <h1 class="text-4xl sm:text-5xl md:text-6xl font-black text-white mb-4 leading-tight drop-shadow-md font-heading">
                    <?php the_title(); ?>
                </h1>

                <div class="flex flex-wrap gap-2.5 text-xs md:text-sm font-bold text-white/95">
                    <?php if (!empty($city)) : ?>
                        <span class="flex items-center gap-1.5 bg-white/10 backdrop-blur-md px-4 py-1.5 rounded-full border border-white/20">
                            <i data-lucide="map-pin" class="w-4 h-4 text-funna-red"></i>
                            <?php echo esc_html($city); ?>
                        </span>
                    <?php endif; ?>
                    <?php if ($is_independent) : ?>
                        <span class="flex items-center gap-1.5 bg-funna-navy/85 backdrop-blur-md px-4 py-1.5 rounded-full border border-white/20 text-white">
                            <i data-lucide="credit-card" class="w-4 h-4 text-funna-teal"></i>
                            Cash &amp; Portal Eligible
                        </span>
                    <?php elseif (!empty($loyalty)) : ?>
                        <span class="flex items-center gap-1.5 bg-white/10 backdrop-blur-md px-4 py-1.5 rounded-full border border-white/20">
                            <i data-lucide="star" class="w-4 h-4 text-funna-teal"></i>
                            <?php echo esc_html($loyalty); ?> Reward
                        </span>
                    <?php endif; ?>
                    <?php echo funna_render_save_button($pid, 'hero'); ?>
                    <?php if (function_exists('funna_render_compare_button')) : ?>
                        <?php echo funna_render_compare_button($pid, 'hero'); ?>
                    <?php endif; ?>
                </div>

                <?php funna_render_editorial_byline($pid, true); ?>
            </div>
        </div>
        <?php funna_render_photo_credit($pid); ?>
    </section>

    <div class="max-w-7xl mx-auto px-6 lg:px-10 py-10 md:py-12 grid grid-cols-1 lg:grid-cols-12 gap-8">
        <div class="lg:col-span-8 space-y-6">

            <div class="bg-white rounded-2xl border border-gray-100 p-6 md:p-7 shadow-sm reveal">
                <h2 class="text-2xl md:text-3xl font-black text-funna-navy border-b-2 border-funna-teal inline-block pb-1 mb-4 font-heading">
                    The Property Vibe
                </h2>
                <div class="text-gray-600 text-base md:text-lg leading-relaxed border-l-4 border-funna-teal/30 pl-5 space-y-4">
                    <?php echo wpautop(wp_kses_post($vibe)); ?>
                </div>
                <?php if (!empty($amenities_list)) : ?>
                    <div class="mt-5 pt-4 border-t border-gray-100">
                        <span class="block text-[10px] font-black uppercase tracking-[0.18em] text-funna-navy/60 mb-2.5">
                            Standout Amenities
                        </span>
                        <div class="flex flex-wrap gap-2">
                            <?php foreach ($amenities_list as $am_item) : ?>
                                <span class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-funna-cream border border-funna-teal/25 text-xs font-bold text-funna-navy">
                                    <i data-lucide="sparkles" class="w-3.5 h-3.5 text-funna-teal shrink-0"></i>
                                    <?php echo esc_html($am_item); ?>
                                </span>
                            <?php endforeach; ?>
                        </div>
                    </div>
                <?php endif; ?>
            </div>

            <div class="bg-funna-teal/10 border-l-8 border-funna-navy rounded-r-2xl p-6 md:p-8 shadow-sm relative overflow-hidden reveal">
                <div class="absolute right-4 top-4 opacity-10">
                    <i data-lucide="credit-card" class="w-24 h-24 text-funna-navy"></i>
                </div>

                <div class="relative z-10">
                    <div class="flex flex-wrap items-center justify-between gap-2 mb-4">
                        <h3 class="text-2xl font-black text-funna-navy flex items-center gap-2.5 font-heading">
                            <i data-lucide="<?php echo $is_independent ? 'wallet' : 'zap'; ?>" class="w-5 h-5 text-funna-teal"></i>
                            <?php echo $is_independent ? 'Cash &amp; Portal Rates' : 'Points &amp; Redemptions'; ?>
                        </h3>
                        <?php if (!empty($verified_str)) : ?>
                            <span class="inline-flex items-center gap-1.5 text-[11px] font-bold text-funna-navy/75 bg-white/80 px-3 py-1 rounded-full border border-funna-teal/25">
                                <i data-lucide="check-circle" class="w-3.5 h-3.5 text-funna-teal"></i>
                                <?php echo esc_html($verified_str); ?>
                            </span>
                        <?php endif; ?>
                    </div>

                    <?php if ($is_independent) : ?>
                        <div class="grid grid-cols-1 sm:grid-cols-2 gap-4 text-gray-700">
                            <div class="bg-white/85 p-4 rounded-xl border border-funna-navy/15">
                                <p class="text-[10px] uppercase tracking-wider font-black text-gray-400 mb-1">Booking Type</p>
                                <p class="text-lg md:text-xl font-black text-funna-navy">Boutique / Cash &amp; Portal Stay</p>
                            </div>
                            <?php if ($cash_low_num > 0) : ?>
                                <div class="bg-white/85 p-4 rounded-xl border border-gray-100">
                                    <p class="text-[10px] uppercase tracking-wider font-black text-gray-400 mb-1">Typical Cash Rate</p>
                                    <p class="text-lg md:text-xl font-black text-gray-700">
                                        <?php
                                        if ($cash_high_num > $cash_low_num) {
                                            echo esc_html('$' . number_format($cash_low_num) . ' – $' . number_format($cash_high_num) . ' / night');
                                        } else {
                                            echo esc_html('From $' . number_format($cash_low_num) . ' / night');
                                        }
                                        ?>
                                    </p>
                                </div>
                            <?php endif; ?>
                        </div>
                        <p class="mt-4 text-xs md:text-sm font-semibold text-funna-navy/85">
                            Book with cash or through a credit card travel portal like Amex FHR / Chase Travel to earn or redeem points.
                        </p>
                    <?php else : ?>
                        <div class="grid grid-cols-1 sm:grid-cols-3 gap-4 text-gray-700">
                            <div class="bg-white/80 p-4 rounded-xl border border-funna-teal/20">
                                <p class="text-[10px] uppercase tracking-wider font-black text-gray-400 mb-1">Standard Award Rate</p>
                                <p class="text-lg md:text-xl font-black text-funna-navy">
                                    <?php
                                    if ($pts_low_num > 0 && $pts_high_num > $pts_low_num) {
                                        echo esc_html(number_format($pts_low_num) . ' – ' . number_format($pts_high_num) . ' pts');
                                    } elseif ($pts_low_num > 0) {
                                        echo esc_html(number_format($pts_low_num) . ' pts');
                                    } else {
                                        echo 'Standard Award';
                                    }
                                    ?>
                                </p>
                            </div>

                            <?php if ($cash_low_num > 0) : ?>
                                <div class="bg-white/80 p-4 rounded-xl border border-gray-100">
                                    <p class="text-[10px] uppercase tracking-wider font-black text-gray-400 mb-1">Typical Cash Rate</p>
                                    <p class="text-lg md:text-xl font-black text-gray-700">
                                        <?php
                                        if ($cash_high_num > $cash_low_num) {
                                            echo esc_html('$' . number_format($cash_low_num) . ' – $' . number_format($cash_high_num));
                                        } else {
                                            echo esc_html('From $' . number_format($cash_low_num));
                                        }
                                        ?>
                                    </p>
                                </div>
                            <?php endif; ?>

                            <?php if ($waives_fees) : ?>
                                <div class="bg-white/80 p-4 rounded-xl border border-funna-teal/20 flex items-center gap-3">
                                    <i data-lucide="check-circle" class="text-funna-teal w-6 h-6 flex-shrink-0"></i>
                                    <p class="text-xs md:text-sm font-bold text-funna-navy">Resort Fees Waived on Award Stays</p>
                                </div>
                            <?php endif; ?>
                        </div>
                    <?php endif; ?>
                </div>
            </div>

            <div class="bg-white border border-funna-navy/20 rounded-2xl p-6 md:p-8 shadow-sm relative reveal">
                <div class="inline-block bg-funna-red text-white px-4 py-1 rounded-full text-[10px] font-black uppercase tracking-widest mb-3">
                    Elite Member Benefits
                </div>

                <h3 class="text-xl md:text-2xl font-black text-funna-navy mb-4 flex items-center gap-2.5 font-heading">
                    <i data-lucide="shield-check" class="text-funna-red w-6 h-6"></i>
                    What to Expect with Status
                </h3>

                <div class="bg-funna-cream/50 rounded-xl p-5 mb-5 text-gray-700 text-sm md:text-base leading-relaxed border border-funna-teal/15 space-y-3">
                    <?php echo wpautop(wp_kses_post($perks)); ?>
                </div>

                <div class="flex flex-wrap gap-5 pt-2">
                    <?php if ($has_lounge) : ?>
                        <div class="flex items-center gap-2 text-xs md:text-sm font-bold text-funna-navy">
                            <i data-lucide="coffee" class="text-funna-teal w-4 h-4"></i> Club Lounge
                        </div>
                    <?php endif; ?>
                    <?php if ($has_spa) : ?>
                        <div class="flex items-center gap-2 text-xs md:text-sm font-bold text-funna-navy">
                            <i data-lucide="flower-2" class="text-funna-teal w-4 h-4"></i> Full Spa
                        </div>
                    <?php endif; ?>
                    <div class="flex items-center gap-2 text-xs md:text-sm font-bold text-funna-navy">
                        <i data-lucide="utensils" class="text-funna-teal w-4 h-4"></i> Property Dining
                    </div>
                </div>
            </div>

            <?php if ($room_rec !== '' || $pros_cons !== '' || $on_prop_dining !== '') : ?>
                <div class="bg-white rounded-2xl border border-gray-100 p-6 md:p-7 shadow-sm reveal space-y-5">
                    <div>
                        <span class="eyebrow !mb-0.5">Insider Property Playbook</span>
                        <h3 class="text-xl md:text-2xl font-black text-funna-navy font-heading">
                            Room Strategy, Dining &amp; Honest Verdict
                        </h3>
                    </div>

                    <?php if ($room_rec !== '') : ?>
                        <div class="bg-funna-cream/60 rounded-xl p-4 md:p-5 border border-funna-navy/10">
                            <h4 class="text-xs font-black uppercase tracking-[0.16em] text-funna-navy flex items-center gap-2 mb-2">
                                <i data-lucide="bed-double" class="w-4 h-4 text-funna-teal"></i>
                                Which Room to Book
                            </h4>
                            <div class="text-gray-700 text-sm md:text-base leading-relaxed space-y-2.5">
                                <?php echo wpautop(wp_kses_post($room_rec)); ?>
                            </div>
                        </div>
                    <?php endif; ?>

                    <?php if ($on_prop_dining !== '') : ?>
                        <div class="bg-funna-cream/40 rounded-xl p-4 md:p-5 border border-funna-teal/20">
                            <h4 class="text-xs font-black uppercase tracking-[0.16em] text-funna-navy flex items-center gap-2 mb-2">
                                <i data-lucide="utensils" class="w-4 h-4 text-funna-red"></i>
                                On-Property Dining &amp; Drinks
                            </h4>
                            <div class="text-gray-700 text-sm md:text-base leading-relaxed space-y-2.5">
                                <?php echo wpautop(wp_kses_post($on_prop_dining)); ?>
                            </div>
                        </div>
                    <?php endif; ?>

                    <?php if ($pros_cons !== '') : ?>
                        <div class="bg-funna-navy/5 rounded-xl p-4 md:p-5 border border-funna-navy/15">
                            <h4 class="text-xs font-black uppercase tracking-[0.16em] text-funna-navy flex items-center gap-2 mb-2">
                                <i data-lucide="scale" class="w-4 h-4 text-funna-teal"></i>
                                Pros &amp; Tradeoffs
                            </h4>
                            <div class="text-gray-700 text-sm md:text-base leading-relaxed space-y-2.5">
                                <?php echo wpautop(wp_kses_post($pros_cons)); ?>
                            </div>
                        </div>
                    <?php endif; ?>
                </div>
            <?php endif; ?>

            <?php
            get_template_part('template-parts/gear-carousel', null, array(
                'post_id'      => $pid,
                'context'      => 'accommodation',
                'subject_name' => trim(preg_replace('/\s*[:|–—].*$/u', '', wp_strip_all_tags(get_the_title($pid)))),
            ));
            ?>

            <?php funna_render_faq_section($pid, 'Property FAQs'); ?>

        </div>

        <aside class="lg:col-span-4" aria-label="Points estimator and top card pick">
            <div class="lg:sticky lg:top-24 space-y-4">
                <?php if ($show_calc) :
                    $default_nights     = 3;
                    $default_balance    = 60000;
                    $pts_std_num        = (int) round(($pts_low_num + $pts_high_num) / 2);
                    $cash_std_num       = (int) round(($cash_low_num + $cash_high_num) / 2);
                    $init_total_pts     = $pts_std_num * $default_nights;
                    $init_fee_total     = $resort_fee_num * $default_nights;
                    $init_cash_avoided  = ($cash_std_num * $default_nights) + ($waives_fees ? $init_fee_total : 0);
                    $init_cpp           = ($init_cash_avoided / $init_total_pts) * 100;
                    $init_covered       = (int) floor($default_balance / $pts_std_num);
                    $init_gap           = max(0, (int) ceil($init_total_pts - $default_balance));
                    if ($init_cpp >= 2.0) {
                        $init_cpp_label = 'High Value Redemption';
                        $init_cpp_class = 'bg-funna-teal/15 text-funna-navy border-funna-teal/30';
                    } elseif ($init_cpp >= 1.2) {
                        $init_cpp_label = 'Solid Points Value';
                        $init_cpp_class = 'bg-amber-100/80 text-funna-navy border-amber-300/60';
                    } else {
                        $init_cpp_label = 'Consider Paying Cash';
                        $init_cpp_class = 'bg-gray-100 text-gray-600 border-gray-200';
                    }
                    $loyalty_slug_raw = strtolower(trim((string) get_post_meta($pid, 'loyalty_program_slug', true)));
                    if ($loyalty_slug_raw === 'world-of-hyatt') {
                        $chart_note = 'World of Hyatt 3-tier award chart (Off-Peak / Standard / Peak)';
                    } elseif ($loyalty_slug_raw === 'wyndham-rewards') {
                        $chart_note = 'Wyndham Rewards fixed 3-tier chart (7.5k / 15k / 30k)';
                    } elseif ($loyalty_slug_raw === 'accor-live-limitless') {
                        $chart_note = 'Accor ALL fixed-value redemption (2,000 pts = €40)';
                    } elseif ($loyalty_slug_raw === 'independent-luxury') {
                        $chart_note = 'Card portal estimate (~1.0–1.25¢/pt via FHR / Chase Travel)';
                    } else {
                        $chart_note = 'Dynamic award pricing (typical low / standard / peak range)';
                    }
                ?>
                    <section data-points-calc
                             data-points-low="<?php echo esc_attr($pts_low_num); ?>"
                             data-points-standard="<?php echo esc_attr($pts_std_num); ?>"
                             data-points-high="<?php echo esc_attr($pts_high_num); ?>"
                             data-cash-low="<?php echo esc_attr($cash_low_num); ?>"
                             data-cash-standard="<?php echo esc_attr($cash_std_num); ?>"
                             data-cash-high="<?php echo esc_attr($cash_high_num); ?>"
                             data-resort-fee="<?php echo esc_attr($resort_fee_num); ?>"
                             data-waives-fees="<?php echo $waives_fees ? 'true' : 'false'; ?>"
                             class="bg-white rounded-2xl border border-funna-navy/10 p-5 shadow-sm reveal">
                        <div class="flex items-center justify-between gap-2 mb-3">
                            <div>
                                <span class="eyebrow !mb-0.5">Interactive Estimator</span>
                                <h3 class="text-lg md:text-xl font-black text-funna-navy font-heading leading-tight">
                                    Points-to-Reality Calculator
                                </h3>
                            </div>
                            <div class="w-9 h-9 rounded-xl bg-funna-cream flex items-center justify-center text-funna-navy shrink-0">
                                <i data-lucide="calculator" class="w-4 h-4 text-funna-teal"></i>
                            </div>
                        </div>

                        <div class="space-y-3">
                            <div>
                                <div class="flex items-center justify-between text-[11px] font-black uppercase tracking-wider text-funna-navy/70 mb-1.5">
                                    <label for="calc-nights-range">Stay Length</label>
                                    <span data-calc-nights-label class="text-funna-navy font-black">3 Nights</span>
                                </div>
                                <div class="flex items-center gap-2">
                                    <button type="button" data-calc-nights-dec aria-label="Decrease nights" class="w-7 h-7 rounded-full bg-funna-cream border border-funna-navy/15 text-funna-navy font-black text-sm hover:bg-funna-navy hover:text-white transition-colors flex items-center justify-center shrink-0">&minus;</button>
                                    <input id="calc-nights-range" type="range" min="1" max="10" step="1" value="3" data-calc-nights class="w-full accent-funna-red cursor-pointer h-1.5 bg-funna-cream rounded-lg">
                                    <button type="button" data-calc-nights-inc aria-label="Increase nights" class="w-7 h-7 rounded-full bg-funna-cream border border-funna-navy/15 text-funna-navy font-black text-sm hover:bg-funna-navy hover:text-white transition-colors flex items-center justify-center shrink-0">+</button>
                                </div>
                            </div>

                            <div class="space-y-2.5">
                                <div>
                                    <span class="block text-[10px] font-black uppercase tracking-wider text-funna-navy/60 mb-1">Award Tier</span>
                                    <div class="grid grid-cols-3 bg-funna-cream p-0.5 rounded-full border border-funna-navy/10" role="group" aria-label="Award rate tier">
                                        <button type="button" data-calc-tier="off-peak" aria-pressed="false" class="px-2 py-1 text-[11px] font-black rounded-full transition-all text-funna-navy/75 hover:text-funna-navy">Off-Peak</button>
                                        <button type="button" data-calc-tier="standard" aria-pressed="true" class="px-2 py-1 text-[11px] font-black rounded-full transition-all bg-funna-red text-white shadow-sm">Standard</button>
                                        <button type="button" data-calc-tier="peak" aria-pressed="false" class="px-2 py-1 text-[11px] font-black rounded-full transition-all text-funna-navy/75 hover:text-funna-navy">Peak</button>
                                    </div>
                                </div>

                                <div>
                                    <label for="calc-points-balance" class="block text-[10px] font-black uppercase tracking-wider text-funna-navy/60 mb-1">Your Points Balance</label>
                                    <input id="calc-points-balance" type="number" min="0" step="5000" value="60000" data-calc-balance class="w-full px-3 py-1.5 text-xs font-black text-funna-navy bg-funna-cream rounded-full border border-funna-navy/15 focus:outline-none focus:border-funna-teal">
                                </div>
                            </div>

                            <div class="grid grid-cols-2 gap-2.5 pt-1">
                                <div class="bg-funna-cream/70 rounded-xl p-3 border border-funna-teal/20">
                                    <span class="block text-[9px] font-black uppercase tracking-wider text-gray-400 mb-0.5">Total Points Needed</span>
                                    <span data-calc-total-points class="text-base md:text-lg font-black text-funna-navy leading-tight block"><?php echo esc_html(number_format($init_total_pts) . ' pts'); ?></span>
                                    <span data-calc-nightly-points class="text-[10px] font-bold text-funna-teal block mt-0.5"><?php echo esc_html(number_format($pts_std_num) . ' pts / night'); ?></span>
                                </div>
                                <div class="bg-funna-cream/70 rounded-xl p-3 border border-gray-100">
                                    <span class="block text-[9px] font-black uppercase tracking-wider text-gray-400 mb-0.5">Est. Cash Value</span>
                                    <span data-calc-total-cash class="text-base md:text-lg font-black text-gray-700 leading-tight block"><?php echo esc_html('$' . number_format($init_cash_avoided)); ?></span>
                                    <span data-calc-cash-note class="text-[10px] font-semibold text-gray-400 block mt-0.5">
                                        <?php echo ($waives_fees && $init_fee_total > 0) ? esc_html('Incl. $' . number_format($init_fee_total) . ' waived fees') : esc_html('$' . number_format($cash_std_num) . ' / night'); ?>
                                    </span>
                                </div>
                            </div>

                            <p class="text-[10px] text-gray-400 font-semibold leading-snug px-0.5">
                                <?php echo esc_html($chart_note); ?>
                            </p>

                            <?php if ($waives_fees) : ?>
                                <div data-calc-fee-badge class="flex items-center gap-1.5 text-[11px] font-bold text-funna-navy bg-funna-teal/10 border border-funna-teal/25 px-3 py-1.5 rounded-xl">
                                    <i data-lucide="badge-check" class="w-3.5 h-3.5 text-funna-teal shrink-0"></i>
                                    <span data-calc-fee-badge-text>
                                        <?php echo $init_fee_total > 0 ? esc_html('Includes $' . number_format($init_fee_total) . ' waived resort fees') : 'Resort fees waived on award stays ($0 fees)'; ?>
                                    </span>
                                </div>
                            <?php endif; ?>

                            <div class="flex flex-wrap items-center justify-between gap-2 bg-funna-cream/50 rounded-xl px-3 py-2 border border-gray-100">
                                <div>
                                    <span class="block text-[9px] font-black uppercase tracking-wider text-gray-400">Redemption Value</span>
                                    <span data-calc-cpp class="text-sm font-black text-funna-navy"><?php echo esc_html(number_format($init_cpp, 2) . '¢ / pt'); ?></span>
                                </div>
                                <span data-calc-cpp-pill class="text-[10px] font-black uppercase tracking-wider px-2.5 py-1 rounded-full border <?php echo esc_attr($init_cpp_class); ?>">
                                    <?php echo esc_html($init_cpp_label); ?>
                                </span>
                            </div>

                            <div class="rounded-xl px-3 py-2.5 bg-funna-navy/5 border border-funna-navy/10 text-xs">
                                <p data-calc-coverage-text class="font-bold text-funna-navy leading-snug">
                                    <?php if ($init_gap <= 0) : ?>
                                        You have enough points for this entire stay!
                                    <?php else : ?>
                                        <?php echo esc_html("Your balance covers {$init_covered} of {$default_nights} nights • You need " . number_format($init_gap) . " more points"); ?>
                                    <?php endif; ?>
                                </p>
                                <a href="#funna-best-card-box"
                                   data-calc-gap-link
                                   class="<?php echo $init_gap <= 0 ? 'hidden ' : ''; ?>inline-flex items-center gap-1 text-[11px] font-black text-funna-red hover:text-funna-navy underline underline-offset-2 mt-1 transition-colors">
                                    Bridge the gap with our top card pick &darr;
                                </a>
                            </div>
                        </div>
                    </section>
                <?php endif; ?>

                <div class="bg-white rounded-2xl border border-funna-navy/15 p-5 shadow-sm reveal">
                    <?php if ($is_independent) : ?>
                        <span class="inline-block bg-funna-navy text-white text-[10px] font-black uppercase tracking-wider px-3 py-1 rounded-full mb-2.5">
                            Boutique / Cash &amp; Portal Stay
                        </span>
                        <?php if ($cash_low_num > 0) : ?>
                            <div class="mb-2">
                                <span class="block text-[10px] font-black uppercase tracking-wider text-gray-400">Typical Nightly Cash Rate</span>
                                <p class="text-2xl font-black text-funna-navy font-heading">
                                    <?php
                                    if ($cash_high_num > $cash_low_num) {
                                        echo esc_html('$' . number_format($cash_low_num) . ' – $' . number_format($cash_high_num) . '/nt');
                                    } else {
                                        echo esc_html('From $' . number_format($cash_low_num) . '/nt');
                                    }
                                    ?>
                                </p>
                            </div>
                        <?php endif; ?>
                        <p class="text-xs text-gray-600 leading-relaxed mb-3.5">
                            Book with cash or through a credit card travel portal like Amex FHR / Chase Travel to earn or redeem points.
                        </p>
                    <?php else : ?>
                        <div class="flex items-center justify-between gap-2 mb-2">
                            <span class="text-[10px] font-black uppercase tracking-wider text-funna-navy/60">Paying Cash or Comparing Rates?</span>
                            <i data-lucide="external-link" class="w-3.5 h-3.5 text-funna-teal shrink-0"></i>
                        </div>
                    <?php endif; ?>
                    <a href="<?php echo esc_url($cash_booking_url); ?>"
                       target="_blank"
                       rel="nofollow sponsored noopener"
                       data-ga-event="stay22_booking_click"
                       data-booking-type="stay"
                       class="w-full inline-flex items-center justify-center gap-2 px-4 py-3 rounded-full bg-funna-red text-white text-xs font-black tracking-brand hover:bg-funna-navy transition-colors shadow-sm">
                        Check Live Cash Rates &rarr;
                    </a>
                    <?php if (function_exists('funna_get_peer_stay_compare_url')) :
                        $stay_geo_meta = funna_get_post_geo_meta($pid);
                        $peer_dest_lbl = !empty($stay_geo_meta['destination_name']) ? $stay_geo_meta['destination_name'] : ($city ?: 'Destination');
                        $peer_cmp_url  = funna_get_peer_stay_compare_url($pid);
                    ?>
                        <a href="<?php echo esc_url($peer_cmp_url); ?>"
                           class="mt-2.5 w-full inline-flex items-center justify-center gap-1.5 px-4 py-2.5 rounded-full bg-funna-cream border border-funna-navy/15 text-funna-navy text-[11px] font-black uppercase tracking-wider hover:bg-funna-navy hover:text-white transition-colors">
                            <i data-lucide="git-compare" class="w-3.5 h-3.5 text-funna-teal"></i>
                            <?php echo esc_html('Compare With Other ' . $peer_dest_lbl . ' Stays →'); ?>
                        </a>
                    <?php endif; ?>

                    <div data-nosnippet class="mt-3 pt-3 border-t border-gray-100 space-y-1.5">
                        <?php echo funna_render_save_button($pid, 'sidebar'); ?>
                        <button type="button"
                                data-trip-open
                                class="w-full text-center text-[11px] font-extrabold text-funna-navy/70 hover:text-funna-red transition-colors cursor-pointer inline-flex items-center justify-center gap-1 py-0.5">
                            <span>View My Saved Trip Shortlist</span>
                            <span data-trip-badge class="hidden min-w-[16px] h-4 px-1 rounded-full bg-funna-red text-white text-[9px] font-black leading-none items-center justify-center">0</span>
                            <span aria-hidden="true">&rarr;</span>
                        </button>
                    </div>
                </div>

                <?php funna_render_best_card_box('accommodation', $pid, 'stack', 3); ?>
            </div>
        </aside>
    </div>
</article>
</main>

<?php endwhile; endif; ?>

<?php get_footer(); ?>
