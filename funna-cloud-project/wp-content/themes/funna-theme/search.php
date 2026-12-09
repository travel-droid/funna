<?php
/**
 * Visual Search Results Template (/?s=...)
 * Surfaces higher-level Regions, Countries, U.S. State Clusters, Trip Styles & Loyalty Hubs first,
 * followed by category-filterable Premium Explorer cards (Destinations first).
 */
get_header();

$search_term  = trim((string) get_search_query());
$matched_hubs = ($search_term !== '' && function_exists('funna_find_matching_higher_level_hubs'))
    ? funna_find_matching_higher_level_hubs($search_term, 6)
    : array();

$silo_meta = array(
    'destinations'   => array('label' => 'Destination',       'tab' => 'Destinations',       'icon' => 'compass',     'fb' => 'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=900&q=80'),
    'accommodations' => array('label' => 'Stay',              'tab' => 'Stays',              'icon' => 'bed-double',  'fb' => 'https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=900&q=80'),
    'dining'         => array('label' => 'Dining',            'tab' => 'Dining',             'icon' => 'utensils',    'fb' => 'https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=900&q=80'),
    'activities'     => array('label' => 'Activity',          'tab' => 'Activities',         'icon' => 'sparkles',    'fb' => 'https://images.unsplash.com/photo-1469474968028-56623f02e42e?auto=format&fit=crop&w=900&q=80'),
    'flight_routes'  => array('label' => 'Award Flight Route','tab' => 'Flight Routes',      'icon' => 'plane',       'fb' => 'https://images.unsplash.com/photo-1476514525535-07fb3b4ae5f1?auto=format&fit=crop&w=900&q=80'),
    'credit_cards'   => array('label' => 'Credit Card Offer', 'tab' => 'Credit Card Offers', 'icon' => 'credit-card', 'fb' => 'https://images.unsplash.com/photo-1556742049-0cfed4f6a45d?auto=format&fit=crop&w=900&q=80'),
);

$hub_kind_icons = array(
    'region'        => 'globe',
    'country'       => 'globe',
    'state'         => 'map-pin',
    'collection'    => 'compass',
    'activity_type' => 'sparkles',
    'tool'          => 'calculator',
    'loyalty'       => 'award',
);

// Pre-build renderable post cards from current query page so we can skip inactive cards and compute exact tab counts
$rendered_cards = array();
$silo_counts    = array();

