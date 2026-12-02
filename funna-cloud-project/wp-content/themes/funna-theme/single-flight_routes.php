<?php get_header(); ?>

<?php if ( have_posts() ) : while ( have_posts() ) : the_post();
    $pid         = get_the_ID();
    $origin_code = get_post_meta($pid, 'origin_airport_code', true);
    $origin_city = get_post_meta($pid, 'origin_city_name', true);
    $dest_code   = get_post_meta($pid, 'destination_airport_code', true);
    $dest_city   = get_post_meta($pid, 'destination_city_name', true);
    $hours       = get_post_meta($pid, 'flight_duration_hours', true);
    $seasonality = get_post_meta($pid, 'seasonality', true);
    $sweet_notes = get_post_meta($pid, 'award_sweet_spot_notes', true);
    $best_points = get_post_meta($pid, 'best_points_to_use', true);
    $is_direct   = funna_meta_bool($pid, 'is_direct_flight');
?>

<main class="bg-funna-cream/30">
<article>
    <section class="relative min-h-[40vh] md:min-h-[46vh] flex items-end pt-28 md:pt-32 pb-10 md:pb-12 px-6 lg:px-10 bg-funna-navy overflow-hidden">
        <div class="absolute inset-0 z-0">
            <img src="https://images.unsplash.com/photo-1476514525535-07fb3b4ae5f1?auto=format&fit=crop&w=1600&q=80"
                 alt="<?php echo esc_attr(get_the_title()); ?>"
                 class="w-full h-full object-cover opacity-55">
            <div class="absolute inset-0 bg-gradient-to-t from-funna-navy via-funna-navy/50 to-transparent"></div>
        </div>

        <div class="relative z-10 max-w-7xl mx-auto w-full reveal">
            <span class="eyebrow text-funna-teal block mb-2">Award Flight Route</span>
            <h1 class="text-3xl sm:text-5xl md:text-6xl font-black text-white font-heading leading-tight mb-4">
                <?php echo esc_html(($origin_city && $dest_city) ? "$origin_city ($origin_code) → $dest_city ($dest_code)" : get_the_title()); ?>
            </h1>
            <div class="flex flex-wrap gap-2.5 text-xs md:text-sm font-bold text-white/95">
                <?php if (!empty($hours)) : ?>
                    <span class="flex items-center gap-1.5 bg-white/10 backdrop-blur-md px-4 py-1.5 rounded-full border border-white/20">
                        <i data-lucide="clock" class="w-4 h-4 text-funna-teal"></i>
                        <?php echo esc_html($hours); ?> Hours
                    </span>
                <?php endif; ?>
                <span class="flex items-center gap-1.5 bg-white/10 backdrop-blur-md px-4 py-1.5 rounded-full border border-white/20">
                    <i data-lucide="plane" class="w-4 h-4 text-funna-teal"></i>
                    <?php echo $is_direct ? 'Nonstop Route' : 'Connecting Route'; ?>
                </span>
                <?php if (!empty($seasonality)) : ?>
                    <span class="flex items-center gap-1.5 bg-white/10 backdrop-blur-md px-4 py-1.5 rounded-full border border-white/20">
                        <i data-lucide="calendar" class="w-4 h-4 text-funna-red"></i>
                        <?php echo esc_html($seasonality); ?>
                    </span>
                <?php endif; ?>
            </div>
            <?php funna_render_editorial_byline($pid, false); ?>
        </div>
    </section>

    <div class="max-w-5xl mx-auto px-6 py-10 md:py-12 space-y-6">
        <?php if (!empty($sweet_notes)) : ?>
            <div class="bg-white rounded-2xl border border-gray-100 p-6 md:p-8 shadow-sm reveal">
                <h2 class="text-2xl font-black text-funna-navy border-b-2 border-funna-teal inline-block pb-1 mb-4 font-heading">
                    Award Sweet Spot Strategy
                </h2>
                <p class="text-gray-600 text-base md:text-lg leading-relaxed border-l-4 border-funna-teal/30 pl-5">
                    <?php echo esc_html($sweet_notes); ?>
                </p>
            </div>
        <?php endif; ?>

        <?php if (!empty($best_points) && is_array($best_points)) : ?>
            <div class="bg-funna-teal/10 border-l-8 border-funna-navy rounded-r-2xl p-6 md:p-8 shadow-sm reveal">
                <h3 class="text-xl md:text-2xl font-black text-funna-navy mb-4 font-heading flex items-center gap-2">
                    <i data-lucide="sparkles" class="w-5 h-5 text-funna-teal"></i>
                    Best Points Currencies to Book
                </h3>
                <div class="flex flex-wrap gap-2.5">
                    <?php foreach ($best_points as $currency) : ?>
                        <span class="px-4 py-2 bg-white rounded-full text-xs font-black text-funna-navy border border-funna-teal/25 shadow-sm">
                            <?php echo esc_html($currency); ?>
                        </span>
                    <?php endforeach; ?>
                </div>
            </div>
        <?php endif; ?>
    </div>
</article>
</main>

<?php endwhile; endif; ?>

<?php get_footer(); ?>
