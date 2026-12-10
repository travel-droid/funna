<?php get_header(); ?>

<?php
$dining_fallback = 'https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=1000&q=80';
?>

<main class="max-w-7xl mx-auto px-6 sm:px-8 lg:px-10 pt-24 md:pt-28 pb-12">

    <header class="mb-4 max-w-3xl reveal">
        <span class="eyebrow">Culinary Guide</span>
        <h1 class="text-3xl md:text-5xl font-black text-funna-navy mb-2 font-heading leading-tight">
            Dining
        </h1>
        <p class="text-gray-500 text-sm md:text-base leading-relaxed">
            Standout local tables, cliffside sunsets, and family-friendly favorites vetted for every itinerary.
        </p>
    </header>

    <?php
    $price_options = array();
    $total_posts   = 0;
    if ( ! empty( $GLOBALS['wp_query']->posts ) ) {
        $total_posts = count( $GLOBALS['wp_query']->posts );
        foreach ( $GLOBALS['wp_query']->posts as $p ) {
            $pt = trim( (string) get_post_meta( $p->ID, 'price_tier', true ) );
            if ( ! empty( $pt ) && ! in_array( $pt, $price_options, true ) ) {
                $price_options[] = $pt;
            }
        }
        usort( $price_options, function( $a, $b ) {
            return strlen( $a ) <=> strlen( $b );
        } );
    }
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
            <?php if ( ! empty( $price_options ) ) : ?>
                <div class="max-w-full flex items-center gap-1.5 flex-nowrap overflow-x-auto no-scrollbar md:flex-wrap" data-filter-group="price">
                    <span class="text-[10px] uppercase tracking-wider font-bold text-funna-navy/50 shrink-0 mr-0.5">Price</span>
                    <button type="button" data-filter-value="all" aria-pressed="true" class="<?php echo esc_attr( "$pill_base $pill_active" ); ?>">All Prices</button>
                    <?php foreach ( $price_options as $tier ) : ?>
                        <button type="button" data-filter-value="<?php echo esc_attr( $tier ); ?>" aria-pressed="false" class="<?php echo esc_attr( "$pill_base $pill_inactive" ); ?>"><?php echo esc_html( $tier ); ?></button>
                    <?php endforeach; ?>
                </div>
                <span class="hidden md:block h-4 w-px bg-funna-navy/15" aria-hidden="true"></span>
            <?php endif; ?>

            <div class="max-w-full flex items-center gap-1.5 flex-nowrap overflow-x-auto no-scrollbar md:flex-wrap">
                <button type="button" data-filter-toggle="accolade" aria-pressed="false" class="<?php echo esc_attr( "$pill_base $pill_inactive" ); ?> inline-flex items-center gap-1">
                    <i data-lucide="award" class="w-3.5 h-3.5"></i>
                    Michelin &amp; Award-Winning
                </button>
                <button type="button" data-filter-toggle="family" aria-pressed="false" class="<?php echo esc_attr( "$pill_base $pill_inactive" ); ?> inline-flex items-center gap-1">
                    <i data-lucide="users" class="w-3.5 h-3.5"></i>
                    Family-Friendly
                </button>
                <button type="button" data-filter-toggle="kids-menu" aria-pressed="false" class="<?php echo esc_attr( "$pill_base $pill_inactive" ); ?> inline-flex items-center gap-1">
                    <i data-lucide="smile" class="w-3.5 h-3.5"></i>
                    Kids Menu
                </button>
            </div>
        </div>
    </section>

    <div data-filter-grid class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5 md:gap-6">
        <?php
        $i = 1;
        if ( have_posts() ) : while ( have_posts() ) : the_post();
            $pid          = get_the_ID();
            $geo          = funna_get_post_geo_meta($pid);
            $hero_url     = funna_image_or_fallback(get_post_meta($pid, 'hero_image_url', true), $dining_fallback);
            $price_tier   = trim((string) get_post_meta($pid, 'price_tier', true));
            $accolade     = trim((string) get_post_meta($pid, 'accolade_badge', true));
            $neighborhood = trim((string) get_post_meta($pid, 'neighborhood', true));
            $is_michelin  = (stripos($accolade, 'Michelin') === 0 || strcasecmp($accolade, 'Bib Gourmand') === 0);
            $is_critic    = (strcasecmp($accolade, "Critic's Pick") === 0);
            $has_accolade = ($is_michelin || $is_critic);
            $family_ok    = funna_meta_bool($pid, 'is_family_friendly');
            $kids_menu    = funna_meta_bool($pid, 'kids_menu_available');
            $vibe         = get_post_meta($pid, 'vibe', true);
            $review       = get_post_meta($pid, 'content_review', true);
            $location     = implode(', ', array_filter(array($geo['destination_name'], $geo['country'])));
            if ($location === '') {
                $location = funna_format_slug(get_post_meta($pid, 'location_slug', true));
            }
            $loc_with_nbhd = !empty($neighborhood) ? $location . ' · ' . $neighborhood : $location;
            $cuisines     = get_post_meta($pid, 'cuisine_type', true);
            $cuisine_text = (!empty($cuisines) && is_array($cuisines)) ? implode(' • ', array_slice($cuisines, 0, 2)) : 'Curated Kitchen';
            $badge_parts  = array_filter(array($price_tier, $cuisine_text));
            $badge_label  = !empty($badge_parts) ? implode(' • ', $badge_parts) : 'Verified Table';
            $delay_class  = 'reveal-delay-' . (($i % 3 == 0) ? 3 : ($i % 3));
        ?>
            <article data-filter-card
                     data-region="<?php echo esc_attr($geo['region_slug']); ?>"
                     data-region-label="<?php echo esc_attr($geo['region']); ?>"
                     data-country="<?php echo esc_attr($geo['country_slug']); ?>"
                     data-country-label="<?php echo esc_attr($geo['country']); ?>"
                     data-dest="<?php echo esc_attr($geo['dest_slug']); ?>"
                     data-dest-label="<?php echo esc_attr($geo['destination_name']); ?>"
                     data-price="<?php echo esc_attr($price_tier); ?>"
                     data-accolade="<?php echo $has_accolade ? 'true' : 'false'; ?>"
                     data-family="<?php echo $family_ok ? 'true' : 'false'; ?>"
                     data-kids-menu="<?php echo $kids_menu ? 'true' : 'false'; ?>"
                     class="group reveal <?php echo esc_attr($delay_class); ?> bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden hover:shadow-xl hover:shadow-funna-navy/10 hover:-translate-y-1 transition-all duration-300 flex flex-col">
                <div class="relative h-48 overflow-hidden bg-funna-navy">
                    <img <?php echo funna_responsive_image_attrs($hero_url, 'card', ($i === 1) ? 'lcp' : (($i <= 3) ? 'eager' : 'lazy')); ?>
                         class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500 ease-out"
                         alt="<?php echo esc_attr(get_the_title()); ?>">

                    <div class="absolute top-3.5 left-3.5 max-w-[calc(100%-5.75rem)] bg-funna-navy/85 backdrop-blur-md border border-white/20 px-3 py-1 rounded-full text-[10px] font-black text-white tracking-wider uppercase shadow-md">
                        <span class="flex items-center gap-1.5">
                            <i data-lucide="utensils" class="w-3 h-3 text-funna-teal flex-shrink-0"></i>
                            <span class="truncate"><?php echo esc_html($badge_label); ?></span>
                        </span>
                    </div>

                    <?php echo funna_render_save_button($pid, 'card', 'absolute top-3 right-3 z-20'); ?>

                    <?php if ($has_accolade) : ?>
                        <div class="absolute bottom-3 left-3.5 px-2.5 py-0.5 rounded-full text-[10px] font-black uppercase tracking-wider shadow-md border <?php echo $is_michelin ? 'bg-amber-400 text-funna-navy border-amber-200' : 'bg-funna-teal text-funna-navy border-white/30'; ?>">
                            <span class="inline-flex items-center gap-1">
                                <i data-lucide="award" class="w-3 h-3 flex-shrink-0"></i>
                                <?php echo esc_html($accolade); ?>
                            </span>
                        </div>
                    <?php endif; ?>
                </div>

                <div class="p-5 flex flex-col flex-grow">
                    <div class="flex flex-wrap items-center justify-between gap-1.5 mb-2">
                        <?php if (!empty($loc_with_nbhd)) : ?>
                            <span class="inline-flex items-center gap-1 bg-funna-cream text-funna-navy/80 border border-funna-navy/10 px-2.5 py-0.5 rounded-full text-[10px] font-black uppercase tracking-wider max-w-full">
                                <i data-lucide="map-pin" class="w-3 h-3 text-funna-red flex-shrink-0"></i>
                                <span class="truncate"><?php echo esc_html($loc_with_nbhd); ?></span>
                            </span>
                        <?php endif; ?>
                        <span class="text-[10px] font-bold text-gray-400 truncate">
                            <?php echo !empty($vibe) ? esc_html($vibe) : ($family_ok ? 'Family-Friendly' : 'Curated Dining'); ?>
                        </span>
                    </div>

                    <h2 class="text-xl md:text-2xl font-black text-funna-navy mb-2 font-heading leading-snug group-hover:text-funna-teal transition-colors">
                        <a href="<?php the_permalink(); ?>"><?php the_title(); ?></a>
                    </h2>

                    <?php if (!empty($review) || !empty($vibe)) : ?>
                        <p class="text-gray-500 text-xs md:text-sm leading-relaxed mb-4 line-clamp-2">
                            <?php echo esc_html(!empty($review) ? $review : $vibe); ?>
                        </p>
                    <?php endif; ?>

                    <div class="mt-auto pt-3 border-t border-gray-100 flex items-center justify-between gap-2">
                        <?php echo funna_render_save_button($pid, 'inline'); ?>
                        <a href="<?php the_permalink(); ?>"
                           class="inline-flex items-center justify-center px-4 py-2 bg-funna-red text-white text-[10px] font-black tracking-brand rounded-full hover:bg-funna-navy transition-colors shrink-0">
                            View Table
                            <i data-lucide="arrow-right" class="w-3.5 h-3.5 ml-1.5 group-hover:translate-x-0.5 transition-transform"></i>
                        </a>
                    </div>
                </div>
            </article>
        <?php $i++; endwhile; else : ?>
            <div class="col-span-full bg-white rounded-2xl p-8 text-center border border-gray-100 text-gray-500">
                No dining guides published yet.
            </div>
        <?php endif; ?>
    </div>

    <div data-filter-empty class="hidden bg-white rounded-2xl border border-gray-100 shadow-sm p-8 text-center mt-6">
        <div class="w-12 h-12 mx-auto mb-3 rounded-full bg-funna-cream flex items-center justify-center text-funna-navy">
            <i data-lucide="search-x" class="w-5 h-5"></i>
        </div>
        <h3 class="text-xl font-black text-funna-navy font-heading mb-1.5">No Restaurants Match Your Filters</h3>
        <p class="text-gray-500 text-sm mb-4">Try clearing the price tier or family-friendly filters to see all curated tables.</p>
        <button type="button" data-filter-reset class="px-6 py-2.5 bg-funna-red text-white text-[10px] font-black tracking-brand rounded-full hover:bg-funna-navy transition-colors">
            Reset Filters
        </button>
    </div>
</main>

<?php get_footer(); ?>
