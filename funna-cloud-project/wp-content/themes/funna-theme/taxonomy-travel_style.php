<?php
/**
 * Travel Style SEO Hub Landing Page:
 * /travel-style/beach-tropical/, /travel-style/family-vacations/, /travel-style/all-inclusive-cruises/, etc.
 */
get_header();

$term = get_queried_object();
if ( ! $term || is_wp_error( $term ) ) {
    get_footer();
    return;
}

$style_meta = function_exists( 'funna_get_travel_style_meta' )
    ? funna_get_travel_style_meta( $term->slug, $term->name, $term->description )
    : array(
        'headline' => $term->name . ' on Points',
        'intro'    => $term->description ?: 'Explore curated ' . strtolower( $term->name ) . ' destinations and points-bookable stays ranked by real Cents-Per-Point value.',
        'hero_img' => 'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1800&q=80',
        'icon'     => 'compass',
    );

$all_styles = get_terms( array(
    'taxonomy'   => 'travel_style',
    'hide_empty' => false,
    'orderby'    => 'name',
    'order'      => 'ASC',
) );
if ( is_wp_error( $all_styles ) ) {
    $all_styles = array();
}

$dest_q = new WP_Query( array(
    'post_type'      => 'destinations',
    'post_status'    => 'publish',
    'posts_per_page' => 100,
    'no_found_rows'  => true,
    'tax_query'      => array(
        array(
            'taxonomy' => 'travel_style',
            'field'    => 'term_id',
            'terms'    => $term->term_id,
        ),
    ),
) );

$stays_q = new WP_Query( array(
    'post_type'      => 'accommodations',
    'post_status'    => 'publish',
    'posts_per_page' => 500,
    'no_found_rows'  => true,
    'tax_query'      => array(
        array(
            'taxonomy' => 'travel_style',
            'field'    => 'term_id',
            'terms'    => $term->term_id,
        ),
    ),
) );

// Hydrate & sort accommodations: Points-bookable stays ranked #1..#N by highest CPP first, then Boutique Cash/Portal stays
$points_stays   = array();
$boutique_stays = array();
$stay_fallback  = 'https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=1000&q=80';

