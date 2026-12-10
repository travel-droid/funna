<?php get_header(); ?>

<?php
$hero_fallback = 'https://images.unsplash.com/photo-1476514525535-07fb3b4ae5f1?auto=format&fit=crop&w=1800&q=80';
$dest_fallback = 'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1000&q=80';
$stay_fallback = 'https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=1000&q=80';

$trip_types = array(
    array(
        'title'    => 'Beach & Tropical',
        'subtitle' => 'Overwater lagoons & oceanfront award resorts',
        'icon'     => 'waves',
        'url'      => home_url('/travel-style/beach-tropical/'),
        'img'      => 'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1000&q=80',
    ),
    array(
        'title'    => 'Family Vacations',
        'subtitle' => 'Connecting suites, kids clubs & theme-park perks',
        'icon'     => 'users',
        'url'      => home_url('/travel-style/family-vacations/'),
        'img'      => 'https://images.unsplash.com/photo-1511895426328-dc8714191300?auto=format&fit=crop&w=1000&q=80',
    ),
    array(
        'title'    => 'All-Inclusive & Cruises',
        'subtitle' => 'Unlimited dining resorts & cruise gateway stays',
        'icon'     => 'ship',
        'url'      => home_url('/travel-style/all-inclusive-cruises/'),
        'img'      => 'https://images.unsplash.com/photo-1540541338287-41700207dee6?auto=format&fit=crop&w=1000&q=80',
    ),
    array(
        'title'    => 'City Breaks',
        'subtitle' => 'Iconic capitals, Michelin tables & flagship hotels',
        'icon'     => 'building-2',
        'url'      => home_url('/travel-style/city-breaks/'),
        'img'      => 'https://images.unsplash.com/photo-1502602898657-3e91760cbb34?auto=format&fit=crop&w=1000&q=80',
    ),
    array(
        'title'    => 'Outdoors & Adventure',
        'subtitle' => 'Coastal redwoods, fjords, reefs & national parks',
        'icon'     => 'compass',
        'url'      => home_url('/travel-style/outdoors-adventure/'),
        'img'      => 'https://images.unsplash.com/photo-1469474968028-56623f02e42e?auto=format&fit=crop&w=1000&q=80',
    ),
    array(
        'title'    => 'Ski & Winter Sports',
        'subtitle' => 'Alpine powder gateways & fireside mountain lodges',
        'icon'     => 'mountain-snow',
        'url'      => home_url('/travel-style/ski-winter-sports/'),
        'img'      => 'https://images.unsplash.com/photo-1551524559-8af4e6624178?auto=format&fit=crop&w=1000&q=80',
    ),
    array(
        'title'    => 'Romantic Getaways',
        'subtitle' => 'Honeymoon villas, cliffside suites & palace stays',
        'icon'     => 'heart',
        'url'      => home_url('/travel-style/romantic-getaways/'),
        'img'      => 'https://images.unsplash.com/photo-1514282401047-d79a71a590e8?auto=format&fit=crop&w=1000&q=80',
    ),
    array(
        'title'    => 'Wellness & Retreats',
        'subtitle' => 'Thermal hot springs, full-service spas & sanctuaries',
        'icon'     => 'sparkles',
        'url'      => home_url('/travel-style/wellness-retreats/'),
        'img'      => 'https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=1000&q=80',
    ),
    array(
        'title'    => 'Cultural & Historical',
        'subtitle' => 'Ancient temples, royal palaces & heritage districts',
        'icon'     => 'landmark',
        'url'      => home_url('/travel-style/cultural-historical/'),
        'img'      => 'https://images.unsplash.com/photo-1493976040374-85c8e12f0c0e?auto=format&fit=crop&w=1000&q=80',
    ),
);

$activity_hubs = array(
    array('slug' => 'active-adventure',    'label' => 'Active & Adventure',    'icon' => 'compass'),
    array('slug' => 'kids-family',         'label' => 'Kids & Family',         'icon' => 'baby'),
    array('slug' => 'culture-history',     'label' => 'Culture & History',     'icon' => 'landmark'),
    array('slug' => 'food-nightlife',      'label' => 'Food & Nightlife',      'icon' => 'utensils'),
    array('slug' => 'wellness-relaxation', 'label' => 'Wellness & Relaxation', 'icon' => 'flower-2'),
    array('slug' => 'classes-lessons',     'label' => 'Classes & Lessons',     'icon' => 'graduation-cap'),
);
?>

