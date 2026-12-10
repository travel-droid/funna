<?php
/**
 * Activity Type SEO Hub Landing Page:
 * /activity-type/active-adventure/, /activity-type/kids-family/, /activity-type/culture-history/, etc.
 */
get_header();

$term = get_queried_object();
if ( ! $term || is_wp_error( $term ) ) {
    get_footer();
    return;
}

$cat_meta = function_exists( 'funna_get_activity_type_meta' )
    ? funna_get_activity_type_meta( $term->slug, $term->name, $term->description )
    : array(
        'headline' => $term->name . ' Experiences & Tours',
        'intro'    => $term->description ?: 'Explore curated ' . strtolower( $term->name ) . ' experiences across top points destinations—with pacing, family readiness, and live ticket links.',
        'hero_img' => 'https://images.unsplash.com/photo-1469474968028-56623f02e42e?auto=format&fit=crop&w=1800&q=80',
        'icon'     => 'compass',
    );

$all_types = get_terms( array(
    'taxonomy'   => 'activity_type',
    'hide_empty' => false,
    'orderby'    => 'name',
    'order'      => 'ASC',
) );
if ( is_wp_error( $all_types ) ) {
    $all_types = array();
}

$act_q = new WP_Query( array(
    'post_type'      => 'activities',
    'post_status'    => 'publish',
    'posts_per_page' => 500,
    'no_found_rows'  => true,
    'tax_query'      => array(
        array(
            'taxonomy' => 'activity_type',
            'field'    => 'term_id',
            'terms'    => $term->term_id,
        ),
    ),
) );

$total_acts    = count( $act_q->posts );
$lead_act_id   = $total_acts > 0 ? (int) $act_q->posts[0]->ID : 0;
$pill_base     = 'px-2.5 py-1 text-[11px] font-semibold rounded-full border transition-all cursor-pointer shrink-0 whitespace-nowrap';
$pill_inactive = 'bg-funna-cream text-funna-navy border-funna-navy/10 hover:border-funna-teal hover:text-funna-teal';
?>