foreach ( $stays_q->posts as $sp ) {
    $pid          = (int) $sp->ID;
    $loyalty_slug = strtolower( trim( (string) get_post_meta( $pid, 'loyalty_program_slug', true ) ) );
    $pts_low_raw  = get_post_meta( $pid, 'points_cost_low', true );
    $pts_high_raw = get_post_meta( $pid, 'points_cost_high', true );
    $cash_low_raw = get_post_meta( $pid, 'cash_rate_low', true );
    $cash_hi_raw  = get_post_meta( $pid, 'cash_rate_high', true );
    $fee_raw      = get_post_meta( $pid, 'resort_fee_cash', true );
    $waives       = funna_meta_bool( $pid, 'waives_resort_fees_on_award' );

    $is_ind = ( $loyalty_slug === '' || $loyalty_slug === 'independent-cash' || $loyalty_slug === 'independent-luxury' || ! is_numeric( $pts_low_raw ) || (float) $pts_low_raw <= 0 );

    $pts_low   = $is_ind ? 0 : (int) round( (float) $pts_low_raw );
    $pts_high  = $is_ind ? 0 : ( ( is_numeric( $pts_high_raw ) && (float) $pts_high_raw >= $pts_low ) ? (int) round( (float) $pts_high_raw ) : $pts_low );
    $cash_low  = ( is_numeric( $cash_low_raw ) && (float) $cash_low_raw > 0 ) ? (int) round( (float) $cash_low_raw ) : 0;
    $cash_high = ( is_numeric( $cash_hi_raw ) && (float) $cash_hi_raw >= $cash_low ) ? (int) round( (float) $cash_hi_raw ) : $cash_low;
    $fee_num   = ( is_numeric( $fee_raw ) && (float) $fee_raw > 0 ) ? (int) round( (float) $fee_raw ) : 0;

    $cpp = 0.0;
    if ( ! $is_ind && $pts_low > 0 && $cash_low > 0 ) {
        $eff_cash = $cash_low + ( $waives ? $fee_num : 0 );
        $cpp      = round( ( $eff_cash / $pts_low ) * 100.0, 2 );
    }

    $geo         = funna_get_post_geo_meta( $pid );
    $raw_title   = html_entity_decode( wp_strip_all_tags( get_the_title( $pid ) ), ENT_QUOTES, 'UTF-8' );
    $short_title = trim( preg_replace( '/\s*[:|–—].*$/u', '', $raw_title ) ) ?: $raw_title;
    $tier_lbl    = trim( (string) get_post_meta( $pid, 'category_tier', true ) );
    $vibe_snip   = funna_seo_clean_text( (string) get_post_meta( $pid, 'content_intro_vibe', true ), 150 );
    $raw_tp      = $is_ind ? array() : get_post_meta( $pid, 'transfer_partners', true );
    $partners    = array();
    if ( is_array( $raw_tp ) ) {
        foreach ( $raw_tp as $tp ) {
            $c = funna_clean_partner_display( $tp );
            if ( $c !== '' && ! in_array( $c, $partners, true ) ) {
                $partners[] = $c;
            }
        }
    }

    $record = array(
        'id'           => $pid,
        'title'        => $short_title,
        'url'          => get_permalink( $pid ),
        'stay22_url'   => funna_build_stay22_booking_url( $pid, 'stay' ),
        'img'          => funna_image_or_fallback( get_post_meta( $pid, 'hero_image_url', true ), $stay_fallback ),
        'geo'          => $geo,
        'loc'          => implode( ', ', array_filter( array( $geo['destination_name'], $geo['country'] ) ) ),
        'is_ind'       => $is_ind,
        'loyalty_slug' => $is_ind ? 'independent-cash' : $loyalty_slug,
        'loyalty_lbl'  => $is_ind ? 'Boutique / Cash & Portal Stay' : ( funna_format_slug( $loyalty_slug ) ?: 'Points Partner' ),
        'tier'         => $tier_lbl,
        'pts_low'      => $pts_low,
        'pts_high'     => $pts_high,
        'cash_low'     => $cash_low,
        'cash_high'    => $cash_high,
        'waives'       => ! $is_ind && $waives,
        'cpp'          => $cpp,
        'vibe'         => $vibe_snip,
        'partners'     => $partners,
        'rank'         => 0,
    );

    if ( $is_ind ) {
        $boutique_stays[] = $record;
    } else {
        $points_stays[] = $record;
    }
}

usort( $points_stays, function ( $a, $b ) {
    if ( abs( $b['cpp'] - $a['cpp'] ) > 0.005 ) {
        return $b['cpp'] <=> $a['cpp'];
    }
    return $b['cash_low'] <=> $a['cash_low'];
} );
foreach ( $points_stays as $idx => &$ps ) {
    $ps['rank'] = $idx + 1;
}
unset( $ps );

usort( $boutique_stays, function ( $a, $b ) {
    return $b['cash_low'] <=> $a['cash_low'];
} );

$ordered_stays = array_merge( $points_stays, $boutique_stays );
$dest_count    = count( $dest_q->posts );
$stay_count    = count( $ordered_stays );
$lead_dest_id  = $dest_count > 0 ? (int) $dest_q->posts[0]->ID : ( $stay_count > 0 ? (int) $ordered_stays[0]['id'] : 0 );
$card_ctx      = $dest_count > 0 ? 'destination' : 'accommodation';

$pill_base     = 'px-2.5 py-1 text-[11px] font-semibold rounded-full border transition-all cursor-pointer shrink-0 whitespace-nowrap';
$pill_inactive = 'bg-funna-cream text-funna-navy border-funna-navy/10 hover:border-funna-teal hover:text-funna-teal';
$pill_active   = 'bg-funna-red text-white border-funna-red shadow-sm shadow-funna-red/20';
?>

