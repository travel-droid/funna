<?php
/**
 * Activity Type Taxonomy Landing Page: /activity-type/museums-culture/, /activity-type/outdoor-nature/, etc.
 */
get_header();

$term = get_queried_object();
if (!$term || is_wp_error($term)) {
    get_footer();
    return;
}

$all_types = get_terms(array(
    'taxonomy'   => 'activity_type',
    'hide_empty' => true,
    'orderby'    => 'name',
    'order'      => 'ASC',
));
if (is_wp_error($all_types)) {
    $all_types = array();
}

$act_q = new WP_Query(array(
    'post_type'      => 'activities',
    'post_status'    => 'publish',
    'posts_per_page' => 200,
    'no_found_rows'  => true,
    'tax_query'      => array(
        array(
            'taxonomy' => 'activity_type',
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
            <li><a href="<?php echo esc_url(get_post_type_archive_link('activities')); ?>" class="hover:text-funna-teal transition-colors">Activities</a></li>
            <li aria-hidden="true" class="text-gray-300">&rsaquo;</li>
            <li aria-current="page" class="text-funna-navy font-black"><?php echo esc_html($term->name); ?></li>
        </ol>
    </nav>

    <header class="mb-5 max-w-3xl reveal">
        <span class="eyebrow">Activity Collection</span>
        <h1 class="text-3xl md:text-5xl font-black text-funna-navy mb-2 font-heading leading-tight">
            <?php echo esc_html($term->name); ?> Experiences
        </h1>
        <p class="text-gray-500 text-sm md:text-base leading-relaxed">
            Explore <?php echo esc_html(count($act_q->posts)); ?> curated <?php echo esc_html(strtolower($term->name)); ?> guides across our global destinations—with pacing, pricing, and insider tips.
        </p>
    </header>

    <div class="flex flex-wrap items-center justify-between gap-3 mb-6">
        <?php if (!empty($all_types)) : ?>
            <div class="flex items-center gap-1.5 overflow-x-auto no-scrollbar pb-1">
                <?php foreach ($all_types as $t) :
                    $tlink = get_term_link($t, 'activity_type');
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

        <a href="<?php echo esc_url(add_query_arg('type', $term->slug, get_post_type_archive_link('activities'))); ?>"
           class="text-xs font-black text-funna-teal hover:text-funna-red transition-colors whitespace-nowrap">
            Filter in Activities Archive &rarr;
        </a>
    </div>

    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5 md:gap-6">
        <?php foreach ($act_q->posts as $ap) :
            $pid      = $ap->ID;
            $geo      = funna_get_post_geo_meta($pid);
            $img      = funna_image_or_fallback(
                get_post_meta($pid, 'hero_image_url', true),
                'https://images.unsplash.com/photo-1469474968028-56623f02e42e?auto=format&fit=crop&w=1000&q=80'
            );
            $review   = get_post_meta($pid, 'content_review', true);
            $loc      = implode(', ', array_filter(array($geo['destination_name'], $geo['country'])));
            $duration = get_post_meta($pid, 'duration_hours', true);
            $dur_fmt  = (is_numeric($duration) && (float) $duration > 0) ? rtrim(rtrim(number_format((float) $duration, 1), '0'), '.') . ' hrs' : '';
            $inten    = trim((string) get_post_meta($pid, 'intensity_level', true)) ?: 'Relaxed';
            $cost     = get_post_meta($pid, 'cash_cost_adult', true);
            $is_free  = is_numeric($cost) && (int) $cost === 0;
            $cost_lbl = $is_free ? 'Free' : (is_numeric($cost) && (int) $cost > 0 ? 'From $' . number_format((float) $cost) : 'Ticketed');
        ?>
            <article class="group bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden hover:shadow-xl hover:shadow-funna-navy/10 hover:-translate-y-1 transition-all duration-300 flex flex-col">
                <div class="relative h-48 overflow-hidden bg-funna-navy">
                    <img src="<?php echo esc_url($img); ?>" alt="<?php echo esc_attr(get_the_title($pid)); ?>" loading="lazy"
                         class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500">
                    <div class="absolute top-3 left-3 max-w-[calc(100%-5.75rem)] bg-funna-navy/85 backdrop-blur-md border border-white/20 px-3 py-1 rounded-full text-[10px] font-black text-white uppercase tracking-wider truncate">
                        <?php echo esc_html($term->name); ?>
                    </div>
                    <?php echo funna_render_save_button($pid, 'card', 'absolute top-3 right-3 z-20'); ?>
                    <div class="absolute bottom-3 left-3 px-2.5 py-1 rounded-full text-[10px] font-black uppercase tracking-wider shadow-md <?php echo $is_free ? 'bg-funna-teal text-white' : 'bg-white/95 text-funna-navy'; ?>">
                        <?php echo esc_html($cost_lbl); ?>
                    </div>
                </div>
                <div class="p-5 flex flex-col flex-grow">
                    <?php if (!empty($loc)) : ?>
                        <p class="text-funna-navy/75 font-black text-[10px] uppercase tracking-wider mb-1.5 flex items-center gap-1">
                            <i data-lucide="map-pin" class="w-3 h-3 text-funna-red flex-shrink-0"></i>
                            <?php echo esc_html($loc); ?>
                        </p>
                    <?php endif; ?>
                    <h2 class="text-xl font-black text-funna-navy mb-2 font-heading leading-snug group-hover:text-funna-teal transition-colors">
                        <a href="<?php echo esc_url(get_permalink($pid)); ?>"><?php echo esc_html(get_the_title($pid)); ?></a>
                    </h2>
                    <?php if (!empty($review)) : ?>
                        <p class="text-gray-500 text-xs leading-relaxed line-clamp-2 mb-3"><?php echo esc_html($review); ?></p>
                    <?php endif; ?>
                    <div class="flex flex-wrap items-center gap-1.5 mb-3">
                        <?php if ($dur_fmt !== '') : ?>
                            <span class="inline-flex items-center gap-1 bg-funna-cream text-funna-navy px-2.5 py-0.5 rounded-full text-[10px] font-bold border border-funna-navy/10">
                                <i data-lucide="clock" class="w-3 h-3 text-funna-teal"></i>
                                <?php echo esc_html($dur_fmt); ?>
                            </span>
                        <?php endif; ?>
                        <span class="inline-flex items-center gap-1 bg-funna-cream text-funna-navy/80 px-2.5 py-0.5 rounded-full text-[10px] font-bold border border-funna-navy/10">
                            <?php echo esc_html($inten); ?>
                        </span>
                    </div>
                    <div class="mt-auto pt-3 border-t border-gray-100 flex items-center justify-between gap-2">
                        <?php echo funna_render_save_button($pid, 'inline'); ?>
                        <a href="<?php echo esc_url(get_permalink($pid)); ?>"
                           class="inline-flex items-center px-4 py-2 bg-funna-red text-white text-[10px] font-black tracking-brand rounded-full hover:bg-funna-navy transition-colors shrink-0">
                            View Guide <i data-lucide="arrow-right" class="w-3.5 h-3.5 ml-1"></i>
                        </a>
                    </div>
                </div>
            </article>
        <?php endforeach; ?>
    </div>
</main>

<?php get_footer(); ?>
