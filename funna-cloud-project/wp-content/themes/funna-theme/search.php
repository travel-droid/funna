<?php
/**
 * Visual Search Results Template (/?s=...)
 * Renders rich Premium Explorer cards with hero thumbnails, silo badges, points/cash pills, and pagination.
 */
get_header();

$search_term = trim((string) get_search_query());
$found_total = isset($GLOBALS['wp_query']->found_posts) ? (int) $GLOBALS['wp_query']->found_posts : 0;

$silo_meta = array(
    'destinations'   => array('label' => 'Destination Guide', 'icon' => 'compass',    'fb' => 'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=900&q=80'),
    'accommodations' => array('label' => 'Luxury Stay',       'icon' => 'bed-double', 'fb' => 'https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=900&q=80'),
    'dining'         => array('label' => 'Curated Dining',    'icon' => 'utensils',   'fb' => 'https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=900&q=80'),
    'activities'     => array('label' => 'Activity & Tour',   'icon' => 'sparkles',   'fb' => 'https://images.unsplash.com/photo-1469474968028-56623f02e42e?auto=format&fit=crop&w=900&q=80'),
    'flight_routes'  => array('label' => 'Award Flight Route','icon' => 'plane',      'fb' => 'https://images.unsplash.com/photo-1476514525535-07fb3b4ae5f1?auto=format&fit=crop&w=900&q=80'),
);
?>

