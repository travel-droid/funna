<?php
/**
 * 1. TRIPLE FIX: Force HTTPS & REST API Authentication for Google Cloud
 * This section forces WordPress to recognize the SSL proxy and fixes 403 REST API errors.
 */
if (isset($_SERVER['HTTP_X_FORWARDED_PROTO']) && strpos($_SERVER['HTTP_X_FORWARDED_PROTO'], 'https') !== false) {
    $_SERVER['HTTPS'] = 'on';
}

/** * Force internal URLs (Commented out to prevent 500 errors/DB locks)
 * Run these once if needed, then leave them commented out.
 * update_option('siteurl', 'https://fun-na.com');
 * update_option('home', 'https://fun-na.com');
 */

// Filter to ensure REST API nonces work over HTTPS proxy
add_filter('rest_nonce_action', function($action) {
    return $action;
});

/**
 * fun-na Theme functions and definitions
 */

if ( ! defined( '_S_VERSION' ) ) {
	define( '_S_VERSION', '1.0.0' );
}

/**
 * Sets up theme defaults and registers support for various WordPress features.
 */
function funna_setup() {
	load_theme_textdomain( 'fun-na', get_template_directory() . '/languages' );
	add_theme_support( 'automatic-feed-links' );
	add_theme_support( 'title-tag' );
	add_theme_support( 'post-thumbnails' );

	register_nav_menus(
		array(
			'menu-1' => esc_html__( 'Primary', 'fun-na' ),
			'footer' => esc_html__( 'Footer Menu', 'fun-na' ),
		)
	);

	add_theme_support( 'html5', array( 'search-form', 'comment-form', 'comment-list', 'gallery', 'caption', 'style', 'script' ) );
	add_theme_support( 'customize-selective-refresh-widgets' );
	add_theme_support( 'custom-logo', array( 'height' => 250, 'width' => 250, 'flex-width' => true, 'flex-height' => true ) );
}
add_action( 'after_setup_theme', 'funna_setup' );

/**
 * Enqueue scripts and styles.
 */
function funna_scripts() {
	wp_enqueue_style( 'fun-na-style', get_stylesheet_uri(), array(), _S_VERSION );
	wp_style_add_data( 'fun-na-style', 'rtl', 'replace' );
	if ( is_singular() && comments_open() && get_option( 'thread_comments' ) ) {
		wp_enqueue_script( 'comment-reply' );
	}
}
add_action( 'wp_enqueue_scripts', 'funna_scripts' );

/**
 * MENU SPELLING CORRECTION
 * Automatically corrects "Dinings" and "Activitys" in the header and footer menus.
 */
function fix_funna_menu_spelling($items) {
    foreach($items as $item) {
        if (strcasecmp($item->title, 'Dinings') == 0) {
            $item->title = 'Dining';
        }
        if (strcasecmp($item->title, 'Activitys') == 0) {
            $item->title = 'Activities';
        }
    }
    return $items;
}
add_filter('wp_get_nav_menu_items', 'fix_funna_menu_spelling');

/**
 * THEME TEMPLATE HELPERS
 */
function funna_meta_bool($post_id, $key) {
    return filter_var(get_post_meta($post_id, $key, true), FILTER_VALIDATE_BOOLEAN);
}

function funna_format_slug($slug) {
    if (empty($slug) || !is_string($slug)) {
        return '';
    }
    return ucwords(str_replace(array('-', '_'), ' ', $slug));
}

function funna_image_or_fallback($url, $fallback) {
    return !empty($url) ? $url : $fallback;
}

function funna_render_photo_credit($post_id) {
    $credit_name = get_post_meta($post_id, 'photo_credit_name', true);
    if (empty($credit_name)) {
        return;
    }
    $credit_url   = get_post_meta($post_id, 'photo_credit_url', true);
    $unsplash_url = 'https://unsplash.com/?utm_source=fun_na&utm_medium=referral';
    ?>
    <div class="absolute bottom-3 right-4 z-20 text-[10px] text-white/80 bg-funna-navy/65 backdrop-blur-sm px-2.5 py-0.5 rounded-full border border-white/15">
        Photo by
        <?php if (!empty($credit_url)) : ?>
            <a href="<?php echo esc_url($credit_url); ?>" target="_blank" rel="noopener noreferrer" class="underline hover:text-white transition-colors"><?php echo esc_html($credit_name); ?></a>
        <?php else : ?>
            <span><?php echo esc_html($credit_name); ?></span>
        <?php endif; ?>
        on <a href="<?php echo esc_url($unsplash_url); ?>" target="_blank" rel="noopener noreferrer" class="underline hover:text-white transition-colors">Unsplash</a>
    </div>
    <?php
}