if (have_posts()) {
    while (have_posts()) {
        the_post();
        $pid = get_the_ID();
        $pt  = get_post_type($pid);

        if ($pt === 'credit_cards' && function_exists('funna_meta_bool') && !funna_meta_bool($pid, 'is_active')) {
            continue;
        }

        $cfg  = isset($silo_meta[$pt]) ? $silo_meta[$pt] : array('label' => 'Travel Guide', 'tab' => 'Guides', 'icon' => 'compass', 'fb' => $silo_meta['destinations']['fb']);
        $hero = funna_image_or_fallback(get_post_meta($pid, 'hero_image_url', true), $cfg['fb']);
        $geo  = function_exists('funna_get_post_geo_meta') ? funna_get_post_geo_meta($pid) : array('destination_name' => '', 'country' => '');
        $loc  = implode(', ', array_filter(array($geo['destination_name'], $geo['country'])));
        $url  = get_permalink($pid);
        $cta  = 'Explore Guide';

        $pill = '';
        $desc = '';
        if ($pt === 'accommodations') {
            $pts_low = get_post_meta($pid, 'points_cost_low', true);
            $cash_l  = get_post_meta($pid, 'cash_rate_low', true);
            $loy     = strtolower(trim((string) get_post_meta($pid, 'loyalty_program_slug', true)));
            $is_ind  = ($loy === 'independent-cash' || $loy === 'independent-luxury' || !is_numeric($pts_low) || (float) $pts_low <= 0);
            $pill    = $is_ind
                ? ((is_numeric($cash_l) && (float) $cash_l > 0) ? 'From $' . number_format((float) $cash_l) . '/nt' : 'Boutique / Cash & Portal Stay')
                : 'From ' . number_format((float) $pts_low) . ' pts/nt';
            $desc    = (string) get_post_meta($pid, 'content_intro_vibe', true);
        } elseif ($pt === 'dining') {
            $acc  = trim((string) get_post_meta($pid, 'accolade_badge', true));
            $pr   = trim((string) get_post_meta($pid, 'price_tier', true));
            $pill = implode(' • ', array_filter(array($acc, $pr)));
            $desc = (string) get_post_meta($pid, 'content_review', true);
        } elseif ($pt === 'activities') {
            $cost = get_post_meta($pid, 'cash_cost_adult', true);
            $pill = (is_numeric($cost) && (float) $cost == 0) ? 'Free' : ((is_numeric($cost) && (float) $cost > 0) ? '$' . number_format((float) $cost) . '/adult' : '');
            $desc = (string) get_post_meta($pid, 'content_review', true);
        } elseif ($pt === 'destinations') {
            $pill = trim((string) get_post_meta($pid, 'region', true));
            $desc = (string) get_post_meta($pid, 'content_intro_vibe', true);
            $cta  = 'Open City Guide';
        } elseif ($pt === 'flight_routes') {
            $oc   = strtoupper(trim((string) get_post_meta($pid, 'origin_airport_code', true)));
            $dc   = strtoupper(trim((string) get_post_meta($pid, 'destination_airport_code', true)));
            $pill = ($oc && $dc) ? "{$oc} → {$dc}" : 'Award Flight';
            $desc = (string) get_post_meta($pid, 'award_sweet_spot_notes', true);
            $cta  = 'View Award Route';
        } elseif ($pt === 'credit_cards') {
            $sid      = trim((string) get_post_meta($pid, 'bq_sync_id', true));
            $anchor   = $sid !== '' ? $sid : sanitize_title(get_the_title($pid));
            $url      = home_url('/credit-cards/#' . $anchor);
            $fee_raw  = get_post_meta($pid, 'annual_fee', true);
            $fee_lbl  = (is_numeric($fee_raw) && (float) $fee_raw == 0) ? '$0 Annual Fee' : ((is_numeric($fee_raw) && (float) $fee_raw > 0) ? '$' . number_format((float) $fee_raw) . '/yr' : '');
            $best_for = trim((string) get_post_meta($pid, 'best_for_tag', true));
            $eco      = trim((string) get_post_meta($pid, 'points_ecosystem', true));
            $bonus    = trim((string) get_post_meta($pid, 'current_bonus', true));
            $perk     = trim((string) get_post_meta($pid, 'highlight_perk', true));
            $pill     = implode(' • ', array_filter(array($fee_lbl, $best_for)));
            $loc      = $eco !== '' ? $eco : 'Verified Card Offer';
            $desc     = implode(' — ', array_filter(array($bonus, $perk)));
            $cta      = 'Compare Card Value';
        }

        $clean_desc = wp_trim_words(wp_strip_all_tags($desc ?: get_the_excerpt()), 22, '...');
        $silo_counts[$pt] = isset($silo_counts[$pt]) ? $silo_counts[$pt] + 1 : 1;

        $rendered_cards[] = array(
            'pid'         => $pid,
            'pt'          => $pt,
            'cfg'         => $cfg,
            'hero'        => $hero,
            'loc'         => $loc,
            'title'       => get_the_title($pid),
            'url'         => $url,
            'pill'        => $pill,
            'clean_desc'  => $clean_desc,
            'cta'         => $cta,
            'card_save'   => ($pt !== 'credit_cards' && function_exists('funna_render_save_button')) ? funna_render_save_button($pid, 'card', 'absolute top-3 right-3 z-20') : '',
            'inline_save' => ($pt !== 'credit_cards' && function_exists('funna_render_save_button')) ? funna_render_save_button($pid, 'inline') : '',
        );
    }
}

