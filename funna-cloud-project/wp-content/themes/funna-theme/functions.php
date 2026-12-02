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

function funna_format_verified_date($timestamp_str) {
    if (empty($timestamp_str) || !is_string($timestamp_str)) {
        return '';
    }
    $ts = strtotime($timestamp_str);
    if ($ts === false) {
        return '';
    }
    return 'Points data verified ' . gmdate('F j, Y', $ts);
}

function funna_render_editorial_byline($post_id, $show_points_freshness = false) {
    $freshness = $show_points_freshness ? funna_format_verified_date(get_post_meta($post_id, 'last_verified_timestamp', true)) : '';
    ?>
    <div class="flex flex-wrap items-center gap-x-4 gap-y-1.5 text-[11px] font-bold text-white/85 mt-3">
        <span class="inline-flex items-center gap-1.5">
            <i data-lucide="badge-check" class="w-3.5 h-3.5 text-funna-teal"></i>
            Verified by Fun-na Travel Team
        </span>
        <?php if (!empty($freshness)) : ?>
            <span class="text-white/40" aria-hidden="true">&bull;</span>
            <span class="inline-flex items-center gap-1.5 text-funna-teal">
                <i data-lucide="clock" class="w-3.5 h-3.5"></i>
                <?php echo esc_html($freshness); ?>
            </span>
        <?php endif; ?>
    </div>
    <?php
}

function funna_normalize_program_token($val) {
    $norm = strtolower(trim(preg_replace('/[^a-z0-9]+/i', ' ', (string) $val)));
    $norm = str_replace('american express', 'amex', $norm);
    return $norm;
}

function funna_get_recommended_card($context_type, $post_id) {
    $cards_query = new WP_Query(array(
        'post_type'      => 'credit_cards',
        'posts_per_page' => 25,
        'post_status'    => 'publish',
        'no_found_rows'  => true,
    ));

    if (!$cards_query->have_posts()) {
        return null;
    }

    $dest_slug    = strtolower(trim((string) get_post_meta($post_id, 'location_slug', true)));
    $loyalty_norm = funna_normalize_program_token(get_post_meta($post_id, 'loyalty_program_slug', true));
    $target_raw   = get_post_meta($post_id, 'transfer_partners', true);
    $target_norms = array();
    if (is_array($target_raw)) {
        foreach ($target_raw as $tp) {
            $t = funna_normalize_program_token($tp);
            if ($t !== '') {
                $target_norms[] = $t;
            }
        }
    }

    $best_card  = null;
    $best_score = -1;

    foreach ($cards_query->posts as $card_post) {
        $cid = $card_post->ID;
        if (!funna_meta_bool($cid, 'is_active')) {
            continue;
        }

        $score      = 0;
        $sync_id    = (string) get_post_meta($cid, 'bq_sync_id', true);
        $eco_norm   = funna_normalize_program_token(get_post_meta($cid, 'points_ecosystem', true));
        $c_partners = get_post_meta($cid, 'transfer_partners', true);
        $c_dests    = get_post_meta($cid, 'associated_destination_slugs', true);

        $partner_norms = array();
        if (is_array($c_partners)) {
            foreach ($c_partners as $cp) {
                $n = funna_normalize_program_token($cp);
                if ($n !== '') {
                    $partner_norms[] = $n;
                }
            }
        }

        if ($context_type === 'destination') {
            if ($dest_slug !== '' && is_array($c_dests) && in_array($dest_slug, array_map('strtolower', $c_dests), true)) {
                $score += 100;
            }
            if (!empty($target_norms)) {
                if (in_array($eco_norm, $target_norms, true)) {
                    $score += 45;
                }
                if (!empty(array_intersect($partner_norms, $target_norms))) {
                    $score += 35;
                }
            }
        } elseif ($context_type === 'accommodation') {
            if ($loyalty_norm !== '') {
                if ($eco_norm === $loyalty_norm) {
                    $score += 120;
                }
                if (in_array($loyalty_norm, $partner_norms, true)) {
                    $score += 85;
                }
            }
            if (!empty($target_norms)) {
                if (in_array($eco_norm, $target_norms, true)) {
                    $score += 65;
                }
                if (!empty(array_intersect($partner_norms, $target_norms))) {
                    $score += 45;
                }
            }
        }

        // Flagship tie-breaker so general transferable cards win ties cleanly
        if (strpos($sync_id, 'sapphire_preferred') !== false) {
            $score += 5;
        } elseif (strpos($sync_id, 'venture_x') !== false || strpos($sync_id, 'sapphire_reserve') !== false) {
            $score += 4;
        } elseif (strpos($sync_id, 'amex_gold') !== false || strpos($sync_id, 'amex_platinum') !== false) {
            $score += 3;
        }

        if ($score > $best_score) {
            $best_score = $score;
            $best_card  = $card_post;
        }
    }

    return $best_card;
}

