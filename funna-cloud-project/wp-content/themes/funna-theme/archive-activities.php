<?php get_header(); ?>

<main class="max-w-7xl mx-auto px-6 sm:px-8 lg:px-10 pt-24 md:pt-28 pb-12">

    <header class="mb-4 max-w-3xl reveal">
        <span class="eyebrow">Experience More</span>
        <h1 class="text-3xl md:text-5xl font-black text-funna-navy mb-2 font-heading leading-tight">
            Things to Do
        </h1>
        <p class="text-gray-500 text-sm md:text-base leading-relaxed">
            From hidden local gems to iconic bucket-list adventures, discover the best activities for your next journey.
        </p>
    </header>

    <?php
    $total_posts   = ! empty( $GLOBALS['wp_query']->posts ) ? count( $GLOBALS['wp_query']->posts ) : 0;
    $pill_base     = 'px-3 py-1 text-xs font-semibold rounded-full border transition-all cursor-pointer shrink-0 whitespace-nowrap';
    $pill_inactive = 'bg-funna-cream text-funna-navy border-funna-navy/10 hover:border-funna-teal hover:text-funna-teal';
    $pill_active   = 'bg-funna-red text-white border-funna-red shadow-sm shadow-funna-red/20';
    ?>

    <section data-filter-bar class="rounded-2xl border border-funna-navy/10 bg-white/85 backdrop-blur-sm p-3 md:px-4 md:py-3 mb-5 reveal space-y-2.5">
        <div class="flex flex-wrap items-center gap-x-3 gap-y-2 pb-2 border-b border-funna-navy/10">
            <?php get_template_part('template-parts/geo-filter-controls'); ?>
            <div class="flex items-center gap-2.5 ml-auto shrink-0">
                <span data-filter-count class="text-xs font-semibold text-funna-navy/70 whitespace-nowrap">
                    Showing <?php echo esc_html( $total_posts ); ?> of <?php echo esc_html( $total_posts ); ?>
                </span>
                <button type="button" data-filter-reset class="text-xs font-bold text-funna-teal hover:text-funna-red underline underline-offset-2 transition-colors cursor-pointer">
                    Reset
                </button>
            </div>
        </div>

        <div class="flex flex-wrap items-center gap-x-4 gap-y-2">
            <div class="max-w-full flex items-center gap-1.5 flex-nowrap overflow-x-auto no-scrollbar md:flex-wrap" data-filter-group="intensity">
                <span class="text-[10px] uppercase tracking-wider font-bold text-funna-navy/50 shrink-0 mr-0.5">Intensity</span>
                <button type="button" data-filter-value="all" aria-pressed="true" class="<?php echo esc_attr( "$pill_base $pill_active" ); ?>">All Intensities</button>
                <button type="button" data-filter-value="low" aria-pressed="false" class="<?php echo esc_attr( "$pill_base $pill_inactive" ); ?>">Low</button>
                <button type="button" data-filter-value="medium" aria-pressed="false" class="<?php echo esc_attr( "$pill_base $pill_inactive" ); ?>">Medium</button>
                <button type="button" data-filter-value="high" aria-pressed="false" class="<?php echo esc_attr( "$pill_base $pill_inactive" ); ?>">High</button>
            </div>

            <span class="hidden md:block h-4 w-px bg-funna-navy/15" aria-hidden="true"></span>

            <div class="max-w-full flex items-center gap-1.5 flex-nowrap overflow-x-auto no-scrollbar md:flex-wrap" data-filter-group="duration">
                <span class="text-[10px] uppercase tracking-wider font-bold text-funna-navy/50 shrink-0 mr-0.5">Duration</span>
                <button type="button" data-filter-value="all" aria-pressed="true" class="<?php echo esc_attr( "$pill_base $pill_active" ); ?>">Any Duration</button>
                <button type="button" data-filter-value="under-3" aria-pressed="false" class="<?php echo esc_attr( "$pill_base $pill_inactive" ); ?>">Under 3 hrs</button>
                <button type="button" data-filter-value="3-plus" aria-pressed="false" class="<?php echo esc_attr( "$pill_base $pill_inactive" ); ?>">3+ hrs</button>
            </div>

            <span class="hidden md:block h-4 w-px bg-funna-navy/15" aria-hidden="true"></span>

            <div class="max-w-full flex items-center gap-1.5 flex-nowrap overflow-x-auto no-scrollbar">
                <button type="button" data-filter-toggle="stroller" aria-pressed="false" class="<?php echo esc_attr( "$pill_base $pill_inactive" ); ?> inline-flex items-center gap-1">
                    <i data-lucide="baby" class="w-3.5 h-3.5"></i>
                    Stroller-Friendly
                </button>
            </div>
        </div>
    </section>

    <div data-filter-grid class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5 md:gap-6">
        <?php $i = 1; if ( have_posts() ) : while ( have_posts() ) : the_post();
            $pid  = get_the_ID();
            $geo  = funna_get_post_geo_meta($pid);
            $hero = funna_image_or_fallback(
                get_post_meta($pid, 'hero_image_url', true),
                'https://images.unsplash.com/photo-1469474968028-56623f02e42e?auto=format&fit=crop&w=1000&q=80'
            );
            $intensity       = (string) get_post_meta($pid, 'intensity_level', true);
            $intensity_lower = strtolower($intensity);
            if (strpos($intensity_lower, 'high') !== false) {
                $intensity_norm = 'high';
            } elseif (strpos($intensity_lower, 'medium') !== false) {
                $intensity_norm = 'medium';
            } elseif (strpos($intensity_lower, 'low') !== false) {
                $intensity_norm = 'low';
            } else {
                $intensity_norm = '';
            }
            $stroller        = funna_meta_bool($pid, 'is_stroller_friendly');
            $duration        = get_post_meta($pid, 'duration_hours', true);
            $cost            = get_post_meta($pid, 'cash_cost_adult', true);
            $review          = get_post_meta($pid, 'content_review', true);
            $location        = implode(', ', array_filter(array($geo['destination_name'], $geo['country'])));
            if ($location === '') {
                $location = funna_format_slug(get_post_meta($pid, 'location_slug', true));
            }
            $intensity_label = !empty($intensity) ? $intensity . ' Intensity' : 'Verified Experience';
            $delay_class     = 'reveal-delay-' . (($i % 3 == 0) ? 3 : ($i % 3));
        ?>
            <article data-filter-card
                     data-region="<?php echo esc_attr($geo['region_slug']); ?>"
                     data-region-label="<?php echo esc_attr($geo['region']); ?>"
                     data-country="<?php echo esc_attr($geo['country_slug']); ?>"
                     data-country-label="<?php echo esc_attr($geo['country']); ?>"
                     data-dest="<?php echo esc_attr($geo['dest_slug']); ?>"
                     data-dest-label="<?php echo esc_attr($geo['destination_name']); ?>"
                     data-intensity="<?php echo esc_attr($intensity_norm); ?>"
                     data-stroller="<?php echo $stroller ? 'true' : 'false'; ?>"
                     data-duration="<?php echo esc_attr(is_numeric($duration) ? $duration : ''); ?>"
                     class="group reveal <?php echo esc_attr($delay_class); ?> bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden hover:shadow-xl hover:shadow-funna-navy/10 hover:-translate-y-1 transition-all duration-300 flex flex-col">

                <div class="relative h-48 overflow-hidden bg-funna-navy">
                    <img src="<?php echo esc_url($hero); ?>"
                         class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500 ease-out"
                         alt="<?php echo esc_attr(get_the_title()); ?>">

                    <div class="absolute top-3.5 left-3.5 max-w-[calc(100%-1.75rem)] bg-funna-navy/85 backdrop-blur-md border border-white/20 px-3 py-1 rounded-full text-[10px] font-black text-white tracking-wider uppercase shadow-md">
                        <span class="flex items-center gap-1.5">
                            <i data-lucide="zap" class="w-3 h-3 text-funna-teal flex-shrink-0"></i>
                            <span class="truncate"><?php echo esc_html($intensity_label); ?></span>
                        </span>
                    </div>
                </div>

                <div class="p-5 flex flex-col flex-grow">
                    <?php if (!empty($location)) : ?>
                        <div class="mb-2">
                            <span class="inline-flex items-center gap-1 bg-funna-cream text-funna-navy/80 border border-funna-navy/10 px-2.5 py-0.5 rounded-full text-[10px] font-black uppercase tracking-wider max-w-full">
                                <i data-lucide="map-pin" class="w-3 h-3 text-funna-red flex-shrink-0"></i>
                                <span class="truncate"><?php echo esc_html($location); ?></span>
                            </span>
                        </div>
                    <?php endif; ?>

                    <h2 class="text-xl md:text-2xl font-black text-funna-navy mb-2 font-heading leading-snug group-hover:text-funna-teal transition-colors">
                        <?php the_title(); ?>
                    </h2>

                    <?php if (!empty($review)) : ?>
                        <p class="text-gray-500 text-xs md:text-sm leading-relaxed line-clamp-2 mb-4">
                            <?php echo esc_html($review); ?>
                        </p>
                    <?php endif; ?>

                    <div class="mt-auto pt-3 border-t border-gray-100 flex items-center justify-between gap-3">
                        <span class="text-xs font-bold text-gray-500">
                            <?php
                            $meta_bits = array();
                            if (!empty($duration)) {
                                $meta_bits[] = $duration . ' hrs';
                            }
                            if (is_numeric($cost)) {
                                $meta_bits[] = 'From $' . number_format((float) $cost);
                            }
                            echo esc_html(implode(' • ', $meta_bits));
                            ?>
                        </span>
                        <a href="<?php the_permalink(); ?>"
                           class="inline-flex items-center justify-center px-4 py-2 bg-funna-red text-white text-[10px] font-black tracking-brand rounded-full hover:bg-funna-navy transition-colors shrink-0">
                            View Activity
                            <i data-lucide="arrow-right" class="w-3.5 h-3.5 ml-1.5 group-hover:translate-x-0.5 transition-transform"></i>
                        </a>
                    </div>
                </div>
            </article>
        <?php $i++; endwhile; endif; ?>
    </div>

    <div data-filter-empty class="hidden bg-white rounded-2xl border border-gray-100 shadow-sm p-8 text-center mt-6">
        <div class="w-12 h-12 mx-auto mb-3 rounded-full bg-funna-cream flex items-center justify-center text-funna-navy">
            <i data-lucide="search-x" class="w-5 h-5"></i>
        </div>
        <h3 class="text-xl font-black text-funna-navy font-heading mb-1.5">No Activities Match Your Filters</h3>
        <p class="text-gray-500 text-sm mb-4">Try adjusting the intensity, duration, or stroller-friendly filter.</p>
        <button type="button" data-filter-reset class="px-6 py-2.5 bg-funna-red text-white text-[10px] font-black tracking-brand rounded-full hover:bg-funna-navy transition-colors">
            Reset Filters
        </button>
    </div>
</main>

<?php get_footer(); ?>
