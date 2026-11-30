<?php get_header(); ?>

<?php
$dining_fallback = 'https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=1000&q=80';
?>

<main class="max-w-7xl mx-auto px-6 sm:px-8 lg:px-12 py-32">

    <header class="mb-12 max-w-3xl reveal">
        <span class="eyebrow">Culinary Guide</span>
        <h1 class="text-5xl md:text-7xl font-black text-funna-navy mb-6 font-heading leading-tight">
            Curated Dining
        </h1>
        <p class="text-gray-500 text-xl leading-relaxed">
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
    $pill_base     = 'px-4 py-2 rounded-full text-[11px] font-black uppercase tracking-wider border transition-all cursor-pointer';
    $pill_inactive = 'bg-funna-cream text-funna-navy border-funna-navy/10 hover:border-funna-teal hover:text-funna-teal';
    $pill_active   = 'bg-funna-red text-white border-funna-red shadow-md shadow-funna-red/20';
    ?>

    <section data-filter-bar class="bg-white rounded-[2rem] border border-gray-100 shadow-sm p-6 md:p-8 mb-12 space-y-6 reveal">
        <div class="flex flex-wrap items-center justify-between gap-4 border-b border-gray-100 pb-4">
            <div class="flex items-center gap-2.5 text-funna-navy">
                <i data-lucide="sliders-horizontal" class="w-4 h-4 text-funna-teal"></i>
                <span class="text-xs font-black uppercase tracking-[0.2em]">Filter Dining</span>
            </div>
            <span data-filter-count class="text-[11px] font-black uppercase tracking-[0.18em] text-funna-navy bg-funna-cream px-4 py-1.5 rounded-full">
                Showing <?php echo esc_html( $total_posts ); ?> of <?php echo esc_html( $total_posts ); ?>
            </span>
        </div>

        <div class="flex flex-col md:flex-row md:items-center gap-6 justify-between">
            <?php if ( ! empty( $price_options ) ) : ?>
                <div class="space-y-2">
                    <span class="block text-[10px] font-black uppercase tracking-[0.2em] text-gray-400">Price Tier</span>
                    <div class="flex flex-wrap gap-2" data-filter-group="price">
                        <button type="button" data-filter-value="all" aria-pressed="true" class="<?php echo esc_attr( "$pill_base $pill_active" ); ?>">All Prices</button>
                        <?php foreach ( $price_options as $tier ) : ?>
                            <button type="button" data-filter-value="<?php echo esc_attr( $tier ); ?>" aria-pressed="false" class="<?php echo esc_attr( "$pill_base $pill_inactive" ); ?>"><?php echo esc_html( $tier ); ?></button>
                        <?php endforeach; ?>
                    </div>
                </div>
            <?php endif; ?>

            <div class="space-y-2">
                <span class="block text-[10px] font-black uppercase tracking-[0.2em] text-gray-400">Family Options</span>
                <div class="flex flex-wrap gap-2">
                    <button type="button" data-filter-toggle="family" aria-pressed="false" class="<?php echo esc_attr( "$pill_base $pill_inactive" ); ?> inline-flex items-center gap-1.5">
                        <i data-lucide="users" class="w-3.5 h-3.5"></i>
                        Family-Friendly
                    </button>
                    <button type="button" data-filter-toggle="kids-menu" aria-pressed="false" class="<?php echo esc_attr( "$pill_base $pill_inactive" ); ?> inline-flex items-center gap-1.5">
                        <i data-lucide="smile" class="w-3.5 h-3.5"></i>
                        Kids Menu
                    </button>
                </div>
            </div>
        </div>
    </section>

    <div data-filter-grid class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-12">
        <?php
        $i = 1;
        if ( have_posts() ) : while ( have_posts() ) : the_post();
            $pid          = get_the_ID();
            $hero_url     = funna_image_or_fallback(get_post_meta($pid, 'hero_image_url', true), $dining_fallback);
            $price_tier   = trim((string) get_post_meta($pid, 'price_tier', true));
            $family_ok    = funna_meta_bool($pid, 'is_family_friendly');
            $kids_menu    = funna_meta_bool($pid, 'kids_menu_available');
            $vibe         = get_post_meta($pid, 'vibe', true);
            $location     = funna_format_slug(get_post_meta($pid, 'location_slug', true));
            $cuisines     = get_post_meta($pid, 'cuisine_type', true);
            $cuisine_text = (!empty($cuisines) && is_array($cuisines)) ? implode(' • ', array_slice($cuisines, 0, 2)) : 'Curated Kitchen';
            $badge_parts  = array_filter(array($price_tier, $cuisine_text));
            $badge_label  = !empty($badge_parts) ? implode(' • ', $badge_parts) : 'Verified Table';
            $delay_class  = 'reveal-delay-' . (($i % 3 == 0) ? 3 : ($i % 3));
        ?>
            <article data-filter-card
                     data-price="<?php echo esc_attr($price_tier); ?>"
                     data-family="<?php echo $family_ok ? 'true' : 'false'; ?>"
                     data-kids-menu="<?php echo $kids_menu ? 'true' : 'false'; ?>"
                     class="group reveal <?php echo esc_attr($delay_class); ?> bg-white rounded-[2.5rem] shadow-sm border border-gray-100 overflow-hidden hover:shadow-2xl hover:shadow-funna-navy/10 hover:-translate-y-1.5 transition-all duration-500 flex flex-col">
                <div class="relative h-72 overflow-hidden bg-funna-navy">
                    <img src="<?php echo esc_url($hero_url); ?>"
                         class="w-full h-full object-cover group-hover:scale-110 transition-transform duration-700 ease-out"
                         alt="<?php echo esc_attr(get_the_title()); ?>">

                    <div class="absolute top-6 left-6 max-w-[calc(100%-3rem)] bg-funna-navy/85 backdrop-blur-md border border-white/20 px-4 py-2 rounded-full text-[10px] font-black text-white tracking-wider uppercase shadow-lg">
                        <span class="flex items-center gap-2">
                            <i data-lucide="utensils" class="w-3.5 h-3.5 text-funna-teal flex-shrink-0"></i>
                            <span class="truncate"><?php echo esc_html($badge_label); ?></span>
                        </span>
                    </div>
                </div>

                <div class="p-10 flex flex-col flex-grow">
                    <?php if (!empty($location)) : ?>
                        <p class="text-funna-teal font-black text-[10px] tracking-brand mb-3 flex items-center gap-2">
                            <i data-lucide="map-pin" class="w-3.5 h-3.5 text-funna-red flex-shrink-0"></i>
                            <?php echo esc_html($location); ?>
                        </p>
                    <?php endif; ?>

                    <h2 class="text-3xl font-black text-funna-navy mb-4 font-heading group-hover:text-funna-teal transition-colors duration-300">
                        <?php the_title(); ?>
                    </h2>

                    <?php if (!empty($vibe)) : ?>
                        <p class="text-gray-500 text-sm mb-8 line-clamp-2">
                            <?php echo esc_html($vibe); ?>
                        </p>
                    <?php endif; ?>

                    <div class="mt-auto">
                        <a href="<?php the_permalink(); ?>"
                           class="inline-flex items-center justify-center px-8 py-3.5 bg-funna-red text-white text-[10px] font-black tracking-brand rounded-full hover:bg-funna-navy transition-all transform hover:-translate-y-0.5 shadow-xl shadow-funna-red/20 active:scale-95">
                            View Restaurant
                            <i data-lucide="arrow-right" class="w-4 h-4 ml-2 group-hover:translate-x-1 transition-transform"></i>
                        </a>
                    </div>
                </div>
            </article>
        <?php $i++; endwhile; else : ?>
            <div class="col-span-full bg-white rounded-[2rem] p-12 text-center border border-gray-100 text-gray-500">
                No dining guides published yet.
            </div>
        <?php endif; ?>
    </div>

    <div data-filter-empty class="hidden bg-white rounded-[2.5rem] border border-gray-100 shadow-sm p-12 text-center mt-8">
        <div class="w-14 h-14 mx-auto mb-5 rounded-full bg-funna-cream flex items-center justify-center text-funna-navy">
            <i data-lucide="search-x" class="w-6 h-6"></i>
        </div>
        <h3 class="text-2xl font-black text-funna-navy font-heading mb-2">No Restaurants Match Your Filters</h3>
        <p class="text-gray-500 mb-6">Try clearing the price tier or family-friendly filters to see all curated tables.</p>
        <button type="button" data-filter-reset class="px-8 py-3 bg-funna-red text-white text-[11px] font-black tracking-brand rounded-full hover:bg-funna-navy transition-colors">
            Reset Filters
        </button>
    </div>
</main>

<?php get_footer(); ?>