<main class="bg-funna-cream/40 min-h-screen pb-14">
    <!-- Editorial Hero -->
    <section class="relative min-h-[44vh] md:min-h-[50vh] flex items-end pt-28 md:pt-32 pb-10 md:pb-12 px-6 lg:px-10 bg-funna-navy overflow-hidden">
        <div class="absolute inset-0 z-0 pointer-events-none">
            <img <?php echo funna_responsive_image_attrs( $cat_meta['hero_img'], 'hero' ); ?>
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
                        <li><a href="<?php echo esc_url( get_post_type_archive_link( 'activities' ) ); ?>" class="hover:text-funna-teal transition-colors">Activities</a></li>
                        <li aria-hidden="true" class="text-white/40">&rsaquo;</li>
                        <li aria-current="page" class="text-white font-black"><?php echo esc_html( $term->name ); ?></li>
                    </ol>
                </nav>

                <span class="eyebrow text-funna-teal mb-2 block">Activity Category Hub</span>
                <h1 class="text-3xl sm:text-5xl md:text-6xl font-black text-white mb-3 leading-tight drop-shadow-xl font-heading">
                    <?php echo esc_html( $cat_meta['headline'] ); ?>
                </h1>
                <p class="text-white/85 text-sm sm:text-base md:text-lg leading-relaxed max-w-3xl mb-4 font-medium">
                    <?php echo esc_html( $cat_meta['intro'] ); ?>
                </p>

                <div class="flex flex-wrap items-center gap-2.5 text-xs font-black text-white">
                    <span class="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-white/15 backdrop-blur-md border border-white/25">
                        <i data-lucide="compass" class="w-3.5 h-3.5 text-funna-teal"></i>
                        <?php echo esc_html( number_format( $total_acts ) . ' Curated Experiences' ); ?>
                    </span>
                </div>
            </div>
        </div>
    </section>

    <div class="max-w-7xl mx-auto px-6 sm:px-8 lg:px-10 pt-8 space-y-8">

        <!-- Sibling Activity Category Switcher Pills -->
        <?php if ( ! empty( $all_types ) ) : ?>
            <nav aria-label="Switch activity category" class="flex flex-wrap items-center justify-between gap-3 reveal">
                <div class="flex items-center gap-2 overflow-x-auto no-scrollbar pb-1">
                    <span class="text-[10px] font-black uppercase tracking-[0.18em] text-funna-navy/55 shrink-0 mr-1">Categories:</span>
                    <?php foreach ( $all_types as $t ) :
                        $tlink = get_term_link( $t, 'activity_type' );
                        if ( is_wp_error( $tlink ) ) {
                            continue;
                        }
                        $is_cur = ( (int) $t->term_id === (int) $term->term_id );
                    ?>
                        <a href="<?php echo esc_url( $tlink ); ?>"
                           aria-current="<?php echo $is_cur ? 'page' : 'false'; ?>"
                           class="px-3.5 py-1.5 rounded-full text-xs font-black border transition-all shrink-0 whitespace-nowrap <?php echo $is_cur ? 'bg-funna-red text-white border-funna-red shadow-sm' : 'bg-white text-funna-navy border-funna-navy/10 hover:border-funna-teal hover:text-funna-teal'; ?>">
                            <?php echo esc_html( $t->name ); ?>
                        </a>
                    <?php endforeach; ?>
                </div>

                <a href="<?php echo esc_url( get_post_type_archive_link( 'activities' ) ); ?>"
                   class="text-xs font-black text-funna-teal hover:text-funna-red transition-colors whitespace-nowrap">
                    All Activities Archive &rarr;
                </a>
            </nav>
        <?php endif; ?>

        <!-- Cascading Region -> Country -> Destination + Duration/Price/Intensity/Family Filter Bar -->
        <section data-filter-bar class="rounded-2xl border border-funna-navy/10 bg-white p-3.5 md:px-4 md:py-3.5 shadow-xs space-y-2.5 reveal">
            <div class="flex flex-wrap items-center gap-x-3 gap-y-2 pb-2.5 border-b border-funna-navy/10">
                <?php get_template_part( 'template-parts/geo-filter-controls' ); ?>

                <div class="relative flex-1 min-w-[180px] max-w-xs">
                    <input type="search"
                           data-filter-query
                           placeholder="Filter experience or city..."
                           aria-label="Filter activities by experience or city"
                           class="w-full pl-8 pr-3 py-1 text-xs font-bold rounded-full border border-funna-navy/15 bg-funna-cream text-funna-navy placeholder:text-gray-400 focus:outline-none focus:border-funna-teal">
                    <i data-lucide="search" class="w-3.5 h-3.5 text-funna-navy/50 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none"></i>
                </div>

                <div class="flex items-center gap-2.5 ml-auto shrink-0">
                    <span data-filter-count class="text-xs font-semibold text-funna-navy/70 whitespace-nowrap">
                        Showing <?php echo esc_html( $total_acts ); ?> of <?php echo esc_html( $total_acts ); ?>
                    </span>
                    <button type="button" data-filter-reset class="text-xs font-bold text-funna-teal hover:text-funna-red underline underline-offset-2 transition-colors cursor-pointer">
                        Reset
                    </button>
                </div>
            </div>

            <div class="flex flex-wrap items-center gap-2">
                <label class="sr-only" for="tax-act-duration">Duration</label>
                <select id="tax-act-duration"
                        data-filter-select="duration"
                        class="px-2.5 py-1 text-[11px] font-semibold rounded-full border border-funna-navy/15 bg-funna-cream text-funna-navy hover:border-funna-teal focus:outline-none focus:border-funna-teal cursor-pointer">
                    <option value="all">Any Duration</option>
                    <option value="quick">Quick (&lt;2h)</option>
                    <option value="half-day">Half-Day (2–4h)</option>
                    <option value="full-day">Full-Day (4h+)</option>
                </select>

                <label class="sr-only" for="tax-act-price">Price</label>
                <select id="tax-act-price"
                        data-filter-select="price"
                        class="px-2.5 py-1 text-[11px] font-semibold rounded-full border border-funna-navy/15 bg-funna-cream text-funna-navy hover:border-funna-teal focus:outline-none focus:border-funna-teal cursor-pointer">
                    <option value="all">Any Price</option>
                    <option value="free">Free ($0)</option>
                    <option value="paid">Ticketed / Guided</option>
                </select>

                <label class="sr-only" for="tax-act-intensity">Intensity</label>
                <select id="tax-act-intensity"
                        data-filter-select="intensity"
                        class="px-2.5 py-1 text-[11px] font-semibold rounded-full border border-funna-navy/15 bg-funna-cream text-funna-navy hover:border-funna-teal focus:outline-none focus:border-funna-teal cursor-pointer">
                    <option value="all">Any Intensity</option>
                    <option value="relaxed">Relaxed</option>
                    <option value="moderate">Moderate</option>
                    <option value="active">Active</option>
                </select>

                <button type="button" data-filter-toggle="stroller" aria-pressed="false" class="<?php echo esc_attr( "$pill_base $pill_inactive" ); ?> inline-flex items-center gap-1">
                    <i data-lucide="baby" class="w-3.5 h-3.5"></i>
                    <span>Stroller / Family-Friendly</span>
                </button>
            </div>
        </section>

        <!-- Activities Grid -->
        <div data-filter-grid class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5 md:gap-6">
            <?php foreach ( $act_q->posts as $ap ) :
                $pid        = (int) $ap->ID;
                $geo        = funna_get_post_geo_meta( $pid );
                $img        = funna_image_or_fallback(
                    get_post_meta( $pid, 'hero_image_url', true ),
                    'https://images.unsplash.com/photo-1469474968028-56623f02e42e?auto=format&fit=crop&w=1000&q=80'
                );
                $review     = get_post_meta( $pid, 'content_review', true );
                $loc        = implode( ', ', array_filter( array( $geo['destination_name'], $geo['country'] ) ) );
                $duration   = get_post_meta( $pid, 'duration_hours', true );
                $dur_fmt    = ( is_numeric( $duration ) && (float) $duration > 0 ) ? rtrim( rtrim( number_format( (float) $duration, 1 ), '0' ), '.' ) . ' hrs' : '';
                $inten_raw  = trim( (string) get_post_meta( $pid, 'intensity_level', true ) );
                $inten_low  = strtolower( $inten_raw );
                if ( strpos( $inten_low, 'active' ) !== false || strpos( $inten_low, 'high' ) !== false ) {
                    $inten_norm = 'active';
                    $inten_lbl  = 'Active';
                } elseif ( strpos( $inten_low, 'moderate' ) !== false || strpos( $inten_low, 'medium' ) !== false ) {
                    $inten_norm = 'moderate';
                    $inten_lbl  = 'Moderate';
                } else {
                    $inten_norm = 'relaxed';
                    $inten_lbl  = 'Relaxed';
                }
                $stroller   = funna_meta_bool( $pid, 'is_stroller_friendly' );
                $family     = funna_meta_bool( $pid, 'is_family_friendly' );
                $cost       = get_post_meta( $pid, 'cash_cost_adult', true );
                $is_free    = is_numeric( $cost ) && (int) $cost === 0;
                $price_attr = $is_free ? 'free' : ( is_numeric( $cost ) && (int) $cost > 0 ? 'paid' : '' );
                $cost_lbl   = $is_free ? 'Free' : ( is_numeric( $cost ) && (int) $cost > 0 ? 'From $' . number_format( (float) $cost ) : 'Ticketed' );
                $raw_aff    = trim( (string) get_post_meta( $pid, 'booking_affiliate_url', true ) );
                $has_aff    = ( $raw_aff !== '' && stripos( $raw_aff, 'https://' ) === 0 && stripos( $raw_aff, 'fun-na.com' ) === false );
                $book_url   = funna_build_stay22_booking_url( $pid, 'activity' );
                $book_lbl   = ( $is_free && ! $has_aff ) ? 'Tours' : 'Tickets';
            ?>
                <article data-filter-card
                         data-region="<?php echo esc_attr( $geo['region_slug'] ); ?>"
                         data-region-label="<?php echo esc_attr( $geo['region'] ); ?>"
                         data-country="<?php echo esc_attr( $geo['country_slug'] ); ?>"
                         data-country-label="<?php echo esc_attr( $geo['country'] ); ?>"
                         data-dest="<?php echo esc_attr( $geo['dest_slug'] ); ?>"
                         data-dest-label="<?php echo esc_attr( $geo['destination_name'] ); ?>"
                         data-intensity="<?php echo esc_attr( $inten_norm ); ?>"
                         data-price="<?php echo esc_attr( $price_attr ); ?>"
                         data-stroller="<?php echo ( $stroller || $family ) ? 'true' : 'false'; ?>"
                         data-duration="<?php echo esc_attr( is_numeric( $duration ) ? $duration : '' ); ?>"
                         class="group bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden hover:shadow-xl hover:shadow-funna-navy/10 hover:-translate-y-1 transition-all duration-300 flex flex-col">
                    <div class="relative h-48 overflow-hidden bg-funna-navy">
                        <a href="<?php echo esc_url( get_permalink( $pid ) ); ?>" class="block w-full h-full">
                            <img <?php echo funna_responsive_image_attrs( $img, 'card' ); ?>
                                 alt="<?php echo esc_attr( get_the_title( $pid ) ); ?>"
                                 class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500">
                        </a>
                        <div class="absolute top-3 left-3 max-w-[calc(100%-5.75rem)] bg-funna-navy/85 backdrop-blur-md border border-white/20 px-3 py-1 rounded-full text-[10px] font-black text-white uppercase tracking-wider truncate">
                            <?php echo esc_html( $term->name ); ?>
                        </div>
                        <?php echo funna_render_save_button( $pid, 'card', 'absolute top-3 right-3 z-20' ); ?>
                        <div class="absolute bottom-3 left-3 px-2.5 py-1 rounded-full text-[10px] font-black uppercase tracking-wider shadow-md <?php echo $is_free ? 'bg-funna-teal text-white' : 'bg-white/95 text-funna-navy'; ?>">
                            <?php echo esc_html( $cost_lbl ); ?>
                        </div>
                    </div>

                    <div class="p-5 flex flex-col flex-grow">
                        <?php if ( ! empty( $loc ) ) : ?>
                            <p class="text-funna-navy/75 font-black text-[10px] uppercase tracking-wider mb-1.5 flex items-center gap-1">
                                <i data-lucide="map-pin" class="w-3 h-3 text-funna-red shrink-0"></i>
                                <span class="truncate"><?php echo esc_html( $loc ); ?></span>
                            </p>
                        <?php endif; ?>

                        <h2 class="text-xl font-black text-funna-navy mb-2 font-heading leading-snug group-hover:text-funna-teal transition-colors">
                            <a href="<?php echo esc_url( get_permalink( $pid ) ); ?>"><?php echo esc_html( get_the_title( $pid ) ); ?></a>
                        </h2>

                        <?php if ( ! empty( $review ) ) : ?>
                            <p class="text-gray-500 text-xs leading-relaxed line-clamp-2 mb-3"><?php echo esc_html( $review ); ?></p>
                        <?php endif; ?>

                        <div class="flex flex-wrap items-center gap-1.5 mb-3">
                            <?php if ( $dur_fmt !== '' ) : ?>
                                <span class="inline-flex items-center gap-1 bg-funna-cream text-funna-navy px-2.5 py-0.5 rounded-full text-[10px] font-bold border border-funna-navy/10">
                                    <i data-lucide="clock" class="w-3 h-3 text-funna-teal"></i>
                                    <?php echo esc_html( $dur_fmt ); ?>
                                </span>
                            <?php endif; ?>
                            <span class="inline-flex items-center gap-1 bg-funna-cream text-funna-navy/80 px-2.5 py-0.5 rounded-full text-[10px] font-bold border border-funna-navy/10">
                                <?php echo esc_html( $inten_lbl ); ?>
                            </span>
                        </div>

                        <div class="mt-auto pt-3 border-t border-gray-100 flex items-center justify-between gap-2">
                            <a href="<?php echo esc_url( get_permalink( $pid ) ); ?>"
                               class="inline-flex items-center justify-center px-3.5 py-2 bg-funna-navy text-white text-[10px] font-black uppercase tracking-wider rounded-full hover:bg-funna-red transition-colors">
                                View Guide &rarr;
                            </a>
                            <a href="<?php echo esc_url( $book_url ); ?>"
                               target="_blank"
                               rel="nofollow sponsored noopener"
                               data-ga-event="stay22_booking_click"
                               data-booking-type="activity"
                               class="inline-flex items-center justify-center px-3.5 py-2 bg-funna-cream border border-funna-navy/15 text-funna-navy text-[10px] font-black uppercase tracking-wider rounded-full hover:bg-funna-teal hover:text-white hover:border-funna-teal transition-colors">
                                <?php echo esc_html( $book_lbl ); ?> &rarr;
                            </a>
                        </div>
                    </div>
                </article>
            <?php endforeach; ?>
        </div>

        <div data-filter-empty class="hidden bg-white rounded-2xl border border-gray-100 shadow-sm p-8 text-center mt-4">
            <h3 class="text-xl font-black text-funna-navy font-heading mb-1.5">No Experiences Match Your Active Filters</h3>
            <p class="text-gray-500 text-sm mb-4">Reset your region, duration, price, or intensity filters to see all <?php echo esc_html( strtolower( $term->name ) ); ?> guides.</p>
            <button type="button" data-filter-reset class="px-5 py-2.5 bg-funna-red text-white text-[10px] font-black uppercase tracking-wider rounded-full hover:bg-funna-navy transition-colors cursor-pointer">
                Reset Filters
            </button>
        </div>

        <!-- Bottom 2-3 Capped Credit Card Recommendations -->
        <?php if ( $lead_act_id > 0 ) : ?>
            <div>
                <?php funna_render_best_card_box( 'activity', $lead_act_id, 'grid', 3, $term->name . ' Experiences' ); ?>
            </div>
        <?php endif; ?>

    </div>
</main>

<?php get_footer(); ?>