<main class="bg-funna-cream/40">
    <!-- Full-Width Immersive Hero -->
    <section class="relative min-h-[58vh] md:min-h-[64vh] flex items-end pt-28 md:pt-32 pb-10 md:pb-14 px-6 lg:px-10 bg-funna-navy overflow-hidden">
        <div class="absolute inset-0 z-0 pointer-events-none">
            <img <?php echo funna_responsive_image_attrs($hero_fallback, 'hero'); ?>
                 alt="Scenic alpine lake and mountains"
                 class="absolute inset-0 w-full h-full object-cover opacity-75">
            <div class="absolute inset-0 bg-gradient-to-t from-funna-navy via-funna-navy/55 to-funna-navy/25 pointer-events-none"></div>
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
                        Browse Stays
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

        <div class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3.5 md:gap-4">
            <?php foreach ($trip_types as $idx => $trip) :
                $delay_class = 'reveal-delay-' . (($idx % 3) + 1);
            ?>
                <a href="<?php echo esc_url($trip['url']); ?>"
                   class="group relative h-40 md:h-44 rounded-2xl overflow-hidden shadow-sm hover:shadow-xl hover:shadow-funna-navy/15 transition-all duration-300 hover:-translate-y-1 reveal <?php echo esc_attr($delay_class); ?>">
                    <img <?php echo funna_responsive_image_attrs($trip['img'], 'card'); ?>
                         alt="<?php echo esc_attr($trip['title']); ?>"
                         class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500 ease-out">
                    <div class="absolute inset-0 bg-gradient-to-t from-funna-navy via-funna-navy/45 to-transparent"></div>

                    <div class="absolute top-3 left-3 w-8 h-8 rounded-full bg-funna-navy/80 backdrop-blur-md border border-white/20 flex items-center justify-center text-funna-teal">
                        <i data-lucide="<?php echo esc_attr($trip['icon']); ?>" class="w-3.5 h-3.5"></i>
                    </div>

                    <div class="absolute bottom-3.5 left-3.5 right-3.5">
                        <h3 class="text-base md:text-lg font-black text-white font-heading leading-snug mb-0.5 group-hover:text-funna-teal transition-colors">
                            <?php echo esc_html($trip['title']); ?>
                        </h3>
                        <p class="text-white/80 text-[11px] leading-tight line-clamp-2">
                            <?php echo esc_html($trip['subtitle']); ?>
                        </p>
                    </div>
                </a>
            <?php endforeach; ?>
        </div>

        <!-- Direct Activity Category SEO Hub Pills -->
        <div class="mt-5 pt-4 border-t border-funna-navy/10 flex flex-wrap items-center gap-2 reveal">
            <span class="text-[10px] font-black uppercase tracking-[0.18em] text-funna-navy/60 mr-1">
                Experiences by Category:
            </span>
            <?php foreach ($activity_hubs as $ah) : ?>
                <a href="<?php echo esc_url(home_url('/activity-type/' . $ah['slug'] . '/')); ?>"
                   class="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-white border border-funna-navy/15 text-xs font-black text-funna-navy hover:bg-funna-navy hover:text-white hover:border-funna-navy transition-colors shadow-xs">
                    <i data-lucide="<?php echo esc_attr($ah['icon']); ?>" class="w-3.5 h-3.5 text-funna-teal"></i>
                    <span><?php echo esc_html($ah['label']); ?></span>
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
                            <img <?php echo funna_responsive_image_attrs($hero_url, 'card'); ?>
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

    <!-- Best Partners to Use: Top 10 Global Points Redemptions -->
    <?php
    get_template_part('template-parts/best-partners-redemptions', null, array(
        'context' => 'global',
    ));
    ?>
</main>

<?php get_footer(); ?>
