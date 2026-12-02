<?php get_header(); ?>

<?php
$hero_fallback = 'https://images.unsplash.com/photo-1476514525535-07fb3b4ae5f1?auto=format&fit=crop&w=1800&q=80';
$dest_fallback = 'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1000&q=80';
$stay_fallback = 'https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=1000&q=80';

$trip_types = array(
    array(
        'title' => 'Beach & Island',
        'subtitle' => 'Lagoon escapes & coastal resorts',
        'icon' => 'waves',
        'url' => home_url('/type/beach-island/'),
        'img' => 'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1000&q=80',
    ),
    array(
        'title' => 'Family Favorites',
        'subtitle' => 'Multi-room suites & kid-ready perks',
        'icon' => 'users',
        'url' => home_url('/type/family-favorite/'),
        'img' => 'https://images.unsplash.com/photo-1511895426328-dc8714191300?auto=format&fit=crop&w=1000&q=80',
    ),
    array(
        'title' => 'Major Cities',
        'subtitle' => 'Iconic hubs & boutique points stays',
        'icon' => 'building-2',
        'url' => home_url('/type/major-city/'),
        'img' => 'https://images.unsplash.com/photo-1502602898657-3e91760cbb34?auto=format&fit=crop&w=1000&q=80',
    ),
    array(
        'title' => 'Food & Wine',
        'subtitle' => 'Culinary capitals & standout tables',
        'icon' => 'utensils',
        'url' => home_url('/type/food-wine/'),
        'img' => 'https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=1000&q=80',
    ),
    array(
        'title' => 'Nature & Parks',
        'subtitle' => 'Scenic coastlines, hikes & retreats',
        'icon' => 'compass',
        'url' => home_url('/type/nature-parks/'),
        'img' => 'https://images.unsplash.com/photo-1469474968028-56623f02e42e?auto=format&fit=crop&w=1000&q=80',
    ),
    array(
        'title' => 'Resort & Wellness',
        'subtitle' => 'Outsized redemptions & spa escapes',
        'icon' => 'sparkles',
        'url' => home_url('/type/resort-wellness/'),
        'img' => 'https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=1000&q=80',
    ),
);
?>