/**
 * GLOBAL CAROUSEL HELPER (Enhanced)
 * Renders a horizontal-scroll carousel with scroll-snap and prev/next controls.
 */
function render_destination_carousel($post_type, $title, $subtitle, $city_name) {
    // Determine the correct meta key and value to filter by destination
    $meta_key = 'city';
    $meta_value = $city_name;
    $compare = 'LIKE';

    if ($post_type === 'flight_routes') {
        $meta_key = 'destination_city_name';
    } elseif ($post_type === 'dining' || $post_type === 'activities') {
        $meta_key = 'location_slug';
        $location_slug = get_post_meta(get_queried_object_id() ?: get_the_ID(), 'location_slug', true);
        if (!empty($location_slug)) {
            $meta_value = $location_slug;
            $compare = '=';
        }
    }

    $query = new WP_Query(array(
        'post_type'      => $post_type,
        'posts_per_page' => 8,
        'meta_query'     => array(
            array('key' => $meta_key, 'value' => $meta_value, 'compare' => $compare)
        )
    ));

    if (!$query->have_posts()) return;

    $carousel_id = function_exists('wp_unique_id') ? wp_unique_id('funna-carousel-') : 'funna-carousel-' . sanitize_html_class($post_type);
    $fallback_img = 'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1000&q=80';
    if ($post_type === 'dining') {
        $fallback_img = 'https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=1000&q=80';
    } elseif ($post_type === 'accommodations') {
        $fallback_img = 'https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=1000&q=80';
    }
    ?>
    <section class="reveal px-6 mb-10">
        <div class="max-w-7xl mx-auto mb-4 flex flex-col sm:flex-row sm:items-end justify-between gap-3">
            <div>
                <span class="eyebrow"><?php echo esc_html(str_replace('_', ' ', $post_type)); ?></span>
                <h2 class="text-2xl md:text-3xl font-black text-funna-navy font-heading leading-tight"><?php echo esc_html($title); ?></h2>
                <p class="text-gray-500 font-semibold text-sm"><?php echo esc_html($subtitle); ?></p>
            </div>

            <div class="flex items-center gap-2 flex-shrink-0">
                <button type="button"
                        aria-label="Scroll <?php echo esc_attr($title); ?> left"
                        onclick="funnaScrollCarousel('<?php echo esc_attr($carousel_id); ?>', -1)"
                        class="w-9 h-9 rounded-full bg-white border border-gray-200 text-funna-navy hover:bg-funna-navy hover:text-white hover:border-funna-navy transition-all shadow-sm flex items-center justify-center">
                    <i data-lucide="chevron-left" class="w-4 h-4"></i>
                </button>
                <button type="button"
                        aria-label="Scroll <?php echo esc_attr($title); ?> right"
                        onclick="funnaScrollCarousel('<?php echo esc_attr($carousel_id); ?>', 1)"
                        class="w-9 h-9 rounded-full bg-white border border-gray-200 text-funna-navy hover:bg-funna-red hover:text-white hover:border-funna-red transition-all shadow-sm flex items-center justify-center">
                    <i data-lucide="chevron-right" class="w-4 h-4"></i>
                </button>
            </div>
        </div>

        <div class="max-w-7xl mx-auto">
            <div id="<?php echo esc_attr($carousel_id); ?>" class="flex gap-4 md:gap-5 overflow-x-auto pb-3 scrollbar-hide snap-x snap-mandatory scroll-smooth">
                <?php while ($query->have_posts()) : $query->the_post();
                    $post_id  = get_the_ID();
                    $thumb    = funna_image_or_fallback(get_post_meta($post_id, 'hero_image_url', true), $fallback_img);
                    $partners = get_post_meta($post_id, 'transfer_partners', true);

                    if ($post_type === 'accommodations') {
                        $pts = get_post_meta($post_id, 'points_cost_low', true);
                        $sub_label = is_numeric($pts) ? 'From ' . number_format((float) $pts) . ' Pts' : 'Points Stay';
                    } elseif ($post_type === 'flight_routes') {
                        $hrs = get_post_meta($post_id, 'flight_duration_hours', true);
                        $sub_label = !empty($hrs) ? $hrs . ' Hours' : 'Points Route';
                    } elseif ($post_type === 'dining') {
                        $price = get_post_meta($post_id, 'price_tier', true);
                        $sub_label = !empty($price) ? $price . ' • Curated Table' : 'Verified Dining';
                    } else {
                        $sub_label = 'Verified Experience';
                    }
                ?>
                <div class="min-w-[255px] sm:min-w-[285px] md:min-w-[310px] max-w-[310px] flex-shrink-0 snap-start">
                    <a href="<?php the_permalink(); ?>" class="group bg-white rounded-2xl overflow-hidden shadow-sm hover:shadow-xl hover:shadow-funna-navy/10 hover:-translate-y-1 transition-all duration-300 border border-gray-100 h-full flex flex-col">
                        <div class="h-44 overflow-hidden relative bg-funna-navy">
                            <img src="<?php echo esc_url($thumb); ?>"
                                 alt="<?php echo esc_attr(get_the_title()); ?>"
                                 class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500">
                            <div class="absolute top-3 left-3 max-w-[calc(100%-1.5rem)] bg-funna-navy/85 backdrop-blur-md border border-white/20 px-3 py-1 rounded-full text-[10px] font-black text-white tracking-wider uppercase shadow-md">
                                <span class="block truncate"><?php echo esc_html($sub_label); ?></span>
                            </div>
                        </div>
                        <div class="p-4 md:p-5 flex-grow flex flex-col">
                            <h3 class="text-lg md:text-xl font-black text-funna-navy group-hover:text-funna-teal transition-colors font-heading mb-2.5 line-clamp-2 leading-snug"><?php the_title(); ?></h3>

                            <?php if (!empty($partners) && is_array($partners)) : ?>
                                <div class="flex flex-wrap gap-1.5 mb-3">
                                    <?php foreach (array_slice($partners, 0, 3) as $p) : ?>
                                        <span class="text-[9px] font-black bg-funna-cream text-funna-teal px-2 py-0.5 rounded uppercase border border-funna-teal/15"><?php echo esc_html($p); ?></span>
                                    <?php endforeach; ?>
                                </div>
                            <?php endif; ?>

                            <div class="mt-auto pt-1">
                                <span class="text-funna-red font-black text-[10px] tracking-brand flex items-center gap-1.5">
                                    View Details <i data-lucide="arrow-right" class="w-3.5 h-3.5 transition-transform group-hover:translate-x-1"></i>
                                </span>
                            </div>
                        </div>
                    </a>
                </div>
                <?php endwhile; wp_reset_postdata(); ?>
            </div>
        </div>
    </section>
    <?php
}

