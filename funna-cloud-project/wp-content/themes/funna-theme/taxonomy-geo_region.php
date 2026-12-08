<?php
/**
 * Geographic Hub Template: /explore/{region}/, /explore/{region}/{country}/, /explore/{region}/{country}/{city}/
 */
get_header();

$term = get_queried_object();
if (!$term || is_wp_error($term)) {
    get_footer();
    return;
}

$anc_ids = array_reverse(get_ancestors($term->term_id, 'geo_region', 'taxonomy'));
$ancestors = array();
foreach ($anc_ids as $aid) {
    $at = get_term($aid, 'geo_region');
    if ($at && !is_wp_error($at)) {
        $ancestors[] = $at;
    }
}

$child_terms = get_terms(array(
    'taxonomy'   => 'geo_region',
    'parent'     => $term->term_id,
    'hide_empty' => true,
    'orderby'    => 'name',
    'order'      => 'ASC',
));
if (is_wp_error($child_terms)) {
    $child_terms = array();
}

// Build archive pre-filter query args based on term depth (0=region, 1=country, 2=dest)
$depth = count($ancestors);
$filter_q_args = array();
if ($depth === 0) {
    $filter_q_args['region'] = $term->slug;
} elseif ($depth === 1) {
    $filter_q_args['region']  = $ancestors[0]->slug;
    $filter_q_args['country'] = $term->slug;
} else {
    $filter_q_args['region']  = $ancestors[0]->slug;
    $filter_q_args['country'] = $ancestors[1]->slug;
    $filter_q_args['dest']    = $term->slug;
}

$sections_cfg = array(
    'destinations' => array(
        'label'    => 'Destinations',
        'icon'     => 'compass',
        'cta'      => 'Explore Guide',
        'fallback' => 'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1000&q=80',
    ),
    'accommodations' => array(
        'label'    => 'Stays',
        'icon'     => 'bed-double',
        'cta'      => 'View Stay',
        'fallback' => 'https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=1000&q=80',
    ),
    'dining' => array(
        'label'    => 'Dining',
        'icon'     => 'utensils',
        'cta'      => 'View Table',
        'fallback' => 'https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=1000&q=80',
    ),
    'activities' => array(
        'label'    => 'Things to Do',
        'icon'     => 'zap',
        'cta'      => 'View Activity',
        'fallback' => 'https://images.unsplash.com/photo-1469474968028-56623f02e42e?auto=format&fit=crop&w=1000&q=80',
    ),
);

$section_posts = array();
$total_items   = 0;
foreach ($sections_cfg as $pt => $cfg) {
    $q = new WP_Query(array(
        'post_type'      => $pt,
        'post_status'    => 'publish',
        'posts_per_page' => 48,
        'no_found_rows'  => true,
        'tax_query'      => array(
            array(
                'taxonomy'         => 'geo_region',
                'field'            => 'term_id',
                'terms'            => $term->term_id,
                'include_children' => true,
            ),
        ),
    ));
    $section_posts[$pt] = $q->posts;
    $total_items += count($q->posts);
}
?>

