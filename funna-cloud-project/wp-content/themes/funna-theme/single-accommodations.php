<?php get_header(); ?>

<?php if ( have_posts() ) : while ( have_posts() ) : the_post();
    $pid = get_the_ID();
    $hero_url = funna_image_or_fallback(
        get_post_meta($pid, 'hero_image_url', true),
        'https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=1600&q=80'
    );
    $city         = get_post_meta($pid, 'city', true);
    $loyalty      = funna_format_slug(get_post_meta($pid, 'loyalty_program_slug', true));
    $tier         = get_post_meta($pid, 'category_tier', true);
    $points_low   = get_post_meta($pid, 'points_cost_low', true);
    $points_high  = get_post_meta($pid, 'points_cost_high', true);
    $cash_low     = get_post_meta($pid, 'cash_rate_low', true);
    $cash_high    = get_post_meta($pid, 'cash_rate_high', true);
    $perks        = get_post_meta($pid, 'elite_status_perks', true);
    $vibe         = get_post_meta($pid, 'content_intro_vibe', true);
    $verified_str = funna_format_verified_date(get_post_meta($pid, 'last_verified_timestamp', true));

    $has_lounge  = funna_meta_bool($pid, 'has_club_lounge');
    $has_spa     = funna_meta_bool($pid, 'has_dedicated_spa');
    $waives_fees = funna_meta_bool($pid, 'waives_resort_fees_on_award');
?>

<article class="bg-funna-cream/30">
    <section class="relative min-h-[44vh] md:min-h-[52vh] flex items-end pt-28 md:pt-32 pb-10 md:pb-12 px-6 lg:px-10 bg-funna-navy overflow-hidden">
        <div class="absolute inset-0 z-0">
            <img src="<?php echo esc_url($hero_url); ?>"
                 alt="<?php echo esc_attr(get_the_title()); ?>"
                 class="w-full h-full object-cover opacity-80">
            <div class="absolute inset-0 bg-gradient-to-t from-funna-navy via-funna-navy/45 to-transparent"></div>
        </div>

        <div class="relative z-10 max-w-7xl mx-auto w-full">
            <div class="max-w-4xl reveal">
                <?php
                $tier_label = '';
                if (!empty($tier)) {
                    $tier_label = (stripos($tier, 'category') === 0) ? $tier : 'Category ' . $tier;
                }
                $eyebrow_bits = array_filter(array($tier_label, $loyalty));
                if (!empty($eyebrow_bits)) : ?>
                    <span class="inline-block bg-funna-navy/75 backdrop-blur-sm text-funna-teal font-black uppercase tracking-[0.18em] text-[11px] px-3 py-1 rounded-full border border-white/15 mb-2.5">
                        <?php echo esc_html(implode(' • ', $eyebrow_bits)); ?>
                    </span>
                <?php endif; ?>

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
                    <?php if (!empty($loyalty)) : ?>
                        <span class="flex items-center gap-1.5 bg-white/10 backdrop-blur-md px-4 py-1.5 rounded-full border border-white/20">
                            <i data-lucide="star" class="w-4 h-4 text-funna-teal"></i>
                            <?php echo esc_html($loyalty); ?> Reward
                        </span>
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
                <p class="text-gray-600 text-base md:text-lg leading-relaxed border-l-4 border-funna-teal/30 pl-5">
                    <?php echo esc_html($vibe); ?>
                </p>
            </div>

            <div class="bg-funna-teal/10 border-l-8 border-funna-navy rounded-r-2xl p-6 md:p-8 shadow-sm relative overflow-hidden reveal">
                <div class="absolute right-4 top-4 opacity-10">
                    <i data-lucide="credit-card" class="w-24 h-24 text-funna-navy"></i>
                </div>

                <div class="relative z-10">
                    <div class="flex flex-wrap items-center justify-between gap-2 mb-4">
                        <h3 class="text-2xl font-black text-funna-navy flex items-center gap-2.5 font-heading">
                            <i data-lucide="zap" class="w-5 h-5 text-funna-teal"></i>
                            Points &amp; Redemptions
                        </h3>
                        <?php if (!empty($verified_str)) : ?>
                            <span class="inline-flex items-center gap-1.5 text-[11px] font-bold text-funna-navy/75 bg-white/80 px-3 py-1 rounded-full border border-funna-teal/25">
                                <i data-lucide="check-circle" class="w-3.5 h-3.5 text-funna-teal"></i>
                                <?php echo esc_html($verified_str); ?>
                            </span>
                        <?php endif; ?>
                    </div>

                    <div class="grid grid-cols-1 sm:grid-cols-3 gap-4 text-gray-700">
                        <div class="bg-white/80 p-4 rounded-xl border border-funna-teal/20">
                            <p class="text-[10px] uppercase tracking-wider font-black text-gray-400 mb-1">Standard Award Rate</p>
                            <p class="text-lg md:text-xl font-black text-funna-navy">
                                <?php
                                if (is_numeric($points_low) && is_numeric($points_high) && (float) $points_high > (float) $points_low) {
                                    echo esc_html(number_format((float) $points_low) . ' – ' . number_format((float) $points_high) . ' pts');
                                } elseif (is_numeric($points_low)) {
                                    echo esc_html(number_format((float) $points_low) . ' pts');
                                } else {
                                    echo 'Dynamic Points';
                                }
                                ?>
                            </p>
                        </div>

                        <?php if (is_numeric($cash_low)) : ?>
                            <div class="bg-white/80 p-4 rounded-xl border border-gray-100">
                                <p class="text-[10px] uppercase tracking-wider font-black text-gray-400 mb-1">Typical Cash Rate</p>
                                <p class="text-lg md:text-xl font-black text-gray-700">
                                    <?php
                                    if (is_numeric($cash_high) && (float) $cash_high > (float) $cash_low) {
                                        echo esc_html('$' . number_format((float) $cash_low) . ' – $' . number_format((float) $cash_high));
                                    } else {
                                        echo esc_html('From $' . number_format((float) $cash_low));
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

                <div class="bg-funna-cream/50 rounded-xl p-5 mb-5 text-gray-700 text-sm md:text-base leading-relaxed border border-funna-teal/15">
                    <?php echo wp_kses_post($perks); ?>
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

        </div>

        <div class="lg:col-span-4">
            <div class="lg:sticky lg:top-24 space-y-5">
                <?php funna_render_best_card_box('accommodation', $pid); ?>
            </div>
        </div>
    </div>
</article>

<?php endwhile; endif; ?>

<?php get_footer(); ?>