/**
 * CUSTOM POST TYPE REGISTRATION
 */
function funna_register_custom_post_types() {
    $post_types = array(
        'accommodations' => array('singular' => 'Accommodation', 'plural' => 'Accommodations'),
        'dining'         => array('singular' => 'Dining',        'plural' => 'Dining'),
        'destinations'   => array('singular' => 'Destination',   'plural' => 'Destinations'),
        'activities'     => array('singular' => 'Activity',      'plural' => 'Activities'),
        'airlines'       => array('singular' => 'Airline',       'plural' => 'Airlines'),
        'flight_routes'  => array('singular' => 'Flight Route',  'plural' => 'Flight Routes'),
    );

    foreach ( $post_types as $slug => $labels ) {
        register_post_type( $slug, array(
            'labels'       => array( 'name' => $labels['plural'], 'singular_name' => $labels['singular'] ),
            'public'       => true,
            'has_archive'  => true,
            'show_in_rest' => true,
            'supports'     => array( 'title', 'editor', 'thumbnail', 'custom-fields' ),
            'menu_icon'    => 'dashicons-location',
        ) );
    }
}
add_action( 'init', 'funna_register_custom_post_types' );

/**
 * BIGQUERY REST API META FIELD REGISTRATION
 */
function funna_register_all_rest_meta_fields() {
    $cpt_meta_config = array(
        'accommodations' => array(
            'string' => ['bq_sync_id', 'location_slug', 'loyalty_program_slug', 'points_cost_low', 'points_cost_high', 'cash_rate_low', 'cash_rate_high', 'category_tier', 'max_room_occupancy', 'elite_status_perks', 'distance_from_airport_mins', 'resort_fee_cash', 'latitude', 'longitude', 'hero_image_url', 'photo_credit_name', 'photo_credit_url', 'content_intro_vibe', 'content_pros_cons', 'content_room_recommendation', 'on_property_dining', 'seo_meta_title', 'seo_meta_description', 'faq_json', 'street_address', 'city', 'country_code', 'neighborhood_vibe'],
            'array'  => ['nearby_dining_ids', 'related_activity_ids', 'packing_list_product_ids', 'transfer_partners', 'gallery_image_urls', 'amenity_highlights'],
            'boolean'=> ['kids_club_available', 'waives_resort_fees_on_award', 'has_club_lounge', 'has_connecting_rooms', 'has_dedicated_spa', 'has_zero_entry_pool']
        ),
        'dining' => array(
            'string' => ['bq_sync_id', 'location_slug', 'price_tier', 'vibe', 'latitude', 'longitude', 'street_address', 'seo_meta_title', 'seo_meta_description', 'hero_image_url', 'photo_credit_name', 'photo_credit_url', 'content_review', 'city'],
            'array'  => ['cuisine_type', 'dietary_accommodations', 'nearby_accommodation_ids', 'gallery_image_urls', 'must_order_items'],
            'boolean'=> ['reservation_required', 'is_family_friendly', 'kids_menu_available']
        ),
        'destinations' => array(
            'string' => ['bq_sync_id', 'location_slug', 'parent_region_slug', 'weather_vibe', 'getting_around_mode', 'currency_code', 'flight_points_sweet_spots', 'hotel_points_sweet_spots', 'seo_meta_title', 'seo_meta_description', 'faq_json', 'latitude', 'longitude', 'hero_image_url', 'photo_credit_name', 'photo_credit_url', 'content_intro_vibe', 'content_safety_tips'],
            'array'  => ['top_accommodation_ids', 'top_dining_ids', 'top_activity_ids', 'location_packing_list_ids', 'best_months_to_visit', 'closest_airports', 'gallery_image_urls', 'transfer_partners'],
            'boolean'=> ['visa_required_us_citizens']
        ),
        'activities' => array(
            'string' => ['bq_sync_id', 'location_slug', 'minimum_age', 'duration_hours', 'intensity_level', 'cash_cost_adult', 'cash_cost_child', 'booking_affiliate_url', 'seo_meta_title', 'seo_meta_description', 'latitude', 'longitude', 'street_address', 'hero_image_url', 'photo_credit_name', 'photo_credit_url', 'content_review', 'insider_tips', 'city'],
            'array'  => ['activity_type', 'included_in_cost', 'nearby_dining_ids', 'required_gear_product_ids', 'gallery_image_urls'],
            'boolean'=> ['is_stroller_friendly', 'needs_advance_booking']
        ),
        'airlines' => array(
            'string' => ['bq_sync_id', 'airline_name', 'airline_code', 'points_program_name', 'alliance', 'logo_url'],
            'array'  => ['transfer_partners', 'hub_airports'],
            'boolean'=> []
        ),
        'flight_routes' => array(
            'string' => ['route_id', 'airline_sync_id', 'origin_airport_code', 'origin_city_name', 'destination_airport_code', 'destination_city_name', 'flight_duration_hours', 'seasonality', 'award_sweet_spot_notes'],
            'array'  => ['best_points_to_use'],
            'boolean'=> ['is_direct_flight']
        )
    );

    foreach ( $cpt_meta_config as $post_type => $types ) {
        if ( !empty($types['string']) ) {
            foreach ( $types['string'] as $field ) {
                register_post_meta( $post_type, $field, array( 'show_in_rest' => true, 'single' => true, 'type' => 'string' ));
            }
        }
        if ( !empty($types['array']) ) {
            foreach ( $types['array'] as $field ) {
                register_post_meta( $post_type, $field, array( 'show_in_rest' => array( 'schema' => array( 'type'  => 'array', 'items' => array( 'type' => 'string' ) )), 'single' => true, 'type' => 'array' ));
            }
        }
        if ( !empty($types['boolean']) ) {
            foreach ( $types['boolean'] as $field ) {
                register_post_meta( $post_type, $field, array( 'show_in_rest' => true, 'single' => true, 'type' => 'boolean' ));
            }
        }
    }
}
add_action( 'init', 'funna_register_all_rest_meta_fields' );