<main class="bg-funna-cream/40">
    <!-- Full-Width Immersive Hero -->
    <section class="relative min-h-[58vh] md:min-h-[64vh] flex items-end pt-28 md:pt-32 pb-10 md:pb-14 px-6 lg:px-10 bg-funna-navy overflow-hidden">
        <div class="absolute inset-0 z-0">
            <img src="<?php echo esc_url($hero_fallback); ?>"
                 alt="Scenic alpine lake and mountains"
                 class="w-full h-full object-cover opacity-75">
            <div class="absolute inset-0 bg-gradient-to-t from-funna-navy via-funna-navy/55 to-funna-navy/25"></div>
        </div>

        <div class="relative z-10 max-w-7xl mx-auto w-full">
            <div class="max-w-3xl reveal">
                <span class="eyebrow text-funna-teal mb-2.5 block">Premium Explorer &bull; Points Strategy</span>
                <h1 class="text-4xl sm:text-5xl md:text-6xl font-black text-white mb-4 leading-[1.08] drop-shadow-xl font-heading">
                    Travel Further on Points. Live Every Moment.
                </h1>
                <p class="text-white/85 text-base md:text-xl leading-relaxed max-w-2xl mb-6 font-medium">
                    Data-backed destination guides, high-value hotel redemptions, and curated local dining—built to turn everyday rewards into unforgettable trips.
                </p>

                <div class="flex flex-wrap items-center gap-3">
                    <a href="<?php echo esc_url(home_url('/destinations/')); ?>"
                       class="inline-flex items-center justify-center px-6 py-3 bg-funna-red text-white text-[10px] font-black tracking-brand rounded-full hover:bg-white hover:text-funna-navy transition-all transform hover:-translate-y-0.5 shadow-lg shadow-funna-red/30 active:scale-95">
                        Explore Destinations
                        <i data-lucide="arrow-right" class="w-3.5 h-3.5 ml-2"></i>
                    </a>
                    <a href="<?php echo esc_url(home_url('/accommodations/')); ?>"
                       class="inline-flex items-center justify-center px-6 py-3 bg-funna-red/90 border border-white/25 text-white text-[10px] font-black tracking-brand rounded-full hover:bg-funna-navy transition-all transform hover:-translate-y-0.5 shadow-lg active:scale-95">
                        Browse Points Stays
                        <i data-lucide="bed-double" class="w-3.5 h-3.5 ml-2"></i>
                    </a>
                </div>
            </div>
        </div>
    </section>

    <!-- Explore by Trip Type Strip -->
    <section class="max-w-7xl mx-auto px-6 sm:px-8 lg:px-10 py-10 md:py-12">
        <div class="flex flex-col md:flex-row md:items-end justify-between gap-3 mb-5 reveal">
            <div>
                <span class="eyebrow">Curated Collections</span>
                <h2 class="text-2xl md:text-4xl font-black text-funna-navy font-heading leading-tight">
                    Explore by Trip Type
                </h2>
            </div>
            <p class="text-gray-500 text-sm md:text-base max-w-md">
                Start with the vibe you are chasing—from overwater lagoons to family ski weeks.
            </p>
        </div>

        <div class="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3.5 md:gap-4">
            <?php foreach ($trip_types as $idx => $trip) :
                $delay_class = 'reveal-delay-' . (($idx % 3) + 1);
            ?>
                <a href="<?php echo esc_url($trip['url']); ?>"
                   class="group relative h-44 md:h-48 rounded-2xl overflow-hidden shadow-sm hover:shadow-xl hover:shadow-funna-navy/15 transition-all duration-300 hover:-translate-y-1 reveal <?php echo esc_attr($delay_class); ?>">
                    <img src="<?php echo esc_url($trip['img']); ?>"
                         alt="<?php echo esc_attr($trip['title']); ?>"
                         class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500 ease-out">
                    <div class="absolute inset-0 bg-gradient-to-t from-funna-navy via-funna-navy/45 to-transparent"></div>

                    <div class="absolute top-3 left-3 w-8 h-8 rounded-full bg-funna-navy/80 backdrop-blur-md border border-white/20 flex items-center justify-center text-funna-teal">
                        <i data-lucide="<?php echo esc_attr($trip['icon']); ?>" class="w-3.5 h-3.5"></i>
                    </div>

                    <div class="absolute bottom-3.5 left-3.5 right-3.5">
                        <h3 class="text-base font-black text-white font-heading leading-snug mb-0.5 group-hover:text-funna-teal transition-colors">
                            <?php echo esc_html($trip['title']); ?>
                        </h3>
                        <p class="text-white/80 text-[11px] leading-tight line-clamp-2">
                            <?php echo esc_html($trip['subtitle']); ?>
                        </p>
                    </div>
                </a>
            <?php endforeach; ?>
        </div>
    </section>

    <!-- Featured Destinations Grid -->
    <section class="max-w-7xl mx-auto px-6 sm:px-8 lg:px-10 pb-12">
        <div class="flex flex-col sm:flex-row sm:items-end justify-between gap-3 mb-5 reveal">
            <div>
                <span class="eyebrow">The Collection</span>
                <h2 class="text-2xl md:text-4xl font-black text-funna-navy font-heading leading-tight">
                    Featured Destinations
                </h2>
            </div>
            <a href="<?php echo esc_url(home_url('/destinations/')); ?>"
               class="inline-flex items-center text-funna-red font-black text-[10px] tracking-brand hover:text-funna-navy transition-colors">
                All Destinations
                <i data-lucide="arrow-right" class="w-3.5 h-3.5 ml-1.5"></i>
            </a>
        </div>

        <?php
        $dest_query = new WP_Query(array(
            'post_type'      => 'destinations',
            'posts_per_page' => 6,
            'post_status'    => 'publish',
        ));
        if ($dest_query->have_posts()) : ?>
            <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5 md:gap-6">
                <?php $i = 1; while ($dest_query->have_posts()) : $dest_query->the_post();
                    $pid      = get_the_ID();
                    $hero_url = funna_image_or_fallback(get_post_meta($pid, 'hero_image_url', true), $dest_fallback);
                    $weather  = get_post_meta($pid, 'weather_vibe', true);
                    if (empty($weather)) {
                        $weather = 'Year-Round Escape';
                    }
                    $currency = get_post_meta($pid, 'currency_code', true);
                    $vibe     = get_post_meta($pid, 'content_intro_vibe', true);
                    $delay_class = 'reveal-delay-' . (($i % 3 == 0) ? 3 : ($i % 3));
                ?>
                    <article class="group reveal <?php echo esc_attr($delay_class); ?> bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden hover:shadow-xl hover:shadow-funna-navy/10 hover:-translate-y-1 transition-all duration-300 flex flex-col">
                        <div class="relative h-48 overflow-hidden bg-funna-navy">
                            <img src="<?php echo esc_url($hero_url); ?>"
                                 alt="<?php echo esc_attr(get_the_title()); ?>"
                                 class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500 ease-out">

                            <div class="absolute top-3.5 left-3.5 max-w-[calc(100%-1.75rem)] bg-funna-navy/85 backdrop-blur-md border border-white/20 px-3 py-1 rounded-full text-[10px] font-black text-white tracking-wider uppercase shadow-md">
                                <span class="flex items-center gap-1.5">
                                    <i data-lucide="sun" class="w-3 h-3 text-funna-teal flex-shrink-0"></i>
                                    <span class="truncate"><?php echo esc_html($weather); ?></span>
                                </span>
                            </div>
                        </div>

                        <div class="p-5 flex flex-col flex-grow">
                            <h3 class="text-xl md:text-2xl font-black text-funna-navy mb-2 font-heading leading-snug group-hover:text-funna-teal transition-colors">
                                <?php the_title(); ?>
                            </h3>

                            <?php if (!empty($vibe)) : ?>
                                <p class="text-gray-500 text-xs md:text-sm leading-relaxed line-clamp-2 mb-4">
                                    <?php echo esc_html($vibe); ?>
                                </p>
                            <?php endif; ?>

                            <div class="mt-auto pt-3 border-t border-gray-100 flex items-center justify-between gap-3">
                                <?php if (!empty($currency)) : ?>
                                    <span class="text-[10px] font-black uppercase tracking-wider text-funna-teal">
                                        Currency &bull; <?php echo esc_html($currency); ?>
                                    </span>
                                <?php else : ?>
                                    <span></span>
                                <?php endif; ?>

                                <a href="<?php the_permalink(); ?>"
                                   class="inline-flex items-center px-4 py-2 bg-funna-red text-white text-[10px] font-black tracking-brand rounded-full hover:bg-funna-navy transition-colors">
                                    View Guide
                                    <i data-lucide="arrow-right" class="w-3.5 h-3.5 ml-1.5"></i>
                                </a>
                            </div>
                        </div>
                    </article>
                <?php $i++; endwhile; wp_reset_postdata(); ?>
            </div>
        <?php else : ?>
            <div class="bg-white rounded-2xl p-8 text-center border border-gray-100 text-gray-500">
                Destination guides are syncing soon.
            </div>
        <?php endif; ?>
    </section>

    <!-- Featured Points Stays Row -->
    <section class="bg-white border-t border-gray-100 py-12">
        <div class="max-w-7xl mx-auto px-6 sm:px-8 lg:px-10">
            <div class="flex flex-col sm:flex-row sm:items-end justify-between gap-3 mb-5 reveal">
                <div>
                    <span class="eyebrow">Points vs. Cash</span>
                    <h2 class="text-2xl md:text-4xl font-black text-funna-navy font-heading leading-tight">
                        Featured Points Stays
                    </h2>
                </div>
                <a href="<?php echo esc_url(home_url('/accommodations/')); ?>"
                   class="inline-flex items-center text-funna-red font-black text-[10px] tracking-brand hover:text-funna-navy transition-colors">
                    All Points Stays
                    <i data-lucide="arrow-right" class="w-3.5 h-3.5 ml-1.5"></i>
                </a>
            </div>

            <?php
            $stays_query = new WP_Query(array(
                'post_type'      => 'accommodations',
                'posts_per_page' => 4,
                'post_status'    => 'publish',
            ));
            if ($stays_query->have_posts()) : ?>
                <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
                    <?php $j = 1; while ($stays_query->have_posts()) : $stays_query->the_post();
                        $pid        = get_the_ID();
                        $hero_url   = funna_image_or_fallback(get_post_meta($pid, 'hero_image_url', true), $stay_fallback);
                        $city       = get_post_meta($pid, 'city', true);
                        $loyalty    = funna_format_slug(get_post_meta($pid, 'loyalty_program_slug', true));
                        $pts_low    = get_post_meta($pid, 'points_cost_low', true);
                        $cash_low   = get_post_meta($pid, 'cash_rate_low', true);
                        $cash_high  = get_post_meta($pid, 'cash_rate_high', true);

                        $pts_label  = is_numeric($pts_low) ? number_format((float) $pts_low) . ' pts/nt' : 'Award Rates';
                        if (is_numeric($cash_low) && is_numeric($cash_high) && (float) $cash_high > (float) $cash_low) {
                            $cash_label = '$' . number_format((float) $cash_low) . '–$' . number_format((float) $cash_high) . '/nt';
                        } elseif (is_numeric($cash_low)) {
                            $cash_label = 'From $' . number_format((float) $cash_low) . '/nt';
                        } else {
                            $cash_label = 'Cash Rates Vary';
                        }
                        $delay_class = 'reveal-delay-' . (($j % 3 == 0) ? 3 : ($j % 3));
                    ?>
                        <article class="group reveal <?php echo esc_attr($delay_class); ?> bg-funna-cream/40 rounded-2xl border border-gray-100 overflow-hidden hover:bg-white hover:shadow-xl hover:shadow-funna-navy/10 hover:-translate-y-1 transition-all duration-300 flex flex-col">
                            <div class="relative h-44 overflow-hidden bg-funna-navy">
                                <img src="<?php echo esc_url($hero_url); ?>"
                                     alt="<?php echo esc_attr(get_the_title()); ?>"
                                     class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500 ease-out">

                                <?php if (!empty($loyalty)) : ?>
                                    <div class="absolute top-3 left-3 max-w-[calc(100%-1.5rem)] bg-funna-navy/85 backdrop-blur-md border border-white/20 px-3 py-1 rounded-full text-[10px] font-black text-white uppercase tracking-wider shadow-md">
                                        <span class="flex items-center gap-1">
                                            <i data-lucide="star" class="w-3 h-3 text-funna-teal flex-shrink-0"></i>
                                            <span class="truncate"><?php echo esc_html($loyalty); ?></span>
                                        </span>
                                    </div>
                                <?php endif; ?>
                            </div>

                            <div class="p-4 md:p-5 flex flex-col flex-grow">
                                <?php if (!empty($city)) : ?>
                                    <p class="text-[10px] font-black uppercase tracking-[0.16em] text-funna-teal mb-1 flex items-center gap-1">
                                        <i data-lucide="map-pin" class="w-3 h-3 text-funna-red flex-shrink-0"></i>
                                        <?php echo esc_html($city); ?>
                                    </p>
                                <?php endif; ?>

                                <h3 class="text-lg font-black text-funna-navy font-heading mb-3 leading-snug group-hover:text-funna-teal transition-colors line-clamp-2">
                                    <?php the_title(); ?>
                                </h3>

                                <div class="grid grid-cols-2 gap-2 mb-3.5 mt-auto">
                                    <div class="bg-white rounded-xl p-2.5 border border-funna-teal/20">
                                        <span class="block text-[9px] font-black uppercase tracking-wider text-gray-400">Points</span>
                                        <span class="text-xs font-black text-funna-navy"><?php echo esc_html($pts_label); ?></span>
                                    </div>
                                    <div class="bg-white rounded-xl p-2.5 border border-gray-100">
                                        <span class="block text-[9px] font-black uppercase tracking-wider text-gray-400">Cash</span>
                                        <span class="text-xs font-black text-gray-700"><?php echo esc_html($cash_label); ?></span>
                                    </div>
                                </div>

                                <a href="<?php the_permalink(); ?>"
                                   class="inline-flex items-center justify-center w-full py-2.5 bg-funna-navy text-white text-[10px] font-black tracking-brand rounded-full hover:bg-funna-red transition-colors">
                                    Compare Stay
                                    <i data-lucide="arrow-right" class="w-3.5 h-3.5 ml-1.5"></i>
                                </a>
                            </div>
                        </article>
                    <?php $j++; endwhile; wp_reset_postdata(); ?>
                </div>
            <?php else : ?>
                <div class="bg-funna-cream/40 rounded-2xl p-8 text-center border border-gray-100 text-gray-500">
                    Points stay guides are syncing soon.
                </div>
            <?php endif; ?>
        </div>
    </section>
</main>

<?php get_footer(); ?>