<main class="bg-funna-cream/40 min-h-screen pb-14">
    <!-- Editorial Hero -->
    <section class="relative min-h-[44vh] md:min-h-[50vh] flex items-end pt-28 md:pt-32 pb-10 md:pb-12 px-6 lg:px-10 bg-funna-navy overflow-hidden">
        <div class="absolute inset-0 z-0 pointer-events-none">
            <img <?php echo funna_responsive_image_attrs( $style_meta['hero_img'], 'hero' ); ?>
                 alt="<?php echo esc_attr( $term->name ); ?>"
                 class="absolute inset-0 w-full h-full object-cover opacity-65">
            <div class="absolute inset-0 bg-gradient-to-t from-funna-navy via-funna-navy/55 to-funna-navy/20 pointer-events-none"></div>
        </div>

        <div class="relative z-10 max-w-7xl mx-auto w-full">
            <div class="max-w-4xl reveal">
                <nav aria-label="Breadcrumb" class="mb-3">
                    <ol class="flex flex-wrap items-center gap-1.5 text-xs font-bold text-white/75">
                        <li><a href="<?php echo esc_url( home_url( '/' ) ); ?>" class="hover:text-funna-teal transition-colors">Home</a></li>
                        <li aria-hidden="true" class="text-white/40">&rsaquo;</li>
                        <li><a href="<?php echo esc_url( get_post_type_archive_link( 'destinations' ) ); ?>" class="hover:text-funna-teal transition-colors">Destinations</a></li>
                        <li aria-hidden="true" class="text-white/40">&rsaquo;</li>
                        <li aria-current="page" class="text-white font-black"><?php echo esc_html( $term->name ); ?></li>
                    </ol>
                </nav>

                <span class="eyebrow text-funna-teal mb-2 block">Travel Style Collection</span>
                <h1 class="text-3xl sm:text-5xl md:text-6xl font-black text-white mb-3 leading-tight drop-shadow-xl font-heading">
                    <?php echo esc_html( $style_meta['headline'] ); ?>
                </h1>
                <p class="text-white/85 text-sm sm:text-base md:text-lg leading-relaxed max-w-3xl mb-4 font-medium">
                    <?php echo esc_html( $style_meta['intro'] ); ?>
                </p>

                <div class="flex flex-wrap items-center gap-2.5 text-xs font-black text-white">
                    <span class="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-white/15 backdrop-blur-md border border-white/25">
                        <i data-lucide="globe" class="w-3.5 h-3.5 text-funna-teal"></i>
                        <?php echo esc_html( number_format( $dest_count ) . ' ' . ( $dest_count === 1 ? 'Destination' : 'Destinations' ) ); ?>
                    </span>
                    <span class="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-white/15 backdrop-blur-md border border-white/25">
                        <i data-lucide="bed-double" class="w-3.5 h-3.5 text-funna-teal"></i>
                        <?php echo esc_html( number_format( $stay_count ) . ' Ranked & Curated Stays' ); ?>
                    </span>
                </div>
            </div>
        </div>
    </section>

    <div class="max-w-7xl mx-auto px-6 sm:px-8 lg:px-10 pt-8 space-y-10">

        <!-- Sibling Travel Style Switcher Pills -->
        <?php if ( ! empty( $all_styles ) ) : ?>
            <nav aria-label="Switch travel style collection" class="flex items-center gap-2 overflow-x-auto no-scrollbar pb-1 reveal">
                <span class="text-[10px] font-black uppercase tracking-[0.18em] text-funna-navy/55 shrink-0 mr-1">Styles:</span>
                <?php foreach ( $all_styles as $st ) :
                    $slink = get_term_link( $st, 'travel_style' );
                    if ( is_wp_error( $slink ) ) {
                        continue;
                    }
                    $is_cur = ( (int) $st->term_id === (int) $term->term_id );
                ?>
                    <a href="<?php echo esc_url( $slink ); ?>"
                       aria-current="<?php echo $is_cur ? 'page' : 'false'; ?>"
                       class="px-3.5 py-1.5 rounded-full text-xs font-black border transition-all shrink-0 whitespace-nowrap <?php echo $is_cur ? 'bg-funna-red text-white border-funna-red shadow-sm' : 'bg-white text-funna-navy border-funna-navy/10 hover:border-funna-teal hover:text-funna-teal'; ?>">
                        <?php echo esc_html( $st->name ); ?>
                    </a>
                <?php endforeach; ?>
            </nav>
        <?php endif; ?>

        <!-- Featured Matching Destinations Grid -->
        <?php if ( $dest_count > 0 ) : ?>
            <section aria-labelledby="ts-destinations-heading" class="space-y-4">
                <div class="flex flex-wrap items-end justify-between gap-2">
                    <div>
                        <span class="eyebrow !mb-0.5">Destination Guides</span>
                        <h2 id="ts-destinations-heading" class="text-2xl md:text-3xl font-black text-funna-navy font-heading">
                            Top <?php echo esc_html( $term->name ); ?> Destinations (<?php echo esc_html( $dest_count ); ?>)
                        </h2>
                    </div>
                    <a href="<?php echo esc_url( get_post_type_archive_link( 'destinations' ) ); ?>"
                       class="text-xs font-black text-funna-teal hover:text-funna-red transition-colors">
                        Browse All Destinations &rarr;
                    </a>
                </div>

                <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5 md:gap-6">
                    <?php foreach ( array_slice( $dest_q->posts, 0, 9 ) as $dp ) :
                        $dpid  = (int) $dp->ID;
                        $dgeo  = funna_get_post_geo_meta( $dpid );
                        $dimg  = funna_image_or_fallback(
                            get_post_meta( $dpid, 'hero_image_url', true ),
                            'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1000&q=80'
                        );
                        $intro = get_post_meta( $dpid, 'content_intro_vibe', true );
                        $weath = trim( (string) get_post_meta( $dpid, 'weather_vibe', true ) );
                        $dloc  = implode( ' • ', array_filter( array( $dgeo['country'], $dgeo['region'] ) ) );
                    ?>
                        <article class="group bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden hover:shadow-xl hover:shadow-funna-navy/10 hover:-translate-y-1 transition-all duration-300 flex flex-col">
                            <div class="relative h-44 overflow-hidden bg-funna-navy">
                                <a href="<?php echo esc_url( get_permalink( $dpid ) ); ?>" class="block w-full h-full">
                                    <img <?php echo funna_responsive_image_attrs( $dimg, 'card' ); ?>
                                         alt="<?php echo esc_attr( get_the_title( $dpid ) ); ?>"
                                         class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500">
                                </a>
                                <?php if ( $weath !== '' ) : ?>
                                    <div class="absolute top-3 left-3 max-w-[calc(100%-1.5rem)] bg-funna-navy/85 backdrop-blur-md border border-white/20 px-3 py-1 rounded-full text-[10px] font-black text-white uppercase tracking-wider truncate">
                                        <?php echo esc_html( $weath ); ?>
                                    </div>
                                <?php endif; ?>
                            </div>
                            <div class="p-5 flex flex-col flex-grow">
                                <?php if ( $dloc !== '' ) : ?>
                                    <p class="text-funna-teal font-black text-[10px] uppercase tracking-wider mb-1 flex items-center gap-1">
                                        <i data-lucide="map-pin" class="w-3 h-3 text-funna-red shrink-0"></i>
                                        <span><?php echo esc_html( $dloc ); ?></span>
                                    </p>
                                <?php endif; ?>
                                <h3 class="text-xl font-black text-funna-navy mb-2 font-heading leading-snug group-hover:text-funna-teal transition-colors">
                                    <a href="<?php echo esc_url( get_permalink( $dpid ) ); ?>"><?php echo esc_html( get_the_title( $dpid ) ); ?></a>
                                </h3>
                                <?php if ( ! empty( $intro ) ) : ?>
                                    <p class="text-gray-500 text-xs leading-relaxed line-clamp-2 mb-4"><?php echo esc_html( $intro ); ?></p>
                                <?php endif; ?>
                                <div class="mt-auto pt-3 border-t border-gray-100 flex justify-end">
                                    <a href="<?php echo esc_url( get_permalink( $dpid ) ); ?>"
                                       class="inline-flex items-center px-4 py-2 bg-funna-red text-white text-[10px] font-black tracking-brand rounded-full hover:bg-funna-navy transition-colors">
                                        View Guide <i data-lucide="arrow-right" class="w-3.5 h-3.5 ml-1.5"></i>
                                    </a>
                                </div>
                            </div>
                        </article>
                    <?php endforeach; ?>
                </div>
            </section>
        <?php endif; ?>

        <!-- Ranked Cents-Per-Point Stays + Cascading Geographic Filter Bar -->
        <section aria-labelledby="ts-stays-heading" class="space-y-4">
            <div class="flex flex-wrap items-end justify-between gap-2">
                <div>
                    <span class="eyebrow !mb-0.5">Ranked by Points Value (¢/pt)</span>
                    <h2 id="ts-stays-heading" class="text-2xl md:text-3xl font-black text-funna-navy font-heading">
                        Best <?php echo esc_html( $term->name ); ?> Stays on Points (<?php echo esc_html( $stay_count ); ?>)
                    </h2>
                </div>
                <a href="<?php echo esc_url( home_url( '/compare/' ) ); ?>"
                   class="text-xs font-black text-funna-teal hover:text-funna-red transition-colors">
                    Compare Stays Side-by-Side &rarr;
                </a>
            </div>

            <!-- Cascading Region -> Country -> Destination + Loyalty & Sort Filter Bar -->
            <div data-filter-bar class="rounded-2xl border border-funna-navy/10 bg-white p-3.5 md:px-4 md:py-3.5 shadow-xs space-y-2.5 reveal">
                <div class="flex flex-wrap items-center gap-x-3 gap-y-2 pb-2.5 border-b border-funna-navy/10">
                    <?php get_template_part( 'template-parts/geo-filter-controls' ); ?>

                    <div class="relative flex-1 min-w-[180px] max-w-xs">
                        <input type="search"
                               data-filter-query
                               placeholder="Filter hotel or city..."
                               aria-label="Filter stays by hotel or city"
                               class="w-full pl-8 pr-3 py-1 text-xs font-bold rounded-full border border-funna-navy/15 bg-funna-cream text-funna-navy placeholder:text-gray-400 focus:outline-none focus:border-funna-teal">
                        <i data-lucide="search" class="w-3.5 h-3.5 text-funna-navy/50 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none"></i>
                    </div>

                    <div class="flex items-center gap-2.5 ml-auto shrink-0">
                        <span data-filter-count class="text-xs font-semibold text-funna-navy/70 whitespace-nowrap">
                            Showing <?php echo esc_html( $stay_count ); ?> of <?php echo esc_html( $stay_count ); ?>
                        </span>
                        <button type="button" data-filter-reset class="text-xs font-bold text-funna-teal hover:text-funna-red underline underline-offset-2 transition-colors cursor-pointer">
                            Reset
                        </button>
                    </div>
                </div>

                <div class="flex flex-wrap items-center justify-between gap-2.5">
                    <div class="flex items-center gap-1.5 overflow-x-auto no-scrollbar" data-filter-group="loyalty">
                        <span class="text-[10px] uppercase tracking-wider font-bold text-funna-navy/50 shrink-0 mr-0.5">Program</span>
                        <button type="button" data-filter-value="all" aria-pressed="true" class="<?php echo esc_attr( "$pill_base $pill_active" ); ?>">All</button>
                        <button type="button" data-filter-value="world-of-hyatt" aria-pressed="false" class="<?php echo esc_attr( "$pill_base $pill_inactive" ); ?>">World of Hyatt</button>
                        <button type="button" data-filter-value="hilton-honors" aria-pressed="false" class="<?php echo esc_attr( "$pill_base $pill_inactive" ); ?>">Hilton Honors</button>
                        <button type="button" data-filter-value="marriott-bonvoy" aria-pressed="false" class="<?php echo esc_attr( "$pill_base $pill_inactive" ); ?>">Marriott Bonvoy</button>
                        <button type="button" data-filter-value="ihg-one-rewards" aria-pressed="false" class="<?php echo esc_attr( "$pill_base $pill_inactive" ); ?>">IHG One Rewards</button>
                    </div>

                    <div class="flex items-center gap-2 ml-auto">
                        <button type="button" data-filter-toggle="fees-waived" aria-pressed="false" class="<?php echo esc_attr( "$pill_base $pill_inactive" ); ?>">
                            $0 Award Resort Fees
                        </button>
                        <label for="ts-stay-sort" class="sr-only">Sort stays</label>
                        <select id="ts-stay-sort"
                                data-filter-sort
                                class="px-3 py-1 text-[11px] font-bold rounded-full border border-funna-navy/15 bg-funna-cream text-funna-navy focus:outline-none focus:border-funna-teal cursor-pointer">
                            <option value="featured">Ranked by Value (¢/pt)</option>
                            <option value="cpp-desc">Highest Value (¢/pt)</option>
                            <option value="points-asc">Lowest Points / Night</option>
                            <option value="cash-desc">Cash Rate (High &rarr; Low)</option>
                        </select>
                    </div>
                </div>
            </div>

            <!-- Stays Grid -->
            <div data-filter-grid class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5 md:gap-6">
                <?php foreach ( $ordered_stays as $st ) :
                    $sgeo = $st['geo'];
                    $pts_label = $st['is_ind']
                        ? 'Boutique / Cash & Portal Stay'
                        : ( $st['pts_high'] > $st['pts_low']
                            ? funna_format_points_k( $st['pts_low'] ) . '–' . funna_format_points_k( $st['pts_high'] ) . ' pts/nt'
                            : funna_format_points_k( $st['pts_low'] ) . ' pts/nt' );
                    $cash_label = $st['cash_low'] > 0
                        ? ( $st['cash_high'] > $st['cash_low']
                            ? '$' . number_format( $st['cash_low'] ) . '–$' . number_format( $st['cash_high'] ) . '/nt'
                            : 'From $' . number_format( $st['cash_low'] ) . '/nt' )
                        : 'Live Cash Rates';
                ?>
                    <article data-filter-card
                             data-region="<?php echo esc_attr( $sgeo['region_slug'] ); ?>"
                             data-region-label="<?php echo esc_attr( $sgeo['region'] ); ?>"
                             data-country="<?php echo esc_attr( $sgeo['country_slug'] ); ?>"
                             data-country-label="<?php echo esc_attr( $sgeo['country'] ); ?>"
                             data-dest="<?php echo esc_attr( $sgeo['dest_slug'] ); ?>"
                             data-dest-label="<?php echo esc_attr( $sgeo['destination_name'] ); ?>"
                             data-loyalty="<?php echo esc_attr( $st['loyalty_slug'] ); ?>"
                             data-points-low="<?php echo esc_attr( $st['pts_low'] > 0 ? $st['pts_low'] : '' ); ?>"
                             data-cash-low="<?php echo esc_attr( $st['cash_low'] > 0 ? $st['cash_low'] : '' ); ?>"
                             data-cpp="<?php echo esc_attr( $st['cpp'] > 0 ? $st['cpp'] : '' ); ?>"
                             data-fees-waived="<?php echo $st['waives'] ? 'true' : 'false'; ?>"
                             class="group bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden hover:shadow-xl hover:shadow-funna-navy/10 hover:-translate-y-1 transition-all duration-300 flex flex-col">

                        <div class="relative h-48 overflow-hidden bg-funna-navy">
                            <a href="<?php echo esc_url( $st['url'] ); ?>" class="block w-full h-full">
                                <img <?php echo funna_responsive_image_attrs( $st['img'], 'card' ); ?>
                                     alt="<?php echo esc_attr( $st['title'] ); ?>"
                                     class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500">
                            </a>

                            <?php if ( ! $st['is_ind'] && $st['rank'] > 0 ) : ?>
                                <div class="absolute top-3 left-3 flex items-center gap-1.5">
                                    <span class="bg-funna-red text-white px-2.5 py-1 rounded-full text-[10px] font-black uppercase tracking-wider shadow-md">
                                        #<?php echo esc_html( $st['rank'] ); ?>
                                    </span>
                                    <?php if ( $st['cpp'] > 0 ) : ?>
                                        <span class="bg-funna-navy/90 backdrop-blur-md border border-white/20 text-funna-teal px-2.5 py-1 rounded-full text-[10px] font-black uppercase tracking-wider shadow-md">
                                            <?php echo esc_html( number_format( $st['cpp'], 2 ) ); ?>&cent;/pt
                                        </span>
                                    <?php endif; ?>
                                </div>
                            <?php else : ?>
                                <div class="absolute top-3 left-3 bg-funna-navy/85 backdrop-blur-md border border-white/20 px-3 py-1 rounded-full text-[10px] font-black text-white uppercase tracking-wider shadow-md">
                                    Boutique / Cash &amp; Portal Stay
                                </div>
                            <?php endif; ?>

                            <?php echo funna_render_save_button( $st['id'], 'card', 'absolute top-3 right-3 z-20' ); ?>

                            <div class="absolute bottom-3 left-3 px-2.5 py-1 rounded-full text-[10px] font-black uppercase tracking-wider shadow-md <?php echo $st['is_ind'] ? 'bg-white/95 text-funna-navy' : 'bg-funna-teal text-funna-navy'; ?>">
                                <?php echo esc_html( $pts_label ); ?>
                            </div>
                        </div>

                        <div class="p-5 flex flex-col flex-grow">
                            <div class="flex items-center justify-between gap-2 mb-1.5 text-[10px] font-black uppercase tracking-wider">
                                <?php if ( $st['loc'] !== '' ) : ?>
                                    <span class="inline-flex items-center gap-1 text-funna-navy/75 truncate">
                                        <i data-lucide="map-pin" class="w-3 h-3 text-funna-red shrink-0"></i>
                                        <span class="truncate"><?php echo esc_html( $st['loc'] ); ?></span>
                                    </span>
                                <?php endif; ?>
                                <span class="text-funna-teal shrink-0"><?php echo esc_html( $cash_label ); ?></span>
                            </div>

                            <h3 class="text-xl font-black text-funna-navy mb-1.5 font-heading leading-snug group-hover:text-funna-teal transition-colors">
                                <a href="<?php echo esc_url( $st['url'] ); ?>"><?php echo esc_html( $st['title'] ); ?></a>
                            </h3>

                            <?php if ( $st['vibe'] !== '' ) : ?>
                                <p class="text-gray-500 text-xs leading-relaxed line-clamp-2 mb-3"><?php echo esc_html( $st['vibe'] ); ?></p>
                            <?php endif; ?>

                            <?php if ( ! $st['is_ind'] ) : ?>
                                <div class="flex flex-wrap items-center gap-1.5 mb-3">
                                    <span class="px-2.5 py-0.5 rounded-full bg-funna-cream border border-funna-navy/10 text-[10px] font-black text-funna-navy">
                                        <?php echo esc_html( $st['loyalty_lbl'] ); ?>
                                    </span>
                                    <?php if ( $st['waives'] ) : ?>
                                        <span class="px-2.5 py-0.5 rounded-full bg-funna-teal/15 border border-funna-teal/30 text-[10px] font-black text-funna-navy">
                                            $0 Award Fees
                                        </span>
                                    <?php endif; ?>
                                </div>
                            <?php else : ?>
                                <div class="flex flex-wrap items-center gap-1.5 mb-3">
                                    <span class="px-2.5 py-0.5 rounded-full bg-funna-cream border border-funna-navy/10 text-[10px] font-bold text-funna-navy/80">
                                        Boutique / Cash &amp; Portal Stay
                                    </span>
                                </div>
                            <?php endif; ?>

                            <div class="mt-auto pt-3 border-t border-gray-100 flex items-center justify-between gap-2">
                                <a href="<?php echo esc_url( $st['url'] ); ?>"
                                   class="inline-flex items-center justify-center px-3.5 py-2 bg-funna-navy text-white text-[10px] font-black uppercase tracking-wider rounded-full hover:bg-funna-red transition-colors">
                                    View Stay Guide &rarr;
                                </a>
                                <a href="<?php echo esc_url( $st['stay22_url'] ); ?>"
                                   target="_blank"
                                   rel="nofollow sponsored noopener"
                                   data-ga-event="stay22_booking_click"
                                   data-booking-type="stay"
                                   class="inline-flex items-center justify-center px-3.5 py-2 bg-funna-cream border border-funna-navy/15 text-funna-navy text-[10px] font-black uppercase tracking-wider rounded-full hover:bg-funna-teal hover:text-white hover:border-funna-teal transition-colors">
                                    Cash Rates &rarr;
                                </a>
                            </div>
                        </div>
                    </article>
                <?php endforeach; ?>
            </div>

            <div data-filter-empty class="hidden bg-white rounded-2xl border border-gray-100 shadow-sm p-8 text-center mt-4">
                <h3 class="text-xl font-black text-funna-navy font-heading mb-1.5">No Stays Match Your Active Filters</h3>
                <p class="text-gray-500 text-sm mb-4">Reset your region, country, or loyalty program filters to see all <?php echo esc_html( strtolower( $term->name ) ); ?> stays.</p>
                <button type="button" data-filter-reset class="px-5 py-2.5 bg-funna-red text-white text-[10px] font-black uppercase tracking-wider rounded-full hover:bg-funna-navy transition-colors cursor-pointer">
                    Reset Filters
                </button>
            </div>
        </section>

        <!-- Bottom 2-3 Capped Credit Card Recommendations -->
        <?php if ( $lead_dest_id > 0 ) : ?>
            <div>
                <?php funna_render_best_card_box( $card_ctx, $lead_dest_id, 'grid', 3, $term->name . ' Getaways' ); ?>
            </div>
        <?php endif; ?>

    </div>
</main>

<?php get_footer(); ?>