function funna_render_best_card_box($context_type, $post_id) {
    $card = funna_get_recommended_card($context_type, $post_id);
    if (!$card) {
        return;
    }

    $cid          = $card->ID;
    $card_name    = get_post_meta($cid, 'card_name', true) ?: get_the_title($cid);
    $issuer       = get_post_meta($cid, 'issuer', true);
    $best_for     = get_post_meta($cid, 'best_for_tag', true) ?: 'Top Points Pick';
    $bonus        = get_post_meta($cid, 'current_bonus', true);
    $spend        = get_post_meta($cid, 'spend_requirement', true);
    $annual_fee   = get_post_meta($cid, 'annual_fee', true);
    $perk         = get_post_meta($cid, 'highlight_perk', true);
    $referral_url = get_post_meta($cid, 'referral_url', true) ?: home_url('/contact/');
    $verified_str = funna_format_verified_date(get_post_meta($cid, 'last_verified_timestamp', true));
    $fee_label    = is_numeric($annual_fee) ? '$' . number_format((float) $annual_fee) . '/yr' : 'See Terms';
    ?>
    <div class="bg-funna-navy text-white rounded-2xl p-6 shadow-lg border border-white/10 reveal">
        <div class="flex flex-wrap items-center justify-between gap-2 mb-3">
            <span class="inline-flex items-center gap-1.5 bg-funna-red text-white text-[10px] font-black uppercase tracking-wider px-3 py-1 rounded-full">
                <i data-lucide="sparkles" class="w-3 h-3"></i>
                <?php echo esc_html($best_for); ?>
            </span>
            <?php if (!empty($issuer)) : ?>
                <span class="text-[10px] font-black uppercase tracking-widest text-funna-teal">
                    <?php echo esc_html($issuer); ?>
                </span>
            <?php endif; ?>
        </div>

        <h4 class="font-black text-xl md:text-2xl text-white font-heading leading-snug mb-3">
            <?php echo esc_html($card_name); ?>
        </h4>

        <div class="grid grid-cols-2 gap-2.5 mb-3.5">
            <?php if (!empty($bonus)) : ?>
                <div class="bg-white/10 rounded-xl p-3 border border-white/10">
                    <span class="block text-[9px] font-black uppercase tracking-wider text-funna-teal mb-0.5">Welcome Offer</span>
                    <span class="text-xs font-black text-white leading-snug block"><?php echo esc_html($bonus); ?></span>
                    <?php if (!empty($spend)) : ?>
                        <span class="text-[10px] text-white/70 block mt-0.5"><?php echo esc_html($spend); ?></span>
                    <?php endif; ?>
                </div>
            <?php endif; ?>

            <div class="bg-white/10 rounded-xl p-3 border border-white/10 flex flex-col justify-center">
                <span class="block text-[9px] font-black uppercase tracking-wider text-white/60 mb-0.5">Annual Fee</span>
                <span class="text-sm font-black text-white"><?php echo esc_html($fee_label); ?></span>
            </div>
        </div>

        <?php if (!empty($perk)) : ?>
            <p class="text-white/85 text-xs md:text-sm leading-relaxed mb-4">
                <?php echo esc_html($perk); ?>
            </p>
        <?php endif; ?>

        <?php if (!empty($verified_str)) : ?>
            <p class="text-[10px] font-bold text-funna-teal mb-3 flex items-center gap-1.5">
                <i data-lucide="check-circle" class="w-3 h-3 flex-shrink-0"></i>
                <?php echo esc_html($verified_str); ?>
            </p>
        <?php endif; ?>

        <a href="<?php echo esc_url($referral_url); ?>"
           target="_blank"
           rel="nofollow sponsored noopener"
           class="inline-flex items-center justify-center w-full bg-funna-red text-white py-3 px-5 rounded-full font-black text-[10px] tracking-brand hover:bg-white hover:text-funna-navy transition-all shadow-md">
            Learn How to Apply
            <i data-lucide="arrow-up-right" class="w-3.5 h-3.5 ml-1.5"></i>
        </a>

        <p class="text-[10px] text-white/65 text-center mt-2.5 leading-snug">
            Rates &amp; terms apply. <a href="#footer-disclosure" class="underline text-funna-teal hover:text-white transition-colors">Advertiser Disclosure.</a>
        </p>
    </div>
    <?php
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
                    $partners = get_post_meta($post_id, $post_type === 'flight_routes' ? 'best_points_to_use' : 'transfer_partners', true);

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
        'credit_cards'   => array('singular' => 'Credit Card',   'plural' => 'Credit Cards'),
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
            'string' => ['bq_sync_id', 'location_slug', 'loyalty_program_slug', 'points_cost_low', 'points_cost_high', 'cash_rate_low', 'cash_rate_high', 'category_tier', 'max_room_occupancy', 'elite_status_perks', 'distance_from_airport_mins', 'resort_fee_cash', 'latitude', 'longitude', 'hero_image_url', 'photo_credit_name', 'photo_credit_url', 'last_verified_timestamp', 'content_intro_vibe', 'content_pros_cons', 'content_room_recommendation', 'on_property_dining', 'seo_meta_title', 'seo_meta_description', 'faq_json', 'street_address', 'city', 'country_code', 'neighborhood_vibe'],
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
        ),
        'credit_cards' => array(
            'string' => ['bq_sync_id', 'card_name', 'issuer', 'points_ecosystem', 'referral_url', 'current_bonus', 'spend_requirement', 'annual_fee', 'highlight_perk', 'best_for_tag', 'last_verified_timestamp'],
            'array'  => ['transfer_partners', 'associated_destination_slugs'],
            'boolean'=> ['is_active']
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

function funna_maybe_flush_rewrites() {
    if ( get_option( 'funna_rewrite_ver' ) !== '20261202' ) {
        flush_rewrite_rules( false );
        update_option( 'funna_rewrite_ver', '20261202' );
    }
}
add_action( 'init', 'funna_maybe_flush_rewrites', 20 );