$found_total = isset($GLOBALS['wp_query']->found_posts) ? (int) $GLOBALS['wp_query']->found_posts : count($rendered_cards);
if ($found_total < count($rendered_cards)) {
    $found_total = count($rendered_cards);
}

$quick_geo_jumps = array(
    array('label' => 'Asia',           'url' => home_url('/explore/asia/')),
    array('label' => 'Japan',          'url' => home_url('/explore/asia/japan/')),
    array('label' => 'Europe',         'url' => home_url('/explore/europe/')),
    array('label' => 'New Zealand',    'url' => home_url('/explore/south-pacific/new-zealand/')),
    array('label' => 'Hawaii',         'url' => home_url('/?s=Hawaii')),
    array('label' => 'Mexico',         'url' => home_url('/explore/caribbean-latin-america/mexico/')),
    array('label' => 'United Kingdom', 'url' => home_url('/explore/europe/united-kingdom/')),
    array('label' => 'South Pacific',  'url' => home_url('/explore/south-pacific/')),
);
?>

<main class="max-w-7xl mx-auto px-6 sm:px-8 lg:px-10 pt-28 md:pt-32 pb-16 min-h-[70vh]">
    <header class="mb-8 space-y-4">
        <div class="flex flex-col lg:flex-row lg:items-end justify-between gap-4">
            <div>
                <span class="eyebrow">SEARCH &amp; DISCOVERY DIRECTORY</span>
                <h1 class="text-3xl md:text-5xl font-black text-funna-navy font-heading leading-tight">
                    <?php if ($search_term !== '') : ?>
                        Results for &ldquo;<?php echo esc_html($search_term); ?>&rdquo;
                    <?php else : ?>
                        Explore Regions, Countries &amp; Guides
                    <?php endif; ?>
                </h1>
                <p class="text-gray-500 text-sm md:text-base mt-1 font-semibold">
                    <?php if (!empty($matched_hubs)) : ?>
                        <?php echo esc_html(count($matched_hubs)); ?> matching <?php echo count($matched_hubs) === 1 ? 'region/country hub' : 'regions, countries & hubs'; ?>
                        <?php if ($found_total > 0) : ?>
                            &bull; <?php echo esc_html(number_format($found_total)); ?> individual <?php echo $found_total === 1 ? 'guide' : 'guides'; ?>
                        <?php endif; ?>
                    <?php else : ?>
                        <?php echo esc_html(number_format($found_total)); ?> matching <?php echo $found_total === 1 ? 'guide' : 'guides'; ?> across destinations, points hotels, dining, activities, flights, and cards.
                    <?php endif; ?>
                </p>
            </div>

            <form role="search" method="get" action="<?php echo esc_url(home_url('/')); ?>" class="flex items-center gap-2 w-full lg:w-auto">
                <div class="relative flex-1 lg:w-80">
                    <i data-lucide="search" class="w-4 h-4 text-funna-teal absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none"></i>
                    <label for="native-search-box" class="sr-only">Search Fun-na Travel</label>
                    <input id="native-search-box"
                           type="text"
                           name="s"
                           value="<?php echo esc_attr($search_term); ?>"
                           placeholder="Search countries (Japan, NZ), regions, cities..."
                           class="w-full pl-10 pr-4 py-2.5 rounded-full border border-funna-navy/15 bg-white text-sm font-bold text-funna-navy placeholder:text-gray-400 focus:outline-none focus:border-funna-teal shadow-sm">
                </div>
                <button type="submit" class="px-5 py-2.5 rounded-full bg-funna-red text-white text-xs font-black uppercase tracking-wider hover:bg-funna-navy transition-colors cursor-pointer shrink-0">
                    Search
                </button>
            </form>
        </div>

        <!-- Quick Higher-Level Region & Country Bar -->
        <div class="flex flex-wrap items-center gap-2 pt-1">
            <span class="text-[10px] font-black uppercase tracking-widest text-funna-navy/50 mr-1 inline-flex items-center gap-1">
                <i data-lucide="globe" class="w-3.5 h-3.5 text-funna-teal"></i>
                Jump to Hub:
            </span>
            <?php foreach ($quick_geo_jumps as $gj) : ?>
                <a href="<?php echo esc_url($gj['url']); ?>"
                   class="px-3 py-1 rounded-full bg-white border border-funna-navy/12 text-xs font-bold text-funna-navy hover:border-funna-teal hover:text-funna-teal transition-colors shadow-xs">
                    <?php echo esc_html($gj['label']); ?>
                </a>
            <?php endforeach; ?>
        </div>
    </header>

    <?php if (!empty($matched_hubs)) : ?>
        <section class="mb-10 bg-white rounded-3xl border border-funna-teal/30 shadow-md shadow-funna-navy/5 p-5 sm:p-6 md:p-7 space-y-4" aria-label="Matching regions, countries, and travel hubs">
            <div class="flex flex-wrap items-center justify-between gap-2">
                <div class="flex items-center gap-2">
                    <span class="w-8 h-8 rounded-xl bg-funna-navy text-funna-teal flex items-center justify-center shrink-0">
                        <i data-lucide="globe" class="w-4 h-4"></i>
                    </span>
                    <div>
                        <p class="text-[10px] font-black uppercase tracking-[0.18em] text-funna-teal">HIGHER-LEVEL NAVIGATION</p>
                        <h2 class="text-lg md:text-xl font-black text-funna-navy font-heading leading-snug">
                            Regions, Countries &amp; Collections Matching &ldquo;<?php echo esc_html($search_term); ?>&rdquo;
                        </h2>
                    </div>
                </div>
                <a href="<?php echo esc_url(home_url('/destinations/')); ?>" class="text-xs font-black text-funna-teal hover:text-funna-red transition-colors inline-flex items-center gap-1">
                    All Destinations Directory &rarr;
                </a>
            </div>

            <div class="grid grid-cols-1 <?php echo count($matched_hubs) > 1 ? 'lg:grid-cols-2' : ''; ?> gap-4">
                <?php foreach ($matched_hubs as $hub) :
                    $hub_url   = home_url($hub['u']);
                    $hub_kind  = isset($hub['kind']) ? $hub['kind'] : 'region';
                    $hub_icon  = isset($hub_kind_icons[$hub_kind]) ? $hub_kind_icons[$hub_kind] : 'globe';
                    $hub_img   = !empty($hub['img']) ? $hub['img'] : '';
                    $hub_chips = array_merge(
                        (!empty($hub['ch']) && is_array($hub['ch'])) ? $hub['ch'] : array(),
                        (!empty($hub['act']) && is_array($hub['act'])) ? $hub['act'] : array()
                    );
                ?>
                    <div class="rounded-2xl border border-funna-navy/10 bg-funna-cream/55 hover:border-funna-teal/50 hover:bg-white transition-all p-4 sm:p-5 flex flex-col justify-between gap-3.5">
                        <div class="flex flex-col sm:flex-row sm:items-start justify-between gap-3.5">
                            <div class="flex items-start gap-3.5 min-w-0">
                                <?php if ($hub_img !== '') : ?>
                                    <a href="<?php echo esc_url($hub_url); ?>" class="w-16 h-16 sm:w-20 sm:h-20 rounded-xl overflow-hidden bg-funna-navy shrink-0 block shadow-sm">
                                        <img src="<?php echo esc_url($hub_img); ?>"
                                             alt="<?php echo esc_attr($hub['t']); ?>"
                                             loading="lazy"
                                             class="w-full h-full object-cover hover:scale-105 transition-transform duration-300">
                                    </a>
                                <?php else : ?>
                                    <a href="<?php echo esc_url($hub_url); ?>" class="w-14 h-14 sm:w-16 sm:h-16 rounded-xl bg-funna-navy text-funna-teal flex items-center justify-center shrink-0 shadow-sm">
                                        <i data-lucide="<?php echo esc_attr($hub_icon); ?>" class="w-6 h-6"></i>
                                    </a>
                                <?php endif; ?>

                                <div class="min-w-0 space-y-1">
                                    <?php if (!empty($hub['b'])) : ?>
                                        <span class="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-funna-navy text-white text-[10px] font-black uppercase tracking-wider">
                                            <?php echo esc_html($hub['b']); ?>
                                        </span>
                                    <?php endif; ?>
                                    <h3 class="text-xl sm:text-2xl font-black text-funna-navy font-heading leading-tight">
                                        <a href="<?php echo esc_url($hub_url); ?>" class="hover:text-funna-teal transition-colors">
                                            <?php echo esc_html($hub['t']); ?>
                                        </a>
                                    </h3>
                                    <?php if (!empty($hub['loc'])) : ?>
                                        <p class="text-xs font-bold text-gray-500 leading-relaxed">
                                            <?php echo esc_html($hub['loc']); ?>
                                        </p>
                                    <?php endif; ?>
                                </div>
                            </div>

                            <a href="<?php echo esc_url($hub_url); ?>"
                               class="self-start px-3.5 py-2 rounded-full bg-funna-red text-white text-[10px] font-black uppercase tracking-wider hover:bg-funna-navy transition-colors shrink-0 inline-flex items-center gap-1 shadow-xs">
                                Explore Hub &rarr;
                            </a>
                        </div>

                        <?php if (!empty($hub_chips)) : ?>
                            <div class="pt-3 border-t border-funna-navy/10 flex flex-wrap items-center gap-1.5">
                                <span class="text-[10px] font-black uppercase tracking-wider text-funna-navy/45 mr-1">Drill down:</span>
                                <?php foreach ($hub_chips as $chip) :
                                    if (empty($chip['l']) || empty($chip['u'])) continue;
                                    $chip_url = (strpos($chip['u'], 'http') === 0) ? $chip['u'] : home_url($chip['u']);
                                ?>
                                    <a href="<?php echo esc_url($chip_url); ?>"
                                       class="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-white border border-funna-navy/15 text-[11px] font-bold text-funna-navy hover:bg-funna-navy hover:text-white hover:border-funna-navy transition-colors">
                                        <?php echo esc_html($chip['l']); ?> &rarr;
                                    </a>
                                <?php endforeach; ?>
                            </div>
                        <?php endif; ?>
                    </div>
                <?php endforeach; ?>
            </div>
        </section>
    <?php endif; ?>

    <?php if (!empty($rendered_cards)) : ?>
        <?php if (count($silo_counts) > 1) : ?>
            <div class="flex items-center gap-2 overflow-x-auto no-scrollbar pb-3 mb-6 border-b border-funna-navy/10" data-search-silo-tabs role="tablist" aria-label="Filter search results by category">
                <button type="button"
                        role="tab"
                        aria-selected="true"
                        data-silo-filter="all"
                        class="px-3.5 py-1.5 rounded-full text-xs font-black border transition-all cursor-pointer shrink-0 bg-funna-navy text-white border-funna-navy shadow-xs">
                    All on Page (<?php echo esc_html(count($rendered_cards)); ?>)
                </button>
                <?php foreach ($silo_meta as $pt_key => $meta_cfg) :
                    if (empty($silo_counts[$pt_key])) continue;
                ?>
                    <button type="button"
                            role="tab"
                            aria-selected="false"
                            data-silo-filter="<?php echo esc_attr($pt_key); ?>"
                            class="px-3.5 py-1.5 rounded-full text-xs font-bold border transition-all cursor-pointer shrink-0 bg-white text-funna-navy border-funna-navy/15 hover:border-funna-teal hover:text-funna-teal inline-flex items-center gap-1.5">
                        <i data-lucide="<?php echo esc_attr($meta_cfg['icon']); ?>" class="w-3.5 h-3.5 text-funna-teal"></i>
                        <?php echo esc_html($meta_cfg['tab']); ?> (<?php echo esc_html($silo_counts[$pt_key]); ?>)
                    </button>
                <?php endforeach; ?>
            </div>
        <?php endif; ?>

        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5 md:gap-6" data-search-cards-grid>
            <?php foreach ($rendered_cards as $card) : ?>
                <article data-search-silo="<?php echo esc_attr($card['pt']); ?>"
                         class="group bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden hover:shadow-xl hover:shadow-funna-navy/10 hover:-translate-y-1 transition-all duration-300 flex flex-col">
                    <div class="relative h-48 overflow-hidden bg-funna-navy">
                        <a href="<?php echo esc_url($card['url']); ?>" class="block w-full h-full">
                            <img src="<?php echo esc_url($card['hero']); ?>"
                                 alt="<?php echo esc_attr(wp_strip_all_tags($card['title'])); ?>"
                                 loading="lazy"
                                 class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500">
                            <div class="absolute inset-0 bg-gradient-to-t from-funna-navy/75 via-transparent to-transparent"></div>
                        </a>
                        <span class="absolute top-3 left-3 <?php echo $card['card_save'] !== '' ? 'max-w-[calc(100%-5.75rem)] ' : 'max-w-[calc(100%-1.5rem)] '; ?>inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-funna-navy/85 backdrop-blur-md text-white text-[10px] font-black uppercase tracking-wider border border-white/15 pointer-events-none">
                            <i data-lucide="<?php echo esc_attr($card['cfg']['icon']); ?>" class="w-3 h-3 text-funna-teal shrink-0"></i>
                            <span class="truncate"><?php echo esc_html($card['cfg']['label']); ?></span>
                        </span>
                        <?php echo $card['card_save']; ?>
                        <?php if ($card['pill'] !== '') : ?>
                            <span class="absolute bottom-3 left-3 px-2.5 py-1 rounded-full bg-white/95 text-funna-navy text-[10px] font-black shadow-sm pointer-events-none">
                                <?php echo esc_html($card['pill']); ?>
                            </span>
                        <?php endif; ?>
                    </div>

                    <div class="p-5 flex-1 flex flex-col justify-between gap-3">
                        <div class="space-y-1.5">
                            <?php if ($card['loc'] !== '') : ?>
                                <p class="text-[10px] font-black uppercase tracking-widest text-funna-teal"><?php echo esc_html($card['loc']); ?></p>
                            <?php endif; ?>
                            <h2 class="text-lg font-black text-funna-navy font-heading leading-snug group-hover:text-funna-teal transition-colors">
                                <a href="<?php echo esc_url($card['url']); ?>"><?php echo esc_html($card['title']); ?></a>
                            </h2>
                            <?php if ($card['clean_desc'] !== '') : ?>
                                <p class="text-gray-500 text-xs md:text-sm leading-relaxed line-clamp-2"><?php echo esc_html($card['clean_desc']); ?></p>
                            <?php endif; ?>
                        </div>

                        <div class="pt-3 border-t border-gray-100 flex items-center justify-between gap-2">
                            <?php if ($card['inline_save'] !== '') : ?>
                                <?php echo $card['inline_save']; ?>
                            <?php else : ?>
                                <span></span>
                            <?php endif; ?>
                            <a href="<?php echo esc_url($card['url']); ?>" class="inline-flex items-center gap-1 px-3.5 py-1.5 rounded-full bg-funna-red text-white text-[10px] font-black uppercase tracking-wider hover:bg-funna-navy transition-colors shrink-0">
                                <?php echo esc_html($card['cta']); ?> &rarr;
                            </a>
                        </div>
                    </div>
                </article>
            <?php endforeach; ?>
        </div>

        <?php
        $pagination = paginate_links(array(
            'type'      => 'array',
            'prev_text' => '&larr; Prev',
            'next_text' => 'Next &rarr;',
        ));
        if (!empty($pagination) && is_array($pagination)) :
        ?>
            <nav aria-label="Search pagination" class="mt-10 flex flex-wrap items-center justify-center gap-2">
                <?php foreach ($pagination as $plink) : ?>
                    <span class="inline-block [&>a]:px-3.5 [&>a]:py-2 [&>a]:rounded-full [&>a]:bg-white [&>a]:border [&>a]:border-funna-navy/15 [&>a]:text-xs [&>a]:font-black [&>a]:text-funna-navy hover:[&>a]:border-funna-teal [&>span]:px-3.5 [&>span]:py-2 [&>span]:rounded-full [&>span]:bg-funna-red [&>span]:text-white [&>span]:text-xs [&>span]:font-black">
                        <?php echo wp_kses_post($plink); ?>
                    </span>
                <?php endforeach; ?>
            </nav>
        <?php endif; ?>

    <?php elseif (empty($matched_hubs)) : ?>
        <div class="bg-white rounded-2xl border border-funna-navy/10 p-10 text-center max-w-xl mx-auto space-y-4">
            <div class="w-12 h-12 rounded-full bg-funna-cream flex items-center justify-center mx-auto text-funna-teal">
                <i data-lucide="search-x" class="w-6 h-6"></i>
            </div>
            <h2 class="text-2xl font-black text-funna-navy font-heading">No matching guides found</h2>
            <p class="text-gray-500 text-sm leading-relaxed">
                Try searching by country or region (e.g., Japan, Asia, Europe, New Zealand, Hawaii), city (Tokyo, Bangkok, Maui), hotel loyalty program (World of Hyatt, Marriott Bonvoy, Hilton Honors), or Michelin dining.
            </p>
            <div class="flex flex-wrap items-center justify-center gap-3 pt-2">
                <a href="<?php echo esc_url(home_url('/destinations/')); ?>" class="px-5 py-2.5 rounded-full bg-funna-cream border border-funna-navy/15 text-funna-navy text-xs font-black uppercase tracking-wider hover:bg-funna-navy hover:text-white transition-colors">
                    Explore Destinations
                </a>
                <a href="<?php echo esc_url(home_url('/points-finder/')); ?>" class="px-5 py-2.5 rounded-full bg-funna-red text-white text-xs font-black uppercase tracking-wider hover:bg-funna-navy transition-colors">
                    Try Points Finder &rarr;
                </a>
            </div>
        </div>
    <?php endif; ?>
</main>

<script>
document.addEventListener('DOMContentLoaded', function () {
    const tabBar = document.querySelector('[data-search-silo-tabs]');
    if (!tabBar) return;
    const tabs = Array.from(tabBar.querySelectorAll('[data-silo-filter]'));
    const cards = Array.from(document.querySelectorAll('[data-search-cards-grid] [data-search-silo]'));
    const activeCls = ['bg-funna-navy', 'text-white', 'border-funna-navy', 'font-black'];
    const inactiveCls = ['bg-white', 'text-funna-navy', 'border-funna-navy/15', 'font-bold'];

    tabs.forEach(function (btn) {
        btn.addEventListener('click', function () {
            const target = btn.getAttribute('data-silo-filter') || 'all';
            tabs.forEach(function (t) {
                const on = t === btn;
                t.setAttribute('aria-selected', on ? 'true' : 'false');
                t.classList.remove.apply(t.classList, on ? inactiveCls : activeCls);
                t.classList.add.apply(t.classList, on ? activeCls : inactiveCls);
            });
            cards.forEach(function (card) {
                const match = target === 'all' || card.getAttribute('data-search-silo') === target;
                card.classList.toggle('hidden', !match);
            });
        });
    });
});
</script>

<?php get_footer(); ?>
