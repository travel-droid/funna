<?php
/**
 * Destination Type Landing Page: /type/beach-island/, /type/major-city/, etc.
 */
get_header();

$term = get_queried_object();
if (!$term || is_wp_error($term)) {
    get_footer();
    return;
}

$all_types = get_terms(array(
    'taxonomy'   => 'destination_type',
    'hide_empty' => true,
    'orderby'    => 'name',
    'order'      => 'ASC',
));
if (is_wp_error($all_types)) {
    $all_types = array();
}

$dest_q = new WP_Query(array(
    'post_type'      => 'destinations',
    'post_status'    => 'publish',
    'posts_per_page' => 48,
    'no_found_rows'  => true,
    'tax_query'      => array(
        array(
            'taxonomy' => 'destination_type',
            'field'    => 'term_id',
            'terms'    => $term->term_id,
        ),
    ),
));

$stays_q = new WP_Query(array(
    'post_type'      => 'accommodations',
    'post_status'    => 'publish',
    'posts_per_page' => 12,
    'no_found_rows'  => true,
    'tax_query'      => array(
        array(
            'taxonomy' => 'destination_type',
            'field'    => 'term_id',
            'terms'    => $term->term_id,
        ),
    ),
));
?>

<main class="max-w-7xl mx-auto px-6 sm:px-8 lg:px-10 pt-24 md:pt-28 pb-14">

    <nav aria-label="Breadcrumb" class="mb-3">
        <ol class="flex flex-wrap items-center gap-1.5 text-xs font-bold text-funna-navy/65">
            <li><a href="<?php echo esc_url(home_url('/')); ?>" class="hover:text-funna-teal transition-colors">Home</a></li>
            <li aria-hidden="true" class="text-gray-300">&rsaquo;</li>
            <li><a href="<?php echo esc_url(get_post_type_archive_link('destinations')); ?>" class="hover:text-funna-teal transition-colors">Destinations</a></li>
            <li aria-hidden="true" class="text-gray-300">&rsaquo;</li>
            <li aria-current="page" class="text-funna-navy font-black"><?php echo esc_html($term->name); ?></li>
        </ol>
    </nav>

    <header class="mb-5 max-w-3xl reveal">
        <span class="eyebrow">Trip Style Collection</span>
        <h1 class="text-3xl md:text-5xl font-black text-funna-navy mb-2 font-heading leading-tight">
            <?php echo esc_html($term->name); ?> Getaways on Points
        </h1>
        <p class="text-gray-500 text-sm md:text-base leading-relaxed">
            Curated <?php echo esc_html(strtolower($term->name)); ?> destinations and luxury award stays vetted for maximum points value.
        </p>
    </header>

    <?php if (!empty($all_types)) : ?>
        <div class="flex items-center gap-1.5 overflow-x-auto no-scrollbar pb-2 mb-6">
            <?php foreach ($all_types as $t) :
                $tlink = get_term_link($t, 'destination_type');
                if (is_wp_error($tlink)) continue;
                $is_cur = ((int) $t->term_id === (int) $term->term_id);
            ?>
                <a href="<?php echo esc_url($tlink); ?>"
                   class="px-3 py-1.5 rounded-full text-xs font-bold border transition-all shrink-0 whitespace-nowrap <?php echo $is_cur ? 'bg-funna-red text-white border-funna-red shadow-sm' : 'bg-funna-cream text-funna-navy border-funna-navy/10 hover:border-funna-teal hover:text-funna-teal'; ?>">
                    <?php echo esc_html($t->name); ?>
                </a>
            <?php endforeach; ?>
        </div>
    <?php endif; ?>

    <!-- Matching Destinations -->
    <section class="mb-10">
        <div class="flex flex-wrap items-center justify-between gap-2 mb-4">
            <h2 class="text-xl md:text-2xl font-black text-funna-navy font-heading">
                Featured <?php echo esc_html($term->name); ?> Destinations (<?php echo esc_html(count($dest_q->posts)); ?>)
            </h2>
            <a href="<?php echo esc_url(add_query_arg('type', $term->slug, get_post_type_archive_link('destinations'))); ?>"
               class="text-xs font-black text-funna-teal hover:text-funna-red transition-colors">
                Filter in Destinations Archive &rarr;
            </a>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5 md:gap-6">
            <?php foreach ($dest_q->posts as $dp) :
                $pid = $dp->ID;
                $geo = funna_get_post_geo_meta($pid);
                $img = funna_image_or_fallback(
                    get_post_meta($pid, 'hero_image_url', true),
                    'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1000&q=80'
                );
                $intro = get_post_meta($pid, 'content_intro_vibe', true);
                $loc   = implode(', ', array_filter(array($geo['destination_name'], $geo['country'])));
            ?>
                <article class="group bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden hover:shadow-xl hover:shadow-funna-navy/10 hover:-translate-y-1 transition-all duration-300 flex flex-col">
                    <div class="relative h-48 overflow-hidden bg-funna-navy">
                        <img <?php echo funna_responsive_image_attrs($img, 'card'); ?> alt="<?php echo esc_attr(get_the_title($pid)); ?>"
                             class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500">
                        <?php if (!empty($geo['region'])) : ?>
                            <div class="absolute top-3 left-3 bg-funna-navy/85 backdrop-blur-md border border-white/20 px-3 py-1 rounded-full text-[10px] font-black text-white uppercase tracking-wider">
                                <?php echo esc_html($geo['region']); ?>
                            </div>
                        <?php endif; ?>
                    </div>
                    <div class="p-5 flex flex-col flex-grow">
                        <?php if (!empty($loc)) : ?>
                            <p class="text-funna-teal font-black text-[10px] uppercase tracking-wider mb-1.5 flex items-center gap-1">
                                <i data-lucide="map-pin" class="w-3 h-3 text-funna-red flex-shrink-0"></i>
                                <?php echo esc_html($loc); ?>
                            </p>
                        <?php endif; ?>
                        <h3 class="text-xl font-black text-funna-navy mb-2 font-heading leading-snug group-hover:text-funna-teal transition-colors">
                            <?php echo esc_html(get_the_title($pid)); ?>
                        </h3>
                        <?php if (!empty($intro)) : ?>
                            <p class="text-gray-500 text-xs leading-relaxed line-clamp-2 mb-4"><?php echo esc_html($intro); ?></p>
                        <?php endif; ?>
                        <div class="mt-auto pt-3 border-t border-gray-100 flex justify-end">
                            <a href="<?php echo esc_url(get_permalink($pid)); ?>"
                               class="inline-flex items-center px-4 py-2 bg-funna-red text-white text-[10px] font-black tracking-brand rounded-full hover:bg-funna-navy transition-colors">
                                Explore Guide <i data-lucide="arrow-right" class="w-3.5 h-3.5 ml-1.5"></i>
                            </a>
                        </div>
                    </div>
                </article>
            <?php endforeach; ?>
        </div>
    </section>

    <?php if (!empty($stays_q->posts)) : ?>
        <section>
            <div class="flex flex-wrap items-center justify-between gap-2 mb-4">
                <h2 class="text-xl md:text-2xl font-black text-funna-navy font-heading">
                    Top Stays for <?php echo esc_html($term->name); ?>
                </h2>
                <a href="<?php echo esc_url(get_post_type_archive_link('accommodations')); ?>"
                   class="text-xs font-black text-funna-teal hover:text-funna-red transition-colors">
                    Browse All Stays &rarr;
                </a>
            </div>
            <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5 md:gap-6">
                <?php foreach ($stays_q->posts as $sp) :
                    $pid = $sp->ID;
                    $geo = funna_get_post_geo_meta($pid);
                    $img = funna_image_or_fallback(
                        get_post_meta($pid, 'hero_image_url', true),
                        'https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=1000&q=80'
                    );
                    $pts = get_post_meta($pid, 'points_cost_low', true);
                    $loc = implode(', ', array_filter(array($geo['destination_name'], $geo['country'])));
                ?>
                    <article class="group bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden hover:shadow-xl hover:shadow-funna-navy/10 hover:-translate-y-1 transition-all duration-300 flex flex-col">
                        <div class="relative h-44 overflow-hidden bg-funna-navy">
                            <img <?php echo funna_responsive_image_attrs($img, 'card'); ?> alt="<?php echo esc_attr(get_the_title($pid)); ?>"
                                 class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500">
                            <div class="absolute top-3 left-3 bg-funna-navy/85 backdrop-blur-md border border-white/20 px-3 py-1 rounded-full text-[10px] font-black text-white uppercase tracking-wider">
                                <?php echo is_numeric($pts) ? esc_html('From ' . number_format((float) $pts) . ' pts/nt') : 'Points Stay'; ?>
                            </div>
                        </div>
                        <div class="p-5 flex flex-col flex-grow">
                            <?php if (!empty($loc)) : ?>
                                <p class="text-funna-teal font-black text-[10px] uppercase tracking-wider mb-1.5 flex items-center gap-1">
                                    <i data-lucide="map-pin" class="w-3 h-3 text-funna-red flex-shrink-0"></i>
                                    <?php echo esc_html($loc); ?>
                                </p>
                            <?php endif; ?>
                            <h3 class="text-lg font-black text-funna-navy mb-3 font-heading leading-snug group-hover:text-funna-teal transition-colors">
                                <?php echo esc_html(get_the_title($pid)); ?>
                            </h3>
                            <div class="mt-auto pt-3 border-t border-gray-100 flex justify-end">
                                <a href="<?php echo esc_url(get_permalink($pid)); ?>"
                                   class="inline-flex items-center px-4 py-2 bg-funna-red text-white text-[10px] font-black tracking-brand rounded-full hover:bg-funna-navy transition-colors">
                                    View Details <i data-lucide="arrow-right" class="w-3.5 h-3.5 ml-1.5"></i>
                                </a>
                            </div>
                        </div>
                    </article>
                <?php endforeach; ?>
            </div>
        </section>
    <?php endif; ?>

</main>

<?php get_footer(); ?>