<main class="max-w-7xl mx-auto px-6 sm:px-8 lg:px-10 pt-24 md:pt-28 pb-14">

    <nav aria-label="Breadcrumb" class="mb-3">
        <ol class="flex flex-wrap items-center gap-1.5 text-xs font-bold text-funna-navy/65">
            <li><a href="<?php echo esc_url(home_url('/')); ?>" class="hover:text-funna-teal transition-colors">Home</a></li>
            <li aria-hidden="true" class="text-gray-300">&rsaquo;</li>
            <li><a href="<?php echo esc_url(get_post_type_archive_link('destinations')); ?>" class="hover:text-funna-teal transition-colors">Explore</a></li>
            <?php foreach ($ancestors as $anc) :
                $alink = get_term_link($anc, 'geo_region');
                if (is_wp_error($alink)) continue;
            ?>
                <li aria-hidden="true" class="text-gray-300">&rsaquo;</li>
                <li><a href="<?php echo esc_url($alink); ?>" class="hover:text-funna-teal transition-colors"><?php echo esc_html($anc->name); ?></a></li>
            <?php endforeach; ?>
            <li aria-hidden="true" class="text-gray-300">&rsaquo;</li>
            <li aria-current="page" class="text-funna-navy font-black"><?php echo esc_html($term->name); ?></li>
        </ol>
    </nav>

    <header class="mb-5 max-w-3xl reveal">
        <span class="eyebrow">Geographic Hub</span>
        <h1 class="text-3xl md:text-5xl font-black text-funna-navy mb-2 font-heading leading-tight">
            Explore <?php echo esc_html($term->name); ?>
        </h1>
        <p class="text-gray-500 text-sm md:text-base leading-relaxed">
            <?php echo esc_html($total_items); ?> curated travel guides, points-bookable stays, restaurants, and local experiences across <?php echo esc_html($term->name); ?>.
        </p>
    </header>

    <?php if (!empty($child_terms)) : ?>
        <section class="mb-6 reveal" aria-label="Explore sub-regions">
            <div class="flex flex-wrap items-center gap-2">
                <span class="text-[10px] font-black uppercase tracking-wider text-funna-navy/50 mr-1">
                    <?php echo $depth === 0 ? 'Countries' : 'Destinations'; ?>
                </span>
                <?php foreach ($child_terms as $child) :
                    $clink = get_term_link($child, 'geo_region');
                    if (is_wp_error($clink)) continue;
                ?>
                    <a href="<?php echo esc_url($clink); ?>"
                       class="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-white border border-funna-navy/15 text-xs font-bold text-funna-navy hover:border-funna-teal hover:text-funna-teal shadow-sm transition-all">
                        <i data-lucide="map-pin" class="w-3.5 h-3.5 text-funna-red"></i>
                        <?php echo esc_html($child->name); ?>
                    </a>
                <?php endforeach; ?>
            </div>
        </section>
    <?php endif; ?>

    <!-- Category Tabs -->
    <div class="flex items-center gap-2 overflow-x-auto no-scrollbar pb-2 mb-6 border-b border-funna-navy/10" data-geo-hub-tabs role="tablist">
        <button type="button" role="tab" aria-selected="true" data-hub-tab="all"
                class="px-3.5 py-1.5 rounded-full text-xs font-bold border transition-all cursor-pointer shrink-0 bg-funna-red text-white border-funna-red shadow-sm">
            All (<?php echo esc_html($total_items); ?>)
        </button>
        <?php foreach ($sections_cfg as $pt => $cfg) :
            $cnt = count($section_posts[$pt]);
            if ($cnt === 0) continue;
        ?>
            <button type="button" role="tab" aria-selected="false" data-hub-tab="<?php echo esc_attr($pt); ?>"
                    class="px-3.5 py-1.5 rounded-full text-xs font-bold border transition-all cursor-pointer shrink-0 bg-funna-cream text-funna-navy border-funna-navy/10 hover:border-funna-teal hover:text-funna-teal inline-flex items-center gap-1.5">
                <i data-lucide="<?php echo esc_attr($cfg['icon']); ?>" class="w-3.5 h-3.5"></i>
                <?php echo esc_html($cfg['label']); ?> (<?php echo esc_html($cnt); ?>)
            </button>
        <?php endforeach; ?>
    </div>

    <div class="space-y-10" data-geo-hub-panels>
        <?php foreach ($sections_cfg as $pt => $cfg) :
            $items = $section_posts[$pt];
            if (empty($items)) continue;
            $arch_url = add_query_arg($filter_q_args, get_post_type_archive_link($pt));
        ?>
            <section data-hub-panel="<?php echo esc_attr($pt); ?>" class="space-y-4">
                <div class="flex flex-wrap items-center justify-between gap-2">
                    <h2 class="text-xl md:text-2xl font-black text-funna-navy font-heading flex items-center gap-2">
                        <i data-lucide="<?php echo esc_attr($cfg['icon']); ?>" class="w-5 h-5 text-funna-teal"></i>
                        <?php echo esc_html($cfg['label']); ?> in <?php echo esc_html($term->name); ?>
                        <span class="text-xs font-bold text-funna-navy/50">(<?php echo esc_html(count($items)); ?>)</span>
                    </h2>
                    <a href="<?php echo esc_url($arch_url); ?>"
                       class="text-xs font-black text-funna-teal hover:text-funna-red transition-colors inline-flex items-center gap-1">
                        Filter all <?php echo esc_html(strtolower($cfg['label'])); ?>
                        <i data-lucide="arrow-right" class="w-3.5 h-3.5"></i>
                    </a>
                </div>

                <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5 md:gap-6">
                    <?php foreach ($items as $post_obj) :
                        $pid  = $post_obj->ID;
                        $geo  = funna_get_post_geo_meta($pid);
                        $img  = funna_image_or_fallback(get_post_meta($pid, 'hero_image_url', true), $cfg['fallback']);
                        $loc  = implode(', ', array_filter(array($geo['destination_name'], $geo['country'])));
                        $sub  = '';
                        if ($pt === 'accommodations') {
                            $pts = get_post_meta($pid, 'points_cost_low', true);
                            $sub = is_numeric($pts) ? 'From ' . number_format((float) $pts) . ' pts/nt' : 'Points Stay';
                        } elseif ($pt === 'dining') {
                            $sub = trim((string) get_post_meta($pid, 'price_tier', true)) ?: 'Curated Dining';
                        } elseif ($pt === 'activities') {
                            $dur = get_post_meta($pid, 'duration_hours', true);
                            $sub = !empty($dur) ? $dur . ' hrs' : 'Curated Experience';
                        } else {
                            $sub = (string) get_post_meta($pid, 'weather_vibe', true) ?: 'Destination Guide';
                        }
                        $excerpt = get_post_meta($pid, 'content_intro_vibe', true) ?: get_post_meta($pid, 'content_review', true);
                        $geo_card_save   = funna_render_save_button($pid, 'card', 'absolute top-3 right-3 z-20');
                        $geo_inline_save = funna_render_save_button($pid, 'inline');
                    ?>
                        <article class="group bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden hover:shadow-xl hover:shadow-funna-navy/10 hover:-translate-y-1 transition-all duration-300 flex flex-col">
                            <div class="relative h-44 overflow-hidden bg-funna-navy">
                                <a href="<?php echo esc_url(get_permalink($pid)); ?>" class="block w-full h-full">
                                    <img src="<?php echo esc_url($img); ?>"
                                         alt="<?php echo esc_attr(get_the_title($pid)); ?>"
                                         class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500">
                                </a>
                                <?php if (!empty($sub)) : ?>
                                    <div class="absolute top-3 left-3 <?php echo $geo_card_save !== '' ? 'max-w-[calc(100%-5.75rem)]' : 'max-w-[calc(100%-1.5rem)]'; ?> bg-funna-navy/85 backdrop-blur-md border border-white/20 px-3 py-1 rounded-full text-[10px] font-black text-white tracking-wider uppercase shadow-md pointer-events-none">
                                        <span class="block truncate"><?php echo esc_html($sub); ?></span>
                                    </div>
                                <?php endif; ?>
                                <?php echo $geo_card_save; ?>
                            </div>
                            <div class="p-5 flex flex-col flex-grow">
                                <?php if (!empty($loc)) : ?>
                                    <div class="mb-1.5">
                                        <span class="inline-flex items-center gap-1 bg-funna-cream text-funna-navy/80 border border-funna-navy/10 px-2 py-0.5 rounded-full text-[10px] font-black uppercase tracking-wider">
                                            <i data-lucide="map-pin" class="w-3 h-3 text-funna-red flex-shrink-0"></i>
                                            <?php echo esc_html($loc); ?>
                                        </span>
                                    </div>
                                <?php endif; ?>
                                <h3 class="text-lg md:text-xl font-black text-funna-navy mb-2 font-heading leading-snug group-hover:text-funna-teal transition-colors">
                                    <a href="<?php echo esc_url(get_permalink($pid)); ?>"><?php echo esc_html(get_the_title($pid)); ?></a>
                                </h3>
                                <?php if (!empty($excerpt)) : ?>
                                    <p class="text-gray-500 text-xs leading-relaxed line-clamp-2 mb-4">
                                        <?php echo esc_html($excerpt); ?>
                                    </p>
                                <?php endif; ?>
                                <div class="mt-auto pt-3 border-t border-gray-100 flex items-center <?php echo $geo_inline_save !== '' ? 'justify-between' : 'justify-end'; ?> gap-2">
                                    <?php if ($geo_inline_save !== '') : ?>
                                        <?php echo $geo_inline_save; ?>
                                    <?php endif; ?>
                                    <a href="<?php echo esc_url(get_permalink($pid)); ?>"
                                       class="inline-flex items-center justify-center px-4 py-2 bg-funna-red text-white text-[10px] font-black tracking-brand rounded-full hover:bg-funna-navy transition-colors shrink-0">
                                        <?php echo esc_html($cfg['cta']); ?>
                                        <i data-lucide="arrow-right" class="w-3.5 h-3.5 ml-1.5"></i>
                                    </a>
                                </div>
                            </div>
                        </article>
                    <?php endforeach; ?>
                </div>
            </section>
        <?php endforeach; ?>
    </div>
