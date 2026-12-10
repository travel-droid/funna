<?php get_header(); ?>

<main class="max-w-7xl mx-auto px-6 sm:px-8 lg:px-10 pt-24 md:pt-28 pb-12">

    <header class="mb-4 max-w-3xl reveal">
        <span class="eyebrow">Explore the World</span>
        <h1 class="text-3xl md:text-5xl font-black text-funna-navy mb-2 font-heading leading-tight">
            Destinations
        </h1>
        <p class="text-gray-500 text-sm md:text-base leading-relaxed">
            Browse by region, country, or trip style to uncover curated points sweet spots, luxury award stays, and local dining.
        </p>
    </header>

    <?php
    $dest_posts   = !empty($GLOBALS['wp_query']->posts) ? $GLOBALS['wp_query']->posts : array();
    $total_posts  = count($dest_posts);
    $type_options = array();

    foreach ($dest_posts as $p) {
        $dts = get_post_meta($p->ID, 'destination_types', true);
        if (is_array($dts)) {
            foreach ($dts as $dt) {
                $dt = function_exists('funna_normalize_destination_type_label')
                    ? funna_normalize_destination_type_label($dt)
                    : trim((string) $dt);
                if ($dt !== '') {
                    $type_options[sanitize_title($dt)] = $dt;
                }
            }
        }
    }
    asort($type_options);

    $pill_base     = 'px-2.5 py-1 text-[11px] font-semibold rounded-full border transition-all cursor-pointer shrink-0 whitespace-nowrap';
    $pill_inactive = 'bg-funna-cream text-funna-navy border-funna-navy/10 hover:border-funna-teal hover:text-funna-teal';
    $pill_active   = 'bg-funna-red text-white border-funna-red shadow-sm shadow-funna-red/20';
    ?>

    <section data-filter-bar data-default-view="region" class="rounded-2xl border border-funna-navy/10 bg-white/85 backdrop-blur-sm p-3 md:px-4 md:py-3 mb-6 reveal space-y-2.5">
        <div class="flex flex-wrap items-center gap-x-3 gap-y-2">
            <?php get_template_part('template-parts/geo-filter-controls', null, array('posts' => $dest_posts)); ?>

            <div class="flex flex-wrap items-center justify-between sm:justify-end gap-2 w-full sm:w-auto sm:ml-auto">
                <div class="inline-flex items-center rounded-full border border-funna-navy/15 bg-funna-cream p-0.5" role="group" aria-label="Destinations View Mode">
                    <button type="button" data-view-toggle="region" aria-pressed="true"
                            class="px-2.5 py-1 text-[11px] font-bold rounded-full transition-all cursor-pointer bg-funna-navy text-white inline-flex items-center gap-1">
                        <i data-lucide="layers" class="w-3 h-3"></i>
                        By Region
                    </button>
                    <button type="button" data-view-toggle="grid" aria-pressed="false"
                            class="px-2.5 py-1 text-[11px] font-bold rounded-full transition-all cursor-pointer text-funna-navy hover:text-funna-teal inline-flex items-center gap-1">
                        <i data-lucide="layout-grid" class="w-3 h-3"></i>
                        All Grid
                    </button>
                </div>

                <span data-filter-count class="text-xs font-semibold text-funna-navy/70 whitespace-nowrap">
                    Showing <?php echo esc_html($total_posts); ?> of <?php echo esc_html($total_posts); ?>
                </span>
                <button type="button" data-filter-reset class="text-xs font-bold text-funna-teal hover:text-funna-red underline underline-offset-2 transition-colors cursor-pointer">
                    Reset
                </button>
            </div>
        </div>

        <?php if (!empty($type_options)) : ?>
            <div class="pt-2 border-t border-funna-navy/10 max-w-full flex items-center gap-1.5 flex-nowrap overflow-x-auto no-scrollbar md:flex-wrap" data-filter-group="type">
                <span class="text-[10px] uppercase tracking-wider font-bold text-funna-navy/50 shrink-0 mr-0.5">Trip Type</span>
                <button type="button" data-filter-value="all" aria-pressed="true" class="<?php echo esc_attr("$pill_base $pill_active"); ?>">All Types</button>
                <?php foreach ($type_options as $tslug => $tlabel) : ?>
                    <button type="button" data-filter-value="<?php echo esc_attr($tslug); ?>" aria-pressed="false" class="<?php echo esc_attr("$pill_base $pill_inactive"); ?>"><?php echo esc_html($tlabel); ?></button>
                <?php endforeach; ?>
            </div>
        <?php endif; ?>
    </section>

    <div data-grouped-container class="space-y-8 hidden"></div>

    <div data-filter-grid class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5 md:gap-6">
        <?php
        $i = 1;
        if (have_posts()) : while (have_posts()) : the_post();
            $pid      = get_the_ID();
            $geo      = funna_get_post_geo_meta($pid);
            $hero_url = funna_image_or_fallback(
                get_post_meta($pid, 'hero_image_url', true),
                'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1000&q=80'
            );
            $weather   = get_post_meta($pid, 'weather_vibe', true);
            $intro     = get_post_meta($pid, 'content_intro_vibe', true);
            $airports  = get_post_meta($pid, 'closest_airports', true);
            $dest_types = get_post_meta($pid, 'destination_types', true);
            $type_slugs = array();
            $type_labels = array();
            if (is_array($dest_types)) {
                foreach ($dest_types as $dt) {
                    $dt = function_exists('funna_normalize_destination_type_label')
                        ? funna_normalize_destination_type_label($dt)
                        : trim((string) $dt);
                    if ($dt !== '') {
                        $ts = sanitize_title($dt);
                        if (!in_array($ts, $type_slugs, true)) {
                            $type_slugs[]  = $ts;
                            $type_labels[] = $dt;
                        }
                    }
                }
            }
            $region_url = '';
            if (!empty($geo['region_slug'])) {
                $rterm = get_term_by('slug', $geo['region_slug'], 'geo_region');
                if ($rterm && !is_wp_error($rterm)) {
                    $rlink = get_term_link($rterm, 'geo_region');
                    if (!is_wp_error($rlink)) {
                        $region_url = $rlink;
                    }
                }
            }
            $loc_label = implode(', ', array_filter(array($geo['destination_name'], $geo['country'])));
            $delay_class = 'reveal-delay-' . (($i % 3 == 0) ? 3 : ($i % 3));
        ?>
            <article data-filter-card
                     data-index="<?php echo esc_attr($i); ?>"
                     data-region="<?php echo esc_attr($geo['region_slug']); ?>"
                     data-region-label="<?php echo esc_attr($geo['region']); ?>"
                     data-region-url="<?php echo esc_url($region_url); ?>"
                     data-country="<?php echo esc_attr($geo['country_slug']); ?>"
                     data-country-label="<?php echo esc_attr($geo['country']); ?>"
                     data-dest="<?php echo esc_attr($geo['dest_slug']); ?>"
                     data-dest-label="<?php echo esc_attr($geo['destination_name']); ?>"
                     data-types="<?php echo esc_attr(implode('|', $type_slugs)); ?>"
                     class="group reveal <?php echo esc_attr($delay_class); ?> bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden hover:shadow-xl hover:shadow-funna-navy/10 hover:-translate-y-1 transition-all duration-300 flex flex-col">

                <div class="relative h-48 overflow-hidden bg-funna-navy">
                    <img <?php echo funna_responsive_image_attrs($hero_url, 'card', ($i === 1) ? 'lcp' : (($i <= 3) ? 'eager' : 'lazy')); ?>
                         class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500 ease-out"
                         alt="<?php echo esc_attr(get_the_title()); ?>">

                    <?php if (!empty($geo['region']) || !empty($geo['country'])) : ?>
                        <div class="absolute top-3.5 left-3.5 max-w-[calc(100%-1.75rem)] bg-funna-navy/85 backdrop-blur-md border border-white/20 px-3 py-1 rounded-full text-[10px] font-black text-white tracking-wider uppercase shadow-md">
                            <span class="flex items-center gap-1.5">
                                <i data-lucide="compass" class="w-3 h-3 text-funna-teal flex-shrink-0"></i>
                                <span class="truncate"><?php echo esc_html($geo['country'] ?: $geo['region']); ?></span>
                            </span>
                        </div>
                    <?php endif; ?>
                </div>

                <div class="p-5 flex flex-col flex-grow">
                    <div class="flex items-center justify-between gap-2 mb-1.5 text-[10px] font-black uppercase tracking-wider">
                        <span class="text-funna-teal flex items-center gap-1 truncate">
                            <i data-lucide="map-pin" class="w-3 h-3 text-funna-red flex-shrink-0"></i>
                            <?php echo esc_html($loc_label ?: 'Featured Guide'); ?>
                        </span>
                        <?php if (!empty($airports) && is_array($airports)) : ?>
                            <span class="text-gray-400 shrink-0"><?php echo esc_html(implode(' / ', array_slice($airports, 0, 2))); ?></span>
                        <?php endif; ?>
                    </div>

                    <h2 class="text-xl md:text-2xl font-black text-funna-navy mb-2 font-heading leading-snug group-hover:text-funna-teal transition-colors">
                        <?php the_title(); ?>
                    </h2>

                    <?php if (!empty($intro)) : ?>
                        <p class="text-gray-500 text-xs md:text-sm leading-relaxed line-clamp-2 mb-3">
                            <?php echo esc_html($intro); ?>
                        </p>
                    <?php endif; ?>

                    <?php if (!empty($type_labels)) : ?>
                        <div class="flex flex-wrap gap-1.5 mb-3">
                            <?php foreach (array_slice($type_labels, 0, 2) as $tl) : ?>
                                <span class="text-[10px] font-bold bg-funna-cream text-funna-navy/80 border border-funna-navy/10 px-2 py-0.5 rounded-full">
                                    <?php echo esc_html($tl); ?>
                                </span>
                            <?php endforeach; ?>
                        </div>
                    <?php endif; ?>

                    <div class="mt-auto pt-3 border-t border-gray-100 flex items-center justify-between gap-3">
                        <span class="text-xs font-bold text-gray-500 truncate">
                            <?php echo !empty($weather) ? esc_html($weather) : 'Points & Award Guide'; ?>
                        </span>
                        <a href="<?php the_permalink(); ?>"
                           class="inline-flex items-center justify-center px-4 py-2 bg-funna-red text-white text-[10px] font-black tracking-brand rounded-full hover:bg-funna-navy transition-colors shrink-0">
                            Explore Guide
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
        <h3 class="text-xl font-black text-funna-navy font-heading mb-1.5">No Destinations Match Your Filters</h3>
        <p class="text-gray-500 text-sm mb-4">Try broadening your region, country, or trip type selection.</p>
        <button type="button" data-filter-reset class="px-6 py-2.5 bg-funna-red text-white text-[10px] font-black tracking-brand rounded-full hover:bg-funna-navy transition-colors">
            Reset Filters
        </button>
    </div>
</main>

<?php get_footer(); ?>
