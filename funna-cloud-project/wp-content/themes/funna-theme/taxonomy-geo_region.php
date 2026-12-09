<?php
/**
 * Geographic Hub Template: /explore/{region}/, /explore/{region}/{country}/, /explore/{region}/{country}/{city}/
 * Full-bleed Premium Explorer Regional & Country Hub with direct canonical city guide cards,
 * instant keyword filter, category tabs, and Points Finder / archive filter cross-links.
 */
get_header();

$term = get_queried_object();
if (!$term || is_wp_error($term)) {
    get_footer();
    return;
}

$anc_ids   = array_reverse(get_ancestors($term->term_id, 'geo_region', 'taxonomy'));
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
$depth         = count($ancestors);
$region_slug   = $depth === 0 ? $term->slug : $ancestors[0]->slug;
$country_slug  = $depth === 1 ? $term->slug : ($depth >= 2 ? $ancestors[1]->slug : '');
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
        'label'    => 'Destination Guides',
        'tab'      => 'Destinations',
        'icon'     => 'compass',
        'cta'      => 'Open City Guide',
        'fallback' => 'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1000&q=80',
    ),
    'accommodations' => array(
        'label'    => 'Points & Luxury Stays',
        'tab'      => 'Stays',
        'icon'     => 'bed-double',
        'cta'      => 'View Stay',
        'fallback' => 'https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=1000&q=80',
    ),
    'dining' => array(
        'label'    => 'Curated Dining',
        'tab'      => 'Dining',
        'icon'     => 'utensils',
        'cta'      => 'View Table',
        'fallback' => 'https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=1000&q=80',
    ),
    'activities' => array(
        'label'    => 'Activities & Experiences',
        'tab'      => 'Things to Do',
        'icon'     => 'sparkles',
        'cta'      => 'View Activity',
        'fallback' => 'https://images.unsplash.com/photo-1469474968028-56623f02e42e?auto=format&fit=crop&w=1000&q=80',
    ),
);

$section_posts    = array();
$total_items      = 0;
$dest_by_slug     = array();
$dest_by_country  = array();
$counts_by_loc    = array();

