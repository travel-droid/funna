<?php get_header(); ?>

<main class="max-w-7xl mx-auto px-6 sm:px-8 lg:px-10 pt-24 md:pt-28 pb-12">

    <header class="mb-4 max-w-3xl reveal">
        <span class="eyebrow">Experience More</span>
        <h1 class="text-3xl md:text-5xl font-black text-funna-navy mb-2 font-heading leading-tight">
            Activities
        </h1>
        <p class="text-gray-500 text-sm md:text-base leading-relaxed">
            Curated bucket-list sights, local tours, and family-ready adventures—complete with pacing, ticket costs, and nearby dining pairings.
        </p>
    </header>

    <?php
    $total_posts    = ! empty( $GLOBALS['wp_query']->posts ) ? count( $GLOBALS['wp_query']->posts ) : 0;
    $pill_base      = 'px-2.5 py-1 text-[11px] font-semibold rounded-full border transition-all cursor-pointer shrink-0 whitespace-nowrap';
    $pill_inactive  = 'bg-funna-cream text-funna-navy border-funna-navy/10 hover:border-funna-teal hover:text-funna-teal';
    $pill_active    = 'bg-funna-red text-white border-funna-red shadow-sm shadow-funna-red/20';
    $standard_types = array(
        'active-adventure'    => 'Active & Adventure',
        'kids-family'         => 'Kids & Family',
        'culture-history'     => 'Culture & History',
        'food-nightlife'      => 'Food & Nightlife',
        'wellness-relaxation' => 'Wellness & Relaxation',
        'classes-lessons'     => 'Classes & Lessons',
    );
    ?>

    <!-- Direct SEO Category Hub Links (/activity-type/{slug}/) -->
    <nav aria-label="Browse activity category guides" class="mb-4 flex items-center gap-2 overflow-x-auto no-scrollbar pb-1 reveal">
        <span class="text-[10px] font-black uppercase tracking-[0.16em] text-funna-navy/55 shrink-0">Category Hubs:</span>
        <?php foreach ( $standard_types as $hub_slug => $hub_label ) : ?>
            <a href="<?php echo esc_url( home_url( '/activity-type/' . $hub_slug . '/' ) ); ?>"
               class="px-3 py-1.5 rounded-full bg-white border border-funna-navy/15 text-xs font-black text-funna-navy hover:bg-funna-navy hover:text-white hover:border-funna-navy transition-colors shrink-0 whitespace-nowrap shadow-xs">
                <?php echo esc_html( $hub_label ); ?> &rarr;
            </a>
        <?php endforeach; ?>
    </nav>

    <section data-filter-bar class="rounded-2xl border border-funna-navy/10 bg-white/85 backdrop-blur-sm p-3 md:px-4 md:py-3 mb-5 reveal space-y-2.5">
        <!-- Row 1: Cascading Region -> Country -> Destination + Count + Reset -->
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

        <!-- Row 2: Activity Category Pills + Compact Pacing/Price/Intensity/Family Controls -->
        <div class="flex flex-wrap items-center gap-x-3 gap-y-2">
            <div class="max-w-full flex items-center gap-1.5 flex-nowrap overflow-x-auto no-scrollbar md:flex-wrap" data-filter-group="type">
                <span class="text-[10px] uppercase tracking-wider font-bold text-funna-navy/50 shrink-0 mr-0.5">Category</span>
                <button type="button" data-filter-value="all" aria-pressed="true" class="<?php echo esc_attr( "$pill_base $pill_active" ); ?>">All</button>
                <?php foreach ( $standard_types as $slug => $label ) : ?>
                    <button type="button" data-filter-value="<?php echo esc_attr( $slug ); ?>" aria-pressed="false" class="<?php echo esc_attr( "$pill_base $pill_inactive" ); ?>">
                        <?php echo esc_html( $label ); ?>
                    </button>
                <?php endforeach; ?>
            </div>

            <span class="hidden xl:block h-4 w-px bg-funna-navy/15" aria-hidden="true"></span>

            <div class="max-w-full flex flex-wrap items-center gap-2">
                <label class="sr-only" for="act-filter-duration">Duration</label>
                <select id="act-filter-duration"
                        data-filter-select="duration"
                        class="px-2.5 py-1 text-[11px] font-semibold rounded-full border border-funna-navy/15 bg-funna-cream text-funna-navy hover:border-funna-teal focus:outline-none focus:border-funna-teal cursor-pointer">
                    <option value="all">Any Duration</option>
                    <option value="quick">Quick (&lt;2h)</option>
                    <option value="half-day">Half-Day (2–4h)</option>
                    <option value="full-day">Full-Day (4h+)</option>
                </select>

                <label class="sr-only" for="act-filter-price">Price</label>
                <select id="act-filter-price"
                        data-filter-select="price"
                        class="px-2.5 py-1 text-[11px] font-semibold rounded-full border border-funna-navy/15 bg-funna-cream text-funna-navy hover:border-funna-teal focus:outline-none focus:border-funna-teal cursor-pointer">
                    <option value="all">Any Price</option>
                    <option value="free">Free</option>
                    <option value="paid">Paid</option>
                </select>

                <label class="sr-only" for="act-filter-intensity">Intensity</label>
                <select id="act-filter-intensity"
                        data-filter-select="intensity"
                        class="px-2.5 py-1 text-[11px] font-semibold rounded-full border border-funna-navy/15 bg-funna-cream text-funna-navy hover:border-funna-teal focus:outline-none focus:border-funna-teal cursor-pointer">
                    <option value="all">Any Intensity</option>
                    <option value="relaxed">Relaxed</option>
                    <option value="moderate">Moderate</option>
                    <option value="active">Active</option>
                </select>

                <button type="button" data-filter-toggle="stroller" aria-pressed="false" class="<?php echo esc_attr( "$pill_base $pill_inactive" ); ?> inline-flex items-center gap-1">
                    <i data-lucide="baby" class="w-3.5 h-3.5"></i>
                    Stroller / Family-Friendly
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

            // Resolve canonical activity_type taxonomy terms first, falling back to post meta
            $type_slugs  = array();
            $primary_cat = '';
            $primary_url = '';
            $terms       = wp_get_post_terms($pid, 'activity_type');
            if (!is_wp_error($terms) && !empty($terms)) {
                foreach ($terms as $tm) {
                    $type_slugs[] = $tm->slug;
                    if ($primary_cat === '') {
                        $primary_cat = $tm->name;
                        $tl = get_term_link($tm, 'activity_type');
                        $primary_url = !is_wp_error($tl) ? $tl : '';
                    }
                }
            }
            $raw_types = get_post_meta($pid, 'activity_type', true);
            if (is_array($raw_types)) {
                foreach ($raw_types as $rt) {
                    $label = function_exists('funna_normalize_activity_type_label') ? funna_normalize_activity_type_label($rt) : trim((string) $rt);
                    $tslug = sanitize_title($label);
                    if ($tslug !== '' && !in_array($tslug, $type_slugs, true)) {
                        $type_slugs[] = $tslug;
                        if ($primary_cat === '') {
                            $primary_cat = $label;
                            $primary_url = home_url('/activity-type/' . $tslug . '/');
                        }
                    }
                }
            }
            if ($primary_cat === '') {
                $primary_cat = 'Culture & History';
                $primary_url = home_url('/activity-type/culture-history/');
            }

            $intensity       = trim((string) get_post_meta($pid, 'intensity_level', true));
            $intensity_lower = strtolower($intensity);
            if (strpos($intensity_lower, 'active') !== false || strpos($intensity_lower, 'high') !== false) {
                $intensity_norm  = 'active';
                $intensity_clean = 'Active';
            } elseif (strpos($intensity_lower, 'moderate') !== false || strpos($intensity_lower, 'medium') !== false) {
                $intensity_norm  = 'moderate';
                $intensity_clean = 'Moderate';
            } else {
                $intensity_norm  = 'relaxed';
                $intensity_clean = 'Relaxed';
            }

            $stroller   = funna_meta_bool($pid, 'is_stroller_friendly');
            $family     = funna_meta_bool($pid, 'is_family_friendly');
            $book_ahead = funna_meta_bool($pid, 'needs_advance_booking');
            $duration   = get_post_meta($pid, 'duration_hours', true);
            $dur_fmt    = (is_numeric($duration) && (float) $duration > 0)
                ? rtrim(rtrim(number_format((float) $duration, 1), '0'), '.') . ' hrs'
                : '';
            $cost       = get_post_meta($pid, 'cash_cost_adult', true);
            $is_free    = is_numeric($cost) && (int) $cost === 0;
            $price_attr = $is_free ? 'free' : (is_numeric($cost) && (int) $cost > 0 ? 'paid' : '');
            $cost_label = $is_free ? 'Free' : (is_numeric($cost) && (int) $cost > 0 ? 'From $' . number_format((float) $cost) : 'Ticketed');

            $review   = get_post_meta($pid, 'content_review', true);
            $location = implode(', ', array_filter(array($geo['destination_name'], $geo['country'])));
            if ($location === '') {
                $location = funna_format_slug(get_post_meta($pid, 'location_slug', true));
            }
            $delay_class = 'reveal-delay-' . (($i % 3 == 0) ? 3 : ($i % 3));
        ?>
            <article data-filter-card
                     data-region="<?php echo esc_attr($geo['region_slug']); ?>"
                     data-region-label="<?php echo esc_attr($geo['region']); ?>"
                     data-country="<?php echo esc_attr($geo['country_slug']); ?>"
                     data-country-label="<?php echo esc_attr($geo['country']); ?>"
                     data-dest="<?php echo esc_attr($geo['dest_slug']); ?>"
                     data-dest-label="<?php echo esc_attr($geo['destination_name']); ?>"
                     data-types="<?php echo esc_attr(implode('|', $type_slugs)); ?>"
                     data-intensity="<?php echo esc_attr($intensity_norm); ?>"
                     data-price="<?php echo esc_attr($price_attr); ?>"
                     data-stroller="<?php echo ($stroller || $family) ? 'true' : 'false'; ?>"
                     data-duration="<?php echo esc_attr(is_numeric($duration) ? $duration : ''); ?>"
                     class="group reveal <?php echo esc_attr($delay_class); ?> bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden hover:shadow-xl hover:shadow-funna-navy/10 hover:-translate-y-1 transition-all duration-300 flex flex-col">

                <div class="relative h-48 overflow-hidden bg-funna-navy">
                    <img <?php echo funna_responsive_image_attrs($hero, 'card', ($i === 1) ? 'lcp' : (($i <= 3) ? 'eager' : 'lazy')); ?>
                         class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500 ease-out"
                         alt="<?php echo esc_attr(get_the_title()); ?>">

                    <div class="absolute top-3 left-3 max-w-[calc(100%-5.75rem)] bg-funna-navy/85 backdrop-blur-md border border-white/20 px-3 py-1 rounded-full text-[10px] font-black text-white tracking-wider uppercase shadow-md truncate">
                        <?php echo esc_html($primary_cat); ?>
                    </div>

                    <?php echo funna_render_save_button($pid, 'card', 'absolute top-3 right-3 z-20'); ?>

                    <div class="absolute bottom-3 left-3 px-2.5 py-1 rounded-full text-[10px] font-black uppercase tracking-wider shadow-md <?php echo $is_free ? 'bg-funna-teal text-white' : 'bg-white/95 text-funna-navy'; ?>">
                        <?php echo esc_html($cost_label); ?>
                    </div>
                </div>

                <div class="p-5 flex flex-col flex-grow">
                    <div class="flex items-center justify-between gap-2 mb-1.5 text-[10px] font-black uppercase tracking-wider">
                        <?php if (!empty($location)) : ?>
                            <span class="inline-flex items-center gap-1 text-funna-navy/75 truncate">
                                <i data-lucide="map-pin" class="w-3 h-3 text-funna-red flex-shrink-0"></i>
                                <span class="truncate"><?php echo esc_html($location); ?></span>
                            </span>
                        <?php endif; ?>
                        <?php if ($book_ahead) : ?>
                            <span class="text-funna-red shrink-0">Book Ahead</span>
                        <?php endif; ?>
                    </div>

                    <h2 class="text-xl md:text-2xl font-black text-funna-navy mb-2 font-heading leading-snug group-hover:text-funna-teal transition-colors">
                        <a href="<?php the_permalink(); ?>"><?php the_title(); ?></a>
                    </h2>

                    <?php if (!empty($review)) : ?>
                        <p class="text-gray-500 text-xs md:text-sm leading-relaxed line-clamp-2 mb-3">
                            <?php echo esc_html($review); ?>
                        </p>
                    <?php endif; ?>

                    <div class="flex flex-wrap items-center gap-1.5 mb-3">
                        <?php if ($dur_fmt !== '') : ?>
                            <span class="inline-flex items-center gap-1 bg-funna-cream text-funna-navy px-2.5 py-0.5 rounded-full text-[10px] font-bold border border-funna-navy/10">
                                <i data-lucide="clock" class="w-3 h-3 text-funna-teal"></i>
                                <?php echo esc_html($dur_fmt); ?>
                            </span>
                        <?php endif; ?>
                        <span class="inline-flex items-center gap-1 bg-funna-cream text-funna-navy/80 px-2.5 py-0.5 rounded-full text-[10px] font-bold border border-funna-navy/10">
                            <?php echo esc_html($intensity_clean); ?>
                        </span>
                    </div>

                    <div class="mt-auto pt-3 border-t border-gray-100 flex items-center justify-between gap-2">
                        <?php echo funna_render_save_button($pid, 'inline'); ?>

                        <a href="<?php the_permalink(); ?>"
                           class="inline-flex items-center justify-center px-4 py-2 bg-funna-red text-white text-[10px] font-black tracking-brand rounded-full hover:bg-funna-navy transition-colors shrink-0">
                            View Guide
                            <i data-lucide="arrow-right" class="w-3.5 h-3.5 ml-1"></i>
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
        <p class="text-gray-500 text-sm mb-4">Try broadening your category, duration, price, or intensity filters.</p>
        <button type="button" data-filter-reset class="px-6 py-2.5 bg-funna-red text-white text-[10px] font-black tracking-brand rounded-full hover:bg-funna-navy transition-colors">
            Reset Filters
        </button>
    </div>
</main>

<?php get_footer(); ?>