<main class="max-w-7xl mx-auto px-6 sm:px-8 lg:px-10 pt-28 md:pt-32 pb-16 min-h-[70vh]">
    <header class="mb-8 space-y-4">
        <div class="flex flex-col md:flex-row md:items-end justify-between gap-4">
            <div>
                <span class="eyebrow">SEARCH DIRECTORY</span>
                <h1 class="text-3xl md:text-5xl font-black text-funna-navy font-heading leading-tight">
                    <?php if ($search_term !== '') : ?>
                        Results for &ldquo;<?php echo esc_html($search_term); ?>&rdquo;
                    <?php else : ?>
                        Search All Guides
                    <?php endif; ?>
                </h1>
                <p class="text-gray-500 text-sm md:text-base mt-1 font-semibold">
                    <?php echo esc_html(number_format($found_total)); ?> matching <?php echo $found_total === 1 ? 'guide' : 'guides'; ?> across destinations, points hotels, dining, activities, and award routes.
                </p>
            </div>

            <form role="search" method="get" action="<?php echo esc_url(home_url('/')); ?>" class="flex items-center gap-2 w-full md:w-auto">
                <div class="relative flex-1 md:w-72">
                    <i data-lucide="search" class="w-4 h-4 text-funna-teal absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none"></i>
                    <label for="native-search-box" class="sr-only">Search Fun-na Travel</label>
                    <input id="native-search-box"
                           type="text"
                           name="s"
                           value="<?php echo esc_attr($search_term); ?>"
                           placeholder="Search cities, hotels, dining..."
                           class="w-full pl-10 pr-4 py-2.5 rounded-full border border-funna-navy/15 bg-white text-sm font-bold text-funna-navy placeholder:text-gray-400 focus:outline-none focus:border-funna-teal shadow-sm">
                </div>
                <button type="submit" class="px-5 py-2.5 rounded-full bg-funna-red text-white text-xs font-black uppercase tracking-wider hover:bg-funna-navy transition-colors cursor-pointer shrink-0">
                    Search
                </button>
            </form>
        </div>
    </header>

    <?php if (have_posts()) : ?>
        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5 md:gap-6">
            <?php while (have_posts()) : the_post();
                $pid  = get_the_ID();
                $pt   = get_post_type($pid);
                $cfg  = isset($silo_meta[$pt]) ? $silo_meta[$pt] : array('label' => 'Travel Guide', 'icon' => 'compass', 'fb' => $silo_meta['destinations']['fb']);
                $hero = funna_image_or_fallback(get_post_meta($pid, 'hero_image_url', true), $cfg['fb']);
                $geo  = function_exists('funna_get_post_geo_meta') ? funna_get_post_geo_meta($pid) : array('destination_name' => '', 'country' => '');
                $loc  = implode(', ', array_filter(array($geo['destination_name'], $geo['country'])));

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
                } elseif ($pt === 'flight_routes') {
                    $oc   = strtoupper(trim((string) get_post_meta($pid, 'origin_airport_code', true)));
                    $dc   = strtoupper(trim((string) get_post_meta($pid, 'destination_airport_code', true)));
                    $pill = ($oc && $dc) ? "{$oc} → {$dc}" : 'Award Flight';
                    $desc = (string) get_post_meta($pid, 'award_sweet_spot_notes', true);
                }
                $clean_desc = wp_trim_words(wp_strip_all_tags($desc ?: get_the_excerpt()), 22, '...');
            ?>
                <?php $search_card_save = funna_render_save_button($pid, 'card', 'absolute top-3 right-3 z-20'); ?>
                <?php $search_inline_save = funna_render_save_button($pid, 'inline'); ?>
                <article class="group bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden hover:shadow-xl hover:shadow-funna-navy/10 hover:-translate-y-1 transition-all duration-300 flex flex-col">
                    <div class="relative h-48 overflow-hidden bg-funna-navy">
                        <a href="<?php the_permalink(); ?>" class="block w-full h-full">
                            <img src="<?php echo esc_url($hero); ?>"
                                 alt="<?php echo esc_attr(wp_strip_all_tags(get_the_title())); ?>"
                                 loading="lazy"
                                 class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500">
                            <div class="absolute inset-0 bg-gradient-to-t from-funna-navy/75 via-transparent to-transparent"></div>
                        </a>
                        <span class="absolute top-3 left-3 <?php echo $search_card_save !== '' ? 'max-w-[calc(100%-5.75rem)] ' : 'max-w-[calc(100%-1.5rem)] '; ?>inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-funna-navy/85 backdrop-blur-md text-white text-[10px] font-black uppercase tracking-wider border border-white/15 pointer-events-none">
                            <i data-lucide="<?php echo esc_attr($cfg['icon']); ?>" class="w-3 h-3 text-funna-teal shrink-0"></i>
                            <span class="truncate"><?php echo esc_html($cfg['label']); ?></span>
                        </span>
                        <?php echo $search_card_save; ?>
                        <?php if ($pill !== '') : ?>
                            <span class="absolute bottom-3 left-3 px-2.5 py-1 rounded-full bg-white/95 text-funna-navy text-[10px] font-black shadow-sm pointer-events-none">
                                <?php echo esc_html($pill); ?>
                            </span>
                        <?php endif; ?>
                    </div>

                    <div class="p-5 flex-1 flex flex-col justify-between gap-3">
                        <div class="space-y-1.5">
                            <?php if ($loc !== '') : ?>
                                <p class="text-[10px] font-black uppercase tracking-widest text-funna-teal"><?php echo esc_html($loc); ?></p>
                            <?php endif; ?>
                            <h2 class="text-lg font-black text-funna-navy font-heading leading-snug group-hover:text-funna-teal transition-colors">
                                <a href="<?php the_permalink(); ?>"><?php the_title(); ?></a>
                            </h2>
                            <?php if ($clean_desc !== '') : ?>
                                <p class="text-gray-500 text-xs md:text-sm leading-relaxed line-clamp-2"><?php echo esc_html($clean_desc); ?></p>
                            <?php endif; ?>
                        </div>

                        <div class="pt-3 border-t border-gray-100 flex items-center justify-between gap-2">
                            <?php if ($search_inline_save !== '') : ?>
                                <?php echo $search_inline_save; ?>
                            <?php else : ?>
                                <span></span>
                            <?php endif; ?>
                            <a href="<?php the_permalink(); ?>" class="inline-flex items-center gap-1 px-3.5 py-1.5 rounded-full bg-funna-red text-white text-[10px] font-black uppercase tracking-wider hover:bg-funna-navy transition-colors shrink-0">
                                Explore Guide &rarr;
                            </a>
                        </div>
                    </div>
                </article>
            <?php endwhile; ?>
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

    <?php else : ?>
        <div class="bg-white rounded-2xl border border-funna-navy/10 p-10 text-center max-w-xl mx-auto space-y-4">
            <div class="w-12 h-12 rounded-full bg-funna-cream flex items-center justify-center mx-auto text-funna-teal">
                <i data-lucide="search-x" class="w-6 h-6"></i>
            </div>
            <h2 class="text-2xl font-black text-funna-navy font-heading">No matching guides found</h2>
            <p class="text-gray-500 text-sm leading-relaxed">
                Try searching by city (e.g., Bangkok, Tokyo, Maui), hotel loyalty program (World of Hyatt, Hilton Honors, Marriott Bonvoy), or Michelin dining.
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

<?php get_footer(); ?>
