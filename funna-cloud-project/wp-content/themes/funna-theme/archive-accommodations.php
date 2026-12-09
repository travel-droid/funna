<?php get_header(); ?>

<main class="max-w-7xl mx-auto px-6 sm:px-8 lg:px-10 pt-24 md:pt-28 pb-12">

    <header class="mb-4 max-w-3xl reveal">
        <span class="eyebrow">Points &amp; Boutique Portfolio</span>
        <h1 class="text-3xl md:text-5xl font-black text-funna-navy mb-2 font-heading leading-tight">
            Stays
        </h1>
        <p class="text-gray-500 text-sm md:text-base leading-relaxed">
            Maximize your points and elite-status sweet spots across curated award resorts and boutique properties.
        </p>
    </header>

    <?php
    $loyalty_options = array();
    $total_posts     = 0;
    if ( ! empty( $GLOBALS['wp_query']->posts ) ) {
        $total_posts = count( $GLOBALS['wp_query']->posts );
        foreach ( $GLOBALS['wp_query']->posts as $p ) {
            $slug = get_post_meta( $p->ID, 'loyalty_program_slug', true );
            if ( ! empty( $slug ) && ! isset( $loyalty_options[ $slug ] ) ) {
                $loyalty_options[ $slug ] = funna_format_slug( $slug );
            }
        }
        asort( $loyalty_options );
    }
    $pill_base     = 'px-2.5 py-1 text-[11px] font-semibold rounded-full border transition-all cursor-pointer shrink-0 whitespace-nowrap';
    $pill_inactive = 'bg-funna-cream text-funna-navy border-funna-navy/10 hover:border-funna-teal hover:text-funna-teal';
    $pill_active   = 'bg-funna-red text-white border-funna-red shadow-sm shadow-funna-red/20';
    ?>

    <section data-filter-bar class="rounded-2xl border border-funna-navy/10 bg-white/85 backdrop-blur-sm p-3 md:px-4 md:py-3 mb-5 reveal space-y-2.5">
        <div class="flex flex-wrap items-center gap-x-3 gap-y-2 pb-2 border-b border-funna-navy/10">
            <?php get_template_part('template-parts/geo-filter-controls'); ?>
            <div class="flex flex-wrap items-center justify-between sm:justify-end gap-2 w-full sm:w-auto sm:ml-auto">
                <label class="sr-only" for="filter-sort-select">Sort stays</label>
                <select id="filter-sort-select"
                        data-filter-sort
                        class="px-2.5 py-1 text-[11px] font-semibold rounded-full border border-funna-navy/15 bg-funna-cream text-funna-navy hover:border-funna-teal focus:outline-none focus:border-funna-teal cursor-pointer">
                    <option value="featured">Featured</option>
                    <option value="points-asc">Lowest Points</option>
                    <option value="cash-desc">Highest Cash Value</option>
                    <option value="cpp-desc">Best CPP Value</option>
                </select>
                <span data-filter-count class="text-xs font-semibold text-funna-navy/70 whitespace-nowrap">
                    Showing <?php echo esc_html( $total_posts ); ?> of <?php echo esc_html( $total_posts ); ?>
                </span>
                <button type="button" data-filter-reset class="text-xs font-bold text-funna-teal hover:text-funna-red underline underline-offset-2 transition-colors cursor-pointer">
                    Reset
                </button>
            </div>
        </div>

        <div class="flex flex-wrap items-center gap-x-3 gap-y-2">
            <?php if ( ! empty( $loyalty_options ) ) : ?>
                <div class="max-w-full flex items-center gap-1.5 flex-nowrap overflow-x-auto no-scrollbar md:flex-wrap" data-filter-group="loyalty">
                    <span class="text-[10px] uppercase tracking-wider font-bold text-funna-navy/50 shrink-0 mr-0.5">Program</span>
                    <button type="button" data-filter-value="all" aria-pressed="true" class="<?php echo esc_attr( "$pill_base $pill_active" ); ?>">All</button>
                    <?php foreach ( $loyalty_options as $slug => $label ) : ?>
                        <button type="button" data-filter-value="<?php echo esc_attr( $slug ); ?>" aria-pressed="false" class="<?php echo esc_attr( "$pill_base $pill_inactive" ); ?>"><?php echo esc_html( $label ); ?></button>
                    <?php endforeach; ?>
                </div>
                <span class="hidden xl:block h-4 w-px bg-funna-navy/15" aria-hidden="true"></span>
            <?php endif; ?>

            <div class="max-w-full flex items-center gap-1.5 flex-nowrap overflow-x-auto no-scrollbar md:flex-wrap" data-filter-group="points">
                <span class="text-[10px] uppercase tracking-wider font-bold text-funna-navy/50 shrink-0 mr-0.5">Points</span>
                <button type="button" data-filter-value="all" aria-pressed="true" class="<?php echo esc_attr( "$pill_base $pill_active" ); ?>">All</button>
                <button type="button" data-filter-value="under-30k" aria-pressed="false" class="<?php echo esc_attr( "$pill_base $pill_inactive" ); ?>">&lt;30k</button>
                <button type="button" data-filter-value="30k-45k" aria-pressed="false" class="<?php echo esc_attr( "$pill_base $pill_inactive" ); ?>">30k–45k</button>
                <button type="button" data-filter-value="45k-plus" aria-pressed="false" class="<?php echo esc_attr( "$pill_base $pill_inactive" ); ?>">45k+</button>
            </div>

            <span class="hidden xl:block h-4 w-px bg-funna-navy/15" aria-hidden="true"></span>

            <div class="max-w-full flex items-center gap-1.5 flex-nowrap overflow-x-auto no-scrollbar">
                <button type="button" data-filter-toggle="fees-waived" aria-pressed="false" class="<?php echo esc_attr( "$pill_base $pill_inactive" ); ?> inline-flex items-center gap-1">
                    <i data-lucide="check-circle" class="w-3.5 h-3.5"></i>
                    Resort Fees Waived
                </button>
                <label class="sr-only" for="filter-partner-select">Card Points Partner</label>
                <select id="filter-partner-select"
                        data-filter-select="partner"
                        class="px-2.5 py-1 text-[11px] font-semibold rounded-full border border-funna-navy/15 bg-funna-cream text-funna-navy hover:border-funna-teal focus:outline-none focus:border-funna-teal cursor-pointer shrink-0">
                    <option value="all">All Card Points</option>
                    <option value="chase">Chase</option>
                    <option value="amex">Amex</option>
                    <option value="capital one">Capital One</option>
                    <option value="citi">Citi</option>
                    <option value="bilt">Bilt</option>
                </select>
            </div>
        </div>
    </section>

    <div data-filter-grid class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5 md:gap-6">
        <?php $i = 1; if ( have_posts() ) : while ( have_posts() ) : the_post();
            $pid          = get_the_ID();
            $geo          = funna_get_post_geo_meta($pid);
            $points_low   = get_post_meta($pid, 'points_cost_low', true);
            $cash_low     = get_post_meta($pid, 'cash_rate_low', true);
            $city         = get_post_meta($pid, 'city', true);
            $loc_pill     = implode(', ', array_filter(array($geo['destination_name'] ?: $city, $geo['country'])));
            $vibe         = get_post_meta($pid, 'content_intro_vibe', true);
            $loyalty_slug   = strtolower(trim((string) get_post_meta($pid, 'loyalty_program_slug', true)));
            $is_independent = ($loyalty_slug === 'independent-cash' || $loyalty_slug === 'independent-luxury' || !is_numeric($points_low) || (float) $points_low <= 0);
            $fees_waived    = !$is_independent && funna_meta_bool($pid, 'waives_resort_fees_on_award');
            $hero_url       = funna_image_or_fallback(
                get_post_meta($pid, 'hero_image_url', true),
                'https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=1000&q=80'
            );
            $loyalty = $is_independent ? 'Boutique / Cash & Portal Stay' : (funna_format_slug($loyalty_slug) ?: 'Points Partner');
            if ($is_independent) {
                $pts_text = (is_numeric($cash_low) && (float) $cash_low > 0) ? 'From $' . number_format((float) $cash_low) . '/nt' : 'Boutique / Cash & Portal Stay';
            } else {
                $pts_text = 'From ' . number_format((float) $points_low) . ' pts/nt';
            }
            $cash_text   = (!$is_independent && is_numeric($cash_low)) ? 'Cash ~$' . number_format((float) $cash_low) : '';
            $delay_class = 'reveal-delay-' . (($i % 3 == 0) ? 3 : ($i % 3));

            $raw_partners  = $is_independent ? array() : get_post_meta($pid, 'transfer_partners', true);
            $partner_norms = array();
            if (is_array($raw_partners)) {
                foreach ($raw_partners as $rp) {
                    $norm_p = strtolower(trim((string) $rp));
                    $norm_p = str_replace('american express', 'amex', $norm_p);
                    if ($norm_p !== '' && !in_array($norm_p, $partner_norms, true)) {
                        $partner_norms[] = $norm_p;
                    }
                }
            }
            $partners_attr = implode('|', $partner_norms);
            $cpp_attr      = (is_numeric($cash_low) && is_numeric($points_low) && (float) $points_low > 0)
                ? round(((float) $cash_low / (float) $points_low) * 100, 4)
                : '';
        ?>
            <article data-filter-card
                     data-index="<?php echo esc_attr($i); ?>"
                     data-region="<?php echo esc_attr($geo['region_slug']); ?>"
                     data-region-label="<?php echo esc_attr($geo['region']); ?>"
                     data-country="<?php echo esc_attr($geo['country_slug']); ?>"
                     data-country-label="<?php echo esc_attr($geo['country']); ?>"
                     data-dest="<?php echo esc_attr($geo['dest_slug']); ?>"
                     data-dest-label="<?php echo esc_attr($geo['destination_name']); ?>"
                     data-loyalty="<?php echo esc_attr($loyalty_slug); ?>"
                     data-points-low="<?php echo esc_attr(is_numeric($points_low) ? $points_low : ''); ?>"
                     data-cash-low="<?php echo esc_attr(is_numeric($cash_low) ? $cash_low : ''); ?>"
                     data-cpp="<?php echo esc_attr($cpp_attr); ?>"
                     data-transfer-partners="<?php echo esc_attr($partners_attr); ?>"
                     data-fees-waived="<?php echo $fees_waived ? 'true' : 'false'; ?>"
                     class="group reveal <?php echo esc_attr($delay_class); ?> bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden hover:shadow-xl hover:shadow-funna-navy/10 hover:-translate-y-1 transition-all duration-300 flex flex-col">

                <div class="relative h-48 overflow-hidden bg-funna-navy">
                    <img src="<?php echo esc_url($hero_url); ?>"
                         loading="<?php echo $i <= 6 ? 'eager' : 'lazy'; ?>"
                         class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500 ease-out"
                         alt="<?php echo esc_attr(get_the_title()); ?>">

                    <div class="absolute top-3.5 left-3.5 max-w-[calc(100%-5.75rem)] bg-funna-navy/85 backdrop-blur-md border border-white/20 px-3 py-1 rounded-full text-[10px] font-black text-white tracking-wider uppercase shadow-md">
                        <span class="flex items-center gap-1.5">
                            <i data-lucide="star" class="w-3 h-3 text-funna-teal flex-shrink-0"></i>
                            <span class="truncate"><?php echo esc_html($loyalty); ?></span>
                        </span>
                    </div>

                    <?php echo funna_render_save_button($pid, 'card', 'absolute top-3 right-3 z-20'); ?>
                    <?php if (function_exists('funna_render_compare_button')) : ?>
                        <?php echo funna_render_compare_button($pid, 'card', 'absolute bottom-3 right-3 z-20'); ?>
                    <?php endif; ?>
                </div>

                <div class="p-5 flex flex-col flex-grow">
                    <div class="flex items-center justify-between gap-2 mb-1.5 text-[10px] font-black uppercase tracking-wider">
                        <span class="text-funna-teal shrink-0"><?php echo esc_html($pts_text); ?></span>
                        <?php if (!empty($loc_pill)) : ?>
                            <span class="inline-flex items-center gap-1 bg-funna-cream text-funna-navy/80 border border-funna-navy/10 px-2 py-0.5 rounded-full truncate">
                                <i data-lucide="map-pin" class="w-3 h-3 text-funna-red flex-shrink-0"></i>
                                <span class="truncate"><?php echo esc_html($loc_pill); ?></span>
                            </span>
                        <?php endif; ?>
                    </div>

                    <h2 class="text-xl md:text-2xl font-black text-funna-navy mb-2 font-heading leading-snug group-hover:text-funna-teal transition-colors">
                        <a href="<?php the_permalink(); ?>"><?php the_title(); ?></a>
                    </h2>

                    <?php if (!empty($vibe)) : ?>
                        <p class="text-gray-500 text-xs md:text-sm leading-relaxed line-clamp-2 mb-3">
                            <?php echo esc_html($vibe); ?>
                        </p>
                    <?php endif; ?>

                    <?php
                    $stay_meta_note = !empty($cash_text) ? $cash_text : ($fees_waived ? 'No Resort Fees on Points' : '');
                    if ($stay_meta_note !== '') :
                    ?>
                        <p class="text-[11px] font-bold text-gray-500 mb-3">
                            <?php echo esc_html($stay_meta_note); ?>
                        </p>
                    <?php endif; ?>

                    <div class="mt-auto pt-3 border-t border-gray-100 flex items-center justify-between gap-2">
                        <?php echo funna_render_save_button($pid, 'inline'); ?>
                        <a href="<?php the_permalink(); ?>"
                           class="inline-flex items-center justify-center px-4 py-2 bg-funna-red text-white text-[10px] font-black tracking-brand rounded-full hover:bg-funna-navy transition-colors shrink-0">
                            View Details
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
        <h3 class="text-xl font-black text-funna-navy font-heading mb-1.5">No Stays Match Your Filters</h3>
        <p class="text-gray-500 text-sm mb-4">Try broadening your loyalty program, points tier, or award perk selection.</p>
        <button type="button" data-filter-reset class="px-6 py-2.5 bg-funna-red text-white text-[10px] font-black tracking-brand rounded-full hover:bg-funna-navy transition-colors">
            Reset Filters
        </button>
    </div>
</main>

<?php get_footer(); ?>
