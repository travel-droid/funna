<?php get_header(); ?>

<?php if ( have_posts() ) : while ( have_posts() ) : the_post();
    $pid      = get_the_ID();
    $hero_url = funna_image_or_fallback(
        get_post_meta($pid, 'hero_image_url', true),
        'https://images.unsplash.com/photo-1469474968028-56623f02e42e?auto=format&fit=crop&w=1600&q=80'
    );
    $duration    = get_post_meta($pid, 'duration_hours', true);
    $cost        = get_post_meta($pid, 'cash_cost_adult', true);
    $tips        = get_post_meta($pid, 'insider_tips', true);
    $review      = get_post_meta($pid, 'content_review', true);
    $intensity        = get_post_meta($pid, 'intensity_level', true);
    $geo_meta         = funna_get_post_geo_meta($pid);
    $dest_name_clean  = !empty($geo_meta['destination_name']) ? $geo_meta['destination_name'] : (string) get_post_meta($pid, 'city', true);
    $clean_act_name   = trim(preg_replace('/\s*[:|–—].*$/u', '', html_entity_decode(wp_strip_all_tags(get_the_title()), ENT_QUOTES, 'UTF-8')));
    $act_search_query = trim($clean_act_name . ($dest_name_clean !== '' && stripos($clean_act_name, $dest_name_clean) === false ? ' ' . $dest_name_clean : ''));
    $booking_url      = trim((string) get_post_meta($pid, 'booking_affiliate_url', true));
    $has_ext_url      = !empty($booking_url) && strpos($booking_url, 'http') === 0;
    $cta_href         = $has_ext_url
        ? $booking_url
        : 'https://www.getyourguide.com/s/?q=' . urlencode($act_search_query);
?>

<main class="bg-funna-cream/30">
<article>
    <section class="relative min-h-[44vh] md:min-h-[52vh] flex items-end pt-28 md:pt-32 pb-10 md:pb-12 px-6 lg:px-10 bg-funna-navy overflow-hidden">
        <div class="absolute inset-0 z-0">
            <img src="<?php echo esc_url($hero_url); ?>"
                 alt="<?php echo esc_attr(get_the_title()); ?>"
                 class="w-full h-full object-cover opacity-70">
            <div class="absolute inset-0 bg-gradient-to-t from-funna-navy via-funna-navy/35 to-transparent"></div>
        </div>

        <div class="relative z-10 max-w-7xl mx-auto w-full">
            <div class="max-w-4xl reveal">
                <?php funna_render_geo_breadcrumbs($pid, 'Activities', 'activities', true); ?>
                <span class="inline-block text-funna-teal font-black uppercase tracking-[0.2em] text-xs mb-2">
                    <?php echo !empty($intensity) ? esc_html($intensity) . ' Intensity • ' : ''; ?>Activity Guide
                </span>

                <h1 class="text-4xl sm:text-5xl md:text-6xl font-black text-white mb-4 leading-tight drop-shadow-md font-heading">
                    <?php the_title(); ?>
                </h1>

                <div class="flex flex-wrap gap-2.5 text-xs md:text-sm font-bold text-white/95">
                    <?php if (!empty($duration)) : ?>
                        <span class="flex items-center gap-1.5 bg-white/10 backdrop-blur-md px-4 py-1.5 rounded-full border border-white/20">
                            <i data-lucide="clock" class="w-4 h-4 text-funna-teal"></i>
                            <?php echo esc_html($duration); ?> Hours
                        </span>
                    <?php endif; ?>
                    <?php if (is_numeric($cost)) : ?>
                        <span class="flex items-center gap-1.5 bg-white/10 backdrop-blur-md px-4 py-1.5 rounded-full border border-white/20">
                            <i data-lucide="ticket" class="w-4 h-4 text-funna-teal"></i>
                            From $<?php echo esc_html(number_format((float) $cost)); ?>
                        </span>
                    <?php endif; ?>
                    <span class="flex items-center gap-1.5 bg-white/10 backdrop-blur-md px-4 py-1.5 rounded-full border border-white/20">
                        <i data-lucide="award" class="w-4 h-4 text-funna-red"></i>
                        Fun-na Verified
                    </span>
                </div>
                <?php funna_render_editorial_byline($pid, false); ?>
            </div>
        </div>
        <?php funna_render_photo_credit($pid); ?>
    </section>

    <div class="max-w-5xl mx-auto px-6 py-10 md:py-12 space-y-6">

        <div class="bg-white rounded-2xl border border-gray-100 p-6 md:p-7 shadow-sm reveal">
            <h2 class="text-2xl md:text-3xl font-black text-funna-navy border-b-2 border-funna-teal inline-block pb-1 mb-4 font-heading">
                The Fun-na Review
            </h2>
            <div class="text-gray-600 text-base md:text-lg leading-relaxed border-l-4 border-funna-teal/30 pl-5">
                <?php echo wp_kses_post($review); ?>
            </div>
        </div>

        <div class="bg-funna-teal/10 border-l-8 border-funna-navy rounded-r-2xl p-6 md:p-8 shadow-sm relative overflow-hidden reveal">
            <div class="absolute right-4 top-4 opacity-10">
                <i data-lucide="lightbulb" class="w-24 h-24 text-funna-navy"></i>
            </div>

            <div class="relative z-10">
                <h3 class="text-2xl font-black text-funna-navy mb-3 flex items-center gap-2.5 font-heading">
                    <i data-lucide="sparkles" class="w-5 h-5 text-funna-teal"></i>
                    Insider Secrets
                </h3>
                <div class="text-gray-700 text-sm md:text-base leading-relaxed space-y-3">
                    <?php echo wp_kses_post($tips); ?>
                </div>
            </div>
        </div>

        <div class="bg-white border border-gray-100 rounded-2xl p-6 md:p-8 shadow-sm flex flex-col sm:flex-row items-center justify-between gap-4 reveal">
            <div>
                <h3 class="text-xl font-black text-funna-navy mb-1 font-heading">Ready for Adventure?</h3>
                <p class="text-gray-500 text-xs md:text-sm">High-demand activity—we recommend booking at least 48 hours ahead for the best rates.</p>
            </div>
            <a href="<?php echo esc_url($cta_href); ?>"
               target="_blank"
               rel="nofollow sponsored noopener"
               class="inline-flex items-center justify-center bg-funna-navy text-white px-6 py-3 rounded-full text-xs font-black tracking-brand hover:bg-funna-teal transition-all shadow-sm shrink-0">
                Check Tours &amp; Tickets &rarr;
            </a>
        </div>

        <?php funna_render_best_card_box('activity', $pid, 'grid', 6); ?>

    </div>
</article>
</main>

<?php endwhile; endif; ?>

<?php get_footer(); ?>