foreach ($sections_cfg as $pt => $cfg) {
    $q = new WP_Query(array(
        'post_type'      => $pt,
        'post_status'    => 'publish',
        'posts_per_page' => 96,
        'no_found_rows'  => true,
        'orderby'        => 'title',
        'order'          => 'ASC',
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
    $total_items       += count($q->posts);

    foreach ($q->posts as $p_obj) {
        $lslug = strtolower(trim((string) get_post_meta($p_obj->ID, 'location_slug', true)));
        if ($lslug !== '') {
            $counts_by_loc[$lslug] = isset($counts_by_loc[$lslug]) ? $counts_by_loc[$lslug] + 1 : 1;
        }
        if ($pt === 'destinations') {
            $g_meta = funna_get_post_geo_meta($p_obj->ID);
            $d_slug = $lslug !== '' ? $lslug : ($g_meta['dest_slug'] ?: $p_obj->post_name);
            $d_img  = funna_image_or_fallback(get_post_meta($p_obj->ID, 'hero_image_url', true), $cfg['fallback']);
            $d_name = $g_meta['destination_name'] ?: wp_strip_all_tags(get_the_title($p_obj->ID));
            $d_card = array(
                'id'           => $p_obj->ID,
                'name'         => $d_name,
                'slug'         => $d_slug,
                'url'          => get_permalink($p_obj->ID),
                'img'          => $d_img,
                'country'      => $g_meta['country'],
                'country_slug' => $g_meta['country_slug'],
                'vibe'         => (string) get_post_meta($p_obj->ID, 'weather_vibe', true),
            );
            $dest_by_slug[$d_slug] = $d_card;
            $dest_by_slug[$p_obj->post_name] = $d_card;
            if (!empty($g_meta['country_slug'])) {
                if (!isset($dest_by_country[$g_meta['country_slug']])) {
                    $dest_by_country[$g_meta['country_slug']] = array();
                }
                $dest_by_country[$g_meta['country_slug']][] = $d_card;
            }
        }
    }
}

// Resolve hero background image from top destination or luxury stay in this region/country
$hero_bg = $sections_cfg['destinations']['fallback'];
if (!empty($section_posts['destinations'])) {
    $hero_bg = funna_image_or_fallback(get_post_meta($section_posts['destinations'][0]->ID, 'hero_image_url', true), $hero_bg);
} elseif (!empty($section_posts['accommodations'])) {
    $hero_bg = funna_image_or_fallback(get_post_meta($section_posts['accommodations'][0]->ID, 'hero_image_url', true), $hero_bg);
}

$term_display = html_entity_decode($term->name, ENT_QUOTES, 'UTF-8');
$hub_eyebrow  = $depth === 0 ? 'GLOBAL REGION HUB' : ($depth === 1 ? 'COUNTRY TRAVEL & POINTS HUB' : 'DESTINATION HUB');
$dest_count   = count($section_posts['destinations']);
$stay_count   = count($section_posts['accommodations']);
$dine_count   = count($section_posts['dining']);
$act_count    = count($section_posts['activities']);

// Build rich visual sub-cards for Countries (when depth === 0) or Cities (when depth === 1)
$sub_cards = array();
foreach ($child_terms as $child) {
    $c_name = html_entity_decode($child->name, ENT_QUOTES, 'UTF-8');
    $c_slug = $child->slug;

    if ($depth === 0) {
        // Region page -> Child is a Country (or single-city state like Singapore / Maldives)
        $c_dests = isset($dest_by_country[$c_slug]) ? $dest_by_country[$c_slug] : array();
        if (empty($c_dests) && isset($dest_by_slug[$c_slug])) {
            $c_dests = array($dest_by_slug[$c_slug]);
        }
        $c_guide_count = 0;
        $c_city_names  = array();
        foreach ($c_dests as $cd) {
            $c_city_names[] = $cd['name'];
            $c_guide_count += isset($counts_by_loc[$cd['slug']]) ? (int) $counts_by_loc[$cd['slug']] : 1;
        }
        if ($c_guide_count <= 0) {
            $c_guide_count = (int) $child->count;
        }

        // Single-city country whose name matches its sole destination (e.g., Singapore, Maldives) -> link directly to Destination Guide
        if (count($c_dests) === 1 && strcasecmp($c_dests[0]['name'], $c_name) === 0) {
            $c_url = $c_dests[0]['url'];
            $c_cta = 'City Guide';
            $c_sub = 'Direct Destination Guide';
        } else {
            $tlink = get_term_link($child, 'geo_region');
            if (is_wp_error($tlink)) {
                continue;
            }
            $c_url = $tlink;
            $c_cta = 'Country Hub';
            $c_sub = !empty($c_city_names) ? implode(', ', array_slice($c_city_names, 0, 4)) . (count($c_city_names) > 4 ? ' +' . (count($c_city_names) - 4) : '') : 'Country Hub';
        }
        $c_img = !empty($c_dests) ? $c_dests[0]['img'] : $hero_bg;

        $sub_cards[] = array(
            'name'  => $c_name,
            'url'   => $c_url,
            'img'   => $c_img,
            'sub'   => $c_sub,
            'badge' => $c_guide_count . ' ' . ($c_guide_count === 1 ? 'Guide' : 'Guides'),
            'cta'   => $c_cta,
        );
    } else {
        // Country page -> Child is a City; link directly to canonical /destinations/<city>/ guide when available!
        $d_match = isset($dest_by_slug[$c_slug]) ? $dest_by_slug[$c_slug] : null;
        if ($d_match) {
            $c_url   = $d_match['url'];
            $c_img   = $d_match['img'];
            $c_sub   = $d_match['vibe'] !== '' ? $d_match['vibe'] : 'Points Stays, Dining & Activities';
            $c_count = isset($counts_by_loc[$d_match['slug']]) ? (int) $counts_by_loc[$d_match['slug']] : (int) $child->count;
        } else {
            $tlink = get_term_link($child, 'geo_region');
            if (is_wp_error($tlink)) {
                continue;
            }
            $c_url   = $tlink;
            $c_img   = $hero_bg;
            $c_sub   = 'Curated Travel Hub';
            $c_count = (int) $child->count;
        }
        $sub_cards[] = array(
            'name'  => $c_name,
            'url'   => $c_url,
            'img'   => $c_img,
            'sub'   => $c_sub,
            'badge' => $c_count . ' ' . ($c_count === 1 ? 'Guide' : 'Guides'),
            'cta'   => 'Open Guide',
        );
    }
}

$pf_url    = add_query_arg(array('region' => $region_slug), home_url('/points-finder/'));
$stays_url = add_query_arg($filter_q_args, get_post_type_archive_link('accommodations'));
?>

<!-- Full-Bleed Regional / Country Hero -->
<section class="relative bg-funna-navy text-white pt-28 md:pt-36 pb-12 md:pb-16 overflow-hidden">
    <div class="absolute inset-0">
        <img src="<?php echo esc_url($hero_bg); ?>"
             alt="<?php echo esc_attr($term_display); ?>"
             class="w-full h-full object-cover opacity-35 scale-105">
        <div class="absolute inset-0 bg-gradient-to-b from-funna-navy/85 via-funna-navy/80 to-funna-navy"></div>
    </div>

    <div class="relative z-10 max-w-7xl mx-auto px-6 sm:px-8 lg:px-10 space-y-5">
        <nav aria-label="Breadcrumb">
            <ol class="flex flex-wrap items-center gap-1.5 text-xs font-bold text-white/70">
                <li><a href="<?php echo esc_url(home_url('/')); ?>" class="hover:text-funna-teal transition-colors">Home</a></li>
                <li aria-hidden="true" class="text-white/35">&rsaquo;</li>
                <li><a href="<?php echo esc_url(get_post_type_archive_link('destinations')); ?>" class="hover:text-funna-teal transition-colors">Destinations</a></li>
                <?php foreach ($ancestors as $anc) :
                    $alink = get_term_link($anc, 'geo_region');
                    if (is_wp_error($alink)) continue;
                ?>
                    <li aria-hidden="true" class="text-white/35">&rsaquo;</li>
                    <li><a href="<?php echo esc_url($alink); ?>" class="hover:text-funna-teal transition-colors"><?php echo esc_html(html_entity_decode($anc->name, ENT_QUOTES, 'UTF-8')); ?></a></li>
                <?php endforeach; ?>
                <li aria-hidden="true" class="text-white/35">&rsaquo;</li>
                <li aria-current="page" class="text-funna-teal font-black"><?php echo esc_html($term_display); ?></li>
            </ol>
        </nav>

        <div class="max-w-3xl space-y-3">
            <span class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white/10 border border-white/20 text-funna-teal text-[10px] font-black uppercase tracking-[0.2em]">
                <i data-lucide="globe" class="w-3.5 h-3.5"></i>
                <?php echo esc_html($hub_eyebrow); ?>
            </span>
            <h1 class="text-4xl sm:text-5xl md:text-6xl font-black text-white font-heading leading-tight">
                Explore <?php echo esc_html($term_display); ?>
            </h1>
            <p class="text-white/80 text-sm sm:text-base md:text-lg leading-relaxed font-semibold">
                Discover <?php echo esc_html(number_format($total_items)); ?> verified guides across <?php echo esc_html($term_display); ?>&mdash;including
                <?php if ($dest_count > 0) : ?><?php echo esc_html($dest_count); ?> destination <?php echo $dest_count === 1 ? 'guide' : 'guides'; ?>, <?php endif; ?>
                <?php echo esc_html($stay_count); ?> points &amp; luxury stays, <?php echo esc_html($dine_count); ?> dining spots, and <?php echo esc_html($act_count); ?> local experiences.
            </p>
        </div>

        <div class="flex flex-wrap items-center gap-3 pt-1">
            <a href="<?php echo esc_url($stays_url); ?>"
               class="inline-flex items-center gap-2 px-5 py-2.5 rounded-full bg-funna-red text-white text-xs font-black uppercase tracking-wider hover:bg-funna-teal hover:text-funna-navy transition-colors shadow-lg">
                <i data-lucide="bed-double" class="w-4 h-4"></i>
                Filter <?php echo esc_html($term_display); ?> Stays
            </a>
            <a href="<?php echo esc_url($pf_url); ?>"
               class="inline-flex items-center gap-2 px-5 py-2.5 rounded-full bg-white/12 border border-white/25 text-white text-xs font-black uppercase tracking-wider hover:bg-white hover:text-funna-navy transition-colors">
                <i data-lucide="calculator" class="w-4 h-4 text-funna-teal"></i>
                Open in Points Finder &rarr;
            </a>
        </div>
    </div>
</section>

<main class="max-w-7xl mx-auto px-6 sm:px-8 lg:px-10 py-10 md:py-12">

    <?php if (!empty($sub_cards)) : ?>
        <section class="mb-10 space-y-4" aria-label="<?php echo $depth === 0 ? 'Countries in ' . esc_attr($term_display) : 'Destinations in ' . esc_attr($term_display); ?>">
            <div class="flex items-center justify-between gap-2">
                <div>
                    <p class="text-[10px] font-black uppercase tracking-[0.18em] text-funna-teal">
                        <?php echo $depth === 0 ? 'DRILL DOWN BY COUNTRY' : 'CITY & ISLAND GUIDES'; ?>
                    </p>
                    <h2 class="text-2xl md:text-3xl font-black text-funna-navy font-heading">
                        <?php echo $depth === 0 ? 'Countries & Destinations in ' . esc_html($term_display) : 'Where to Go in ' . esc_html($term_display); ?>
                    </h2>
                </div>
            </div>

            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
                <?php foreach ($sub_cards as $sc) : ?>
                    <a href="<?php echo esc_url($sc['url']); ?>"
                       class="group relative h-40 rounded-2xl overflow-hidden bg-funna-navy shadow-sm hover:shadow-xl hover:-translate-y-0.5 transition-all duration-300 flex flex-col justify-between p-4">
                        <img src="<?php echo esc_url($sc['img']); ?>"
                             alt="<?php echo esc_attr($sc['name']); ?>"
                             loading="lazy"
                             class="absolute inset-0 w-full h-full object-cover group-hover:scale-105 transition-transform duration-500">
                        <div class="absolute inset-0 bg-gradient-to-t from-funna-navy/90 via-funna-navy/45 to-funna-navy/20"></div>

                        <div class="relative z-10 flex items-center justify-between gap-2">
                            <span class="px-2.5 py-0.5 rounded-full bg-funna-navy/80 backdrop-blur-md border border-white/20 text-white text-[10px] font-black uppercase tracking-wider">
                                <?php echo esc_html($sc['badge']); ?>
                            </span>
                            <span class="w-7 h-7 rounded-full bg-white/15 backdrop-blur-md text-white flex items-center justify-center group-hover:bg-funna-red transition-colors">
                                <i data-lucide="arrow-up-right" class="w-3.5 h-3.5"></i>
                            </span>
                        </div>

                        <div class="relative z-10">
                            <h3 class="text-xl font-black text-white font-heading leading-tight group-hover:text-funna-teal transition-colors">
                                <?php echo esc_html($sc['name']); ?>
                            </h3>
                            <p class="text-[11px] font-bold text-white/75 truncate mt-0.5">
                                <?php echo esc_html($sc['sub']); ?>
                            </p>
                        </div>
                    </a>
                <?php endforeach; ?>
            </div>
        </section>
    <?php endif; ?>

    <!-- Category Tabs + Instant Within-Hub Keyword Filter -->
    <div class="flex flex-col md:flex-row md:items-center justify-between gap-3 pb-3 mb-7 border-b border-funna-navy/10">
        <div class="flex items-center gap-2 overflow-x-auto no-scrollbar" data-geo-hub-tabs role="tablist">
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
                    <?php echo esc_html($cfg['tab']); ?> (<?php echo esc_html($cnt); ?>)
                </button>
            <?php endforeach; ?>
        </div>

        <div class="relative w-full md:w-72 shrink-0">
            <i data-lucide="search" class="w-3.5 h-3.5 text-funna-teal absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none"></i>
            <label for="geo-hub-filter-input" class="sr-only">Filter guides in <?php echo esc_html($term_display); ?></label>
            <input id="geo-hub-filter-input"
                   type="search"
                   data-geo-hub-search
                   placeholder="Filter <?php echo esc_attr($term_display); ?> (city, Hyatt, ramen...)"
                   class="w-full pl-9 pr-3.5 py-1.5 rounded-full bg-white border border-funna-navy/15 text-xs font-bold text-funna-navy placeholder:text-gray-400 focus:outline-none focus:border-funna-teal">
        </div>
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
                        <?php echo esc_html($cfg['label']); ?> in <?php echo esc_html($term_display); ?>
                        <span class="text-xs font-bold text-funna-navy/50" data-hub-panel-count>(<?php echo esc_html(count($items)); ?>)</span>
                    </h2>
                    <a href="<?php echo esc_url($arch_url); ?>"
                       class="text-xs font-black text-funna-teal hover:text-funna-red transition-colors inline-flex items-center gap-1">
                        Filter all <?php echo esc_html(strtolower($cfg['tab'])); ?>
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
                        $extra_kw = '';
                        if ($pt === 'accommodations') {
                            $pts    = get_post_meta($pid, 'points_cost_low', true);
                            $cash_l = get_post_meta($pid, 'cash_rate_low', true);
                            $loy    = strtolower(trim((string) get_post_meta($pid, 'loyalty_program_slug', true)));
                            $is_ind = ($loy === 'independent-cash' || $loy === 'independent-luxury' || !is_numeric($pts) || (float) $pts <= 0);
                            $sub    = $is_ind
                                ? ((is_numeric($cash_l) && (float) $cash_l > 0) ? 'From $' . number_format((float) $cash_l) . '/nt' : 'Boutique / Cash & Portal Stay')
                                : 'From ' . number_format((float) $pts) . ' pts/nt';
                            $extra_kw = $is_ind ? 'boutique cash portal' : str_replace('-', ' ', $loy);
                        } elseif ($pt === 'dining') {
                            $acc = trim((string) get_post_meta($pid, 'accolade_badge', true));
                            $pr  = trim((string) get_post_meta($pid, 'price_tier', true));
                            $sub = implode(' • ', array_filter(array($acc, $pr))) ?: 'Curated Dining';
                            $extra_kw = $acc;
                        } elseif ($pt === 'activities') {
                            $dur = get_post_meta($pid, 'duration_hours', true);
                            $sub = !empty($dur) ? $dur . ' hrs' : 'Curated Experience';
                        } else {
                            $sub = (string) get_post_meta($pid, 'weather_vibe', true) ?: 'Destination Guide';
                        }
                        $excerpt = get_post_meta($pid, 'content_intro_vibe', true) ?: get_post_meta($pid, 'content_review', true);
                        $geo_card_save   = funna_render_save_button($pid, 'card', 'absolute top-3 right-3 z-20');
                        $geo_inline_save = funna_render_save_button($pid, 'inline');
                        $search_blob     = strtolower(wp_strip_all_tags(get_the_title($pid) . ' ' . $loc . ' ' . $sub . ' ' . $extra_kw . ' ' . $excerpt));
                    ?>
                        <article data-hub-card data-hub-haystack="<?php echo esc_attr($search_blob); ?>"
                                 class="group bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden hover:shadow-xl hover:shadow-funna-navy/10 hover:-translate-y-1 transition-all duration-300 flex flex-col">
                            <div class="relative h-44 overflow-hidden bg-funna-navy">
                                <a href="<?php echo esc_url(get_permalink($pid)); ?>" class="block w-full h-full">
                                    <img src="<?php echo esc_url($img); ?>"
                                         alt="<?php echo esc_attr(get_the_title($pid)); ?>"
                                         loading="lazy"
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
                                        <?php echo esc_html(wp_strip_all_tags($excerpt)); ?>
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
    const searchInput = document.querySelector('[data-geo-hub-search]');
    const activeCls = ['bg-funna-red', 'text-white', 'border-funna-red', 'shadow-sm'];
    const inactiveCls = ['bg-funna-cream', 'text-funna-navy', 'border-funna-navy/10', 'hover:border-funna-teal', 'hover:text-funna-teal'];
    let activeTab = 'all';

    function applyHubFilters() {
        const q = searchInput ? searchInput.value.trim().toLowerCase() : '';
        panels.forEach(function (panel) {
            const pt = panel.dataset.hubPanel;
            const tabMatches = (activeTab === 'all' || pt === activeTab);
            const cards = Array.from(panel.querySelectorAll('[data-hub-card]'));
            let visibleCount = 0;

            cards.forEach(function (card) {
                const hay = card.getAttribute('data-hub-haystack') || '';
                const kwMatch = !q || hay.indexOf(q) !== -1;
                card.classList.toggle('hidden', !kwMatch);
                if (kwMatch) visibleCount++;
            });

            const countEl = panel.querySelector('[data-hub-panel-count]');
            if (countEl) {
                countEl.textContent = '(' + visibleCount + ')';
            }
            panel.classList.toggle('hidden', !tabMatches || visibleCount === 0);
        });
    }

    tabs.forEach(function (btn) {
        btn.addEventListener('click', function () {
            activeTab = btn.dataset.hubTab || 'all';
            tabs.forEach(function (t) {
                const on = t === btn;
                t.setAttribute('aria-selected', on ? 'true' : 'false');
                if (on) {
                    t.classList.remove.apply(t.classList, inactiveCls);
                    t.classList.add.apply(t.classList, activeCls);
                } else {
                    t.classList.remove.apply(t.classList, activeCls);
                    t.classList.add.apply(t.classList, inactiveCls);
                }
            });
            applyHubFilters();
        });
    });

    if (searchInput) {
        searchInput.addEventListener('input', applyHubFilters);
    }
});
</script>

<?php get_footer(); ?>