</main>

<script>
document.addEventListener('DOMContentLoaded', function () {
    const tabBar = document.querySelector('[data-geo-hub-tabs]');
    if (!tabBar) return;
    const tabs = Array.from(tabBar.querySelectorAll('[data-hub-tab]'));
    const panels = Array.from(document.querySelectorAll('[data-hub-panel]'));
    const activeCls = ['bg-funna-red', 'text-white', 'border-funna-red', 'shadow-sm'];
    const inactiveCls = ['bg-funna-cream', 'text-funna-navy', 'border-funna-navy/10', 'hover:border-funna-teal', 'hover:text-funna-teal'];

    tabs.forEach((btn) => {
        btn.addEventListener('click', () => {
            const target = btn.dataset.hubTab;
            tabs.forEach((t) => {
                const on = t === btn;
                t.setAttribute('aria-selected', on ? 'true' : 'false');
                if (on) {
                    t.classList.remove(...inactiveCls);
                    t.classList.add(...activeCls);
                } else {
                    t.classList.remove(...activeCls);
                    t.classList.add(...inactiveCls);
                }
            });
            panels.forEach((p) => {
                p.classList.toggle('hidden', target !== 'all' && p.dataset.hubPanel !== target);
            });
        });
    });
});
</script>

<?php get_footer(); ?>
