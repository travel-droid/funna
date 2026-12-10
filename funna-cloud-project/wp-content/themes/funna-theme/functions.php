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
	$tw_rel  = '/assets/css/funna-tailwind.min.css';
	$tw_path = get_template_directory() . $tw_rel;
	wp_enqueue_style(
		'funna-tailwind',
		get_template_directory_uri() . $tw_rel,
		array(),
		file_exists( $tw_path ) ? (string) filemtime( $tw_path ) : _S_VERSION
	);
	wp_enqueue_style( 'fun-na-style', get_stylesheet_uri(), array( 'funna-tailwind' ), _S_VERSION );
	wp_style_add_data( 'fun-na-style', 'rtl', 'replace' );
	if ( is_singular() && comments_open() && get_option( 'thread_comments' ) ) {
		wp_enqueue_script( 'comment-reply' );
	}
	if ( is_singular( 'destinations' ) ) {
		wp_enqueue_style(
			'leaflet',
			'https://cdn.jsdelivr.net/npm/leaflet@1.9.4/dist/leaflet.css',
			array(),
			'1.9.4'
		);
		wp_enqueue_script(
			'leaflet',
			'https://cdn.jsdelivr.net/npm/leaflet@1.9.4/dist/leaflet.js',
			array(),
			'1.9.4',
			true
		);
		wp_enqueue_script(
			'funna-concierge-map',
			get_template_directory_uri() . '/assets/js/concierge-map.js',
			array( 'leaflet' ),
			'1.1.0',
			true
		);
	}
	if ( funna_is_points_finder() ) {
		wp_enqueue_script(
			'funna-points-finder',
			get_template_directory_uri() . '/assets/js/points-finder.js',
			array(),
			'1.5.0',
			array(
				'in_footer' => true,
				'strategy'  => 'defer',
			)
		);
	}
	if ( function_exists( 'funna_is_transfer_partners' ) && funna_is_transfer_partners() ) {
		wp_enqueue_script(
			'funna-transfer-partners',
			get_template_directory_uri() . '/assets/js/transfer-partners.js',
			array(),
			'1.1.0',
			array(
				'in_footer' => true,
				'strategy'  => 'defer',
			)
		);
	}
	if ( function_exists( 'funna_is_compare' ) && funna_is_compare() ) {
		wp_enqueue_script(
			'funna-hotel-compare',
			get_template_directory_uri() . '/assets/js/hotel-compare.js',
			array(),
			'1.2.0',
			array(
				'in_footer' => true,
				'strategy'  => 'defer',
			)
		);
	}
	if ( ! is_admin() ) {
		wp_enqueue_script(
			'funna-global-search',
			get_template_directory_uri() . '/assets/js/global-search.js',
			array(),
			'1.5.0',
			array(
				'in_footer' => true,
				'strategy'  => 'defer',
			)
		);
		wp_enqueue_script(
			'funna-trip-drawer',
			get_template_directory_uri() . '/assets/js/trip-drawer.js',
			array(),
			'1.5.0',
			array(
				'in_footer' => true,
				'strategy'  => 'defer',
			)
		);
		wp_enqueue_script(
			'funna-compare-dock',
			get_template_directory_uri() . '/assets/js/compare-dock.js',
			array(),
			'1.0.0',
			array(
				'in_footer' => true,
				'strategy'  => 'defer',
			)
		);
	}
	if ( ! is_admin() && ! current_user_can( 'manage_options' ) ) {
		wp_enqueue_script(
			'funna-analytics',
			get_template_directory_uri() . '/assets/js/funna-analytics.js',
			array(),
			'1.3.0',
			array(
				'in_footer' => true,
				'strategy'  => 'defer',
			)
		);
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

function funna_is_blocked_image_url($url) {
    if (empty($url) || !is_string($url)) {
        return true;
    }
    $decoded = strtolower(rawurldecode($url));
    $blocked = array(
        'nudist', 'nude', 'naked', 'terra_cotta', 'toilet', 'unisex', 'restroom',
        'pool_time', 'nikcyclist', 'lighting_storm', 'indian_brunch', 'king_power_group',
        'thumbnail.jpg',
    );
    foreach ($blocked as $tok) {
        if (strpos($decoded, $tok) !== false) {
            return true;
        }
    }
    return false;
}

function funna_image_or_fallback($url, $fallback) {
    if (empty($url) || funna_is_blocked_image_url($url)) {
        return $fallback;
    }
    return $url;
}

function funna_unsplash_resize_url($url, $width, $quality = 80) {
    $raw = trim((string) $url);
    if ($raw === '' || stripos($raw, 'images.unsplash.com') === false) {
        return $raw;
    }
    $parts = wp_parse_url($raw);
    if (empty($parts['host'])) {
        return $raw;
    }
    $query = array();
    if (!empty($parts['query'])) {
        parse_str($parts['query'], $query);
    }
    $query['auto'] = 'format';
    $query['fit']  = 'crop';
    $query['w']    = (string) (int) $width;
    $query['q']    = (string) (int) $quality;
    $scheme = !empty($parts['scheme']) ? $parts['scheme'] : 'https';
    $path   = !empty($parts['path']) ? $parts['path'] : '';
    return $scheme . '://' . $parts['host'] . $path . '?' . http_build_query($query, '', '&', PHP_QUERY_RFC3986);
}

/**
 * Generates responsive `src`, Unsplash `srcset` + `sizes`, and LCP `fetchpriority="high"` / `loading="lazy"` attributes.
 *
 * @param string           $url           Raw hero or card image URL.
 * @param string           $context       'hero' (640w/1024w/1600w, 100vw) or 'card' (480w/800w, (max-width: 768px) 100vw, 33vw).
 * @param string|bool|null $priority_mode 'lcp' / true (fetchpriority="high", no lazy), 'eager' (no lazy), or 'lazy' / false.
 * @return string Escaped HTML attribute string ready to echo inside `<img ...>`.
 */
function funna_responsive_image_attrs($url, $context = 'card', $priority_mode = null) {
    $raw         = trim((string) $url);
    $is_hero     = ($context === 'hero');
    $is_unsplash = ($raw !== '' && stripos($raw, 'images.unsplash.com') !== false);

    if ($priority_mode === null) {
        $mode = $is_hero ? 'lcp' : 'lazy';
    } elseif ($priority_mode === true || $priority_mode === 'lcp' || $priority_mode === 'high') {
        $mode = 'lcp';
    } elseif ($priority_mode === 'eager') {
        $mode = 'eager';
    } else {
        $mode = 'lazy';
    }

    $src   = $is_unsplash ? funna_unsplash_resize_url($raw, $is_hero ? 1600 : 800, 80) : $raw;
    $attrs = array('src="' . esc_url($src) . '"');

    if ($is_unsplash) {
        if ($is_hero) {
            $srcset = esc_url(funna_unsplash_resize_url($raw, 640, 75)) . ' 640w, '
                . esc_url(funna_unsplash_resize_url($raw, 1024, 80)) . ' 1024w, '
                . esc_url(funna_unsplash_resize_url($raw, 1600, 80)) . ' 1600w';
            $sizes  = '100vw';
        } else {
            $srcset = esc_url(funna_unsplash_resize_url($raw, 480, 75)) . ' 480w, '
                . esc_url(funna_unsplash_resize_url($raw, 800, 80)) . ' 800w';
            $sizes  = '(max-width: 768px) 100vw, 33vw';
        }
        $attrs[] = 'srcset="' . $srcset . '"';
        $attrs[] = 'sizes="' . esc_attr($sizes) . '"';
    }

    if ($mode === 'lcp') {
        $attrs[] = 'fetchpriority="high"';
        $attrs[] = 'decoding="async"';
    } elseif ($mode === 'eager') {
        $attrs[] = 'decoding="async"';
    } else {
        $attrs[] = 'loading="lazy"';
        $attrs[] = 'decoding="async"';
    }

    return implode(' ', $attrs);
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

function funna_is_external_referral_url($url) {
    $u = trim((string) $url);
    if ($u === '' || stripos($u, 'https://') !== 0) {
        return false;
    }
    $low = strtolower($u);
    if (
        strpos($low, 'fun-na.com') !== false ||
        strpos($low, '/contact') !== false ||
        strpos($low, 'localhost') !== false ||
        strpos($low, 'example.com') !== false
    ) {
        return false;
    }
    return (bool) filter_var($u, FILTER_VALIDATE_URL);
}

function funna_is_personal_referral_url($url) {
    $low = strtolower(trim((string) $url));
    if ($low === '') {
        return false;
    }
    return (
        strpos($low, 'referyourchasecard.com') !== false ||
        strpos($low, '/referral/') !== false ||
        strpos($low, 'invite=') !== false
    );
}

function funna_is_amex_card($issuer, $card_name = '') {
    $hay = strtolower(trim((string) $issuer . ' ' . (string) $card_name));
    return (strpos($hay, 'american express') !== false || strpos($hay, 'amex') !== false);
}

function funna_normalize_program_token($val) {
    $norm = strtolower(trim(preg_replace('/[^a-z0-9]+/i', ' ', (string) $val)));
    $norm = str_replace('american express', 'amex', $norm);
    return $norm;
}

function funna_get_matching_credit_cards_bundle($post_id, $context = 'destination', $max_primary = 3, $max_companions = 2) {
    $max_primary    = max(1, min(3, (int) $max_primary));
    $max_companions = max(0, min(2, (int) $max_companions));

    $cards_query = new WP_Query(array(
        'post_type'      => 'credit_cards',
        'posts_per_page' => 50,
        'post_status'    => 'publish',
        'no_found_rows'  => true,
    ));

    if (!$cards_query->have_posts()) {
        return array('primary' => array(), 'companion_cards' => array());
    }

    $active_cards = array();
    $by_sync_id   = array();
    foreach ($cards_query->posts as $card_post) {
        if (!funna_meta_bool($card_post->ID, 'is_active')) {
            continue;
        }
        $ref_url = get_post_meta($card_post->ID, 'referral_url', true);
        if (!funna_is_external_referral_url($ref_url)) {
            continue;
        }
        $active_cards[] = $card_post;
        $sid = strtolower(trim((string) get_post_meta($card_post->ID, 'bq_sync_id', true)));
        if ($sid !== '') {
            $by_sync_id[$sid] = $card_post;
        }
    }

    if (empty($active_cards)) {
        return array('primary' => array(), 'companion_cards' => array());
    }

    // Gather post context signals (note: legacy recommended_card_ids is used only as a soft +12 tie-breaker,
    // never bypassing chain co-brand #1 ranking, dining exclusion on activities/hotels, or $0-fee companion demotion).
    $pinned_set = array();
    $pinned_raw = get_post_meta($post_id, 'recommended_card_ids', true);
    if (is_array($pinned_raw)) {
        foreach ($pinned_raw as $pid_sync) {
            $k = strtolower(trim((string) $pid_sync));
            if ($k !== '') {
                $pinned_set[$k] = true;
            }
        }
    }

    $dest_slug          = strtolower(trim((string) get_post_meta($post_id, 'location_slug', true)));
    $loyalty_norm       = funna_normalize_program_token(get_post_meta($post_id, 'loyalty_program_slug', true));
    $pts_low_check      = (float) get_post_meta($post_id, 'points_cost_low', true);
    $cash_low_check     = (float) get_post_meta($post_id, 'cash_rate_low', true);
    $target_norms       = array();
    $dest_chain_counts  = array();
    $target_raw         = get_post_meta($post_id, 'transfer_partners', true);
    if (is_array($target_raw)) {
        foreach ($target_raw as $tp) {
            $t = funna_normalize_program_token($tp);
            if ($t !== '' && !in_array($t, $target_norms, true)) {
                $target_norms[] = $t;
            }
        }
    }

    if ($context === 'destination' && $dest_slug !== '') {
        $linked_stays = new WP_Query(array(
            'post_type'      => 'accommodations',
            'posts_per_page' => 24,
            'post_status'    => 'publish',
            'no_found_rows'  => true,
            'meta_query'     => array(array('key' => 'location_slug', 'value' => $dest_slug, 'compare' => '=')),
        ));
        foreach ($linked_stays->posts as $sp) {
            $l_tok = funna_normalize_program_token(get_post_meta($sp->ID, 'loyalty_program_slug', true));
            if ($l_tok !== '' && $l_tok !== 'independent luxury' && $l_tok !== 'independent cash') {
                $dest_chain_counts[$l_tok] = isset($dest_chain_counts[$l_tok]) ? $dest_chain_counts[$l_tok] + 1 : 1;
                if (!in_array($l_tok, $target_norms, true)) {
                    $target_norms[] = $l_tok;
                }
            }
            $s_tp = get_post_meta($sp->ID, 'transfer_partners', true);
            if (is_array($s_tp)) {
                foreach ($s_tp as $tp) {
                    $t = funna_normalize_program_token($tp);
                    if ($t !== '' && !in_array($t, $target_norms, true)) {
                        $target_norms[] = $t;
                    }
                }
            }
        }
        arsort($dest_chain_counts);
        $route_bundle = funna_get_destination_routes_data($post_id, get_the_title($post_id));
        foreach ($route_bundle['routes'] as $rt) {
            if (!empty($rt['transfer_partners']) && is_array($rt['transfer_partners'])) {
                foreach ($rt['transfer_partners'] as $rtp) {
                    $t = funna_normalize_program_token($rtp);
                    if ($t !== '' && !in_array($t, $target_norms, true)) {
                        $target_norms[] = $t;
                    }
                }
            }
        }
    }

    $is_us_resy_tock = false;
    if ($context === 'dining' && $post_id > 0) {
        $d_plat = strtolower(trim((string) get_post_meta($post_id, 'reservation_platform', true)));
        $d_geo  = funna_get_post_geo_meta($post_id);
        $d_cnt  = strtoupper(trim((string) (get_post_meta($post_id, 'country', true) ?: ($d_geo['country'] ?? ''))));
        if (in_array($d_plat, array('resy', 'tock'), true) && in_array($d_cnt, array('UNITED STATES', 'USA', 'US', 'UNITED STATES OF AMERICA'), true)) {
            $is_us_resy_tock = true;
        }
    }

    $primary_candidates   = array();
    $companion_candidates = array();

    foreach ($active_cards as $card_post) {
        $cid       = $card_post->ID;
        $sync_id   = strtolower(trim((string) get_post_meta($cid, 'bq_sync_id', true)));
        $issuer    = strtolower(trim((string) get_post_meta($cid, 'issuer', true)));
        $card_name = strtolower((string) (get_post_meta($cid, 'card_name', true) ?: get_the_title($cid)));
        $eco_norm  = funna_normalize_program_token(get_post_meta($cid, 'points_ecosystem', true));
        $fee_num   = (int) get_post_meta($cid, 'annual_fee', true);
        $c_partners = get_post_meta($cid, 'transfer_partners', true);
        $c_dests    = get_post_meta($cid, 'associated_destination_slugs', true);

        $is_no_fee_card  = ($fee_num === 0);
        $is_freedom      = (strpos($sync_id, 'freedom') !== false || strpos($card_name, 'freedom') !== false);
        $is_dining_only  = (strpos($sync_id, 'amex_gold') !== false || strpos($card_name, 'gold card') !== false);
        $is_hotel_cobrand = in_array($eco_norm, array('world of hyatt', 'hilton honors', 'marriott bonvoy', 'ihg one rewards'), true);

        $partner_norms = array();
        if (is_array($c_partners)) {
            foreach ($c_partners as $cp) {
                $n = funna_normalize_program_token($cp);
                if ($n !== '') {
                    $partner_norms[] = $n;
                }
            }
        }

        $tie = 0;
        if ($sync_id === 'card_chase_sapphire_preferred') {
            $tie = 16;
        } elseif ($sync_id === 'card_chase_sapphire_reserve') {
            $tie = 15;
        } elseif ($sync_id === 'card_capital_one_venture_x') {
            $tie = 14;
        } elseif ($sync_id === 'card_bilt_palladium') {
            $tie = 13;
        } elseif ($sync_id === 'card_amex_platinum') {
            $tie = 12;
        } elseif ($sync_id === 'card_bilt_obsidian') {
            $tie = 11;
        } elseif ($sync_id === 'card_citi_strata_premier') {
            $tie = 10;
        } elseif ($sync_id === 'card_world_of_hyatt') {
            $tie = 9;
        } elseif ($sync_id === 'card_hilton_honors_aspire') {
            $tie = 8;
        } elseif ($sync_id === 'card_marriott_bonvoy_boundless') {
            $tie = 7;
        } elseif ($sync_id === 'card_marriott_bonvoy_brilliant') {
            $tie = 6;
        } elseif ($sync_id === 'card_ihg_one_rewards_premier') {
            $tie = 5;
        } elseif ($sync_id === 'card_amex_gold') {
            $tie = 4;
        } elseif ($sync_id === 'card_chase_freedom_unlimited') {
            $tie = 3;
        } elseif ($sync_id === 'card_chase_freedom_flex') {
            $tie = 2;
        } else {
            $tie = 1;
        }

        // Separate $0-annual-fee everyday/companion cards into secondary companion_cards bucket
        if ($is_no_fee_card || $is_freedom) {
            $comp_score = 0;
            if ($context === 'accommodation') {
                $is_ind_ctx = ($loyalty_norm === '' || $loyalty_norm === 'independent cash' || $loyalty_norm === 'independent luxury' || $pts_low_check <= 0);
                if (!$is_ind_ctx && $eco_norm === $loyalty_norm) {
                    $comp_score = 220; // e.g. Hilton Honors Amex ($0) on Hilton stays, Marriott Bold ($0) on Marriott stays
                } elseif (!$is_ind_ctx && (in_array($eco_norm, $target_norms, true) || in_array($loyalty_norm, $partner_norms, true))) {
                    $comp_score = ($sync_id === 'card_chase_freedom_unlimited') ? 160 : (($sync_id === 'card_bilt_blue') ? 150 : 140);
                } elseif ($is_ind_ctx && $is_freedom) {
                    $comp_score = ($sync_id === 'card_chase_freedom_unlimited') ? 150 : 135;
                }
            } elseif ($context === 'dining') {
                if ($sync_id === 'card_chase_freedom_unlimited') {
                    $comp_score = 170; // 3% Dining + pairs w/ Sapphire
                } elseif ($sync_id === 'card_bilt_blue') {
                    $comp_score = 155; // Up to 4x Bilt Dining + $0 rent/mortgage
                } elseif ($sync_id === 'card_chase_freedom_flex') {
                    $comp_score = 140;
                }
            } elseif ($context === 'activity') {
                if ($sync_id === 'card_chase_freedom_unlimited') {
                    $comp_score = 160; // 1.5x catch-all on tickets/shows + pairs w/ Sapphire
                } elseif ($sync_id === 'card_chase_freedom_flex') {
                    $comp_score = 135;
                }
            } else { // destination
                if (in_array($eco_norm, $target_norms, true) || $is_freedom) {
                    $comp_score = ($sync_id === 'card_chase_freedom_unlimited') ? 165 : (($sync_id === 'card_bilt_blue') ? 155 : 145);
                } elseif ($sync_id === 'card_hilton_honors_amex' && isset($dest_chain_counts['hilton honors'])) {
                    $comp_score = 150;
                }
            }

            if ($comp_score > 0) {
                $companion_candidates[] = array(
                    'post'     => $card_post,
                    'sync_id'  => $sync_id,
                    'eco_norm' => $eco_norm,
                    'issuer'   => $issuer,
                    'score'    => $comp_score,
                    'tie'      => $tie,
                );
            }
            continue;
        }

        // Primary paid / flagship card scoring by context
        $score = 0;

        if ($context === 'accommodation') {
            // Never rank dining-only cards (Amex Gold) on hotel stays
            if ($is_dining_only) {
                continue;
            }
            $is_ind_ctx = ($loyalty_norm === '' || $loyalty_norm === 'independent cash' || $loyalty_norm === 'independent luxury' || $pts_low_check <= 0);
            if ($is_ind_ctx) {
                if ($sync_id === 'card_chase_sapphire_reserve') {
                    $score = 220;
                } elseif ($sync_id === 'card_amex_platinum') {
                    $score = 210;
                } elseif ($sync_id === 'card_capital_one_venture_x') {
                    $score = 200;
                } elseif ($sync_id === 'card_chase_sapphire_preferred') {
                    $score = 190;
                }
            } else {
                // Exact loyalty chain co-branded card MUST rank #1
                if ($eco_norm === $loyalty_norm) {
                    if ($loyalty_norm === 'marriott bonvoy') {
                        if ($cash_low_check >= 600 && $sync_id === 'card_marriott_bonvoy_brilliant') {
                            $score = 320;
                        } elseif ($sync_id === 'card_marriott_bonvoy_boundless') {
                            $score = 315;
                        } elseif ($sync_id === 'card_marriott_bonvoy_brilliant') {
                            $score = 305;
                        } else {
                            $score = 290;
                        }
                    } else {
                        $score = 320; // World of Hyatt #1 on Hyatt, Hilton Aspire #1 on Hilton, IHG Premier #1 on IHG
                    }
                } elseif (!$is_hotel_cobrand) {
                    // Transferable points cards that transfer 1:1 / 4:3 to this exact hotel program
                    $transfers_to_hotel = in_array($loyalty_norm, $partner_norms, true) || in_array($eco_norm, $target_norms, true);
                    if ($transfers_to_hotel) {
                        if ($loyalty_norm === 'world of hyatt') {
                            if ($sync_id === 'card_chase_sapphire_reserve') {
                                $score = 235; // Full 1:1 Hyatt
                            } elseif ($sync_id === 'card_bilt_palladium') {
                                $score = 220;
                            } elseif ($sync_id === 'card_chase_sapphire_preferred') {
                                $score = 215; // 4:3 Hyatt + $100 hotel credit
                            } elseif ($sync_id === 'card_bilt_obsidian') {
                                $score = 195;
                            }
                        } elseif ($loyalty_norm === 'hilton honors') {
                            if ($sync_id === 'card_amex_platinum') {
                                $score = 235; // 1:2 Hilton + automatic Hilton Gold status
                            } elseif ($sync_id === 'card_bilt_palladium') {
                                $score = 185;
                            }
                        } elseif ($loyalty_norm === 'marriott bonvoy') {
                            if ($sync_id === 'card_chase_sapphire_preferred') {
                                $score = 225;
                            } elseif ($sync_id === 'card_amex_platinum') {
                                $score = 220; // Marriott Gold status + 1:1 transfers
                            } elseif ($sync_id === 'card_chase_sapphire_reserve') {
                                $score = 215;
                            }
                        } elseif ($loyalty_norm === 'ihg one rewards') {
                            if ($sync_id === 'card_chase_sapphire_preferred') {
                                $score = 225;
                            } elseif ($sync_id === 'card_bilt_palladium') {
                                $score = 215;
                            } elseif ($sync_id === 'card_chase_sapphire_reserve') {
                                $score = 210;
                            }
                        } else {
                            $score = 210;
                        }
                    } elseif ($loyalty_norm === 'hilton honors' && $sync_id === 'card_capital_one_venture_x') {
                        // Clean 3rd flexible travel credit option when < 2 transferable partners exist for Hilton
                        $score = 175;
                    }
                }
            }
        } elseif ($context === 'dining') {
            if ($sync_id === 'card_amex_gold') {
                $score = $is_us_resy_tock ? 250 : 240; // 4x Worldwide Restaurants + $100/yr U.S. Resy/Tock credit
            } elseif ($is_us_resy_tock && $sync_id === 'card_amex_platinum') {
                $score = 242; // Up to $400/yr ($100/quarter) U.S. Resy/Tock statement credit
            } elseif ($sync_id === 'card_chase_sapphire_preferred') {
                $score = 225; // 3x Dining + -$5 net annual fee
            } elseif ($sync_id === 'card_bilt_obsidian') {
                $score = 215; // 3x Dining + up to 6x Bilt Dining + -$5 net fee
            } elseif ($sync_id === 'card_citi_strata_premier') {
                $score = 205; // 3x Restaurants
            } elseif ($sync_id === 'card_chase_sapphire_reserve') {
                $score = 195; // 3x Dining
            }
        } elseif ($context === 'activity') {
            // Strictly general travel & experience cards — ZERO dining-only cards (never Amex Gold!) and zero hotel co-brands
            if ($is_dining_only || $is_hotel_cobrand) {
                continue;
            }
            if ($sync_id === 'card_capital_one_venture_x') {
                $score = 235; // Flat 2x everywhere + $300 travel credit
            } elseif ($sync_id === 'card_chase_sapphire_reserve') {
                $score = 225; // $300 flexible travel credit + travel protections
            } elseif ($sync_id === 'card_chase_sapphire_preferred') {
                $score = 215; // 2x Travel + $95 starter flagship
            } elseif ($sync_id === 'card_citi_strata_premier') {
                $score = 185;
            } elseif ($sync_id === 'card_bilt_palladium') {
                $score = 180; // Flat 2x everyday spend
            }
        } else { // destination
            if ($is_dining_only) {
                continue;
            }
            if (!$is_hotel_cobrand) {
                if (in_array($eco_norm, $target_norms, true) || !empty(array_intersect($partner_norms, $target_norms))) {
                    $score += 170;
                }
                if ($dest_slug !== '' && is_array($c_dests) && in_array($dest_slug, array_map('strtolower', $c_dests), true)) {
                    $score += 35;
                }
                if ($sync_id === 'card_chase_sapphire_preferred' || $sync_id === 'card_chase_sapphire_reserve') {
                    $score += 25;
                } elseif ($sync_id === 'card_bilt_palladium' || $sync_id === 'card_capital_one_venture_x' || $sync_id === 'card_amex_platinum' || $sync_id === 'card_citi_strata_premier') {
                    $score += 20;
                }
            } else {
                // Top co-branded hotel card matching the destination's leading points chain
                $chain_cnt = isset($dest_chain_counts[$eco_norm]) ? (int) $dest_chain_counts[$eco_norm] : 0;
                if ($chain_cnt > 0) {
                    if ($sync_id === 'card_world_of_hyatt' || $sync_id === 'card_hilton_honors_aspire' || $sync_id === 'card_marriott_bonvoy_boundless' || $sync_id === 'card_ihg_one_rewards_premier') {
                        $score = 165 + min(30, $chain_cnt * 4);
                    }
                }
            }
        }

        if ($score <= 0) {
            continue;
        }

        // Gentle tie-breakers that NEVER allow a transferable card (max ~255) to jump a #1 chain co-brand (315–320)
        if (isset($pinned_set[$sync_id])) {
            $score += 8;
        }
        $ref_check = (string) get_post_meta($cid, 'referral_url', true);
        if (funna_is_personal_referral_url($ref_check)) {
            $score += 6;
        }

        $primary_candidates[] = array(
            'post'       => $card_post,
            'sync_id'    => $sync_id,
            'eco_norm'   => $eco_norm,
            'issuer'     => $issuer,
            'is_cobrand' => $is_hotel_cobrand,
            'score'      => $score,
            'tie'        => $tie,
        );
    }

    usort($primary_candidates, function ($a, $b) {
        if ($b['score'] !== $a['score']) {
            return $b['score'] <=> $a['score'];
        }
        return $b['tie'] <=> $a['tie'];
    });

    $primary_posts = array();
    if ($context === 'destination') {
        // Up to 2 primary transferable-points cards across distinct ecosystems + 1 top hotel co-branded card
        $transfer_picks = array();
        $used_ecos      = array();
        $top_cobrand    = null;
        foreach ($primary_candidates as $cand) {
            if ($cand['is_cobrand']) {
                if ($top_cobrand === null) {
                    $top_cobrand = $cand['post'];
                }
            } else {
                if (!isset($used_ecos[$cand['eco_norm']]) && count($transfer_picks) < 2) {
                    $transfer_picks[] = $cand['post'];
                    $used_ecos[$cand['eco_norm']] = true;
                }
            }
        }
        $primary_posts = $transfer_picks;
        if ($top_cobrand !== null && count($primary_posts) < $max_primary) {
            $primary_posts[] = $top_cobrand;
        }
        if (count($primary_posts) < $max_primary) {
            foreach ($primary_candidates as $cand) {
                if (!in_array($cand['post'], $primary_posts, true)) {
                    $primary_posts[] = $cand['post'];
                    if (count($primary_posts) >= $max_primary) {
                        break;
                    }
                }
            }
        }
        $primary_posts = array_slice($primary_posts, 0, $max_primary);
    } elseif ($context === 'accommodation') {
        // At most 1 co-branded card for the chain (#1) + top 1–2 transferable/portal cards
        $used_cobrand = false;
        $used_ecos    = array();
        foreach ($primary_candidates as $cand) {
            if ($cand['is_cobrand']) {
                if ($used_cobrand) {
                    continue;
                }
                $used_cobrand = true;
                $primary_posts[] = $cand['post'];
            } else {
                // Allow at most 1 card per transferable ecosystem first so stack is diverse (e.g. Hyatt Card + Sapphire Reserve + Bilt Palladium)
                if (isset($used_ecos[$cand['eco_norm']])) {
                    continue;
                }
                $used_ecos[$cand['eco_norm']] = true;
                $primary_posts[] = $cand['post'];
            }
            if (count($primary_posts) >= $max_primary) {
                break;
            }
        }
        // Backfill if < $max_primary (e.g., Sapphire Preferred alongside Sapphire Reserve if only Chase transfers)
        if (count($primary_posts) < $max_primary) {
            foreach ($primary_candidates as $cand) {
                if ($cand['is_cobrand'] && $used_cobrand) {
                    continue;
                }
                if (!in_array($cand['post'], $primary_posts, true)) {
                    $primary_posts[] = $cand['post'];
                    if (count($primary_posts) >= $max_primary) {
                        break;
                    }
                }
            }
        }
    } elseif ($context === 'dining') {
        // Distinct ecosystems so we don't show both Sapphire Preferred and Sapphire Reserve at once
        // (Exception: U.S. Resy/Tock venues allow both Amex Gold $100/yr & Amex Platinum $400/yr Resy credit cards)
        $eco_counts = array();
        foreach ($primary_candidates as $cand) {
            $ec = $cand['eco_norm'];
            $cur_cnt = isset($eco_counts[$ec]) ? $eco_counts[$ec] : 0;
            $cap_for_eco = ($is_us_resy_tock && $ec === 'amex membership rewards') ? 2 : 1;
            if ($cur_cnt >= $cap_for_eco) {
                continue;
            }
            $eco_counts[$ec] = $cur_cnt + 1;
            $primary_posts[] = $cand['post'];
            if (count($primary_posts) >= $max_primary) {
                break;
            }
        }
    } else { // activity
        foreach ($primary_candidates as $cand) {
            $primary_posts[] = $cand['post'];
            if (count($primary_posts) >= $max_primary) {
                break;
            }
        }
    }

    // Fallback ONLY if 0 primary cards matched: promote #1 companion or Sapphire Preferred
    if (empty($primary_posts)) {
        if (isset($by_sync_id['card_chase_sapphire_preferred'])) {
            $primary_posts[] = $by_sync_id['card_chase_sapphire_preferred'];
        } elseif (!empty($active_cards)) {
            $primary_posts[] = $active_cards[0];
        }
    }

    // Sort & cap $0-annual-fee companion cards (max 2)
    usort($companion_candidates, function ($a, $b) {
        if ($b['score'] !== $a['score']) {
            return $b['score'] <=> $a['score'];
        }
        return $b['tie'] <=> $a['tie'];
    });
    $companion_posts = array();
    foreach ($companion_candidates as $cc) {
        if (!in_array($cc['post'], $primary_posts, true)) {
            $companion_posts[] = $cc['post'];
            if (count($companion_posts) >= $max_companions) {
                break;
            }
        }
    }

    return array(
        'primary'         => $primary_posts,
        'companion_cards' => $companion_posts,
    );
}

function funna_get_matching_credit_cards($post_id, $context = 'destination', $max_cards = 3) {
    $cap    = max(1, min(3, (int) $max_cards));
    $bundle = funna_get_matching_credit_cards_bundle($post_id, $context, $cap, 0);
    return $bundle['primary'];
}

function funna_get_recommended_card($context_type, $post_id) {
    $matches = funna_get_matching_credit_cards($post_id, $context_type, 1);
    return !empty($matches) ? $matches[0] : null;
}

function funna_render_best_card_box($context_type, $post_id, $layout = 'stack', $max_cards = 3, $subject_name = '') {
    $cap    = max(1, min(3, (int) $max_cards));
    $bundle = funna_get_matching_credit_cards_bundle($post_id, $context_type, $cap, 2);
    if (empty($bundle['primary'])) {
        return;
    }
    if ($subject_name === '') {
        $geo = funna_get_post_geo_meta($post_id);
        $subject_name = !empty($geo['destination_name']) ? $geo['destination_name'] : wp_strip_all_tags(get_the_title($post_id));
    }
    get_template_part('template-parts/credit-card-matches', null, array(
        'cards'           => $bundle['primary'],
        'companion_cards' => $bundle['companion_cards'],
        'context'         => $context_type,
        'layout'          => $layout,
        'subject_name'    => $subject_name,
    ));
}

function funna_parse_photo_credit($raw_credit, $is_wikimedia = false) {
    $txt = html_entity_decode(wp_strip_all_tags((string) $raw_credit), ENT_QUOTES, 'UTF-8');
    $txt = preg_replace('/\s+/u', ' ', trim($txt));
    if ($txt === '') {
        return array('author' => '', 'license' => '');
    }

    // Extract embedded license if present, e.g. "(CC BY-SA 4.0)" or "(CC BY-SA 3.0 nl)" or "(CC0)" or "(Public domain)"
    $license = '';
    if (preg_match('/\(((?:CC\s*BY(?:-SA)?(?:\s*[0-9.]+)?(?:\s+[a-z]{2,3})?|CC0(?:\s*1\.0)?|Public\s+domain|PD-[A-Za-z0-9-]+|CC))\)/iu', $txt, $lm)) {
        $license = trim(preg_replace('/\s+/', ' ', $lm[1]));
        if (strcasecmp($license, 'public domain') === 0 || stripos($license, 'pd-') === 0) {
            $license = 'Public Domain';
        }
        $txt = str_replace($lm[0], ' ', $txt);
    }

    // Strip leading "Photo by"
    $txt = preg_replace('/^(?:Photo|Photograph)\s+by\s+/iu', '', $txt);

    // Strip Wikimedia / Wikipedia / Wikivoyage uploader boilerplate
    $txt = preg_replace('/^No\s+machine-readable\s+author\s+provided\.?\s*/iu', '', $txt);
    $txt = preg_replace('/~?\s*commonswiki\b.*$/iu', '', $txt);
    $txt = preg_replace('/\s*assumed\s*\(based\s+on\s+copyright\s+claims\)\.?\s*/iu', '', $txt);
    if (preg_match('/Original\s+uploader\s+was\s+(.+?)\s+at\s+[a-z0-9._-]+/iu', $txt, $um)) {
        $txt = $um[1];
    }
    $txt = preg_replace('/^\(?WT-[a-z-]+\)\s*/iu', '', $txt);
    $txt = preg_replace('/\s+at\s+(?:[a-z]{2,3}\s+|\b[a-z]{2,3}\.)?(?:wikipedia|wikivoyage|wikimedia)(?:\.org)?\b.*$/iu', '', $txt);
    $txt = preg_replace('/\s+at\s+English\s+(?:Wikipedia|Wikivoyage)\b.*$/iu', '', $txt);

    // Strip Camera/Object GPS EXIF tails, timestamps, talk/contribs, Own work, User: prefixes
    $txt = preg_replace('/\b(?:Camera|Object)\s+location.*$/iu', '', $txt);
    $txt = preg_replace('/\bTransferred\s+from\b.*$/iu', '', $txt);
    $txt = preg_replace('/\(\s*user:[^)]+\)/iu', '', $txt);
    $txt = preg_replace('/,?\s*\bUser:\s*[A-Za-z0-9._-]+/iu', '', $txt);
    $txt = preg_replace('/\(\s*(?:talk|contribs|unsigned|Flickr|Own\s+work)\s*\)/iu', '', $txt);
    $txt = preg_replace('/\b(?:Own\s+work(?:\s+by)?|Self-photographed)\b/iu', '', $txt);
    $txt = preg_replace('/\b\d{4}-\d{2}-\d{2}(?:\s+\d{2}:\d{2}(?::\d{2})?)?\b/u', '', $txt);
    $txt = preg_replace('/\b\d{1,2}:\d{2}(?:,\s*\d{1,2}\s+[A-Za-z]+\s+\d{4})?\b/u', '', $txt);

    // Strip Wikimedia / Unsplash trailing source suffixes so they are never duplicated
    $txt = preg_replace('/(?:\s*(?:\/|\||-|–|—)?\s*(?:via\s+)?\(?\s*Wikimedia\s+Commons\s*\)?)+/iu', '', $txt);
    $txt = preg_replace('/\s+on\s+Unsplash\s*$/iu', '', $txt);
    $txt = preg_replace('/^User:\s*/iu', '', trim($txt));
    $txt = preg_replace('/^User\s+(?=[A-Z0-9_])/u', '', trim($txt));
    $txt = preg_replace('/\s+from\s+[A-Z][A-Za-z .,-]{3,35}$/u', '', trim($txt));
    if (strpos($txt, '(') !== false && strpos($txt, ')') === false) {
        $txt = preg_replace('/\s*\([^)]*$/u', '', $txt);
    }

    // Collapse whitespace & stray punctuation
    $txt = preg_replace('/\s+/u', ' ', $txt);
    $txt = trim($txt, " \t\n\r\0\x0B,;:/|-–—()");

    if ($is_wikimedia) {
        if (strlen($txt) >= 6 && strlen($txt) % 2 === 0 && substr($txt, 0, strlen($txt) / 2) === substr($txt, strlen($txt) / 2)) {
            $txt = substr($txt, 0, strlen($txt) / 2);
        }
        if ($txt === '' || in_array(strtolower($txt), array('wikimedia', 'commons', 'wikimedia commons', 'unknown', 'unknown author'), true)) {
            $txt = 'Wikimedia Contributor';
        }
        if (function_exists('mb_strlen') && mb_strlen($txt, 'UTF-8') > 44) {
            $txt = rtrim(mb_substr($txt, 0, 42, 'UTF-8')) . '…';
        } elseif (strlen($txt) > 44) {
            $txt = rtrim(substr($txt, 0, 42)) . '…';
        }
        if ($license === '') {
            $license = 'CC BY-SA';
        }
    }

    return array(
        'author'  => $txt,
        'license' => $license,
    );
}

function funna_render_photo_credit($post_id) {
    $raw_credit = get_post_meta($post_id, 'photo_credit_name', true);
    if (empty($raw_credit)) {
        return;
    }
    $hero_url     = (string) get_post_meta($post_id, 'hero_image_url', true);
    $credit_url   = (string) get_post_meta($post_id, 'photo_credit_url', true);
    $is_wikimedia = (stripos($credit_url, 'wikimedia.org') !== false || stripos($hero_url, 'wikimedia.org') !== false || stripos((string) $raw_credit, 'wikimedia') !== false);
    $is_unsplash  = !$is_wikimedia && (stripos($credit_url, 'unsplash.com') !== false || stripos($hero_url, 'unsplash.com') !== false || empty($credit_url));
    $parsed       = funna_parse_photo_credit($raw_credit, $is_wikimedia);
    if ($parsed['author'] === '') {
        return;
    }
    $unsplash_url = 'https://unsplash.com/?utm_source=fun_na&utm_medium=referral';
    ?>
    <div data-nosnippet class="absolute bottom-3 right-4 z-20 max-w-[calc(100%-2rem)] truncate text-[10px] text-white/80 bg-funna-navy/65 backdrop-blur-sm px-2.5 py-0.5 rounded-full border border-white/15">
        Photo by
        <?php if (!empty($credit_url)) : ?>
            <a href="<?php echo esc_url($credit_url); ?>" target="_blank" rel="noopener noreferrer" class="underline hover:text-white transition-colors"><?php echo esc_html($parsed['author']); ?></a><?php
        else :
            ?><span><?php echo esc_html($parsed['author']); ?></span><?php
        endif;
        if ($is_wikimedia) :
            echo ' (' . esc_html($parsed['license']) . ') via Wikimedia Commons';
        elseif ($is_unsplash) :
            ?> on <a href="<?php echo esc_url($unsplash_url); ?>" target="_blank" rel="noopener noreferrer" class="underline hover:text-white transition-colors">Unsplash</a><?php
        endif; ?>
    </div>
    <?php
}

function funna_clean_partner_display($label) {
    $trimmed = trim((string) $label);
    if ($trimmed === '') {
        return '';
    }
    $lower = strtolower($trimmed);
    if ($lower === 'american express membership rewards') {
        return 'Amex Membership Rewards';
    }
    if ($lower === 'capital one') {
        return 'Capital One Miles';
    }
    if ($lower === 'citi thankyou') {
        return 'Citi ThankYou';
    }
    return $trimmed;
}

function funna_get_airport_display_meta($iata) {
    $code = strtoupper(trim((string) $iata));
    static $directory = array(
        // US & Canada Gateways
        'ATL' => array('city' => 'Atlanta',           'airport' => 'Hartsfield-Jackson Int\'l'),
        'AUS' => array('city' => 'Austin',            'airport' => 'Austin-Bergstrom Int\'l'),
        'AVL' => array('city' => 'Asheville',         'airport' => 'Asheville Regional'),
        'BOS' => array('city' => 'Boston',            'airport' => 'Logan Int\'l'),
        'BUR' => array('city' => 'Burbank',           'airport' => 'Hollywood Burbank'),
        'BWI' => array('city' => 'Baltimore / D.C.',  'airport' => 'Baltimore/Washington Int\'l'),
        'CHA' => array('city' => 'Chattanooga',       'airport' => 'Chattanooga Metropolitan'),
        'DAL' => array('city' => 'Dallas',            'airport' => 'Dallas Love Field'),
        'DCA' => array('city' => 'Washington, D.C.',  'airport' => 'Reagan National'),
        'DEN' => array('city' => 'Denver',            'airport' => 'Denver Int\'l'),
        'DFW' => array('city' => 'Dallas-Fort Worth', 'airport' => 'DFW Int\'l'),
        'EWR' => array('city' => 'Newark / NYC',      'airport' => 'Newark Liberty Int\'l'),
        'FLL' => array('city' => 'Fort Lauderdale',   'airport' => 'Fort Lauderdale-Hollywood'),
        'HNL' => array('city' => 'Honolulu, Oahu',    'airport' => 'Daniel K. Inouye Int\'l'),
        'HOU' => array('city' => 'Houston',           'airport' => 'William P. Hobby'),
        'IAD' => array('city' => 'Washington, D.C.',  'airport' => 'Washington Dulles Int\'l'),
        'IAH' => array('city' => 'Houston',           'airport' => 'George Bush Intercontinental'),
        'JFK' => array('city' => 'New York City',     'airport' => 'John F. Kennedy Int\'l'),
        'LAX' => array('city' => 'Los Angeles',       'airport' => 'Los Angeles Int\'l'),
        'LGA' => array('city' => 'New York City',     'airport' => 'LaGuardia'),
        'LGB' => array('city' => 'Long Beach',        'airport' => 'Long Beach Airport'),
        'LIH' => array('city' => 'Kauai (Lihue)',     'airport' => 'Lihue Airport'),
        'MCO' => array('city' => 'Orlando',           'airport' => 'Orlando Int\'l'),
        'MDW' => array('city' => 'Chicago',           'airport' => 'Chicago Midway'),
        'MIA' => array('city' => 'Miami',             'airport' => 'Miami Int\'l'),
        'MRY' => array('city' => 'Monterey / Carmel', 'airport' => 'Monterey Regional'),
        'OAK' => array('city' => 'Oakland / Bay Area','airport' => 'Oakland Int\'l'),
        'OGG' => array('city' => 'Maui (Kahului)',    'airport' => 'Kahului Airport'),
        'ORD' => array('city' => 'Chicago',           'airport' => 'O\'Hare Int\'l'),
        'SEA' => array('city' => 'Seattle',           'airport' => 'Seattle-Tacoma Int\'l'),
        'SFB' => array('city' => 'Orlando Sanford',   'airport' => 'Orlando Sanford Int\'l'),
        'SFO' => array('city' => 'San Francisco',     'airport' => 'San Francisco Int\'l'),
        'SJC' => array('city' => 'San Jose',          'airport' => 'Mineta San Jose Int\'l'),
        'SNA' => array('city' => 'Orange County',     'airport' => 'John Wayne Airport'),
        'TYS' => array('city' => 'Knoxville / Smokies','airport' => 'McGhee Tyson Airport'),
        'YTZ' => array('city' => 'Toronto Downtown',  'airport' => 'Billy Bishop City Airport'),
        'YVR' => array('city' => 'Vancouver',         'airport' => 'Vancouver Int\'l'),
        'YYZ' => array('city' => 'Toronto',           'airport' => 'Toronto Pearson Int\'l'),
        // Latin America & Caribbean
        'CUN' => array('city' => 'Cancun',            'airport' => 'Cancún Int\'l'),
        'MEX' => array('city' => 'Mexico City',       'airport' => 'Benito Juárez Int\'l'),
        'NLU' => array('city' => 'Mexico City North', 'airport' => 'Felipe Ángeles Int\'l'),
        'SJD' => array('city' => 'Los Cabos',         'airport' => 'Los Cabos Int\'l'),
        // Europe
        'AMS' => array('city' => 'Amsterdam',         'airport' => 'Amsterdam Schiphol'),
        'BCN' => array('city' => 'Barcelona',         'airport' => 'Josep Tarradellas El Prat'),
        'CDG' => array('city' => 'Paris',             'airport' => 'Charles de Gaulle'),
        'CIA' => array('city' => 'Rome',              'airport' => 'Rome Ciampino'),
        'EDI' => array('city' => 'Edinburgh',         'airport' => 'Edinburgh Airport'),
        'FCO' => array('city' => 'Rome',              'airport' => 'Leonardo da Vinci–Fiumicino'),
        'GRO' => array('city' => 'Girona / Costa Brava','airport' => 'Girona-Costa Brava'),
        'LCY' => array('city' => 'London Central',    'airport' => 'London City Airport'),
        'LGW' => array('city' => 'London',            'airport' => 'London Gatwick'),
        'LHR' => array('city' => 'London',            'airport' => 'London Heathrow'),
        'LIS' => array('city' => 'Lisbon',            'airport' => 'Humberto Delgado Airport'),
        'ORY' => array('city' => 'Paris',             'airport' => 'Paris Orly'),
        'VIE' => array('city' => 'Vienna',            'airport' => 'Vienna Int\'l'),
        // Asia, Middle East & Indian Ocean
        'BKK' => array('city' => 'Bangkok',           'airport' => 'Suvarnabhumi Int\'l'),
        'DMK' => array('city' => 'Bangkok',           'airport' => 'Don Mueang Int\'l'),
        'DWC' => array('city' => 'Dubai South',       'airport' => 'Al Maktoum Int\'l'),
        'DXB' => array('city' => 'Dubai',             'airport' => 'Dubai Int\'l'),
        'GMP' => array('city' => 'Seoul Central',     'airport' => 'Gimpo Int\'l'),
        'HKG' => array('city' => 'Hong Kong',         'airport' => 'Hong Kong Int\'l'),
        'HND' => array('city' => 'Tokyo',             'airport' => 'Tokyo Haneda'),
        'ICN' => array('city' => 'Seoul',             'airport' => 'Incheon Int\'l'),
        'ITM' => array('city' => 'Osaka / Kyoto',     'airport' => 'Osaka Itami'),
        'KIX' => array('city' => 'Osaka / Kyoto',     'airport' => 'Kansai Int\'l'),
        'MLE' => array('city' => 'Malé, Maldives',    'airport' => 'Velana Int\'l'),
        'NRT' => array('city' => 'Tokyo',             'airport' => 'Tokyo Narita'),
        'PVG' => array('city' => 'Shanghai',          'airport' => 'Shanghai Pudong Int\'l'),
        'SHA' => array('city' => 'Shanghai Central',  'airport' => 'Shanghai Hongqiao'),
        'SIN' => array('city' => 'Singapore',         'airport' => 'Singapore Changi'),
        // South Pacific
        'AKL' => array('city' => 'Auckland',          'airport' => 'Auckland Int\'l'),
        'BOB' => array('city' => 'Bora Bora',         'airport' => 'Motu Mute (via PPT)'),
        'CHC' => array('city' => 'Christchurch',      'airport' => 'Christchurch Int\'l'),
        'PPT' => array('city' => 'Papeete, Tahiti',   'airport' => 'Faaʻa Int\'l Gateway'),
        'ROT' => array('city' => 'Rotorua',           'airport' => 'Rotorua Regional'),
        'SYD' => array('city' => 'Sydney',            'airport' => 'Kingsford Smith Int\'l'),
        'WLG' => array('city' => 'Wellington',        'airport' => 'Wellington Int\'l'),
        'ZQN' => array('city' => 'Queenstown',        'airport' => 'Queenstown Airport'),
    );
    if (isset($directory[$code])) {
        return array(
            'code'    => $code,
            'city'    => $directory[$code]['city'],
            'airport' => $directory[$code]['airport'],
        );
    }
    return array(
        'code'    => $code,
        'city'    => $code,
        'airport' => 'Airport',
    );
}

function funna_get_destination_routes_data($dest_id, $dest_title = '') {
    $closest_raw = get_post_meta($dest_id, 'closest_airports', true);
    $airport_codes = array();
    if (is_array($closest_raw)) {
        foreach ($closest_raw as $code) {
            // Extract 3-letter IATA code cleanly even if formatted with annotations
            $raw_str = strtoupper(trim((string) $code));
            if (preg_match('/\b([A-Z]{3})\b/', $raw_str, $m)) {
                $clean = $m[1];
                if (!in_array($clean, $airport_codes, true)) {
                    $airport_codes[] = $clean;
                }
            }
        }
    }
    // Put PPT ahead of BOB on Bora Bora so international searches work out of the box
    if (in_array('BOB', $airport_codes, true) && in_array('PPT', $airport_codes, true) && $airport_codes[0] === 'BOB') {
        $airport_codes = array_values(array_unique(array_merge(array('PPT', 'BOB'), $airport_codes)));
    }

    $airport_details = array();
    foreach ($airport_codes as $ac) {
        $airport_details[] = funna_get_airport_display_meta($ac);
    }

    $dest_clean_name = trim((string) get_post_meta($dest_id, 'destination_name', true));
    if ($dest_clean_name === '') {
        $stripped = trim(preg_replace('/[:|–—].*$/u', '', (string) $dest_title));
        $stripped = trim(preg_replace('/^(the\s+ultimate\s+guide\s+to\s+)/iu', '', $stripped));
        $stripped = trim(preg_replace('/\s+on\s+points$/iu', '', $stripped));
        $dest_clean_name = $stripped !== '' ? $stripped : (string) $dest_title;
    }

    $location_slug = strtolower(trim((string) get_post_meta($dest_id, 'location_slug', true)));
    $slug_parts    = array_values(array_filter(explode('-', $location_slug), function($w) {
        return strlen($w) >= 4 && !in_array($w, array(
            'france', 'japan', 'mexico', 'hawaii', 'california', 'united', 'states',
            'china', 'italy', 'canada', 'texas', 'zealand', 'australia', 'spain',
            'portugal', 'austria', 'netherlands', 'thailand', 'korea', 'south', 'north',
        ), true);
    }));
    $title_primary = strtolower($dest_clean_name);

    // Build airline lookup keyed by bq_sync_id AND airline_code
    $airlines_map = array();
    $airlines_q   = new WP_Query(array(
        'post_type'      => 'airlines',
        'posts_per_page' => 100,
        'post_status'    => 'publish',
        'no_found_rows'  => true,
    ));
    if ($airlines_q->have_posts()) {
        foreach ($airlines_q->posts as $air_post) {
            $aid     = $air_post->ID;
            $sync_id = trim((string) get_post_meta($aid, 'bq_sync_id', true));
            $acode   = strtoupper(trim((string) get_post_meta($aid, 'airline_code', true)));
            $raw_partners = get_post_meta($aid, 'transfer_partners', true);
            $clean_list   = array();
            if (is_array($raw_partners)) {
                foreach ($raw_partners as $rp) {
                    $c = funna_clean_partner_display($rp);
                    if ($c !== '' && !in_array($c, $clean_list, true)) {
                        $clean_list[] = $c;
                    }
                }
            }
            $entry = array(
                'airline_name'      => get_post_meta($aid, 'airline_name', true) ?: get_the_title($aid),
                'airline_code'      => $acode,
                'program_name'      => (string) get_post_meta($aid, 'points_program_name', true),
                'alliance'          => (string) get_post_meta($aid, 'alliance', true),
                'transfer_partners' => $clean_list,
            );
            if ($sync_id !== '') {
                $airlines_map[$sync_id] = $entry;
            }
            if ($acode !== '') {
                $airlines_map[$acode] = $entry;
            }
        }
    }

    // Targeted meta_query + 250 limit so routes are NEVER truncated across 39+ destinations
    $meta_clauses = array('relation' => 'OR');
    if (!empty($airport_codes)) {
        $meta_clauses[] = array(
            'key'     => 'destination_airport_code',
            'value'   => $airport_codes,
            'compare' => 'IN',
        );
    }
    if ($dest_clean_name !== '') {
        $meta_clauses[] = array(
            'key'     => 'destination_city_name',
            'value'   => $dest_clean_name,
            'compare' => 'LIKE',
        );
    }

    $routes_q = new WP_Query(array(
        'post_type'      => 'flight_routes',
        'posts_per_page' => 250,
        'post_status'    => 'publish',
        'no_found_rows'  => true,
        'meta_query'     => count($meta_clauses) > 1 ? $meta_clauses : array(),
    ));

    $matched = array();
    $seen_route_keys = array();
    if ($routes_q->have_posts()) {
        foreach ($routes_q->posts as $r_post) {
            $rid       = $r_post->ID;
            $dest_code = strtoupper(trim((string) get_post_meta($rid, 'destination_airport_code', true)));
            $dest_city = trim((string) get_post_meta($rid, 'destination_city_name', true));
            $city_low  = strtolower($dest_city);

            $is_match = false;
            if ($dest_code !== '' && in_array($dest_code, $airport_codes, true)) {
                $is_match = true;
            } elseif ($city_low !== '' && $title_primary !== '' && (strpos($city_low, $title_primary) !== false || strpos($title_primary, $city_low) !== false)) {
                $is_match = true;
            } else {
                foreach ($slug_parts as $part) {
                    if ($city_low !== '' && strpos($city_low, $part) !== false) {
                        $is_match = true;
                        break;
                    }
                }
            }

            if (!$is_match) {
                continue;
            }

            $orig_code = strtoupper(trim((string) get_post_meta($rid, 'origin_airport_code', true)));
            $air_sync  = trim((string) get_post_meta($rid, 'airline_sync_id', true));
            $dedupe_k  = $orig_code . '|' . $dest_code . '|' . $air_sync;
            if (isset($seen_route_keys[$dedupe_k])) {
                continue;
            }
            $seen_route_keys[$dedupe_k] = true;

            $air_info = isset($airlines_map[$air_sync]) ? $airlines_map[$air_sync] : array(
                'airline_name'      => 'Partner Airline',
                'airline_code'      => '',
                'program_name'      => '',
                'alliance'          => '',
                'transfer_partners' => array(),
            );

            $partners  = $air_info['transfer_partners'];
            $route_pts = get_post_meta($rid, 'best_points_to_use', true);
            if (is_array($route_pts)) {
                foreach ($route_pts as $rp) {
                    $c = funna_clean_partner_display($rp);
                    if ($c !== '' && !in_array($c, $partners, true)) {
                        $partners[] = $c;
                    }
                }
            }

            $orig_meta = funna_get_airport_display_meta($orig_code);
            $dest_meta = funna_get_airport_display_meta($dest_code);
            $raw_orig_city = trim((string) get_post_meta($rid, 'origin_city_name', true));
            $season = trim((string) get_post_meta($rid, 'seasonality', true));

            $matched[] = array(
                'route_id'          => (string) get_post_meta($rid, 'route_id', true),
                'airline_name'      => (string) $air_info['airline_name'],
                'airline_code'      => (string) $air_info['airline_code'],
                'program_name'      => (string) $air_info['program_name'],
                'alliance'          => (string) $air_info['alliance'],
                'origin_code'       => $orig_code,
                'origin_city'       => $raw_orig_city !== '' ? $raw_orig_city : $orig_meta['city'],
                'origin_airport'    => $orig_meta['airport'],
                'dest_code'         => $dest_code,
                'dest_city'         => $dest_meta['city'] !== $dest_code ? $dest_meta['city'] : ($dest_city ?: $dest_clean_name),
                'dest_airport'      => $dest_meta['airport'],
                'duration_hours'    => (string) get_post_meta($rid, 'flight_duration_hours', true),
                'is_direct'         => funna_meta_bool($rid, 'is_direct_flight'),
                'seasonality'       => $season !== '' ? $season : 'Year-Round',
                'sweet_spot_notes'  => (string) get_post_meta($rid, 'award_sweet_spot_notes', true),
                'transfer_partners' => array_values($partners),
                'permalink'         => get_permalink($rid),
            );
        }
    }

    // Sort: Nonstop routes first (with primary gateway preferred), then shortest flight duration
    $primary_gw = !empty($airport_codes) ? $airport_codes[0] : '';
    usort($matched, function ($a, $b) use ($primary_gw) {
        if ($a['is_direct'] !== $b['is_direct']) {
            return $a['is_direct'] ? -1 : 1;
        }
        $a_pri = ($a['dest_code'] === $primary_gw) ? 0 : 1;
        $b_pri = ($b['dest_code'] === $primary_gw) ? 0 : 1;
        if ($a_pri !== $b_pri) {
            return $a_pri - $b_pri;
        }
        $da = is_numeric($a['duration_hours']) ? (float) $a['duration_hours'] : 99.0;
        $db = is_numeric($b['duration_hours']) ? (float) $b['duration_hours'] : 99.0;
        if ($da != $db) {
            return $da <=> $db;
        }
        return strcmp($a['origin_code'], $b['origin_code']);
    });

    return array(
        'primary_iata'    => $primary_gw,
        'airport_codes'   => $airport_codes,
        'airport_details' => $airport_details,
        'dest_clean_name' => $dest_clean_name,
        'routes'          => $matched,
    );
}

function funna_format_points_k($pts) {
    $val = (float) $pts;
    if ($val >= 1000) {
        $k = $val / 1000;
        return (floor($k) == $k ? number_format($k, 0) : rtrim(rtrim(number_format($k, 1), '0'), '.')) . 'k';
    }
    return number_format($val, 0);
}

function funna_get_destination_map_pois($dest_post_id) {
    $location_slug = trim((string) get_post_meta($dest_post_id, 'location_slug', true));
    $sources = array(
        array(
            'post_type' => 'accommodations',
            'poi_type'  => 'stay',
            'top_ids'   => get_post_meta($dest_post_id, 'top_accommodation_ids', true),
        ),
        array(
            'post_type' => 'dining',
            'poi_type'  => 'dining',
            'top_ids'   => get_post_meta($dest_post_id, 'top_dining_ids', true),
        ),
        array(
            'post_type' => 'activities',
            'poi_type'  => 'activity',
            'top_ids'   => get_post_meta($dest_post_id, 'top_activity_ids', true),
        ),
    );

    $pois     = array();
    $seen_ids = array();

    foreach ($sources as $src) {
        $clauses = array();
        if ($location_slug !== '') {
            $clauses[] = array(
                'key'     => 'location_slug',
                'value'   => $location_slug,
                'compare' => '=',
            );
        }
        $top_ids = is_array($src['top_ids']) ? array_values(array_filter(array_map('strval', $src['top_ids']))) : array();
        if (!empty($top_ids)) {
            $clauses[] = array(
                'key'     => 'bq_sync_id',
                'value'   => $top_ids,
                'compare' => 'IN',
            );
        }
        if (empty($clauses)) {
            continue;
        }
        $meta_query = count($clauses) > 1 ? array_merge(array('relation' => 'OR'), $clauses) : $clauses;

        $q = new WP_Query(array(
            'post_type'      => $src['post_type'],
            'post_status'    => 'publish',
            'posts_per_page' => 60,
            'no_found_rows'  => true,
            'meta_query'     => $meta_query,
        ));

        if (!$q->have_posts()) {
            continue;
        }

        foreach ($q->posts as $p) {
            $pid = (int) $p->ID;
            if (isset($seen_ids[$pid])) {
                continue;
            }
            $seen_ids[$pid] = true;

            $lat_raw = get_post_meta($pid, 'latitude', true);
            $lng_raw = get_post_meta($pid, 'longitude', true);
            if (!is_numeric($lat_raw) || !is_numeric($lng_raw)) {
                continue;
            }
            $lat = (float) $lat_raw;
            $lng = (float) $lng_raw;
            if (($lat == 0.0 && $lng == 0.0) || abs($lat) > 90 || abs($lng) > 180) {
                continue;
            }

            $badge = '';
            if ($src['poi_type'] === 'stay') {
                $p_low  = get_post_meta($pid, 'points_cost_low', true);
                $p_high = get_post_meta($pid, 'points_cost_high', true);
                $l_slug = strtolower(trim((string) get_post_meta($pid, 'loyalty_program_slug', true)));
                $c_low  = get_post_meta($pid, 'cash_rate_low', true);
                if ($l_slug !== 'independent-cash' && $l_slug !== 'independent-luxury' && is_numeric($p_low) && (float) $p_low > 0) {
                    if (is_numeric($p_high) && (float) $p_high > (float) $p_low) {
                        $badge = funna_format_points_k($p_low) . '–' . funna_format_points_k($p_high) . ' pts';
                    } else {
                        $badge = funna_format_points_k($p_low) . ' pts';
                    }
                } else {
                    $badge = (is_numeric($c_low) && (float) $c_low > 0) ? 'From $' . number_format((float) $c_low) . '/nt' : 'Cash / Portal Stay';
                }
            } elseif ($src['poi_type'] === 'dining') {
                $price    = trim((string) get_post_meta($pid, 'price_tier', true));
                $cuisines = get_post_meta($pid, 'cuisine_type', true);
                $first_c  = (is_array($cuisines) && !empty($cuisines[0])) ? trim((string) $cuisines[0]) : '';
                $parts    = array_filter(array($price, $first_c));
                $badge    = !empty($parts) ? implode(' • ', $parts) : 'Curated Dining';
            } else {
                $dur   = get_post_meta($pid, 'duration_hours', true);
                $inten = trim((string) get_post_meta($pid, 'intensity_level', true));
                $parts = array();
                if (is_numeric($dur) && (float) $dur > 0) {
                    $parts[] = rtrim(rtrim(number_format((float) $dur, 1), '0'), '.') . ' hrs';
                }
                if ($inten !== '') {
                    $parts[] = $inten;
                }
                $badge = !empty($parts) ? implode(' • ', $parts) : 'Curated Activity';
            }

            $pois[] = array(
                'id'        => $pid,
                'title'     => html_entity_decode(wp_strip_all_tags(get_the_title($pid)), ENT_QUOTES, 'UTF-8'),
                'type'      => $src['poi_type'],
                'url'       => get_permalink($pid),
                'lat'       => round($lat, 6),
                'lng'       => round($lng, 6),
                'image'     => trim((string) get_post_meta($pid, 'hero_image_url', true)),
                'address'   => trim((string) get_post_meta($pid, 'street_address', true)),
                'badge'     => $badge,
                'trip_item' => funna_build_trip_item_payload($pid),
            );
        }
    }

    return $pois;
}

/**
 * GLOBAL CAROUSEL HELPER (Enhanced)
 * Renders a horizontal-scroll carousel with scroll-snap and prev/next controls.
 */
function render_destination_carousel($post_type, $title, $subtitle, $city_name) {
    $dest_obj_id   = get_queried_object_id() ?: get_the_ID();
    $location_slug = get_post_meta($dest_obj_id, 'location_slug', true);
    $meta_query    = array();

    if ($post_type === 'flight_routes') {
        $closest = get_post_meta($dest_obj_id, 'closest_airports', true);
        $codes   = array();
        if (is_array($closest)) {
            foreach ($closest as $c) {
                $clean = strtoupper(trim((string) $c));
                if (preg_match('/^[A-Z]{3}$/', $clean)) {
                    $codes[] = $clean;
                }
            }
        }
        if (!empty($codes)) {
            $meta_query = array(
                'relation' => 'OR',
                array('key' => 'destination_airport_code', 'value' => $codes, 'compare' => 'IN'),
                array('key' => 'destination_city_name', 'value' => $city_name, 'compare' => 'LIKE'),
            );
        } else {
            $meta_query = array(
                array('key' => 'destination_city_name', 'value' => $city_name, 'compare' => 'LIKE'),
            );
        }
    } elseif (in_array($post_type, array('accommodations', 'dining', 'activities'), true) && !empty($location_slug)) {
        $meta_query = array(
            array('key' => 'location_slug', 'value' => $location_slug, 'compare' => '='),
        );
    } else {
        $meta_query = array(
            array('key' => 'city', 'value' => $city_name, 'compare' => 'LIKE'),
        );
    }

    if ($post_type === 'activities') {
        $carousel_limit = 36;
    } elseif ($post_type === 'accommodations') {
        $carousel_limit = 18;
    } elseif ($post_type === 'dining') {
        $carousel_limit = 16;
    } elseif ($post_type === 'flight_routes') {
        $carousel_limit = 8;
    } else {
        $carousel_limit = 12;
    }
    $query = new WP_Query(array(
        'post_type'      => $post_type,
        'posts_per_page' => $carousel_limit,
        'meta_query'     => $meta_query,
    ));

    if (!$query->have_posts()) return;

    $total_found = (int) $query->found_posts;
    $view_all_url = '';
    $view_all_label = '';
    if (in_array($post_type, array('accommodations', 'dining', 'activities'), true)) {
        $archive_base = get_post_type_archive_link($post_type);
        if ($archive_base) {
            $dest_geo = funna_get_post_geo_meta($dest_obj_id);
            $q_args   = array();
            if (!empty($dest_geo['region_slug'])) {
                $q_args['region'] = $dest_geo['region_slug'];
            }
            if (!empty($dest_geo['country_slug'])) {
                $q_args['country'] = $dest_geo['country_slug'];
            }
            if (!empty($dest_geo['dest_slug'])) {
                $q_args['dest'] = $dest_geo['dest_slug'];
            }
            $view_all_url = !empty($q_args) ? add_query_arg($q_args, $archive_base) : $archive_base;
            $noun = ($post_type === 'accommodations') ? 'stays' : (($post_type === 'dining') ? 'dining' : 'activities');
            $view_all_label = 'View all ' . number_format($total_found) . ' ' . $noun;
        }
    }

    $activity_cat_counts = array();
    if ($post_type === 'activities' && !empty($query->posts)) {
        foreach ($query->posts as $act_post) {
            $raw_cats = get_post_meta($act_post->ID, 'activity_type', true);
            if (is_array($raw_cats)) {
                foreach ($raw_cats as $rc) {
                    $clean_cat = trim((string) $rc);
                    if ($clean_cat !== '') {
                        $activity_cat_counts[$clean_cat] = isset($activity_cat_counts[$clean_cat]) ? $activity_cat_counts[$clean_cat] + 1 : 1;
                    }
                }
            }
        }
        arsort($activity_cat_counts);
    }
    $show_activity_controls = ($post_type === 'activities' && count($query->posts) > 6);

    $carousel_id = function_exists('wp_unique_id') ? wp_unique_id('funna-carousel-') : 'funna-carousel-' . sanitize_html_class($post_type);
    $fallback_img = 'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1000&q=80';
    if ($post_type === 'dining') {
        $fallback_img = 'https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=1000&q=80';
    } elseif ($post_type === 'accommodations') {
        $fallback_img = 'https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=1000&q=80';
    } elseif ($post_type === 'flight_routes') {
        $fallback_img = 'https://images.unsplash.com/photo-1436491865332-7a61a109cc05?auto=format&fit=crop&w=1000&q=80';
    }
    $eyebrow_map = array(
        'destinations'   => 'Destinations',
        'accommodations' => 'Stays',
        'dining'         => 'Dining',
        'activities'     => 'Activities',
        'flight_routes'  => 'Flight Routes',
    );
    $eyebrow_lbl = isset($eyebrow_map[$post_type]) ? $eyebrow_map[$post_type] : str_replace('_', ' ', $post_type);
    ?>
    <section class="reveal px-6 mb-10" data-carousel-section="<?php echo esc_attr($carousel_id); ?>">
        <div class="max-w-7xl mx-auto mb-4 flex flex-col sm:flex-row sm:items-end justify-between gap-3">
            <div>
                <span class="eyebrow"><?php echo esc_html($eyebrow_lbl); ?></span>
                <h2 class="text-2xl md:text-3xl font-black text-funna-navy font-heading leading-tight"><?php echo esc_html($title); ?></h2>
                <p class="text-gray-500 font-semibold text-sm"><?php echo esc_html($subtitle); ?></p>
            </div>

            <div class="flex items-center gap-2 flex-shrink-0">
                <?php if ($show_activity_controls) : ?>
                    <button type="button"
                            data-carousel-grid-toggle="<?php echo esc_attr($carousel_id); ?>"
                            aria-pressed="false"
                            class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-white border border-funna-navy/15 text-[11px] font-black text-funna-navy hover:bg-funna-teal hover:text-white hover:border-funna-teal transition-colors whitespace-nowrap shadow-xs">
                        <i data-lucide="layout-grid" class="w-3.5 h-3.5"></i>
                        <span data-grid-toggle-label>Grid View (<?php echo esc_html(count($query->posts)); ?>)</span>
                    </button>
                <?php endif; ?>
                <?php if (!empty($view_all_url)) : ?>
                    <a href="<?php echo esc_url($view_all_url); ?>"
                       class="inline-flex items-center gap-1 px-3 py-1.5 rounded-full bg-funna-cream border border-funna-navy/15 text-[11px] font-black text-funna-navy hover:bg-funna-navy hover:text-white hover:border-funna-navy transition-colors mr-1 whitespace-nowrap">
                        <?php echo esc_html($view_all_label); ?>
                        <i data-lucide="arrow-right" class="w-3.5 h-3.5"></i>
                    </a>
                <?php endif; ?>
                <button type="button"
                        data-carousel-nav="<?php echo esc_attr($carousel_id); ?>"
                        aria-label="Scroll <?php echo esc_attr($title); ?> left"
                        onclick="funnaScrollCarousel('<?php echo esc_attr($carousel_id); ?>', -1)"
                        class="w-9 h-9 rounded-full bg-white border border-gray-200 text-funna-navy hover:bg-funna-navy hover:text-white hover:border-funna-navy transition-all shadow-sm flex items-center justify-center">
                    <i data-lucide="chevron-left" class="w-4 h-4"></i>
                </button>
                <button type="button"
                        data-carousel-nav="<?php echo esc_attr($carousel_id); ?>"
                        aria-label="Scroll <?php echo esc_attr($title); ?> right"
                        onclick="funnaScrollCarousel('<?php echo esc_attr($carousel_id); ?>', 1)"
                        class="w-9 h-9 rounded-full bg-white border border-gray-200 text-funna-navy hover:bg-funna-red hover:text-white hover:border-funna-red transition-all shadow-sm flex items-center justify-center">
                    <i data-lucide="chevron-right" class="w-4 h-4"></i>
                </button>
            </div>
        </div>

        <?php if ($show_activity_controls && !empty($activity_cat_counts)) : ?>
            <div class="max-w-7xl mx-auto mb-4 flex items-center gap-2 overflow-x-auto pb-1 scrollbar-hide" data-act-cat-bar="<?php echo esc_attr($carousel_id); ?>">
                <button type="button"
                        data-act-cat-btn="all"
                        aria-pressed="true"
                        class="px-3.5 py-1.5 rounded-full text-[11px] font-black border transition-all whitespace-nowrap shrink-0 bg-funna-red text-white border-funna-red shadow-sm">
                    All Experiences (<?php echo esc_html(count($query->posts)); ?>)
                </button>
                <?php foreach ($activity_cat_counts as $cat_name => $cat_cnt) : ?>
                    <button type="button"
                            data-act-cat-btn="<?php echo esc_attr(sanitize_title($cat_name)); ?>"
                            aria-pressed="false"
                            class="px-3.5 py-1.5 rounded-full text-[11px] font-bold border transition-all whitespace-nowrap shrink-0 bg-white text-funna-navy border-funna-navy/10 hover:border-funna-teal hover:text-funna-teal">
                        <?php echo esc_html($cat_name . ' (' . $cat_cnt . ')'); ?>
                    </button>
                <?php endforeach; ?>
            </div>
        <?php endif; ?>

        <div class="max-w-7xl mx-auto">
            <div id="<?php echo esc_attr($carousel_id); ?>" class="flex gap-4 md:gap-5 overflow-x-auto pb-3 scrollbar-hide snap-x snap-mandatory scroll-smooth">
                <?php
                $card_idx = 0;
                while ($query->have_posts()) : $query->the_post();
                    $card_idx++;
                    $post_id      = get_the_ID();
                    $thumb        = funna_image_or_fallback(get_post_meta($post_id, 'hero_image_url', true), $fallback_img);
                    $partners     = get_post_meta($post_id, $post_type === 'flight_routes' ? 'best_points_to_use' : 'transfer_partners', true);
                    $teaser_text  = '';
                    $cat_pills    = array();
                    $cat_slugs    = array();

                    if ($post_type === 'accommodations') {
                        $pts    = get_post_meta($post_id, 'points_cost_low', true);
                        $l_slug = strtolower(trim((string) get_post_meta($post_id, 'loyalty_program_slug', true)));
                        $c_low  = get_post_meta($post_id, 'cash_rate_low', true);
                        if ($l_slug !== 'independent-cash' && $l_slug !== 'independent-luxury' && is_numeric($pts) && (float) $pts > 0) {
                            $sub_label = 'From ' . number_format((float) $pts) . ' Pts';
                        } else {
                            $sub_label = (is_numeric($c_low) && (float) $c_low > 0) ? 'From $' . number_format((float) $c_low) . '/nt' : 'Boutique / Cash & Portal Stay';
                            $cat_pills = array('Boutique / Cash & Portal Stay');
                            $partners  = array();
                        }
                    } elseif ($post_type === 'flight_routes') {
                        $hrs = get_post_meta($post_id, 'flight_duration_hours', true);
                        $sub_label = !empty($hrs) ? $hrs . ' Hours' : 'Points Route';
                    } elseif ($post_type === 'dining') {
                        $price    = get_post_meta($post_id, 'price_tier', true);
                        $accolade = trim((string) get_post_meta($post_id, 'accolade_badge', true));
                        $sub_label = !empty($price) ? $price . ' • ' . ($accolade !== '' ? $accolade : 'Curated Table') : 'Verified Dining';
                        $cuisines = get_post_meta($post_id, 'cuisine_type', true);
                        if (is_array($cuisines)) {
                            $cat_pills = array_slice(array_filter(array_map('trim', array_map('strval', $cuisines))), 0, 2);
                        }
                        $raw_rev = wp_strip_all_tags((string) get_post_meta($post_id, 'content_review', true));
                        if ($raw_rev !== '') {
                            $teaser_text = wp_trim_words($raw_rev, 18, '…');
                        }
                    } else {
                        $adult_cost = get_post_meta($post_id, 'cash_cost_adult', true);
                        $dur_hrs    = get_post_meta($post_id, 'duration_hours', true);
                        $sub_parts  = array();
                        if ($adult_cost !== '' && is_numeric($adult_cost)) {
                            $sub_parts[] = ((int) $adult_cost === 0) ? 'Free Entry' : 'From $' . number_format((int) $adult_cost);
                        }
                        if (is_numeric($dur_hrs) && (float) $dur_hrs > 0) {
                            $sub_parts[] = rtrim(rtrim(number_format((float) $dur_hrs, 1), '0'), '.') . ' hrs';
                        }
                        $sub_label = !empty($sub_parts) ? implode(' • ', $sub_parts) : 'Verified Experience';

                        $raw_types = get_post_meta($post_id, 'activity_type', true);
                        if (is_array($raw_types)) {
                            foreach ($raw_types as $rt) {
                                $rt_clean = trim((string) $rt);
                                if ($rt_clean !== '') {
                                    $cat_pills[] = $rt_clean;
                                    $cat_slugs[] = sanitize_title($rt_clean);
                                }
                            }
                        }
                        $raw_rev = wp_strip_all_tags((string) get_post_meta($post_id, 'content_review', true));
                        if ($raw_rev !== '') {
                            $teaser_text = wp_trim_words($raw_rev, 19, '…');
                        }
                    }
                ?>
                <div data-carousel-card
                     <?php if (!empty($cat_slugs)) : ?>data-act-cats="<?php echo esc_attr(implode(' ', $cat_slugs)); ?>"<?php endif; ?>
                     class="relative min-w-[255px] sm:min-w-[285px] md:min-w-[310px] max-w-[310px] flex-shrink-0 snap-start">
                    <?php if (in_array($post_type, array('accommodations', 'dining', 'activities'), true)) : ?>
                        <?php echo funna_render_save_button($post_id, 'card', 'absolute top-3 right-3 z-20'); ?>
                    <?php endif; ?>
                    <?php if ($post_type === 'accommodations' && function_exists('funna_render_compare_button')) : ?>
                        <?php echo funna_render_compare_button($post_id, 'card', 'absolute top-[8.4rem] right-3 z-20'); ?>
                    <?php endif; ?>
                    <article class="group bg-white rounded-2xl overflow-hidden shadow-sm hover:shadow-xl hover:shadow-funna-navy/10 hover:-translate-y-1 transition-all duration-300 border border-gray-100 h-full flex flex-col">
                        <a href="<?php the_permalink(); ?>" class="h-44 overflow-hidden relative bg-funna-navy block">
                            <img <?php echo funna_responsive_image_attrs($thumb, 'card', ($card_idx <= 3) ? 'eager' : 'lazy'); ?>
                                 alt="<?php echo esc_attr(get_the_title()); ?>"
                                 class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500">
                            <div class="absolute top-3 left-3 max-w-[calc(100%-5.75rem)] bg-funna-navy/85 backdrop-blur-md border border-white/20 px-3 py-1 rounded-full text-[10px] font-black text-white tracking-wider uppercase shadow-md">
                                <span class="block truncate"><?php echo esc_html($sub_label); ?></span>
                            </div>
                        </a>
                        <div class="p-4 md:p-5 flex-grow flex flex-col">
                            <h3 class="text-lg md:text-xl font-black text-funna-navy group-hover:text-funna-teal transition-colors font-heading mb-2 line-clamp-2 leading-snug">
                                <a href="<?php the_permalink(); ?>"><?php the_title(); ?></a>
                            </h3>

                            <?php if (!empty($cat_pills)) : ?>
                                <div class="flex flex-wrap gap-1.5 mb-2.5">
                                    <?php foreach (array_slice($cat_pills, 0, 2) as $cp) : ?>
                                        <span class="text-[9px] font-black bg-funna-cream text-funna-navy/80 px-2 py-0.5 rounded uppercase border border-funna-navy/10"><?php echo esc_html($cp); ?></span>
                                    <?php endforeach; ?>
                                </div>
                            <?php elseif (!empty($partners) && is_array($partners)) : ?>
                                <div class="flex flex-wrap gap-1.5 mb-3">
                                    <?php foreach (array_slice($partners, 0, 3) as $p) : ?>
                                        <span class="text-[9px] font-black bg-funna-cream text-funna-teal px-2 py-0.5 rounded uppercase border border-funna-teal/15"><?php echo esc_html($p); ?></span>
                                    <?php endforeach; ?>
                                </div>
                            <?php endif; ?>

                            <?php if ($teaser_text !== '') : ?>
                                <p class="text-xs text-gray-500 leading-relaxed line-clamp-2 mb-3"><?php echo esc_html($teaser_text); ?></p>
                            <?php endif; ?>

                            <div class="mt-auto pt-3 border-t border-gray-100 flex items-center justify-between gap-2">
                                <?php if (in_array($post_type, array('accommodations', 'dining', 'activities'), true)) : ?>
                                    <?php echo funna_render_save_button($post_id, 'inline'); ?>
                                <?php else : ?>
                                    <span></span>
                                <?php endif; ?>
                                <a href="<?php the_permalink(); ?>" class="text-funna-red hover:text-funna-navy font-black text-[10px] tracking-brand inline-flex items-center gap-1 transition-colors shrink-0">
                                    View Details <i data-lucide="arrow-right" class="w-3.5 h-3.5 transition-transform group-hover:translate-x-0.5"></i>
                                </a>
                            </div>
                        </div>
                    </article>
                </div>
                <?php endwhile; wp_reset_postdata(); ?>
            </div>
        </div>

        <?php if ($show_activity_controls) : ?>
            <script>
            (function() {
                const track = document.getElementById(<?php echo wp_json_encode($carousel_id); ?>);
                const section = track ? track.closest('[data-carousel-section]') : null;
                if (!track || !section) return;
                const cards = Array.from(track.querySelectorAll('[data-carousel-card]'));
                const catBar = section.querySelector('[data-act-cat-bar]');
                const catBtns = catBar ? Array.from(catBar.querySelectorAll('[data-act-cat-btn]')) : [];
                const gridBtn = section.querySelector('[data-carousel-grid-toggle]');
                const navBtns = Array.from(section.querySelectorAll('[data-carousel-nav]'));
                let isGrid = false;
                let activeCat = 'all';

                function applyState() {
                    let shown = 0;
                    cards.forEach((card) => {
                        const cats = (card.getAttribute('data-act-cats') || '').split(/\s+/).filter(Boolean);
                        const match = activeCat === 'all' || cats.includes(activeCat);
                        card.style.display = match ? '' : 'none';
                        if (match) shown++;
                        if (isGrid) {
                            card.classList.remove('min-w-[255px]', 'sm:min-w-[285px]', 'md:min-w-[310px]', 'max-w-[310px]', 'flex-shrink-0', 'snap-start');
                        } else {
                            card.classList.add('min-w-[255px]', 'sm:min-w-[285px]', 'md:min-w-[310px]', 'max-w-[310px]', 'flex-shrink-0', 'snap-start');
                        }
                    });
                    if (isGrid) {
                        track.className = 'grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 md:gap-5 pb-3';
                        navBtns.forEach((b) => { b.style.display = 'none'; });
                    } else {
                        track.className = 'flex gap-4 md:gap-5 overflow-x-auto pb-3 scrollbar-hide snap-x snap-mandatory scroll-smooth';
                        navBtns.forEach((b) => { b.style.display = ''; });
                    }
                    if (gridBtn) {
                        gridBtn.setAttribute('aria-pressed', isGrid ? 'true' : 'false');
                        const lbl = gridBtn.querySelector('[data-grid-toggle-label]');
                        if (lbl) lbl.textContent = isGrid ? 'Carousel View' : ('Grid View (' + shown + ')');
                        gridBtn.className = isGrid
                            ? 'inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-funna-navy border border-funna-navy text-[11px] font-black text-white transition-colors whitespace-nowrap shadow-sm'
                            : 'inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-white border border-funna-navy/15 text-[11px] font-black text-funna-navy hover:bg-funna-teal hover:text-white hover:border-funna-teal transition-colors whitespace-nowrap shadow-xs';
                    }
                }

                catBtns.forEach((btn) => {
                    btn.addEventListener('click', () => {
                        activeCat = btn.getAttribute('data-act-cat-btn') || 'all';
                        catBtns.forEach((b) => {
                            const on = b === btn;
                            b.setAttribute('aria-pressed', on ? 'true' : 'false');
                            b.className = on
                                ? 'px-3.5 py-1.5 rounded-full text-[11px] font-black border transition-all whitespace-nowrap shrink-0 bg-funna-red text-white border-funna-red shadow-sm'
                                : 'px-3.5 py-1.5 rounded-full text-[11px] font-bold border transition-all whitespace-nowrap shrink-0 bg-white text-funna-navy border-funna-navy/10 hover:border-funna-teal hover:text-funna-teal';
                        });
                        applyState();
                        if (!isGrid) track.scrollTo({ left: 0, behavior: 'smooth' });
                    });
                });

                if (gridBtn) {
                    gridBtn.addEventListener('click', () => {
                        isGrid = !isGrid;
                        applyState();
                    });
                }
            })();
            </script>
        <?php endif; ?>
    </section>
    <?php
}

/**
 * CUSTOM POST TYPE REGISTRATION
 */
function funna_register_custom_post_types() {
    $post_types = array(
        'accommodations' => array('singular' => 'Stay',         'plural' => 'Stays',          'rewrite_slug' => 'accommodations'),
        'dining'         => array('singular' => 'Dining',       'plural' => 'Dining',         'rewrite_slug' => 'dining'),
        'destinations'   => array('singular' => 'Destination',  'plural' => 'Destinations',   'rewrite_slug' => 'destinations'),
        'activities'     => array('singular' => 'Activity',     'plural' => 'Activities',     'rewrite_slug' => 'activities'),
        'airlines'       => array('singular' => 'Airline',      'plural' => 'Airlines',       'rewrite_slug' => 'airlines'),
        'flight_routes'  => array('singular' => 'Flight Route', 'plural' => 'Flight Routes',  'rewrite_slug' => 'flight-routes'),
        'credit_cards'   => array('singular' => 'Credit Card',  'plural' => 'Credit Cards',   'rewrite_slug' => 'credit-cards'),
    );

    foreach ( $post_types as $slug => $cfg ) {
        if ( $slug === 'credit_cards' ) {
            $archive_slug = 'credit-cards';
        } elseif ( $slug === 'flight_routes' ) {
            $archive_slug = 'flight-routes';
        } else {
            $archive_slug = true;
        }
        register_post_type( $slug, array(
            'labels'       => array( 'name' => $cfg['plural'], 'singular_name' => $cfg['singular'] ),
            'public'       => true,
            'has_archive'  => $archive_slug,
            'show_in_rest' => true,
            'rest_base'    => $slug,
            'rewrite'      => array(
                'slug'       => $cfg['rewrite_slug'],
                'with_front' => false,
            ),
            'supports'     => array( 'title', 'editor', 'thumbnail', 'custom-fields' ),
            'menu_icon'    => 'dashicons-location',
        ) );
    }
}
add_action( 'init', 'funna_register_custom_post_types' );

/**
 * Allow REST API lookup by ?bq_sync_id=... so BigQuery syncs always match existing posts
 * even when WordPress slugs are clean SEO URLs.
 */
function funna_register_rest_bq_sync_id_filters() {
    $cpts = array( 'destinations', 'accommodations', 'dining', 'activities', 'airlines', 'flight_routes', 'credit_cards' );
    foreach ( $cpts as $cpt ) {
        add_filter( "rest_{$cpt}_query", function( $args, $request ) {
            $sync_id = $request->get_param( 'bq_sync_id' );
            if ( ! empty( $sync_id ) ) {
                $clean = sanitize_text_field( (string) $sync_id );
                $args['meta_query'] = array(
                    'relation' => 'OR',
                    array( 'key' => 'bq_sync_id',   'value' => $clean, 'compare' => '=' ),
                    array( 'key' => 'route_id',     'value' => $clean, 'compare' => '=' ),
                    array( 'key' => 'airline_code', 'value' => $clean, 'compare' => '=' ),
                );
            }
            return $args;
        }, 10, 2 );
    }
}
add_action( 'rest_api_init', 'funna_register_rest_bq_sync_id_filters' );

/**
 * Resolve a legacy raw-ID or suffixed slug directly to its canonical published permalink
 * so all legacy URLs resolve in a single 301 hop (never multi-hop redirect chains).
 */
function funna_resolve_legacy_post_permalink( $raw_slug, $lookup_cpts ) {
    $slug = sanitize_text_field( urldecode( trim( (string) $raw_slug, '/' ) ) );
    if ( $slug === '' ) {
        return '';
    }

    // 1. Direct exact slug match on target CPTs (e.g. /flight_routes/atl-to-sfo-delta/)
    $direct = get_page_by_path( sanitize_title( $slug ), OBJECT, $lookup_cpts );
    if ( $direct && $direct->post_status === 'publish' ) {
        return (string) get_permalink( $direct->ID );
    }

    // 2. Meta match against bq_sync_id, route_id, _wp_old_slug, airline_code, or location_slug
    $meta_clauses = array(
        'relation' => 'OR',
        array( 'key' => 'bq_sync_id',   'value' => $slug, 'compare' => '=' ),
        array( 'key' => '_wp_old_slug', 'value' => $slug, 'compare' => '=' ),
        array( 'key' => 'route_id',     'value' => $slug, 'compare' => '=' ),
        array( 'key' => 'airline_code', 'value' => strtoupper( $slug ), 'compare' => '=' ),
    );
    if ( in_array( 'destinations', (array) $lookup_cpts, true ) ) {
        $meta_clauses[] = array( 'key' => 'location_slug', 'value' => strtolower( $slug ), 'compare' => '=' );
    }
    // Also try underscore variant if incoming slug had hyphens (e.g. route-atl-sfo-dl -> route_atl_sfo_dl)
    $under_variant = str_replace( '-', '_', strtolower( $slug ) );
    if ( $under_variant !== strtolower( $slug ) ) {
        $meta_clauses[] = array( 'key' => 'bq_sync_id', 'value' => $under_variant, 'compare' => '=' );
        $meta_clauses[] = array( 'key' => 'route_id',   'value' => $under_variant, 'compare' => '=' );
    }

    $q = new WP_Query( array(
        'post_type'      => $lookup_cpts,
        'post_status'    => 'publish',
        'posts_per_page' => 1,
        'no_found_rows'  => true,
        'fields'         => 'ids',
        'meta_query'     => $meta_clauses,
    ) );
    if ( ! empty( $q->posts ) ) {
        return (string) get_permalink( (int) $q->posts[0] );
    }

    // 3. Strip trailing -01 / -02 / _01 DB numeric suffixes (e.g. atl-to-mco-delta-01 -> atl-to-mco-delta, dest_big_sur_01 -> big-sur)
    $stripped = preg_replace( '/^(?:dest|route|acc|din|dining|act|activity|airline)[-_]/i', '', $slug );
    $stripped = preg_replace( '/[-_]0?\d+$/', '', (string) $stripped );
    $cand_kebab = sanitize_title( str_replace( '_', '-', (string) $stripped ) );
    if ( $cand_kebab !== '' && $cand_kebab !== sanitize_title( $slug ) ) {
        $by_clean = get_page_by_path( $cand_kebab, OBJECT, $lookup_cpts );
        if ( $by_clean && $by_clean->post_status === 'publish' ) {
            return (string) get_permalink( $by_clean->ID );
        }
    }

    // 4. Structured flight_routes pattern fallback: route_{orig}_{dest}_{carrier} or {orig}-to-{dest}-{carrier}-01
    if ( in_array( 'flight_routes', (array) $lookup_cpts, true ) ) {
        $orig_code = '';
        $dest_code = '';
        $carrier_hint = '';
        if ( preg_match( '/^route[-_]([a-z]{3})[-_]([a-z]{3})(?:[-_]([a-z0-9]+))?/i', $slug, $rm ) ) {
            $orig_code    = strtoupper( $rm[1] );
            $dest_code    = strtoupper( $rm[2] );
            $carrier_hint = isset( $rm[3] ) ? strtolower( $rm[3] ) : '';
        } elseif ( preg_match( '/^([a-z]{3})-to-([a-z]{3})(?:-([a-z0-9-]+))?$/i', $cand_kebab, $rm ) ) {
            $orig_code    = strtoupper( $rm[1] );
            $dest_code    = strtoupper( $rm[2] );
            $carrier_hint = isset( $rm[3] ) ? strtolower( preg_replace( '/-0?\d+$/', '', $rm[3] ) ) : '';
        }
        if ( $orig_code !== '' && $dest_code !== '' ) {
            $rq = new WP_Query( array(
                'post_type'      => 'flight_routes',
                'post_status'    => 'publish',
                'posts_per_page' => 10,
                'no_found_rows'  => true,
                'meta_query'     => array(
                    'relation' => 'AND',
                    array( 'key' => 'origin_airport_code',      'value' => $orig_code, 'compare' => '=' ),
                    array( 'key' => 'destination_airport_code', 'value' => $dest_code, 'compare' => '=' ),
                ),
            ) );
            if ( ! empty( $rq->posts ) ) {
                if ( $carrier_hint !== '' ) {
                    foreach ( $rq->posts as $cand_p ) {
                        $rid_m = strtolower( (string) get_post_meta( $cand_p->ID, 'route_id', true ) );
                        $asid  = strtolower( (string) get_post_meta( $cand_p->ID, 'airline_sync_id', true ) );
                        if (
                            strpos( $cand_p->post_name, $carrier_hint ) !== false
                            || substr( $rid_m, -strlen( '_' . $carrier_hint ) ) === '_' . $carrier_hint
                            || strpos( $asid, $carrier_hint ) !== false
                        ) {
                            return (string) get_permalink( $cand_p->ID );
                        }
                    }
                }
                return (string) get_permalink( $rq->posts[0]->ID );
            }
        }
    }

    return '';
}

/**
 * 301 Permanent Redirects from legacy underscore/bq_sync_id/suffixed URLs to clean SEO URLs (always single-hop).
 */
function funna_seo_301_redirects() {
    if ( is_admin() || wp_doing_ajax() || ( defined( 'REST_REQUEST' ) && REST_REQUEST ) ) {
        return;
    }

    $req_uri   = isset( $_SERVER['REQUEST_URI'] ) ? (string) $_SERVER['REQUEST_URI'] : '';
    $req_path  = (string) wp_parse_url( $req_uri, PHP_URL_PATH );
    $req_query = (string) wp_parse_url( $req_uri, PHP_URL_QUERY );
    $trimmed   = trim( $req_path, '/' );

    $append_qs = function ( $url ) use ( $req_query ) {
        if ( $req_query === '' || $url === '' ) {
            return $url;
        }
        return $url . ( strpos( $url, '?' ) !== false ? '&' : '?' ) . $req_query;
    };

    // Rule A1: /credit_cards(/...) -> single-hop 301 to /credit-cards/ comparison hub
    if ( preg_match( '#^credit_cards(?:/.*)?$#i', $trimmed ) ) {
        wp_redirect( $append_qs( home_url( '/credit-cards/' ) ), 301 );
        exit;
    }

    // Rule A2: /flight_routes(/<sub_slug>)? -> resolve final canonical /flight-routes/<clean-slug>/ in ONE single 301 hop!
    if ( preg_match( '#^flight_routes(?:/(.+))?$#i', $trimmed, $m ) ) {
        $sub_slug = isset( $m[1] ) ? trim( $m[1], '/' ) : '';
        if ( $sub_slug === '' ) {
            wp_redirect( $append_qs( home_url( '/flight-routes/' ) ), 301 );
            exit;
        }
        $resolved = funna_resolve_legacy_post_permalink( $sub_slug, array( 'flight_routes' ) );
        $target   = ( $resolved !== '' ) ? $resolved : home_url( '/flight-routes/' . $sub_slug . '/' );
        wp_redirect( $append_qs( $target ), 301 );
        exit;
    }

    // Rule A3: Legacy non-canonical /activity-type/<old>/ slugs -> single-hop 301 to canonical 6-category hubs
    if ( preg_match( '#^activity-type/([^/]+)/?$#i', $trimmed, $am ) ) {
        $old_act = strtolower( trim( $am[1] ) );
        $act_remap = array(
            'outdoor-nature'      => 'active-adventure',
            'outdoor-and-nature'  => 'active-adventure',
            'museums-culture'     => 'culture-history',
            'museums-and-culture' => 'culture-history',
            'tours-cruises'       => 'culture-history',
            'tours-and-cruises'   => 'culture-history',
            'family-kids'         => 'kids-family',
            'family-and-kids'     => 'kids-family',
            'food-drink'          => 'food-nightlife',
            'food-and-drink'      => 'food-nightlife',
            'nightlife-shows'     => 'food-nightlife',
            'nightlife-and-shows' => 'food-nightlife',
        );
        if ( isset( $act_remap[ $old_act ] ) ) {
            wp_redirect( $append_qs( home_url( '/activity-type/' . $act_remap[ $old_act ] . '/' ) ), 301 );
            exit;
        }
    }

    // Single credit_cards CPT posts consolidate onto /credit-cards/ comparison hub
    if ( is_singular( 'credit_cards' ) ) {
        wp_redirect( $append_qs( home_url( '/credit-cards/' ) ), 301 );
        exit;
    }

    if ( ! is_404() || $trimmed === '' ) {
        return;
    }

    // Rule B: Legacy raw-ID or -01 suffixed slugs on any CPT path -> single-hop 301 to canonical permalink
    $cpt_map = array(
        'destinations'   => array( 'destinations' ),
        'accommodations' => array( 'accommodations' ),
        'dining'         => array( 'dining' ),
        'activities'     => array( 'activities' ),
        'flight-routes'  => array( 'flight_routes' ),
        'airlines'       => array( 'airlines' ),
        'credit-cards'   => array( 'credit_cards' ),
    );

    $parts = explode( '/', $trimmed );
    if ( count( $parts ) >= 2 && isset( $cpt_map[ strtolower( $parts[0] ) ] ) ) {
        $first_seg   = strtolower( $parts[0] );
        $lookup_cpts = $cpt_map[ $first_seg ];
        $lookup_slug = end( $parts );
        if ( $first_seg === 'credit-cards' ) {
            wp_redirect( $append_qs( home_url( '/credit-cards/' ) ), 301 );
            exit;
        }
    } else {
        $lookup_cpts = array( 'destinations', 'accommodations', 'dining', 'activities', 'flight_routes', 'airlines' );
        $lookup_slug = end( $parts );
    }

    $target = funna_resolve_legacy_post_permalink( $lookup_slug, $lookup_cpts );
    if ( $target !== '' ) {
        wp_redirect( $append_qs( $target ), 301 );
        exit;
    }
}
add_action( 'template_redirect', 'funna_seo_301_redirects', 9 );

// Disable legacy XML-RPC attack surface so automated scanners and enterprise firewalls trust the host
add_filter( 'xmlrpc_enabled', '__return_false' );

/**
 * Enterprise Security, Trust & Well-Known Endpoints (HSTS, nosniff, security.txt, traffic-advice)
 * Improves automated reputation scoring across corporate VPN Secure Web Gateways (Zscaler, Palo Alto, Cisco, Netskope).
 */
function funna_handle_well_known_and_security_headers() {
    if ( ! headers_sent() ) {
        if ( function_exists( 'header_remove' ) ) {
            @header_remove( 'X-Powered-By' );
        }
        header( 'Strict-Transport-Security: max-age=31536000; includeSubDomains' );
        header( 'X-Content-Type-Options: nosniff' );
        header( 'X-Frame-Options: SAMEORIGIN' );
        header( 'Referrer-Policy: strict-origin-when-cross-origin' );
        header( 'Permissions-Policy: geolocation=(), microphone=(), camera=()' );
    }

    $req_uri = isset( $_SERVER['REQUEST_URI'] ) ? strtok( (string) $_SERVER['REQUEST_URI'], '?' ) : '';
    if ( $req_uri === '/.well-known/security.txt' ) {
        status_header( 200 );
        header( 'Content-Type: text/plain; charset=utf-8' );
        header( 'Cache-Control: public, max-age=86400' );
        echo "Contact: mailto:travel@fun-na.com\n";
        echo "Preferred-Languages: en\n";
        echo "Canonical: https://fun-na.com/.well-known/security.txt\n";
        echo "Expires: 2027-12-31T23:59:59.000Z\n";
        exit;
    }
    if ( $req_uri === '/.well-known/traffic-advice' ) {
        status_header( 200 );
        header( 'Content-Type: application/trafficadvice+json; charset=utf-8' );
        header( 'Cache-Control: public, max-age=86400' );
        echo '[{"user_agent":"prefetch-proxy","google_prefetch_proxy_eap":{"fraction":1.0}}]';
        exit;
    }
}
add_action( 'init', 'funna_handle_well_known_and_security_headers', 1 );

/**
 * Cloudflare & CDN Edge-Cache Safe Public Headers (anonymous GET/HEAD requests only; zero PHP sessions/cookies).
 */
function funna_send_edge_cache_headers() {
    if ( is_admin() || wp_doing_ajax() || ( defined( 'REST_REQUEST' ) && REST_REQUEST ) ) {
        return;
    }
    $method = isset( $_SERVER['REQUEST_METHOD'] ) ? strtoupper( (string) $_SERVER['REQUEST_METHOD'] ) : 'GET';
    if ( $method !== 'GET' && $method !== 'HEAD' ) {
        return;
    }
    if ( is_user_logged_in() || is_404() || is_search() ) {
        return;
    }
    if ( ! empty( $_COOKIE ) ) {
        foreach ( array_keys( $_COOKIE ) as $ck ) {
            if ( strpos( $ck, 'wordpress_logged_in_' ) === 0 || strpos( $ck, 'wp-postpass_' ) === 0 || strpos( $ck, 'comment_author_' ) === 0 ) {
                return;
            }
        }
    }
    if ( ! headers_sent() ) {
        header( 'Cache-Control: public, max-age=60, s-maxage=900, stale-while-revalidate=120' );
    }
}
add_action( 'template_redirect', 'funna_send_edge_cache_headers', 11 );

/**
 * SHARED GEOGRAPHIC & DESTINATION-TYPE TAXONOMIES
 */
function funna_register_taxonomies() {
    $geo_post_types = array( 'destinations', 'accommodations', 'dining', 'activities' );

    register_taxonomy( 'geo_region', $geo_post_types, array(
        'labels'            => array(
            'name'          => 'Geography',
            'singular_name' => 'Geography',
            'menu_name'     => 'Geography',
        ),
        'hierarchical'      => true,
        'public'            => true,
        'show_ui'           => true,
        'show_in_rest'      => true,
        'show_admin_column' => true,
        'rest_base'         => 'geo_region',
        'rewrite'           => array(
            'slug'         => 'explore',
            'with_front'   => false,
            'hierarchical' => true,
        ),
    ) );

    register_taxonomy( 'destination_type', $geo_post_types, array(
        'labels'            => array(
            'name'          => 'Destination Types',
            'singular_name' => 'Destination Type',
            'menu_name'     => 'Destination Types',
        ),
        'hierarchical'      => false,
        'public'            => true,
        'show_ui'           => true,
        'show_in_rest'      => true,
        'show_admin_column' => true,
        'rest_base'         => 'destination_type',
        'rewrite'           => array(
            'slug'       => 'type',
            'with_front' => false,
        ),
    ) );

    register_taxonomy( 'travel_style', array( 'destinations', 'accommodations' ), array(
        'labels'            => array(
            'name'          => 'Travel Styles',
            'singular_name' => 'Travel Style',
            'menu_name'     => 'Travel Styles',
        ),
        'hierarchical'      => false,
        'public'            => true,
        'show_ui'           => true,
        'show_in_rest'      => true,
        'show_admin_column' => true,
        'rest_base'         => 'travel_style',
        'rewrite'           => array(
            'slug'       => 'travel-style',
            'with_front' => false,
        ),
    ) );

    register_taxonomy( 'activity_type', array( 'activities' ), array(
        'labels'            => array(
            'name'          => 'Activity Types',
            'singular_name' => 'Activity Type',
            'menu_name'     => 'Activity Types',
        ),
        'hierarchical'      => false,
        'public'            => true,
        'show_ui'           => true,
        'show_in_rest'      => true,
        'show_admin_column' => true,
        'rest_base'         => 'activity_type',
        'rewrite'           => array(
            'slug'       => 'activity-type',
            'with_front' => false,
        ),
    ) );
}
add_action( 'init', 'funna_register_taxonomies', 11 );

/**
 * Show all CPT archive entries on page 1 so client-side cascading filters see the full catalog.
 */
function funna_archive_posts_per_page( $query ) {
    if ( ! is_admin() && $query->is_main_query() && $query->is_post_type_archive( array( 'destinations', 'accommodations', 'dining', 'activities', 'credit_cards' ) ) ) {
        $query->set( 'posts_per_page', 1000 );
    }
}
add_action( 'pre_get_posts', 'funna_archive_posts_per_page' );

/**
 * BIGQUERY REST API META FIELD REGISTRATION
 */
function funna_register_all_rest_meta_fields() {
    $cpt_meta_config = array(
        'accommodations' => array(
            'string' => ['bq_sync_id', 'location_slug', 'region', 'country', 'destination_name', 'loyalty_program_slug', 'points_cost_low', 'points_cost_high', 'cash_rate_low', 'cash_rate_high', 'category_tier', 'max_room_occupancy', 'elite_status_perks', 'distance_from_airport_mins', 'resort_fee_cash', 'latitude', 'longitude', 'hero_image_url', 'photo_credit_name', 'photo_credit_url', 'last_verified_timestamp', 'content_intro_vibe', 'content_pros_cons', 'content_room_recommendation', 'on_property_dining', 'seo_meta_title', 'seo_meta_description', 'faq_json', 'street_address', 'city', 'country_code', 'neighborhood_vibe'],
            'array'  => ['nearby_dining_ids', 'related_activity_ids', 'packing_list_product_ids', 'packing_list_amazon_links', 'transfer_partners', 'gallery_image_urls', 'amenity_highlights', 'destination_types', 'travel_styles', 'recommended_card_ids'],
            'boolean'=> ['kids_club_available', 'is_family_friendly', 'is_all_inclusive', 'waives_resort_fees_on_award', 'has_club_lounge', 'has_connecting_rooms', 'has_dedicated_spa', 'has_zero_entry_pool']
        ),
        'dining' => array(
            'string' => ['bq_sync_id', 'location_slug', 'region', 'country', 'destination_name', 'price_tier', 'vibe', 'latitude', 'longitude', 'street_address', 'seo_meta_title', 'seo_meta_description', 'hero_image_url', 'photo_credit_name', 'photo_credit_url', 'content_review', 'city', 'accolade_badge', 'neighborhood', 'know_before_you_go', 'source_consensus_count', 'reservation_platform', 'reservation_url'],
            'array'  => ['cuisine_type', 'dietary_accommodations', 'nearby_accommodation_ids', 'gallery_image_urls', 'must_order_items', 'must_try_dishes', 'destination_types', 'recommended_card_ids'],
            'boolean'=> ['reservation_required', 'is_family_friendly', 'kids_menu_available']
        ),
        'destinations' => array(
            'string' => ['bq_sync_id', 'location_slug', 'parent_region_slug', 'region', 'country', 'destination_name', 'weather_vibe', 'getting_around_mode', 'currency_code', 'flight_points_sweet_spots', 'hotel_points_sweet_spots', 'seo_meta_title', 'seo_meta_description', 'faq_json', 'top_redemptions_json', 'latitude', 'longitude', 'hero_image_url', 'photo_credit_name', 'photo_credit_url', 'content_intro_vibe', 'content_safety_tips'],
            'array'  => ['top_accommodation_ids', 'top_dining_ids', 'top_activity_ids', 'location_packing_list_ids', 'packing_list_product_ids', 'packing_list_amazon_links', 'best_months_to_visit', 'closest_airports', 'gallery_image_urls', 'transfer_partners', 'destination_types', 'travel_styles', 'recommended_card_ids'],
            'boolean'=> ['visa_required_us_citizens']
        ),
        'activities' => array(
            'string' => ['bq_sync_id', 'location_slug', 'region', 'country', 'destination_name', 'minimum_age', 'duration_hours', 'intensity_level', 'best_time_of_day', 'cash_cost_adult', 'cash_cost_child', 'booking_affiliate_url', 'seo_meta_title', 'seo_meta_description', 'latitude', 'longitude', 'street_address', 'hero_image_url', 'photo_credit_name', 'photo_credit_url', 'content_review', 'insider_tips', 'city'],
            'array'  => ['activity_type', 'included_in_cost', 'nearby_dining_ids', 'required_gear_product_ids', 'packing_list_product_ids', 'packing_list_amazon_links', 'gallery_image_urls', 'destination_types', 'recommended_card_ids'],
            'boolean'=> ['is_stroller_friendly', 'is_family_friendly', 'needs_advance_booking']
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

function funna_ensure_strategy_pages() {
    if ( get_option( 'funna_strategy_pages_ver' ) === '20261209_v3' ) {
        return;
    }
    $specs = array(
        array(
            'slug'     => 'points-finder',
            'title'    => 'Points Finder: Where Can My Points Take Me?',
            'template' => 'page-points-finder.php',
        ),
        array(
            'slug'     => 'transfer-partners',
            'title'    => 'Credit Card Transfer Partners Matrix',
            'template' => 'page-transfer-partners.php',
        ),
        array(
            'slug'     => 'elite-status-perks',
            'title'    => 'Hotel Elite Status & Credit Card Perks Guide',
            'template' => 'page-elite-status-perks.php',
        ),
        array(
            'slug'     => 'compare',
            'title'    => 'Compare Points & Luxury Stays Head-to-Head',
            'template' => 'page-compare.php',
        ),
        array(
            'slug'     => 'privacy-policy',
            'title'    => 'Privacy Policy',
            'template' => 'page-privacy-policy.php',
        ),
        array(
            'slug'     => 'terms-of-service',
            'title'    => 'Terms of Service',
            'template' => 'page-terms-of-service.php',
        ),
        array(
            'slug'     => 'advertising-policy',
            'title'    => 'Advertising Policy & Cents-Per-Point Valuation Methodology',
            'template' => 'page-advertising-policy.php',
        ),
    );
    foreach ( $specs as $sp ) {
        $existing = get_page_by_path( $sp['slug'], OBJECT, 'page' );
        if ( $existing && ! is_wp_error( $existing ) ) {
            $page_id = (int) $existing->ID;
            if ( $existing->post_status !== 'publish' ) {
                wp_update_post( array(
                    'ID'          => $page_id,
                    'post_status' => 'publish',
                ) );
            }
        } else {
            $page_id = (int) wp_insert_post( array(
                'post_type'   => 'page',
                'post_name'   => $sp['slug'],
                'post_title'  => $sp['title'],
                'post_status' => 'publish',
            ) );
        }
        if ( $page_id > 0 ) {
            update_post_meta( $page_id, '_wp_page_template', $sp['template'] );
        }
    }
    update_option( 'funna_strategy_pages_ver', '20261209_v3' );
}
add_action( 'init', 'funna_ensure_strategy_pages', 18 );

function funna_maybe_flush_rewrites() {
    if ( get_option( 'funna_rewrite_ver' ) !== '20261209_v6' ) {
        flush_rewrite_rules( false );
        update_option( 'funna_rewrite_ver', '20261209_v6' );
    }
}
add_action( 'init', 'funna_maybe_flush_rewrites', 20 );

/**
 * NEARBY DINING & STAYS FOR ACTIVITY GUIDES (Haversine + nearby_dining_ids)
 */
function funna_haversine_miles($lat1, $lng1, $lat2, $lng2) {
    $r = 3958.8;
    $dLat = deg2rad($lat2 - $lat1);
    $dLng = deg2rad($lng2 - $lng1);
    $a = sin($dLat / 2) * sin($dLat / 2)
       + cos(deg2rad($lat1)) * cos(deg2rad($lat2)) * sin($dLng / 2) * sin($dLng / 2);
    $c = 2 * atan2(sqrt($a), sqrt(max(0.0, 1.0 - $a)));
    return $r * $c;
}

function funna_format_distance_miles($miles) {
    if ($miles === null || !is_numeric($miles)) {
        return '';
    }
    $m = (float) $miles;
    if ($m < 0.1) {
        return '< 0.1 mi away';
    }
    if ($m < 10.0) {
        return number_format($m, 1) . ' mi away';
    }
    return number_format($m, 0) . ' mi away';
}

function funna_get_nearby_places_for_activity($post_id, $limit = 3) {
    $loc_slug = trim((string) get_post_meta($post_id, 'location_slug', true));
    $lat_raw  = get_post_meta($post_id, 'latitude', true);
    $lng_raw  = get_post_meta($post_id, 'longitude', true);
    $has_gps  = is_numeric($lat_raw) && is_numeric($lng_raw)
        && !((float) $lat_raw == 0.0 && (float) $lng_raw == 0.0)
        && abs((float) $lat_raw) <= 90 && abs((float) $lng_raw) <= 180;
    $alat = $has_gps ? (float) $lat_raw : 0.0;
    $alng = $has_gps ? (float) $lng_raw : 0.0;

    // 1. Resolve Nearby Dining (prefer explicit nearby_dining_ids, then GPS proximity in same location_slug)
    $dining_out = array();
    $seen_din   = array();
    $din_fb     = 'https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=800&q=75';

    $nearby_ids = get_post_meta($post_id, 'nearby_dining_ids', true);
    $din_posts  = array();
    if (is_array($nearby_ids) && !empty($nearby_ids)) {
        $clean_ids = array_values(array_filter(array_map('strval', $nearby_ids)));
        if (!empty($clean_ids)) {
            $dq = new WP_Query(array(
                'post_type'      => 'dining',
                'post_status'    => 'publish',
                'posts_per_page' => max($limit * 2, 8),
                'no_found_rows'  => true,
                'meta_query'     => array(array('key' => 'bq_sync_id', 'value' => $clean_ids, 'compare' => 'IN')),
            ));
            $din_posts = $dq->posts;
        }
    }
    if (count($din_posts) < $limit && $loc_slug !== '') {
        $dq2 = new WP_Query(array(
            'post_type'      => 'dining',
            'post_status'    => 'publish',
            'posts_per_page' => 24,
            'no_found_rows'  => true,
            'meta_query'     => array(array('key' => 'location_slug', 'value' => $loc_slug, 'compare' => '=')),
        ));
        $din_posts = array_merge($din_posts, $dq2->posts);
    }

    $scored_din = array();
    foreach ($din_posts as $dp) {
        $did = (int) $dp->ID;
        if (isset($seen_din[$did])) {
            continue;
        }
        $seen_din[$did] = true;
        $dlat = get_post_meta($did, 'latitude', true);
        $dlng = get_post_meta($did, 'longitude', true);
        $dist = null;
        if ($has_gps && is_numeric($dlat) && is_numeric($dlng) && !((float) $dlat == 0.0 && (float) $dlng == 0.0)) {
            $dist = funna_haversine_miles($alat, $alng, (float) $dlat, (float) $dlng);
        }
        $cuisines = get_post_meta($did, 'cuisine_type', true);
        $first_c  = (is_array($cuisines) && !empty($cuisines[0])) ? (string) $cuisines[0] : '';
        $price    = (string) get_post_meta($did, 'price_tier', true);
        $accolade = (string) get_post_meta($did, 'accolade_badge', true);
        $scored_din[] = array(
            'id'       => $did,
            'title'    => html_entity_decode(wp_strip_all_tags(get_the_title($did)), ENT_QUOTES, 'UTF-8'),
            'url'      => get_permalink($did),
            'image'    => funna_image_or_fallback(get_post_meta($did, 'hero_image_url', true), $din_fb),
            'meta'     => implode(' • ', array_filter(array($price, $first_c))),
            'badge'    => ($accolade !== '' && $accolade !== 'Local Classic') ? $accolade : '',
            'dist_num' => $dist !== null ? $dist : 999.0,
            'distance' => funna_format_distance_miles($dist),
        );
    }
    usort($scored_din, function ($a, $b) {
        return $a['dist_num'] <=> $b['dist_num'];
    });
    $dining_out = array_slice($scored_din, 0, $limit);

    // 2. Resolve Nearby Stays in same location_slug by Haversine GPS proximity
    $stays_out = array();
    $stay_fb   = 'https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=800&q=75';
    if ($loc_slug !== '') {
        $sq = new WP_Query(array(
            'post_type'      => 'accommodations',
            'post_status'    => 'publish',
            'posts_per_page' => 30,
            'no_found_rows'  => true,
            'meta_query'     => array(array('key' => 'location_slug', 'value' => $loc_slug, 'compare' => '=')),
        ));
        $scored_stays = array();
        foreach ($sq->posts as $sp) {
            $sid  = (int) $sp->ID;
            $slat = get_post_meta($sid, 'latitude', true);
            $slng = get_post_meta($sid, 'longitude', true);
            $dist = null;
            if ($has_gps && is_numeric($slat) && is_numeric($slng) && !((float) $slat == 0.0 && (float) $slng == 0.0)) {
                $dist = funna_haversine_miles($alat, $alng, (float) $slat, (float) $slng);
            }
            $pts_low = get_post_meta($sid, 'points_cost_low', true);
            $l_slug  = strtolower(trim((string) get_post_meta($sid, 'loyalty_program_slug', true)));
            $c_low   = get_post_meta($sid, 'cash_rate_low', true);
            $is_ind  = ($l_slug === 'independent-cash' || $l_slug === 'independent-luxury' || !is_numeric($pts_low) || (float) $pts_low <= 0);
            $loyalty = $is_ind ? 'Cash / Portal Stay' : (funna_format_slug($l_slug) ?: 'Points Stay');
            $meta_lbl = !$is_ind
                ? 'From ' . number_format((float) $pts_low) . ' pts/nt'
                : ((is_numeric($c_low) && (float) $c_low > 0) ? 'From $' . number_format((float) $c_low) . '/nt' : 'Cash / Portal Stay');
            $scored_stays[] = array(
                'id'       => $sid,
                'title'    => trim(preg_replace('/\s*[:|–—].*$/u', '', html_entity_decode(wp_strip_all_tags(get_the_title($sid)), ENT_QUOTES, 'UTF-8'))),
                'url'      => get_permalink($sid),
                'image'    => funna_image_or_fallback(get_post_meta($sid, 'hero_image_url', true), $stay_fb),
                'meta'     => $meta_lbl,
                'badge'    => $loyalty,
                'dist_num' => $dist !== null ? $dist : 999.0,
                'distance' => funna_format_distance_miles($dist),
            );
        }
        usort($scored_stays, function ($a, $b) {
            return $a['dist_num'] <=> $b['dist_num'];
        });
        $stays_out = array_slice($scored_stays, 0, $limit);
    }

    return array(
        'dining' => $dining_out,
        'stays'  => $stays_out,
    );
}

/**
 * GEOGRAPHIC HIERARCHY & BREADCRUMB HELPERS
 */
function funna_get_post_geo_meta($post_id) {
    $region  = trim((string) get_post_meta($post_id, 'region', true));
    $country = trim((string) get_post_meta($post_id, 'country', true));
    $dest    = trim((string) get_post_meta($post_id, 'destination_name', true));

    if ($region === '' || $country === '' || $dest === '') {
        $terms = wp_get_post_terms($post_id, 'geo_region');
        if (!is_wp_error($terms) && !empty($terms)) {
            $by_id = array();
            foreach ($terms as $t) {
                $by_id[$t->term_id] = $t;
            }
            $deepest = null;
            $max_depth = -1;
            foreach ($terms as $t) {
                $depth = count(get_ancestors($t->term_id, 'geo_region', 'taxonomy'));
                if ($depth > $max_depth) {
                    $max_depth = $depth;
                    $deepest = $t;
                }
            }
            if ($deepest) {
                $anc_ids = array_reverse(get_ancestors($deepest->term_id, 'geo_region', 'taxonomy'));
                $chain   = array();
                foreach ($anc_ids as $aid) {
                    $at = get_term($aid, 'geo_region');
                    if ($at && !is_wp_error($at)) {
                        $chain[] = $at->name;
                    }
                }
                $chain[] = $deepest->name;
                if ($region === '' && isset($chain[0])) {
                    $region = $chain[0];
                }
                if ($country === '' && isset($chain[1])) {
                    $country = $chain[1];
                }
                if ($dest === '' && isset($chain[2])) {
                    $dest = $chain[2];
                }
            }
        }
    }

    if ($dest === '') {
        $city = trim((string) get_post_meta($post_id, 'city', true));
        if ($city !== '') {
            $dest = $city;
        } else {
            $loc_slug = trim((string) get_post_meta($post_id, 'location_slug', true));
            if ($loc_slug !== '') {
                $dest = funna_format_slug($loc_slug);
            }
        }
    }

    return array(
        'region'           => $region,
        'region_slug'      => $region !== '' ? sanitize_title($region) : '',
        'country'          => $country,
        'country_slug'     => $country !== '' ? sanitize_title($country) : '',
        'destination_name' => $dest,
        'dest_slug'        => $dest !== '' ? sanitize_title($dest) : '',
    );
}

function funna_get_geo_breadcrumb_items($post_id, $archive_label = '', $post_type = '') {
    $items = array(
        array('name' => 'Home', 'url' => home_url('/')),
    );

    $terms = wp_get_post_terms($post_id, 'geo_region');
    $geo_chain = array();
    if (!is_wp_error($terms) && !empty($terms)) {
        $deepest = null;
        $max_depth = -1;
        foreach ($terms as $t) {
            $depth = count(get_ancestors($t->term_id, 'geo_region', 'taxonomy'));
            if ($depth > $max_depth) {
                $max_depth = $depth;
                $deepest = $t;
            }
        }
        if ($deepest) {
            $anc_ids = array_reverse(get_ancestors($deepest->term_id, 'geo_region', 'taxonomy'));
            foreach ($anc_ids as $aid) {
                $at = get_term($aid, 'geo_region');
                if ($at && !is_wp_error($at)) {
                    $link = get_term_link($at, 'geo_region');
                    if (!is_wp_error($link)) {
                        $geo_chain[] = array('name' => $at->name, 'url' => $link);
                    }
                }
            }
            $leaf_link = get_term_link($deepest, 'geo_region');
            if (!is_wp_error($leaf_link)) {
                $geo_chain[] = array('name' => $deepest->name, 'url' => $leaf_link);
            }
        }
    }

    if (!empty($geo_chain)) {
        foreach ($geo_chain as $g) {
            $items[] = $g;
        }
        if ($post_type !== '' && $post_type !== 'destinations' && $archive_label !== '') {
            $geo = funna_get_post_geo_meta($post_id);
            $arch_url = get_post_type_archive_link($post_type);
            if ($arch_url && !empty($geo['region_slug'])) {
                $q_args = array('region' => $geo['region_slug']);
                if (!empty($geo['country_slug'])) {
                    $q_args['country'] = $geo['country_slug'];
                }
                if (!empty($geo['dest_slug'])) {
                    $q_args['dest'] = $geo['dest_slug'];
                }
                $arch_url = add_query_arg($q_args, $arch_url);
            }
            $items[] = array('name' => $archive_label, 'url' => $arch_url);
        }
    } elseif ($post_type !== '' && $archive_label !== '') {
        $items[] = array('name' => $archive_label, 'url' => get_post_type_archive_link($post_type));
    }

    return $items;
}

function funna_render_geo_breadcrumbs($post_id, $archive_label = '', $post_type = '', $on_dark = true) {
    $items = funna_get_geo_breadcrumb_items($post_id, $archive_label, $post_type);
    if (count($items) < 2) {
        return;
    }
    $text_cls = $on_dark ? 'text-white/80 hover:text-funna-teal' : 'text-funna-navy/70 hover:text-funna-teal';
    $sep_cls  = $on_dark ? 'text-white/40' : 'text-gray-300';
    $bg_cls   = $on_dark ? 'bg-funna-navy/55 backdrop-blur-sm border border-white/15 px-3 py-1 rounded-full' : '';
    ?>
    <nav aria-label="Breadcrumb" class="mb-3 inline-flex max-w-full">
        <ol class="flex flex-wrap items-center gap-1.5 text-[11px] font-bold <?php echo esc_attr($bg_cls); ?>">
            <?php foreach ($items as $idx => $item) : ?>
                <?php if ($idx > 0) : ?>
                    <li aria-hidden="true" class="<?php echo esc_attr($sep_cls); ?>">&rsaquo;</li>
                <?php endif; ?>
                <li>
                    <a href="<?php echo esc_url($item['url']); ?>" class="transition-colors <?php echo esc_attr($text_cls); ?>">
                        <?php echo esc_html($item['name']); ?>
                    </a>
                </li>
            <?php endforeach; ?>
        </ol>
    </nav>
    <?php
}


/**
 * PHASE 3: FAQ HELPERS (shared by visible FAQ sections and FAQPage schema)
 */
function funna_get_faq_items($post_id) {
    $raw = get_post_meta($post_id, 'faq_json', true);
    if (is_string($raw)) {
        $decoded = json_decode($raw, true);
    } elseif (is_array($raw)) {
        $decoded = $raw;
    } else {
        $decoded = null;
    }
    if (!is_array($decoded)) {
        return array();
    }
    $items = array();
    foreach ($decoded as $row) {
        if (!is_array($row)) {
            continue;
        }
        $q = trim((string) ($row['q'] ?? $row['question'] ?? ''));
        $a = trim((string) ($row['a'] ?? $row['answer'] ?? ''));
        if ($q !== '' && $a !== '') {
            $items[] = array('q' => $q, 'a' => $a);
        }
    }
    return $items;
}

function funna_render_faq_section($post_id, $heading = 'Frequently Asked Questions') {
    $items = funna_get_faq_items($post_id);
    if (empty($items)) {
        return;
    }
    ?>
    <section id="faq" class="bg-white rounded-2xl border border-gray-100 p-6 md:p-7 shadow-sm reveal" aria-labelledby="faq-heading">
        <div class="flex items-center justify-between gap-2 mb-4">
            <h2 id="faq-heading" class="text-xl md:text-2xl font-black text-funna-navy flex items-center gap-2.5 font-heading">
                <i data-lucide="help-circle" class="w-5 h-5 text-funna-teal"></i>
                <?php echo esc_html($heading); ?>
            </h2>
            <span class="text-[11px] font-bold text-gray-400"><?php echo esc_html(count($items)); ?> Q&amp;As</span>
        </div>
        <div class="divide-y divide-gray-100">
            <?php foreach ($items as $idx => $item) : ?>
                <details class="group py-3 first:pt-0 last:pb-0" <?php echo ($idx === 0) ? 'open' : ''; ?>>
                    <summary class="flex items-center justify-between gap-3 cursor-pointer list-none text-sm md:text-base font-black text-funna-navy hover:text-funna-teal transition-colors select-none">
                        <span><?php echo esc_html($item['q']); ?></span>
                        <i data-lucide="chevron-down" class="w-4 h-4 text-funna-teal shrink-0 transition-transform duration-200 group-open:rotate-180"></i>
                    </summary>
                    <p class="mt-2 text-gray-600 text-sm leading-relaxed pr-6"><?php echo esc_html($item['a']); ?></p>
                </details>
            <?php endforeach; ?>
        </div>
    </section>
    <?php
}

/**
 * CANONICAL PRIMARY NAVIGATION: Destinations · Stays · Dining · Activities · Points Finder · Compare
 * Enforces identical nomenclature across the WordPress DB `menu-1` menu, desktop header, and mobile drawer.
 */
function funna_primary_nav_links() {
    return array(
        array('label' => 'Destinations',  'path' => '/destinations/'),
        array('label' => 'Stays',         'path' => '/accommodations/'),
        array('label' => 'Dining',        'path' => '/dining/'),
        array('label' => 'Activities',    'path' => '/activities/'),
        array('label' => 'Points Finder', 'path' => '/points-finder/'),
        array('label' => 'Compare',       'path' => '/compare/'),
    );
}

function funna_primary_menu_fallback($args = array()) {
    $menu_class = isset($args['menu_class']) ? $args['menu_class'] : '';
    echo '<ul class="' . esc_attr($menu_class) . '">';
    foreach (funna_primary_nav_links() as $link) {
        echo '<li class="menu-item"><a href="' . esc_url(home_url($link['path'])) . '" class="hover:text-funna-teal transition-colors">' . esc_html($link['label']) . '</a></li>';
    }
    echo '</ul>';
}

function funna_enforce_canonical_primary_nav_items($items, $args) {
    if (empty($args->theme_location) || $args->theme_location !== 'menu-1') {
        return $items;
    }
    $out = '';
    foreach (funna_primary_nav_links() as $link) {
        $slug = sanitize_html_class(strtolower(str_replace(' ', '-', $link['label'])));
        $out .= '<li class="menu-item menu-item-' . esc_attr($slug) . '"><a href="' . esc_url(home_url($link['path'])) . '" class="hover:text-funna-teal transition-colors">' . esc_html($link['label']) . '</a></li>';
    }
    return $out;
}
add_filter('wp_nav_menu_items', 'funna_enforce_canonical_primary_nav_items', 20, 2);

function funna_sync_canonical_primary_menu_db() {
    if (get_option('funna_primary_menu_ver') === '20261209_v1') {
        return;
    }
    $locations = get_nav_menu_locations();
    $menu_id   = isset($locations['menu-1']) ? (int) $locations['menu-1'] : 0;
    if ($menu_id <= 0) {
        $existing = wp_get_nav_menu_object('Primary');
        if ($existing && !is_wp_error($existing)) {
            $menu_id = (int) $existing->term_id;
        } else {
            $created = wp_create_nav_menu('Primary');
            if (!is_wp_error($created)) {
                $menu_id = (int) $created;
            }
        }
        if ($menu_id > 0) {
            $locations['menu-1'] = $menu_id;
            set_theme_mod('nav_menu_locations', $locations);
        }
    }
    if ($menu_id > 0) {
        $old_items = wp_get_nav_menu_items($menu_id);
        if (is_array($old_items)) {
            foreach ($old_items as $oi) {
                wp_delete_post((int) $oi->ID, true);
            }
        }
        $pos = 1;
        foreach (funna_primary_nav_links() as $link) {
            wp_update_nav_menu_item($menu_id, 0, array(
                'menu-item-title'    => $link['label'],
                'menu-item-url'      => home_url($link['path']),
                'menu-item-status'   => 'publish',
                'menu-item-type'     => 'custom',
                'menu-item-position' => $pos++,
            ));
        }
        update_option('funna_primary_menu_ver', '20261209_v1');
    }
}
add_action('init', 'funna_sync_canonical_primary_menu_db', 19);

/**
 * Verified Editorial Value & Net-Fee Profiles for Active Credit Cards (/credit-cards/).
 * All official offer terms (bonus, spend, annual_fee, highlight_perk, referral_url) remain
 * hydrated strictly from live synced WordPress/BigQuery post meta.
 */
function funna_get_credit_card_value_profile( $sync_id, $annual_fee_num = 0 ) {
    $sid   = strtolower( trim( (string) $sync_id ) );
    $fee_n = is_numeric( $annual_fee_num ) ? (int) $annual_fee_num : 0;
    $hyatt = function_exists( 'funna_get_hyatt_transfer_rules' )
        ? funna_get_hyatt_transfer_rules()
        : array( 'is_post_2027' => false, 'bilt_ratio' => '1:1 through Dec 31, 2026 (4:3 Jan 1, 2027)' );

    $bilt_hyatt_short = ! empty( $hyatt['is_post_2027'] )
        ? 'World of Hyatt (4:3)'
        : 'World of Hyatt (1:1 through Dec 31, 2026; 4:3 starting Jan 1, 2027)';

    $profiles = array(
        'card_chase_sapphire_preferred' => array(
            'rank'            => 1,
            'podium_slot'     => 1,
            'podium_eyebrow'  => '#1 Best Overall Starter Value',
            'podium_headline' => '$100 Hotel Credit Beats the $95 Fee',
            'tier_badge'      => '#1 Best Overall Value',
            'tier_tone'       => 'winner',
            'est_value_num'   => 1350,
            'est_value_label' => '~$1,350+',
            'valuation_basis' => '75,000 pts valued at ~1.8¢/pt via 1:1 airline & 4:3 Hyatt partners',
            'credits_num'     => 100,
            'credits_label'   => '$100 Annual Chase Travel℠ Hotel Credit',
            'net_fee_num'     => -5,
            'net_fee_label'   => '-$5/yr net after $100 hotel credit',
            'min_spend_num'   => 5000,
            'multipliers'     => '5x Chase Travel • 3x Dining, Online Grocery & Streaming • 2x Travel',
            'sweet_spot'      => '1:1 United, Air Canada Aeroplan & Flying Blue • 4:3 World of Hyatt ($0 award resort fees)',
            'value_verdict'   => 'Our #1 pound-for-pound starter card: one $100 Chase Travel hotel booking more than covers the $95 annual fee while unlocking ~75,000 transferable Ultimate Rewards points.',
            'tradeoff'        => 'No airport lounge access, and Hyatt transfers are 4:3 (step up to Sapphire Reserve if you want lounges and full 1:1 Hyatt transfers).',
            'categories'      => array( 'best-value', 'transferable', 'dining-everyday' ),
            'pf_currency'     => 'chase',
            'pf_points'       => 75000,
            'eco_slug'        => 'chase',
        ),
        'card_chase_sapphire_reserve' => array(
            'rank'            => 2,
            'podium_slot'     => 2,
            'podium_eyebrow'  => 'Best 1:1 Hyatt & Lounge Flagship',
            'podium_headline' => '~$2,000+ Bonus Value via 1:1 Hyatt',
            'tier_badge'      => 'Best 1:1 Hyatt & Lounges',
            'tier_tone'       => 'premium',
            'est_value_num'   => 2000,
            'est_value_label' => '~$2,000+',
            'valuation_basis' => '100,000 pts valued at ~2.0¢/pt via full 1:1 World of Hyatt & airline transfers',
            'credits_num'     => 300,
            'credits_label'   => '$300 Automatic Flexible Travel Credit',
            'net_fee_num'     => 495,
            'net_fee_label'   => '$495/yr net after $300 travel credit',
            'min_spend_num'   => 6000,
            'multipliers'     => 'Full 1:1 World of Hyatt Transfers • Sapphire Lounges & Priority Pass • Primary Car Rental Coverage',
            'sweet_spot'      => '1:1 World of Hyatt luxury resorts (2.2¢–3.5¢+/pt + $0 resort fees) & Aeroplan business class',
            'value_verdict'   => 'The premier card for Hyatt loyalists and frequent flyers—preserving full 1:1 transfers to World of Hyatt alongside an effortless $300 travel credit and Sapphire Lounge access.',
            'tradeoff'        => '$495 net cost after the $300 travel credit; best if you redeem with World of Hyatt or use airport lounges several times a year.',
            'categories'      => array( 'best-value', 'transferable', 'lounges-status' ),
            'pf_currency'     => 'chase',
            'pf_points'       => 100000,
            'eco_slug'        => 'chase',
        ),
        'card_bilt_palladium' => array(
            'rank'            => 3,
            'podium_slot'     => 3,
            'podium_eyebrow'  => 'Best Rent & Mortgage Flagship',
            'podium_headline' => '50k Pts + 2x Catch-All + Mortgage Pts',
            'tier_badge'      => '50k Bonus + Rent & Mortgage Pts',
            'tier_tone'       => 'winner',
            'est_value_num'   => 1740,
            'est_value_label' => '~$1,740+ Yr-1',
            'valuation_basis' => '50k Bilt pts (~$900) + $300 Bilt Cash + ~30k housing pts/yr (~$540+ on $2.5k/mo rent/mortgage)',
            'credits_num'     => 600,
            'credits_label'   => 'Up to $600/yr Bilt Cash & Bilt Travel hotel credits + Priority Pass',
            'net_fee_num'     => -105,
            'net_fee_label'   => '-$105/yr net if annual credits used',
            'min_spend_num'   => 4000,
            'multipliers'     => 'Up to 1.25x Rent & Mortgage ($0 fees) • Flat 2x All Everyday Spend • Priority Pass Lounges • Bilt Gold Status',
            'sweet_spot'      => '1:1 Atmos Rewards (Alaska & Hawaiian), JAL, United & Aeroplan • ' . $bilt_hyatt_short,
            'value_verdict'   => 'Bilt’s top-tier powerhouse for homeowners and renters: combines a 50,000-point + $300 Bilt Cash welcome offer, flat 2x everyday earning (making the 1.0x–1.25x mortgage/rent bracket easy to hit), Priority Pass lounges, and up to $600 in annual credits.',
            'tradeoff'        => 'Unlocking the full 1.0x–1.25x housing multiplier requires matching 75%–100%+ of your monthly rent or mortgage in everyday card spend.',
            'categories'      => array( 'best-value', 'rent-mortgage', 'transferable', 'lounges-status' ),
            'pf_currency'     => 'bilt',
            'pf_points'       => 80000,
            'eco_slug'        => 'bilt',
        ),
        'card_hilton_honors_amex' => array(
            'rank'            => 4,
            'podium_slot'     => 4,
            'podium_eyebrow'  => 'Best $0-Fee Hotel Offer',
            'podium_headline' => '70k Pts + Free Night for $0/yr',
            'tier_badge'      => 'Best $0-Fee Hotel Offer',
            'tier_tone'       => 'winner',
            'est_value_num'   => 1050,
            'est_value_label' => '~$1,050+',
            'valuation_basis' => '70k Hilton pts (~$350) + Standard Free Night Reward (~$700+ at Conrad/Waldorf)',
            'credits_num'     => 0,
            'credits_label'   => '$0 annual fee + 5th Night Free on award stays',
            'net_fee_num'     => 0,
            'net_fee_label'   => '$0/yr forever',
            'min_spend_num'   => 2000,
            'multipliers'     => '7x Hilton Hotels • 5x U.S. Restaurants, U.S. Supermarkets & U.S. Gas',
            'sweet_spot'      => 'Redeem the Free Night Reward at flagship Waldorf Astoria, Conrad, or LXR resorts ($700–$1,100+/nt)',
            'value_verdict'   => 'Arguably the highest Year-1 return of any $0-annual-fee hotel card on just $2,000 in 6-month spend—the included Free Night Reward alone can cover an aspirational luxury resort night.',
            'tradeoff'        => 'Points only redeem within Hilton Honors (~0.5¢/pt baseline), so pair with a transferable bank card for flights.',
            'categories'      => array( 'best-value', 'hotel-cards', 'no-fee', 'lounges-status' ),
            'pf_currency'     => 'hilton',
            'pf_points'       => 70000,
            'eco_slug'        => 'hilton',
        ),
        'card_bilt_obsidian' => array(
            'rank'            => 5,
            'podium_slot'     => 0,
            'podium_eyebrow'  => 'Best $95 Rent, Mortgage & 3x Food Card',
            'podium_headline' => '$100 Annual Credit Offsets $95 Fee',
            'tier_badge'      => 'Best $95 Rent & Mortgage Sweet Spot',
            'tier_tone'       => 'winner',
            'est_value_num'   => 740,
            'est_value_label' => '~$740+/yr (w/ housing)',
            'valuation_basis' => '$200 welcome Bilt Cash + ~30k annual rent/mortgage pts (~$540+ via Atmos/Hyatt/JAL)',
            'credits_num'     => 100,
            'credits_label'   => '$100 annual Bilt Cash credit (offsets $95 fee)',
            'net_fee_num'     => -5,
            'net_fee_label'   => '-$5/yr net after $100 annual Bilt Cash',
            'min_spend_num'   => 0,
            'multipliers'     => 'Up to 1.25x Rent & Mortgage ($0 fees) • 3x Choice of Dining or Groceries • Up to 6x Bilt Partner Dining • 2x Travel',
            'sweet_spot'      => '1:1 Atmos Rewards (Alaska & Hawaiian), JAL, United & Aeroplan • ' . $bilt_hyatt_short,
            'value_verdict'   => 'The mid-tier sweet spot in Bilt’s 3-card lineup: $200 Bilt Cash upfront, a $100 annual Bilt Cash credit that offsets the $95 fee, and 3x on dining or groceries alongside fee-free rent & mortgage points.',
            'tradeoff'        => 'Grocery 3x option caps at $25,000/yr, and housing multiplier scales from 0.5x to 1.25x with monthly everyday spend.',
            'categories'      => array( 'best-value', 'rent-mortgage', 'transferable', 'dining-everyday' ),
            'pf_currency'     => 'bilt',
            'pf_points'       => 60000,
            'eco_slug'        => 'bilt',
        ),
        'card_bilt_blue' => array(
            'rank'            => 6,
            'podium_slot'     => 0,
            'podium_eyebrow'  => 'Best $0-Fee Rent & Mortgage Card',
            'podium_headline' => 'Points on Rent & Mortgage for $0/yr',
            'tier_badge'      => 'Best $0-Fee Rent & Mortgage',
            'tier_tone'       => 'winner',
            'est_value_num'   => 640,
            'est_value_label' => '~$640+/yr (w/ housing)',
            'valuation_basis' => '$100 Bilt Cash + ~30k annual rent/mortgage pts (~$540+ via Atmos/Hyatt/JAL on $2.5k/mo housing)',
            'credits_num'     => 100,
            'credits_label'   => '$100 Bilt Cash upon approval ($0 annual fee)',
            'net_fee_num'     => 0,
            'net_fee_label'   => '$0/yr forever',
            'min_spend_num'   => 0,
            'multipliers'     => 'Up to 1.25x Rent & Mortgage ($0 fees) • Up to 4x Bilt Partner Restaurants • Up to 3x Bilt Travel & Lyft',
            'sweet_spot'      => '1:1 Atmos Rewards (Alaska & Hawaiian), JAL, United & Aeroplan • ' . $bilt_hyatt_short,
            'value_verdict'   => 'Zero annual fee to unlock transferable points on your biggest monthly bill—whether you pay rent OR a home mortgage—with $0 transaction fees and $100 Bilt Cash upon approval.',
            'tradeoff'        => 'Earns 1x on non-bonus everyday spend (consider Bilt Obsidian for 3x dining/grocery or Palladium for 2x everywhere).',
            'categories'      => array( 'best-value', 'rent-mortgage', 'no-fee', 'transferable', 'dining-everyday' ),
            'pf_currency'     => 'bilt',
            'pf_points'       => 60000,
            'eco_slug'        => 'bilt',
        ),
        'card_hilton_honors_aspire' => array(
            'rank'            => 7,
            'podium_slot'     => 0,
            'podium_eyebrow'  => 'Best Positive-Carry Luxury Perks',
            'podium_headline' => '$600 Credits + Annual Free Night',
            'tier_badge'      => 'Credits Beat the $550 Fee',
            'tier_tone'       => 'winner',
            'est_value_num'   => 1600,
            'est_value_label' => '~$1,600+ Yr-1',
            'valuation_basis' => '150k Hilton pts (~$750) + Annual Free Night Reward (~$850+ at Waldorf/Conrad)',
            'credits_num'     => 600,
            'credits_label'   => '$400 Hilton Resort + $200 Flight Credits ($600 total)',
            'net_fee_num'     => -50,
            'net_fee_label'   => '-$50/yr if credits used (+ Free Night)',
            'min_spend_num'   => 6000,
            'multipliers'     => '14x Hilton • 7x Flights, Car Rentals & U.S. Dining • Automatic Hilton Diamond Status',
            'sweet_spot'      => 'Waldorf Astoria & Conrad resorts with Diamond daily breakfast/credits + 5th Night Free on points',
            'value_verdict'   => 'A rare luxury card that pays you to keep it: $600 in annual Hilton resort and flight credits plus an uncapped annual Free Night Reward and top-tier Diamond status beat the $550 fee every year.',
            'tradeoff'        => 'Credits split across semi-annual Hilton resort ($200 x 2) and quarterly flight ($50 x 4) windows.',
            'categories'      => array( 'best-value', 'hotel-cards', 'lounges-status' ),
            'pf_currency'     => 'hilton',
            'pf_points'       => 150000,
            'eco_slug'        => 'hilton',
        ),
        'card_marriott_bonvoy_boundless' => array(
            'rank'            => 8,
            'podium_slot'     => 0,
            'podium_eyebrow'  => 'Best $95 Marriott Keeper Card',
            'podium_headline' => '3 Free Nights (Up to 50k Pts Each)',
            'tier_badge'      => 'Best $95 Marriott Value',
            'tier_tone'       => 'winner',
            'est_value_num'   => 1050,
            'est_value_label' => '~$1,050+ (3 Nights)',
            'valuation_basis' => '3 Free Night Awards up to 50,000 pts each (~$350+/night at Autograph, Westin & JW Marriott)',
            'credits_num'     => 225,
            'credits_label'   => 'Annual 35,000-pt Anniversary Free Night (~$225+ value)',
            'net_fee_num'     => -130,
            'net_fee_label'   => '$95 Yr-1 • -$130/yr net Yr-2+ w/ Free Night',
            'min_spend_num'   => 3000,
            'multipliers'     => 'Up to 17x Total at Marriott Bonvoy • 3x Grocery, Gas & Dining (first $6k/yr) • 15 Elite Night Credits',
            'sweet_spot'      => 'Top off each 50k Free Night Award with up to 15,000 Bonvoy pts to book 65,000-pt luxury resorts',
            'value_verdict'   => 'The highest-value $95 entry into Marriott Bonvoy: 3 Free Nights worth ~$1,050+ on just $3,000 spend in Year 1, followed by an annual 35,000-pt anniversary night that easily outvalues the $95 fee every renewal year.',
            'tradeoff'        => 'Marriott collects resort fees even on award nights, and Silver status does not include free breakfast.',
            'categories'      => array( 'best-value', 'hotel-cards', 'lounges-status' ),
            'pf_currency'     => 'marriott',
            'pf_points'       => 150000,
            'eco_slug'        => 'marriott',
        ),
        'card_marriott_bonvoy_brilliant' => array(
            'rank'            => 9,
            'podium_slot'     => 0,
            'podium_eyebrow'  => 'Instant Marriott Platinum & 85k Night',
            'podium_headline' => 'Platinum Breakfast + $300 Dining Credit',
            'tier_badge'      => 'Best Luxury Marriott & Status',
            'tier_tone'       => 'premium',
            'est_value_num'   => 1450,
            'est_value_label' => '~$1,450+ Yr-1',
            'valuation_basis' => '100k Bonvoy pts (~$800) + $300 dining credits + Platinum breakfast/4pm checkout (~$350+)',
            'credits_num'     => 950,
            'credits_label'   => '$300/yr Dining ($25/mo) + Annual 85,000-pt Free Night (~$650+)',
            'net_fee_num'     => -300,
            'net_fee_label'   => '$350 after dining credit (beats fee w/ 85k Night)',
            'min_spend_num'   => 6000,
            'multipliers'     => 'Up to 21x Total at Marriott • Automatic Platinum Elite • Priority Pass Lounges • 25 Elite Night Credits',
            'sweet_spot'      => 'Redeem the 85k Free Night (top-off up to 100k pts) at St. Regis, Ritz-Carlton, or EDITION flagships',
            'value_verdict'   => 'The only card granting automatic Marriott Platinum Elite status (unlocking complimentary daily breakfast, club lounges, and 4pm late checkout) plus $300 in global restaurant credits and a massive 85k annual Free Night.',
            'tradeoff'        => '$300 dining credit distributes monthly ($25/mo), and the 85k Free Night arrives upon renewal after Year 1.',
            'categories'      => array( 'best-value', 'hotel-cards', 'lounges-status' ),
            'pf_currency'     => 'marriott',
            'pf_points'       => 100000,
            'eco_slug'        => 'marriott',
        ),
        'card_world_of_hyatt' => array(
            'rank'            => 10,
            'podium_slot'     => 0,
            'podium_eyebrow'  => '4 Hyatt Free Nights + Annual Keeper',
            'podium_headline' => '4 Cat 1–4 Free Nights ($0 Award Fees)',
            'tier_badge'      => 'Best $95 Hyatt Keeper Card',
            'tier_tone'       => 'winner',
            'est_value_num'   => 1000,
            'est_value_label' => '~$1,000+ (4 Nights)',
            'valuation_basis' => '4 Category 1–4 Hyatt Free Nights (~$250+/night with $0 resort fees on award stays)',
            'credits_num'     => 250,
            'credits_label'   => 'Annual Category 1–4 Anniversary Free Night (~$250+ value)',
            'net_fee_num'     => -155,
            'net_fee_label'   => '$95 Yr-1 • -$155/yr net Yr-2+ w/ Free Night',
            'min_spend_num'   => 5000,
            'multipliers'     => 'Up to 9x Total at Hyatt • 2x Dining, Flights, Transit & Gym • Automatic Discoverist • 5 Elite Night Credits/yr',
            'sweet_spot'      => 'Redeem Category 1–4 certificates at peak $300–$400/nt Hyatt Regency, Thompson & Centric hotels',
            'value_verdict'   => 'An effortless long-term keeper alongside Chase Sapphire: 4 Category 1–4 Hyatt nights in Year 1 plus an automatic Category 1–4 Free Night every anniversary that easily covers the $95 fee.',
            'tradeoff'        => 'Certificates cap at Category 4 (15k–18k/nt peak) and cannot be topped off with points for Category 5–8 resorts.',
            'categories'      => array( 'best-value', 'hotel-cards', 'lounges-status' ),
            'pf_currency'     => 'hyatt',
            'pf_points'       => 60000,
            'eco_slug'        => 'hyatt',
        ),
        'card_capital_one_venture_x' => array(
            'rank'            => 11,
            'podium_slot'     => 0,
            'podium_eyebrow'  => 'Positive-Carry 2x Lounge Card',
            'podium_headline' => '$300 Credit + 10k Miles Beat $395 Fee',
            'tier_badge'      => 'Best Simple 2x + Lounges',
            'tier_tone'       => 'winner',
            'est_value_num'   => 1350,
            'est_value_label' => '~$1,350+',
            'valuation_basis' => '75,000 Capital One miles valued at ~1.8¢/pt via Aeroplan, Flying Blue, Virgin & JAL',
            'credits_num'     => 400,
            'credits_label'   => '$300 Capital One Travel credit + 10,000 anniversary miles (~$100+)',
            'net_fee_num'     => -5,
            'net_fee_label'   => '-$5/yr net w/ $300 credit + 10k miles',
            'min_spend_num'   => 4000,
            'multipliers'     => 'Flat 2x Miles on Everything • 10x Portal Hotels/Cars • 5x Portal Flights • Capital One & Priority Pass Lounges',
            'sweet_spot'      => '1:1 Air Canada Aeroplan, Flying Blue, British Airways, Virgin Atlantic & JAL Mileage Bank (2:1.5)',
            'value_verdict'   => 'The easiest premium lounge card to justify on math alone: one $300 portal booking plus 10,000 annual anniversary miles completely neutralize the $395 fee while earning 2x everywhere.',
            'tradeoff'        => 'No domestic U.S. mainline airline or World of Hyatt/Marriott 1:1 transfer partner—pair with Chase or Bilt for Hyatt.',
            'categories'      => array( 'best-value', 'transferable', 'lounges-status' ),
            'pf_currency'     => 'capital_one',
            'pf_points'       => 75000,
            'eco_slug'        => 'capital_one',
        ),
        'card_amex_gold' => array(
            'rank'            => 12,
            'podium_slot'     => 0,
            'podium_eyebrow'  => 'Best Food & Grocery Earner',
            'podium_headline' => '4x Dining & U.S. Supermarkets',
            'tier_badge'      => 'Best 4x Dining & Groceries',
            'tier_tone'       => 'strong',
            'est_value_num'   => 1800,
            'est_value_label' => 'Up to ~$1,800',
            'valuation_basis' => 'Up to 100k MR pts at ~1.8¢/pt via Aeroplan, Flying Blue, ANA & Virgin (offers vary)',
            'credits_num'     => 325,
            'credits_label'   => 'Annual Dining, Resy & Uber Cash Credits (enrollment req.)',
            'net_fee_num'     => 85,
            'net_fee_label'   => '~$0–$105/yr if food credits used',
            'min_spend_num'   => 8000,
            'multipliers'     => '4x Worldwide Restaurants • 4x U.S. Supermarkets (to annual cap) • 3x Direct Flights',
            'sweet_spot'      => '1:1 Air Canada Aeroplan, Air France-KLM Flying Blue, ANA Mileage Club & Virgin Atlantic',
            'value_verdict'   => 'The highest-earning everyday card for foodies and families—4x points on both restaurants worldwide and U.S. supermarkets piles up transferable Amex points fast.',
            'tradeoff'        => 'Requires utilizing monthly/semi-annual Uber, Resy, and dining credits to offset the $325 annual fee.',
            'categories'      => array( 'best-value', 'transferable', 'dining-everyday' ),
            'pf_currency'     => 'amex',
            'pf_points'       => 100000,
            'eco_slug'        => 'amex',
        ),
        'card_amex_platinum' => array(
            'rank'            => 13,
            'podium_slot'     => 0,
            'podium_eyebrow'  => 'Biggest Bonus Ceiling & Lounges',
            'podium_headline' => 'Up to 175k Pts + Centurion Lounges',
            'tier_badge'      => 'Largest Bonus & Lounge Network',
            'tier_tone'       => 'premium',
            'est_value_num'   => 3150,
            'est_value_label' => 'Up to ~$3,150',
            'valuation_basis' => 'Up to 175k MR pts at ~1.8¢/pt via international airline partners (offers vary)',
            'credits_num'     => 600,
            'credits_label'   => 'Hotel, Airline Fee & Uber Cash Statement Credits',
            'net_fee_num'     => 295,
            'net_fee_label'   => '~$295/yr after core travel credits',
            'min_spend_num'   => 8000,
            'multipliers'     => '5x Direct Flights • Centurion & Delta Sky Club Lounges • Fine Hotels + Resorts® • Dual Gold Status',
            'sweet_spot'      => 'FHR guaranteed 4pm checkout + daily breakfast + $100 credit & 1:1 ANA/Aeroplan/Flying Blue flights',
            'value_verdict'   => 'Unlocks the highest welcome-offer ceiling in travel rewards alongside Centurion Lounges, Fine Hotels + Resorts® VIP perks, and instant Marriott + Hilton Gold status.',
            'tradeoff'        => 'High $895 upfront fee and 1x earning on everyday purchases—pair with Amex Gold for daily spend.',
            'categories'      => array( 'transferable', 'lounges-status' ),
            'pf_currency'     => 'amex',
            'pf_points'       => 175000,
            'eco_slug'        => 'amex',
        ),
        'card_ihg_one_rewards_premier' => array(
            'rank'            => 14,
            'podium_slot'     => 0,
            'podium_eyebrow'  => 'IHG 4th Night Free + 50k Night',
            'podium_headline' => '140k Bonus + 4th Award Night Free',
            'tier_badge'      => 'Best IHG 4th-Night-Free Card',
            'tier_tone'       => 'winner',
            'est_value_num'   => 840,
            'est_value_label' => '~$840+',
            'valuation_basis' => '140,000 IHG pts valued at ~0.6¢/pt when stacked with cardmember 4th-Night-Free awards',
            'credits_num'     => 250,
            'credits_label'   => 'Annual 50,000-pt Anniversary Free Night (~$250+ value)',
            'net_fee_num'     => -100,
            'net_fee_label'   => '$150 Yr-1 • -$100/yr net Yr-2+ w/ 50k Night',
            'min_spend_num'   => 3000,
            'multipliers'     => 'Up to 24x Total at IHG • 4th Night Free on Award Stays • Automatic Platinum Elite • Global Entry/PreCheck',
            'sweet_spot'      => 'Book 4-night InterContinental, Kimpton & Regent stays on points and pay 0 points for every 4th night',
            'value_verdict'   => 'Essential for IHG redemptions: getting every 4th award night free automatically boosts your points value by 25%, while the annual 50k Anniversary Free Night easily outweighs the $150 fee.',
            'tradeoff'        => 'IHG points rarely make sense to transfer from Chase (buy or earn directly on IHG stays/bonuses instead).',
            'categories'      => array( 'best-value', 'hotel-cards', 'lounges-status' ),
            'pf_currency'     => 'ihg',
            'pf_points'       => 140000,
            'eco_slug'        => 'ihg',
        ),
        'card_citi_strata_premier' => array(
            'rank'            => 15,
            'podium_slot'     => 0,
            'podium_eyebrow'  => 'AAdvantage Transfers + Broad 3x',
            'podium_headline' => '1:1 AAdvantage & 3x Five Categories',
            'tier_badge'      => 'Best $95 AAdvantage & 3x Card',
            'tier_tone'       => 'strong',
            'est_value_num'   => 1080,
            'est_value_label' => '~$1,080+',
            'valuation_basis' => '60,000 ThankYou® pts valued at ~1.8¢/pt via American Airlines AAdvantage, Flying Blue & Virgin',
            'credits_num'     => 100,
            'credits_label'   => '$100 off a $500+ Citi Travel hotel stay annually',
            'net_fee_num'     => -5,
            'net_fee_label'   => '-$5/yr net if $100 hotel benefit used',
            'min_spend_num'   => 4000,
            'multipliers'     => '3x Flights, Hotels, Restaurants, Supermarkets & Gas/EV • 10x Citi Travel Portal',
            'sweet_spot'      => '1:1 American Airlines AAdvantage, Virgin Atlantic & Flying Blue • 1:2 Choice Privileges',
            'value_verdict'   => 'Standout $95 workhorse covering five major everyday 3x categories (including supermarkets and gas) plus rare 1:1 bank-point transfers into American Airlines AAdvantage.',
            'tradeoff'        => '$100 hotel savings benefit requires a single $500+ portal stay (less flexible than Chase’s $100 hotel credit).',
            'categories'      => array( 'best-value', 'transferable', 'dining-everyday' ),
            'pf_currency'     => 'citi',
            'pf_points'       => 60000,
            'eco_slug'        => 'citi',
        ),
        'card_marriott_bonvoy_bevy' => array(
            'rank'            => 16,
            'podium_slot'     => 0,
            'podium_eyebrow'  => '150k Marriott Bonus + Gold Status',
            'podium_headline' => 'Big 150k Welcome Bonus + 4x Dining',
            'tier_badge'      => '150k Marriott Bonus + Gold',
            'tier_tone'       => 'strong',
            'est_value_num'   => 1200,
            'est_value_label' => '~$1,200+ Yr-1',
            'valuation_basis' => '150,000 Marriott Bonvoy® pts valued at ~0.8¢/pt across 5th-Night-Free resort awards',
            'credits_num'     => 0,
            'credits_label'   => '50,000-pt Free Night Award unlocked at $15k/yr spend',
            'net_fee_num'     => 250,
            'net_fee_label'   => '$250/yr (no automatic statement credit)',
            'min_spend_num'   => 5000,
            'multipliers'     => 'Up to 18.5x Total at Marriott • 4x Worldwide Restaurants & U.S. Supermarkets (to $15k/yr) • Automatic Gold Elite',
            'sweet_spot'      => 'Combine 150k bonus points with Marriott’s 5th-Night-Free benefit on 5-night resort redemptions',
            'value_verdict'   => 'Strong Year-1 point-accumulation play when targeting a specific 5-night Marriott resort redemption, pairing a 150,000-point bonus with automatic Gold Elite status.',
            'tradeoff'        => 'Unlike Boundless ($95) and Brilliant ($650), Bevy includes no automatic anniversary Free Night unless you spend $15,000/yr.',
            'categories'      => array( 'hotel-cards', 'lounges-status', 'dining-everyday' ),
            'pf_currency'     => 'marriott',
            'pf_points'       => 150000,
            'eco_slug'        => 'marriott',
        ),
        'card_marriott_bonvoy_bold' => array(
            'rank'            => 17,
            'podium_slot'     => 0,
            'podium_eyebrow'  => '$0-Fee Marriott Starter',
            'podium_headline' => '45k Marriott Bonus on $1,000 Spend',
            'tier_badge'      => '$0-Fee Marriott Starter',
            'tier_tone'       => 'strong',
            'est_value_num'   => 360,
            'est_value_label' => '~$360+',
            'valuation_basis' => '45,000 Marriott Bonvoy® pts valued at ~0.8¢/pt with $0 annual fee',
            'credits_num'     => 0,
            'credits_label'   => '$0 annual fee + $0 foreign transaction fees',
            'net_fee_num'     => 0,
            'net_fee_label'   => '$0/yr forever',
            'min_spend_num'   => 1000,
            'multipliers'     => 'Up to 14x Total at Marriott • Automatic Silver Elite • 5 Elite Night Credits/yr • $0 Foreign Fees',
            'sweet_spot'      => 'Top up your Marriott Bonvoy balance for 5th-Night-Free stays with zero annual holding cost',
            'value_verdict'   => 'Clean $0-fee entry into Marriott Bonvoy requiring just $1,000 in 3-month spend—great if you want extra Bonvoy points and 5 elite night credits without committing to an annual fee.',
            'tradeoff'        => 'If you stay at Marriott even once a year, Boundless ($95) delivers nearly 3x the Year-1 value plus an annual 35k Free Night.',
            'categories'      => array( 'hotel-cards', 'no-fee' ),
            'pf_currency'     => 'marriott',
            'pf_points'       => 45000,
            'eco_slug'        => 'marriott',
        ),
        'card_chase_freedom_unlimited' => array(
            'rank'            => 18,
            'podium_slot'     => 0,
            'podium_eyebrow'  => '40% Return on $500 Spend',
            'podium_headline' => '$0-Fee 1.5x Catch-All Companion',
            'tier_badge'      => '40% Return on $500 Spend',
            'tier_tone'       => 'strong',
            'est_value_num'   => 360,
            'est_value_label' => '$200 (~$360 w/ Sapphire)',
            'valuation_basis' => '$200 cash back alone, or 20,000 Ultimate Rewards pts (~$360) when pooled with Sapphire',
            'credits_num'     => 0,
            'credits_label'   => '$0 annual fee forever',
            'net_fee_num'     => 0,
            'net_fee_label'   => '$0/yr forever',
            'min_spend_num'   => 500,
            'multipliers'     => '3% Dining & Drugstores • 1.5% Catch-All on Every Non-Bonus Purchase',
            'sweet_spot'      => 'Combine points instantly into Chase Sapphire Preferred® or Reserve® for airline & Hyatt transfers',
            'value_verdict'   => 'Effortless $200 bonus on just $500 spend (a 40% return) and upgrades all your 1x everyday bills to 1.5x Ultimate Rewards when paired with a Sapphire card.',
            'tradeoff'        => 'Earns cash back standalone—requires a Chase Sapphire card to transfer points to airlines or Hyatt.',
            'categories'      => array( 'no-fee', 'dining-everyday' ),
            'pf_currency'     => 'chase',
            'pf_points'       => 50000,
            'eco_slug'        => 'chase',
        ),
        'card_chase_freedom_flex' => array(
            'rank'            => 19,
            'podium_slot'     => 0,
            'podium_eyebrow'  => '5x Quarterly Multiplier',
            'podium_headline' => '$0-Fee 5% Category Booster',
            'tier_badge'      => 'Best $0-Fee 5x Booster',
            'tier_tone'       => 'strong',
            'est_value_num'   => 360,
            'est_value_label' => '$200 (~$360 w/ Sapphire)',
            'valuation_basis' => '$200 cash back alone, or 20,000 Ultimate Rewards pts (~$360) when pooled with Sapphire',
            'credits_num'     => 0,
            'credits_label'   => '$0 annual fee forever',
            'net_fee_num'     => 0,
            'net_fee_label'   => '$0/yr forever',
            'min_spend_num'   => 500,
            'multipliers'     => '5% Rotating Quarterly Categories (to $1,500/qtr) • 3% Dining & Drugstores',
            'sweet_spot'      => 'Earn up to 7,500 bonus pts/quarter on 5x categories and pool into Sapphire for Hyatt & flight awards',
            'value_verdict'   => 'Zero annual fee, $200 back on $500 spend, and 5x rotating bonus categories—the ideal third card to complete a high-earning $95 Chase Trifecta.',
            'tradeoff'        => 'Requires 1-click quarterly category activation and a Sapphire card to unlock travel partner transfers.',
            'categories'      => array( 'no-fee', 'dining-everyday' ),
            'pf_currency'     => 'chase',
            'pf_points'       => 50000,
            'eco_slug'        => 'chase',
        ),
    );

    if ( isset( $profiles[ $sid ] ) ) {
        return $profiles[ $sid ];
    }

    return array(
        'rank'            => 99,
        'podium_slot'     => 0,
        'podium_eyebrow'  => 'Verified Travel Card',
        'podium_headline' => 'Curated Points Pick',
        'tier_badge'      => $fee_n === 0 ? '$0-Fee Pick' : 'Verified Offer',
        'tier_tone'       => 'strong',
        'est_value_num'   => 500,
        'est_value_label' => 'See Offer',
        'valuation_basis' => 'Evaluated using Fun-na conservative transfer-partner cents-per-point baselines',
        'credits_num'     => 0,
        'credits_label'   => $fee_n === 0 ? '$0 annual fee' : 'See issuer perks & credits',
        'net_fee_num'     => $fee_n,
        'net_fee_label'   => '$' . number_format( $fee_n ) . '/yr',
        'min_spend_num'   => 3000,
        'multipliers'     => 'Bonus travel & dining rewards',
        'sweet_spot'      => 'High-value hotel & airline award redemptions',
        'value_verdict'   => 'Curated by the Fun-na editorial desk for strong points-earning potential and redemption flexibility.',
        'tradeoff'        => 'Compare annual fee against your annual travel and dining spend.',
        'categories'      => $fee_n === 0 ? array( 'no-fee' ) : array( 'transferable' ),
        'pf_currency'     => 'chase',
        'pf_points'       => 75000,
        'eco_slug'        => 'other',
    );
}

/**
 * PHASE 3: SEO META, OPEN GRAPH & JSON-LD STRUCTURED DATA
 */
function funna_seo_plugin_active() {
    return defined('WPSEO_VERSION') || defined('RANK_MATH_VERSION') || defined('AIOSEO_VERSION') || defined('SEOPRESS_VERSION');
}

function funna_seo_clean_text($text, $max_chars = 158) {
    $text = html_entity_decode(wp_strip_all_tags((string) $text, true), ENT_QUOTES, 'UTF-8');
    $text = trim(preg_replace('/\s+/', ' ', $text));
    if ($text === '') {
        return '';
    }
    $len = function_exists('mb_strlen') ? mb_strlen($text, 'UTF-8') : strlen($text);
    if ($len <= $max_chars) {
        return $text;
    }
    $cut = function_exists('mb_substr') ? mb_substr($text, 0, $max_chars - 1, 'UTF-8') : substr($text, 0, $max_chars - 1);
    $last_space = strrpos($cut, ' ');
    if ($last_space !== false && $last_space >= 95) {
        $cut = substr($cut, 0, $last_space);
    }
    return rtrim($cut, " \t\n\r\0\x0B.,;:-–—") . '…';
}

function funna_seo_description_for($post_id) {
    $pid  = (int) $post_id;
    $desc = trim((string) get_post_meta($pid, 'seo_meta_description', true));

    if ($desc === '') {
        foreach (array('content_intro_vibe', 'content_review', 'vibe', 'highlight_perk', 'award_sweet_spot_notes', 'insider_tips', 'hotel_points_sweet_spots', 'know_before_you_go') as $key) {
            $val = get_post_meta($pid, $key, true);
            if (!empty($val) && is_string($val) && trim($val) !== '') {
                $desc = $val;
                break;
            }
        }
    }

    if ($desc === '') {
        $raw_exc = (string) get_post_field('post_excerpt', $pid);
        if (trim($raw_exc) !== '') {
            $desc = $raw_exc;
        } else {
            $raw_cnt = (string) get_post_field('post_content', $pid);
            if (trim($raw_cnt) !== '') {
                $desc = $raw_cnt;
            } elseif (has_excerpt($pid)) {
                $desc = get_the_excerpt($pid);
            }
        }
    }

    // Deterministic unique fallback per CPT if all narrative fields are blank
    if (trim($desc) === '') {
        $pt    = get_post_type($pid);
        $title = html_entity_decode(wp_strip_all_tags(get_the_title($pid)), ENT_QUOTES, 'UTF-8');
        $geo   = funna_get_post_geo_meta($pid);
        $loc   = trim(implode(', ', array_filter(array($geo['destination_name'], $geo['country']))));
        if ($pt === 'accommodations') {
            $loy = funna_format_slug((string) get_post_meta($pid, 'loyalty_program_slug', true));
            $pts = get_post_meta($pid, 'points_cost_low', true);
            $pts_bit = (is_numeric($pts) && (float) $pts > 0) ? ' from ' . number_format((float) $pts) . ' points/night' : '';
            $desc = "{$title}" . ($loc !== '' ? " in {$loc}" : '') . ': award pricing' . $pts_bit . ($loy !== '' ? " ({$loy})" : '') . ', cash rates, elite perks, and room tips.';
        } elseif ($pt === 'dining') {
            $price = trim((string) get_post_meta($pid, 'price_tier', true));
            $desc  = "{$title}" . ($loc !== '' ? " in {$loc}" : '') . ($price !== '' ? " ({$price})" : '') . ': signature dishes, neighborhood vibe, and reservation tips on Fun-na Travel.';
        } elseif ($pt === 'activities') {
            $dur  = get_post_meta($pid, 'duration_hours', true);
            $dbit = (is_numeric($dur) && (float) $dur > 0) ? " ({$dur} hrs)" : '';
            $desc = "{$title}" . ($loc !== '' ? " in {$loc}" : '') . "{$dbit}: insider booking tips, cost breakdown, family readiness, and nearby dining.";
        } elseif ($pt === 'destinations') {
            $desc = "{$title} points & travel guide: best award hotels, transfer partner sweet spots, Michelin dining, curated activities, and interactive map.";
        } elseif ($pt === 'credit_cards') {
            $bonus = trim((string) get_post_meta($pid, 'current_bonus', true));
            $eco   = trim((string) get_post_meta($pid, 'points_ecosystem', true));
            $desc  = "{$title} review: " . ($bonus !== '' ? "{$bonus}, " : '') . ($eco !== '' ? "{$eco} transfer partners, " : '') . 'annual fee math, and top award sweet spots.';
        } elseif ($pt === 'flight_routes') {
            $partners = get_post_meta($pid, 'best_points_to_use', true);
            $p_str    = (is_array($partners) && !empty($partners)) ? implode(', ', array_slice($partners, 0, 3)) : 'transferable bank points';
            $desc     = "{$title}: nonstop & 1-stop flight times, best 1:1 transfer partners ({$p_str}), and award booking tips on Fun-na Travel.";
        } else {
            $desc = "{$title} — data-driven points strategy, award redemptions, and curated travel recommendations from Fun-na Travel.";
        }
    }

    return funna_seo_clean_text($desc, 158);
}

function funna_seo_num($val) {
    return (is_numeric($val) && $val !== '') ? (float) $val : null;
}

function funna_seo_geo($post_id) {
    $lat = funna_seo_num(get_post_meta($post_id, 'latitude', true));
    $lng = funna_seo_num(get_post_meta($post_id, 'longitude', true));
    if ($lat === null || $lng === null) {
        return null;
    }
    return array('@type' => 'GeoCoordinates', 'latitude' => $lat, 'longitude' => $lng);
}

function funna_seo_breadcrumb($archive_label, $post_type, $post_id) {
    $trail = funna_get_geo_breadcrumb_items($post_id, $archive_label, $post_type);
    $trail[] = array(
        'name' => wp_strip_all_tags(get_the_title($post_id)),
        'url'  => get_permalink($post_id),
    );
    $elements = array();
    $pos = 1;
    foreach ($trail as $step) {
        if (empty($step['name']) || empty($step['url'])) {
            continue;
        }
        $elements[] = array(
            '@type'    => 'ListItem',
            'position' => $pos++,
            'name'     => $step['name'],
            'item'     => $step['url'],
        );
    }
    return array(
        '@type'           => 'BreadcrumbList',
        '@id'             => get_permalink($post_id) . '#breadcrumb',
        'itemListElement' => $elements,
    );
}

function funna_seo_faq_node($post_id) {
    $items = funna_get_faq_items($post_id);
    if (empty($items)) {
        return null;
    }
    $entities = array();
    foreach ($items as $item) {
        $entities[] = array(
            '@type'          => 'Question',
            'name'           => $item['q'],
            'acceptedAnswer' => array('@type' => 'Answer', 'text' => $item['a']),
        );
    }
    return array('@type' => 'FAQPage', '@id' => get_permalink($post_id) . '#faq', 'mainEntity' => $entities);
}

function funna_seo_strip_empty($node) {
    foreach ($node as $k => $v) {
        if ($v === null || $v === '' || (is_array($v) && empty($v))) {
            unset($node[$k]);
        }
    }
    return $node;
}

function funna_build_schema_graph() {
    $site_url  = 'https://fun-na.com';
    $graph     = array();

    $is_virtual_route = ( function_exists( 'funna_is_points_finder' ) && funna_is_points_finder() )
        || ( function_exists( 'funna_is_transfer_partners' ) && funna_is_transfer_partners() )
        || ( function_exists( 'funna_is_elite_status_perks' ) && funna_is_elite_status_perks() )
        || ( function_exists( 'funna_is_compare' ) && funna_is_compare() )
        || ( function_exists( 'funna_is_privacy_policy' ) && funna_is_privacy_policy() )
        || ( function_exists( 'funna_is_terms_of_service' ) && funna_is_terms_of_service() )
        || ( function_exists( 'funna_is_advertising_policy' ) && funna_is_advertising_policy() );

    if (is_front_page() && !$is_virtual_route) {
        $graph[] = array(
            '@type'        => 'Organization',
            '@id'          => $site_url . '/#organization',
            'name'         => 'Fun-na Travel',
            'url'          => $site_url,
            'email'        => 'travel@fun-na.com',
            'logo'         => get_template_directory_uri() . '/images/fun-na logo.png',
            'contactPoint' => array(
                '@type'       => 'ContactPoint',
                'email'       => 'travel@fun-na.com',
                'contactType' => 'customer support',
            ),
        );
        $graph[] = array(
            '@type'     => 'WebSite',
            '@id'       => $site_url . '/#website',
            'name'      => 'Fun-na Travel',
            'url'       => $site_url,
            'publisher' => array('@id' => $site_url . '/#organization'),
        );
        return $graph;
    }

    if (is_tax(array('geo_region', 'destination_type', 'travel_style', 'activity_type'))) {
        $term = get_queried_object();
        if ($term && !is_wp_error($term)) {
            $term_link = get_term_link($term);
            if (!is_wp_error($term_link)) {
                $elements = array(
                    array('@type' => 'ListItem', 'position' => 1, 'name' => 'Home', 'item' => home_url('/')),
                );
                $pos = 2;
                if ($term->taxonomy === 'geo_region') {
                    $elements[] = array('@type' => 'ListItem', 'position' => $pos++, 'name' => 'Destinations', 'item' => get_post_type_archive_link('destinations'));
                    $anc_ids = array_reverse(get_ancestors($term->term_id, 'geo_region', 'taxonomy'));
                    foreach ($anc_ids as $aid) {
                        $at = get_term($aid, 'geo_region');
                        if ($at && !is_wp_error($at)) {
                            $alink = get_term_link($at, 'geo_region');
                            if (!is_wp_error($alink)) {
                                $elements[] = array('@type' => 'ListItem', 'position' => $pos++, 'name' => $at->name, 'item' => $alink);
                            }
                        }
                    }
                } elseif ($term->taxonomy === 'activity_type') {
                    $elements[] = array('@type' => 'ListItem', 'position' => $pos++, 'name' => 'Activities', 'item' => get_post_type_archive_link('activities'));
                } else {
                    $elements[] = array('@type' => 'ListItem', 'position' => $pos++, 'name' => 'Destinations', 'item' => get_post_type_archive_link('destinations'));
                }
                $elements[] = array('@type' => 'ListItem', 'position' => $pos, 'name' => $term->name, 'item' => $term_link);

                $tax_cpts = ($term->taxonomy === 'activity_type')
                    ? array('activities')
                    : (($term->taxonomy === 'travel_style') ? array('destinations', 'accommodations') : array('destinations', 'accommodations', 'dining', 'activities'));
                $tq = new WP_Query(array(
                    'post_type'      => $tax_cpts,
                    'post_status'    => 'publish',
                    'posts_per_page' => 24,
                    'no_found_rows'  => true,
                    'tax_query'      => array(
                        array(
                            'taxonomy' => $term->taxonomy,
                            'field'    => 'term_id',
                            'terms'    => $term->term_id,
                        ),
                    ),
                ));
                $list_items = array();
                $lipos      = 1;
                foreach ($tq->posts as $tp) {
                    $list_items[] = array(
                        '@type'    => 'ListItem',
                        'position' => $lipos++,
                        'name'     => wp_strip_all_tags(get_the_title($tp->ID)),
                        'url'      => get_permalink($tp->ID),
                    );
                }

                $col_name = $term->name . ' Guides – Fun-na Travel';
                $col_desc = !empty($term->description)
                    ? funna_seo_clean_text($term->description, 158)
                    : funna_seo_clean_text('Curated ' . $term->name . ' travel guides, ranked Cents-Per-Point hotel redemptions, and experiences on Fun-na Travel.', 158);
                if ($term->taxonomy === 'travel_style' && function_exists('funna_get_travel_style_meta')) {
                    $tm_meta  = funna_get_travel_style_meta($term->slug, $term->name, $term->description);
                    $col_name = $tm_meta['headline'] . ' – Fun-na Travel';
                    $col_desc = $tm_meta['seo_desc'];
                } elseif ($term->taxonomy === 'activity_type' && function_exists('funna_get_activity_type_meta')) {
                    $am_meta  = funna_get_activity_type_meta($term->slug, $term->name, $term->description);
                    $col_name = $am_meta['headline'] . ' – Fun-na Travel';
                    $col_desc = $am_meta['seo_desc'];
                }

                $col_node = array(
                    '@type'       => 'CollectionPage',
                    '@id'         => $term_link . '#collection',
                    'url'         => $term_link,
                    'name'        => $col_name,
                    'description' => $col_desc,
                    'isPartOf'    => array('@id' => $site_url . '/#website'),
                    'breadcrumb'  => array('@id' => $term_link . '#breadcrumb'),
                );
                if (!empty($list_items)) {
                    $col_node['mainEntity'] = array('@id' => $term_link . '#itemlist');
                }
                $graph[] = $col_node;

                if (!empty($list_items)) {
                    $graph[] = array(
                        '@type'           => 'ItemList',
                        '@id'             => $term_link . '#itemlist',
                        'name'            => $term->name,
                        'numberOfItems'   => count($list_items),
                        'itemListElement' => $list_items,
                    );
                }

                $graph[] = array(
                    '@type'           => 'BreadcrumbList',
                    '@id'             => $term_link . '#breadcrumb',
                    'itemListElement' => $elements,
                );
            }
        }
        return $graph;
    }

    if (!is_singular()) {
        return $graph;
    }

    $pid   = get_queried_object_id();
    $ptype = get_post_type($pid);
    $name  = wp_strip_all_tags(get_the_title($pid));
    $url   = get_permalink($pid);
    $image = get_post_meta($pid, 'hero_image_url', true);
    $desc  = funna_seo_description_for($pid);
    $geo   = funna_seo_geo($pid);

    if ($ptype === 'accommodations') {
        $cash_low  = funna_seo_num(get_post_meta($pid, 'cash_rate_low', true));
        $cash_high = funna_seo_num(get_post_meta($pid, 'cash_rate_high', true));
        $price_range = null;
        if ($cash_low !== null) {
            $price_range = '$' . number_format($cash_low);
            if ($cash_high !== null && $cash_high > $cash_low) {
                $price_range .= '–$' . number_format($cash_high);
            }
        }

        $amenities = array();
        $highlights = get_post_meta($pid, 'amenity_highlights', true);
        if (is_array($highlights)) {
            foreach ($highlights as $h) {
                $h = trim((string) $h);
                if ($h !== '') {
                    $amenities[] = array('@type' => 'LocationFeatureSpecification', 'name' => $h, 'value' => true);
                }
            }
        }
        $flag_map = array(
            'has_dedicated_spa'           => 'Spa',
            'kids_club_available'         => 'Kids Club',
            'has_club_lounge'             => 'Club Lounge',
            'has_zero_entry_pool'         => 'Zero-Entry Pool',
            'has_connecting_rooms'        => 'Connecting Rooms',
            'waives_resort_fees_on_award' => 'Resort Fees Waived on Award Stays',
        );
        foreach ($flag_map as $key => $label) {
            if (funna_meta_bool($pid, $key)) {
                $amenities[] = array('@type' => 'LocationFeatureSpecification', 'name' => $label, 'value' => true);
            }
        }

        $graph[] = funna_seo_strip_empty(array(
            '@type'          => 'Hotel',
            '@id'            => $url . '#hotel',
            'name'           => $name,
            'description'    => $desc,
            'url'            => $url,
            'image'          => $image ?: null,
            'address'        => funna_seo_strip_empty(array(
                '@type'           => 'PostalAddress',
                'streetAddress'   => get_post_meta($pid, 'street_address', true),
                'addressLocality' => get_post_meta($pid, 'city', true),
                'addressCountry'  => get_post_meta($pid, 'country_code', true),
            )),
            'geo'            => $geo,
            'priceRange'     => $price_range,
            'amenityFeature' => $amenities,
        ));
        $faq = funna_seo_faq_node($pid);
        if ($faq) {
            $graph[] = $faq;
        }
        $graph[] = funna_seo_breadcrumb('Stays', 'accommodations', $pid);
    } elseif ($ptype === 'dining') {
        $cuisines = get_post_meta($pid, 'cuisine_type', true);
        $graph[] = funna_seo_strip_empty(array(
            '@type'               => 'Restaurant',
            '@id'                 => $url . '#restaurant',
            'name'                => $name,
            'description'         => $desc,
            'url'                 => $url,
            'image'               => $image ?: null,
            'address'             => funna_seo_strip_empty(array(
                '@type'           => 'PostalAddress',
                'streetAddress'   => get_post_meta($pid, 'street_address', true),
                'addressLocality' => get_post_meta($pid, 'city', true),
            )),
            'geo'                 => $geo,
            'priceRange'          => get_post_meta($pid, 'price_tier', true),
            'servesCuisine'       => is_array($cuisines) ? array_values(array_filter(array_map('strval', $cuisines))) : null,
            'acceptsReservations' => funna_meta_bool($pid, 'reservation_required'),
        ));
        $graph[] = funna_seo_breadcrumb('Dining', 'dining', $pid);
    } elseif ($ptype === 'destinations') {
        $graph[] = funna_seo_strip_empty(array(
            '@type'       => 'TouristDestination',
            '@id'         => $url . '#destination',
            'name'        => $name,
            'description' => $desc,
            'url'         => $url,
            'image'       => $image ?: null,
            'geo'         => $geo,
        ));
        $faq = funna_seo_faq_node($pid);
        if ($faq) {
            $graph[] = $faq;
        }
        $graph[] = funna_seo_breadcrumb('Destinations', 'destinations', $pid);
    } elseif ($ptype === 'activities') {
        $graph[] = funna_seo_strip_empty(array(
            '@type'       => 'TouristAttraction',
            '@id'         => $url . '#attraction',
            'name'        => $name,
            'description' => $desc,
            'url'         => $url,
            'image'       => $image ?: null,
            'address'     => funna_seo_strip_empty(array(
                '@type'           => 'PostalAddress',
                'streetAddress'   => get_post_meta($pid, 'street_address', true),
                'addressLocality' => get_post_meta($pid, 'city', true),
            )),
            'geo'         => $geo,
        ));
        $graph[] = funna_seo_breadcrumb('Activities', 'activities', $pid);
    }

    return $graph;
}

function funna_output_seo_and_schema() {
    if (is_admin() || is_feed()) {
        return;
    }

    $json_flags      = JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE;
    $default_image   = 'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1600&q=80';
    $site_name       = 'Fun-na Travel';
    $archive_copy    = array(
        'destinations'   => 'Explore data-driven travel guides with award hotel sweet spots, interactive maps, Michelin dining, and curated activities across top global destinations.',
        'accommodations' => 'Compare points-bookable luxury resorts, family suites, and boutique stays with nightly points ranges, cash rates, and real cents-per-point value.',
        'dining'         => 'Discover Michelin-starred restaurants, Bib Gourmand gems, and local favorites with must-order dishes, neighborhoods, and reservation tips.',
        'activities'     => 'Plan smarter trip days with curated tours, museums, and outdoor experiences featuring duration, family readiness, cost estimates, and nearby dining.',
        'credit_cards'   => 'Compare verified travel and hotel credit card offers ranked by real Year-1 points value, net effective annual fees after credits, $0-fee picks, and airline & Hyatt sweet spots.',
        'flight_routes'  => 'Browse verified airline award flight guides across major US hubs with nonstop durations, cabin sweet spots, and deterministic 1:1 bank transfer partners.',
    );

    $title = wp_get_document_title();
    $desc  = 'Fun-na Travel: data-driven points strategy, luxury award stays, and family-friendly travel guides.';
    $image = $default_image;
    $url   = home_url(add_query_arg(array(), $GLOBALS['wp']->request ? '/' . $GLOBALS['wp']->request . '/' : '/'));
    $type  = 'website';

    if (funna_is_points_finder()) {
        $title = 'Points Finder: Where Can My Points Take Me? – ' . $site_name;
        $desc  = 'Reverse-search 350+ points-bookable luxury stays and award flight routes by your points currency, balance, stay length, and home airport.';
        $url   = home_url('/points-finder/');
        $type  = 'website';
    } elseif (function_exists('funna_is_transfer_partners') && funna_is_transfer_partners()) {
        $title = 'Credit Card Transfer Partners Matrix – ' . $site_name;
        $desc  = 'Compare Chase, Amex, Bilt, Capital One, and Citi hotel and airline transfer ratios, speeds, and sweet spots across bookable stays and routes.';
        $url   = home_url('/transfer-partners/');
        $type  = 'website';
    } elseif (function_exists('funna_is_elite_status_perks') && funna_is_elite_status_perks()) {
        $title = 'Hotel Elite Status & Credit Card Perks Guide – ' . $site_name;
        $desc  = 'Unlock free hotel breakfast, suite upgrades, 5th-night-free awards, and waived resort fees across Hyatt, Hilton, Marriott, and IHG stays.';
        $url   = home_url('/elite-status-perks/');
        $type  = 'website';
    } elseif (function_exists('funna_is_compare') && funna_is_compare()) {
        $title = 'Compare Points & Luxury Stays Head-to-Head – ' . $site_name;
        $desc  = 'Compare luxury points resorts and boutique hotels side-by-side by nightly points, cash rates, waived resort fees, cents-per-point value, and perks.';
        $url   = home_url('/compare/');
        $type  = 'website';
    } elseif (function_exists('funna_is_privacy_policy') && funna_is_privacy_policy()) {
        $title = 'Privacy Policy – ' . $site_name;
        $desc  = 'How Fun-na Travel handles GA4 analytics, edge caching, cookie-free localStorage trip shortlists, voluntary email itineraries, and affiliate redirects.';
        $url   = home_url('/privacy-policy/');
        $type  = 'website';
    } elseif (function_exists('funna_is_terms_of_service') && funna_is_terms_of_service()) {
        $title = 'Terms of Service – ' . $site_name;
        $desc  = 'Fun-na Travel Terms of Service covering informational points and award estimates, transfer-ratio and visa verification, photo credits, and liability.';
        $url   = home_url('/terms-of-service/');
        $type  = 'website';
    } elseif (function_exists('funna_is_advertising_policy') && funna_is_advertising_policy()) {
        $title = 'Advertising Policy & Cents-Per-Point Valuation Methodology – ' . $site_name;
        $desc  = 'Full advertiser disclosure, editorial independence standards, and our exact Cents-Per-Point (CPP) hotel and transfer-partner valuation formula.';
        $url   = home_url('/advertising-policy/');
        $type  = 'website';
    } elseif (is_singular()) {
        $pid       = get_queried_object_id();
        $seo_title = get_post_meta($pid, 'seo_meta_title', true);
        $title     = !empty($seo_title) ? wp_strip_all_tags($seo_title) : wp_strip_all_tags(get_the_title($pid)) . ' – ' . $site_name;
        $desc      = funna_seo_description_for($pid) ?: $desc;
        $hero      = get_post_meta($pid, 'hero_image_url', true);
        $image     = !empty($hero) ? $hero : $default_image;
        $url       = get_permalink($pid);
        $type      = is_front_page() ? 'website' : 'article';
    } elseif (is_tax(array('geo_region', 'destination_type', 'activity_type', 'travel_style'))) {
        $term = get_queried_object();
        if ($term && !is_wp_error($term)) {
            $term_link = get_term_link($term);
            if (!is_wp_error($term_link)) {
                $url = $term_link;
            }
            if ($term->taxonomy === 'travel_style' && function_exists('funna_get_travel_style_meta')) {
                $tm_meta = funna_get_travel_style_meta($term->slug, $term->name, $term->description);
                $title   = $tm_meta['headline'] . ' – ' . $site_name;
                $desc    = $tm_meta['seo_desc'];
                $image   = $tm_meta['hero_img'];
            } elseif ($term->taxonomy === 'activity_type' && function_exists('funna_get_activity_type_meta')) {
                $am_meta = funna_get_activity_type_meta($term->slug, $term->name, $term->description);
                $title   = $am_meta['headline'] . ' – ' . $site_name;
                $desc    = $am_meta['seo_desc'];
                $image   = $am_meta['hero_img'];
            } else {
                $title = $term->name . ' Travel & Points Guides – ' . $site_name;
                $desc  = !empty($term->description)
                    ? funna_seo_clean_text($term->description, 158)
                    : funna_seo_clean_text('Explore ' . $term->name . ' travel & points guides on Fun-na Travel: ranked Cents-Per-Point award stays, Michelin dining, curated activities, and flight sweet spots.', 158);
            }
        }
    } elseif (is_post_type_archive()) {
        $pt = get_query_var('post_type');
        $pt = is_array($pt) ? reset($pt) : $pt;
        if ($pt === 'credit_cards') {
            $title = 'Best Travel & Hotel Credit Card Offers: Real Points Value & Net-Fee Math – ' . $site_name;
        }
        if (isset($archive_copy[$pt])) {
            $desc = $archive_copy[$pt];
        }
        $url = get_post_type_archive_link($pt);
    } elseif (is_front_page() || is_home()) {
        $url = home_url('/');
    }

    if (!funna_seo_plugin_active()) {
        echo "\n<!-- Fun-na SEO -->\n";
        echo '<meta name="description" content="' . esc_attr($desc) . '">' . "\n";
        echo '<meta name="rating" content="general">' . "\n";
        echo '<meta name="classification" content="Travel, Hotels, Flights, Credit Card Points Strategy">' . "\n";
        echo '<link rel="canonical" href="' . esc_url($url) . '">' . "\n";
        echo '<meta property="og:site_name" content="' . esc_attr($site_name) . '">' . "\n";
        echo '<meta property="og:title" content="' . esc_attr($title) . '">' . "\n";
        echo '<meta property="og:description" content="' . esc_attr($desc) . '">' . "\n";
        echo '<meta property="og:image" content="' . esc_url($image) . '">' . "\n";
        echo '<meta property="og:url" content="' . esc_url($url) . '">' . "\n";
        echo '<meta property="og:type" content="' . esc_attr($type) . '">' . "\n";
        echo '<meta name="twitter:card" content="summary_large_image">' . "\n";
    }

    $graph = funna_build_schema_graph();
    if (!empty($graph) && !funna_seo_plugin_active()) {
        $payload = wp_json_encode(array('@context' => 'https://schema.org', '@graph' => $graph), $json_flags);
        if ($payload) {
            echo '<script type="application/ld+json">' . str_replace('</', '<\/', $payload) . '</script>' . "\n";
        }
    }
}
add_action('wp_head', 'funna_output_seo_and_schema', 5);

// WordPress already prints rel=canonical for singular posts; avoid duplicates.
remove_action('wp_head', 'rel_canonical');

// Keep wp-sitemap.xml 100% clean: exclude default empty/Hello-World 'post' type, redirecting/internal CPTs (credit_cards, airlines),
// default 'category'/'post_tag'/'post_format' taxonomies, default 'sample-page', and author user archives, while adding ISO 8601 <lastmod>.
add_filter('wp_sitemaps_post_types', function ($post_types) {
    unset($post_types['post'], $post_types['credit_cards'], $post_types['airlines']);
    return $post_types;
});

add_filter('wp_sitemaps_taxonomies', function ($taxonomies) {
    unset($taxonomies['category'], $taxonomies['post_tag'], $taxonomies['post_format']);
    return $taxonomies;
});

add_filter('wp_sitemaps_add_provider', function ($provider, $name) {
    if ($name === 'users') {
        return false;
    }
    return $provider;
}, 10, 2);

add_filter('wp_sitemaps_posts_query_args', function ($args, $post_type) {
    if ($post_type === 'page') {
        $sample = get_page_by_path('sample-page', OBJECT, 'page');
        if ($sample instanceof WP_Post) {
            $excluded = isset($args['post__not_in']) && is_array($args['post__not_in']) ? $args['post__not_in'] : array();
            $excluded[] = (int) $sample->ID;
            $args['post__not_in'] = array_values(array_unique($excluded));
        }
    }
    return $args;
}, 10, 2);

function funna_get_sitemap_lastmod_map() {
    $cached = get_transient('funna_sitemap_lastmod_v1');
    if (is_array($cached) && !empty($cached['global'])) {
        return $cached;
    }
    global $wpdb;
    $map = array(
        'global' => gmdate('c'),
    );
    if (isset($wpdb) && $wpdb instanceof wpdb) {
        $rows = $wpdb->get_results(
            "SELECT post_type, MAX(IF(post_modified_gmt > '0000-00-00 00:00:00', post_modified_gmt, post_date_gmt)) AS max_gmt
             FROM {$wpdb->posts}
             WHERE post_status = 'publish'
             GROUP BY post_type",
            ARRAY_A
        );
        $max_ts = 0;
        if (is_array($rows)) {
            foreach ($rows as $r) {
                $pt  = isset($r['post_type']) ? (string) $r['post_type'] : '';
                $gmt = isset($r['max_gmt']) ? (string) $r['max_gmt'] : '';
                $ts  = $gmt !== '' ? strtotime($gmt . ' UTC') : false;
                if ($pt !== '' && $ts !== false && $ts > 0) {
                    $map[$pt] = gmdate('c', $ts);
                    if ($ts > $max_ts) {
                        $max_ts = $ts;
                    }
                }
            }
        }
        if ($max_ts > 0) {
            $map['global'] = gmdate('c', $max_ts);
        }
    }
    set_transient('funna_sitemap_lastmod_v1', $map, 4 * HOUR_IN_SECONDS);
    return $map;
}

add_filter('wp_sitemaps_index_entry', function ($sitemap_entry, $object_type = '', $object_subtype = '', $page = 1) {
    if (empty($sitemap_entry['lastmod'])) {
        $map = funna_get_sitemap_lastmod_map();
        if ($object_type === 'posts' && $object_subtype !== '' && !empty($map[$object_subtype])) {
            $sitemap_entry['lastmod'] = $map[$object_subtype];
        } elseif ($object_type === 'taxonomies') {
            if ($object_subtype === 'activity_type' && !empty($map['activities'])) {
                $sitemap_entry['lastmod'] = $map['activities'];
            } elseif (in_array($object_subtype, array('travel_style', 'destination_type', 'geo_region'), true) && !empty($map['destinations'])) {
                $sitemap_entry['lastmod'] = $map['destinations'];
            } else {
                $sitemap_entry['lastmod'] = $map['global'];
            }
        } else {
            $sitemap_entry['lastmod'] = $map['global'];
        }
    }
    return $sitemap_entry;
}, 10, 4);

add_filter('wp_sitemaps_posts_entry', function ($sitemap_entry, $post, $post_type = '') {
    if (empty($sitemap_entry['lastmod']) && ($post instanceof WP_Post)) {
        $raw_gmt = ($post->post_modified_gmt && $post->post_modified_gmt !== '0000-00-00 00:00:00')
            ? $post->post_modified_gmt
            : $post->post_date_gmt;
        $ts = $raw_gmt ? strtotime($raw_gmt . ' UTC') : false;
        $sitemap_entry['lastmod'] = ($ts !== false && $ts > 0) ? gmdate('c', $ts) : gmdate('c');
    }
    return $sitemap_entry;
}, 10, 3);

add_filter('wp_sitemaps_taxonomies_entry', function ($sitemap_entry, $term = null, $taxonomy = '') {
    if (empty($sitemap_entry['lastmod'])) {
        $map = funna_get_sitemap_lastmod_map();
        if ($taxonomy === 'activity_type' && !empty($map['activities'])) {
            $sitemap_entry['lastmod'] = $map['activities'];
        } elseif (!empty($map['destinations'])) {
            $sitemap_entry['lastmod'] = $map['destinations'];
        } else {
            $sitemap_entry['lastmod'] = $map['global'];
        }
    }
    return $sitemap_entry;
}, 10, 3);

/**
 * Hardened robots.txt welcoming major search engines and AI search/citation crawlers.
 */
add_filter('robots_txt', function ($output, $public) {
    if ((string) $public === '0') {
        return $output;
    }
    $lines = array(
        '# Fun-na Travel (https://fun-na.com) — Search & AI Discovery Policy',
        '# Structured AI Directory: https://fun-na.com/llms.txt',
        '',
        'User-agent: Googlebot',
        'Allow: /',
        'Disallow: /wp-admin/',
        'Allow: /wp-admin/admin-ajax.php',
        '',
        'User-agent: Google-Extended',
        'Allow: /',
        '',
        'User-agent: Bingbot',
        'Allow: /',
        'Disallow: /wp-admin/',
        'Allow: /wp-admin/admin-ajax.php',
        '',
        'User-agent: OAI-SearchBot',
        'Allow: /',
        '',
        'User-agent: GPTBot',
        'Allow: /',
        '',
        'User-agent: ChatGPT-User',
        'Allow: /',
        '',
        'User-agent: ClaudeBot',
        'Allow: /',
        '',
        'User-agent: PerplexityBot',
        'Allow: /',
        '',
        'User-agent: Applebot',
        'Allow: /',
        '',
        'User-agent: *',
        'Allow: /',
        'Disallow: /wp-admin/',
        'Allow: /wp-admin/admin-ajax.php',
        '',
        'Sitemap: ' . home_url('/wp-sitemap.xml'),
        '',
    );
    return implode("\n", $lines);
}, 20, 2);

/**
 * Edge-Cached /llms.txt AI Discovery Directory (llmstxt.org Markdown format, 4-hour transient busted on save_post).
 */
function funna_build_llms_txt_markdown() {
    $hyatt     = funna_get_hyatt_transfer_rules();
    $cache_key = 'funna_llms_txt_v1_' . $hyatt['era'];
    $cached    = get_transient($cache_key);
    if (is_string($cached) && $cached !== '') {
        return $cached;
    }

    $md   = array();
    $md[] = '# Fun-na Travel';
    $md[] = '';
    $md[] = '> Fun-na Travel (https://fun-na.com) is a data-driven travel and credit-card points strategy platform covering global destination guides, ranked Cents-Per-Point (CPP) hotel award redemptions, deterministic airline transfer partners, Michelin and local dining, and curated experiences.';
    $md[] = '';
    $md[] = 'Fun-na evaluates every hotel and flight route against verified loyalty transfer rules rather than promotional estimates:';
    $md[] = '- **Cents-Per-Point (CPP) Valuation Formula:** `CPP = ((Nightly Cash Rate + Applicable Cash Resort Fees Waived on Award Stays) / Nightly Points Cost) * 100`.';
    $md[] = '- **Independent Boutique Guardrail:** Non-chain boutique properties (`Boutique / Cash & Portal Stay`) carry zero transferable-point claims and are evaluated strictly for cash or bank travel-portal bookings.';
    $md[] = '- **World of Hyatt 2026/2027 Transfer Rules:** Chase Sapphire Reserve® transfers `1:1` to World of Hyatt; Chase Sapphire Preferred® transfers at `4:3` (effective Oct 1, 2026); Bilt Rewards transfers `' . $hyatt['bilt_ratio'] . '` (with $0 resort fees on World of Hyatt award stays).';
    $md[] = '- **Atmos Rewards (Alaska Airlines + Hawaiian Airlines):** Merged loyalty program; `1:1` direct transfer partner of Bilt Rewards (American Express ended Hawaiian Airlines transfers in June 2025).';
    $md[] = '- **Deterministic Airline Transfer Partners:** Delta Air Lines (`DL`) = Amex Membership Rewards only; American Airlines (`AA`) = Citi ThankYou only; United Airlines (`UA`) = Chase Ultimate Rewards & Bilt Rewards; Southwest Airlines (`WN`) = Chase Ultimate Rewards; JetBlue (`B6`) = Chase, Citi & Amex; Air Canada Aeroplan (`AC`) & British Airways (`BA`) = Chase, Amex, Bilt & Capital One; Air France-KLM Flying Blue (`AF`/`KL`) & Virgin Atlantic (`VS`) = Chase, Amex, Bilt, Capital One & Citi; ANA (`NH`) = Amex Membership Rewards; JAL (`JL`) = Bilt Rewards & Capital One Miles.';
    $md[] = '';

    $md[] = '## Points Strategy Hubs & Interactive Tools';
    $md[] = '';
    $md[] = '- [Points Finder](' . home_url('/points-finder/') . '): Filter ranked hotel and flight award redemptions by transferable bank currency (Chase, Amex, Bilt, Capital One, Citi), budget, and region.';
    $md[] = '- [Transfer Partners Matrix](' . home_url('/transfer-partners/') . '): Live 2026/2027 bank-to-airline and bank-to-hotel transfer ratios, sweet spots, and alliance workarounds.';
    $md[] = '- [Credit Card Offers & Strategy](' . home_url('/credit-cards/') . '): Verified issuer welcome bonuses, spend requirements, annual hotel/dining credits, Bilt 3-tier rent/mortgage earning breakdown, and pairing strategies.';
    $md[] = '- [Hotel Elite Status Perks](' . home_url('/elite-status-perks/') . '): Side-by-side comparison of World of Hyatt, Marriott Bonvoy, Hilton Honors, and IHG One Rewards award-stay resort-fee waivers, breakfast, and 4th/5th-night-free perks.';
    $md[] = '- [Side-by-Side Stay Compare](' . home_url('/compare/') . '): Compare up to 3 points-bookable or boutique stays by nightly points, cash rate, resort-fee waiver, and Cents-Per-Point value.';
    $md[] = '- [All Destination Guides](' . home_url('/destinations/') . '): Complete directory of flagship city, island, and national-park points travel guides.';
    $md[] = '- [All Ranked Stays](' . home_url('/accommodations/') . '): Full catalog of chain points hotels and curated boutique stays.';
    $md[] = '- [Curated Dining Guides](' . home_url('/dining/') . '): Michelin-starred, Bib Gourmand, Resy/Tock Amex-credit-eligible U.S. tables, and neighborhood classics.';
    $md[] = '- [Curated Activities & Experiences](' . home_url('/activities/') . '): Vetted tours, museums, national parks, and family experiences with duration and ticket guidance.';
    $md[] = '';

    // Dynamic Published Destinations
    $dest_q = new WP_Query(array(
        'post_type'      => 'destinations',
        'post_status'    => 'publish',
        'posts_per_page' => 250,
        'orderby'        => 'title',
        'order'          => 'ASC',
        'no_found_rows'  => true,
    ));
    if (!empty($dest_q->posts)) {
        $md[] = '## Destination Guides (' . count($dest_q->posts) . ')';
        $md[] = '';
        foreach ($dest_q->posts as $dp) {
            $did      = (int) $dp->ID;
            $durl     = get_permalink($did);
            $dname    = trim((string) get_post_meta($did, 'destination_name', true));
            $dcountry = trim((string) get_post_meta($did, 'country', true));
            if ($dname === '') {
                $dname = html_entity_decode(wp_strip_all_tags($dp->post_title), ENT_QUOTES, 'UTF-8');
            }
            $label    = ($dcountry !== '' && stripos($dname, $dcountry) === false) ? ($dname . ', ' . $dcountry) : $dname;
            $airports = get_post_meta($did, 'closest_airports', true);
            $iata_str = (is_array($airports) && !empty($airports)) ? ' (' . implode('/', array_slice(array_map('strtoupper', array_filter(array_map('trim', $airports))), 0, 2)) . ')' : '';
            $vibe_raw = wp_strip_all_tags((string) get_post_meta($did, 'content_intro_vibe', true));
            $vibe_one = $vibe_raw !== '' ? wp_trim_words(preg_replace('/\s+/', ' ', $vibe_raw), 22, '…') : 'Ranked points hotels, award flight routes, dining, and activities.';
            $md[]     = '- [' . $label . $iata_str . '](' . $durl . '): ' . $vibe_one;
        }
        $md[] = '';
    }

    // Dynamic Travel Style Taxonomies
    $ts_terms = get_terms(array(
        'taxonomy'   => 'travel_style',
        'hide_empty' => true,
        'orderby'    => 'name',
        'order'      => 'ASC',
    ));
    if (!is_wp_error($ts_terms) && !empty($ts_terms)) {
        $md[] = '## Travel Style Collections';
        $md[] = '';
        foreach ($ts_terms as $term) {
            $tlink = get_term_link($term, 'travel_style');
            if (is_wp_error($tlink)) {
                continue;
            }
            $tname = html_entity_decode($term->name, ENT_QUOTES, 'UTF-8');
            $tdesc = trim(wp_strip_all_tags((string) $term->description));
            if ($tdesc === '' && function_exists('funna_get_travel_style_meta')) {
                $sm    = funna_get_travel_style_meta($term->slug, $tname);
                $tdesc = isset($sm['intro']) ? (string) $sm['intro'] : '';
            }
            $md[] = '- [' . $tname . '](' . $tlink . '): ' . ($tdesc !== '' ? $tdesc : ('Curated ' . $tname . ' destinations and ranked points stays.'));
        }
        $md[] = '';
    }

    // Dynamic Activity Type Taxonomies
    $at_terms = get_terms(array(
        'taxonomy'   => 'activity_type',
        'hide_empty' => true,
        'orderby'    => 'name',
        'order'      => 'ASC',
    ));
    if (!is_wp_error($at_terms) && !empty($at_terms)) {
        $md[] = '## Activity Category Hubs';
        $md[] = '';
        foreach ($at_terms as $term) {
            $tlink = get_term_link($term, 'activity_type');
            if (is_wp_error($tlink)) {
                continue;
            }
            $tname = html_entity_decode($term->name, ENT_QUOTES, 'UTF-8');
            $tdesc = trim(wp_strip_all_tags((string) $term->description));
            if ($tdesc === '' && function_exists('funna_get_activity_type_meta')) {
                $cm    = funna_get_activity_type_meta($term->slug, $tname);
                $tdesc = isset($cm['intro']) ? (string) $cm['intro'] : '';
            }
            $md[] = '- [' . $tname . '](' . $tlink . '): ' . ($tdesc !== '' ? $tdesc : ('Curated ' . $tname . ' guides and ticket tips.'));
        }
        $md[] = '';
    }

    // Dynamic Top-Level Regional Hubs
    $geo_terms = get_terms(array(
        'taxonomy'   => 'geo_region',
        'hide_empty' => true,
        'parent'     => 0,
        'orderby'    => 'name',
        'order'      => 'ASC',
    ));
    if (!is_wp_error($geo_terms) && !empty($geo_terms)) {
        $md[] = '## Regional Exploration Hubs';
        $md[] = '';
        foreach ($geo_terms as $gt) {
            $glink = get_term_link($gt, 'geo_region');
            if (is_wp_error($glink)) {
                continue;
            }
            $gname = html_entity_decode($gt->name, ENT_QUOTES, 'UTF-8');
            $md[]  = '- [' . $gname . ' Travel & Points Hub](' . $glink . '): Country and city points guides across ' . $gname . '.';
        }
        $md[] = '';
    }

    $md[] = '## Methodology, Editorial & Policies';
    $md[] = '';
    $md[] = '- [Advertising Policy & Cents-Per-Point Valuation Methodology](' . home_url('/advertising-policy/') . '): Full editorial independence statement, affiliate compensation disclosure, and exact CPP calculation methodology.';
    $md[] = '- [Privacy Policy](' . home_url('/privacy-policy/') . '): Stateless browser localStorage My Trip privacy, analytics/Clarity PII masking, and affiliate redirect disclosures.';
    $md[] = '- [Terms of Service](' . home_url('/terms-of-service/') . '): Award availability disclaimers, point-transfer verification guidance, and image licensing.';
    $md[] = '- [About Fun-na Travel](' . home_url('/about/') . '): Mission, founding story, and editorial principles.';
    $md[] = '- [Contact Editorial Desk](' . home_url('/contact/') . '): Direct contact (`travel@fun-na.com`).';
    $md[] = '- [XML Sitemap Index](' . home_url('/wp-sitemap.xml') . '): Complete canonical XML sitemap index.';
    $md[] = '';

    $body = implode("\n", $md);
    set_transient($cache_key, $body, 4 * HOUR_IN_SECONDS);
    return $body;
}

function funna_get_indexnow_public_key() {
    $env_key = getenv('FUNNA_INDEXNOW_KEY');
    if (is_string($env_key) && preg_match('/^[a-f0-9]{16,128}$/i', trim($env_key))) {
        return strtolower(trim($env_key));
    }
    return 'f004453374da4c7eb0ccc08f254e0cc3';
}

function funna_serve_llms_txt_endpoint() {
    $req_uri   = isset($_SERVER['REQUEST_URI']) ? strtok((string) $_SERVER['REQUEST_URI'], '?') : '';
    $inow_key  = funna_get_indexnow_public_key();
    $inow_path = '/' . $inow_key . '.txt';

    if ($req_uri === $inow_path) {
        $method = isset($_SERVER['REQUEST_METHOD']) ? strtoupper((string) $_SERVER['REQUEST_METHOD']) : 'GET';
        if (!headers_sent()) {
            status_header(200);
            header('Content-Type: text/plain; charset=utf-8');
            header('Cache-Control: public, max-age=86400, s-maxage=86400');
            header('X-Robots-Tag: noindex');
        }
        if ($method !== 'HEAD') {
            echo $inow_key;
        }
        exit;
    }

    if ($req_uri !== '/llms.txt') {
        return;
    }
    $method = isset($_SERVER['REQUEST_METHOD']) ? strtoupper((string) $_SERVER['REQUEST_METHOD']) : 'GET';
    $body   = funna_build_llms_txt_markdown();
    if (!headers_sent()) {
        status_header(200);
        header('Content-Type: text/plain; charset=utf-8');
        header('Cache-Control: public, max-age=14400, s-maxage=14400, stale-while-revalidate=600');
        header('X-Robots-Tag: all');
    }
    if ($method !== 'HEAD') {
        echo $body;
    }
    exit;
}
add_action('init', 'funna_serve_llms_txt_endpoint', 99);

/**
 * Dynamic 2026/2027 World of Hyatt Transfer Ratio Rules (auto-switches Bilt -> Hyatt to 4:3 on 2027-01-01).
 */
function funna_get_hyatt_transfer_rules() {
    $is_post_2027 = ( current_time( 'Y-m-d' ) >= '2027-01-01' );
    $era          = $is_post_2027 ? 'post2027' : 'pre2027';
    return array(
        'is_post_2027'    => $is_post_2027,
        'era'             => $era,
        'chase_ratio'     => '1:1 (Reserve) / 4:3 (Preferred)',
        'bilt_ratio'      => $is_post_2027 ? '4:3' : '1:1 through Dec 31, 2026 (4:3 starting Jan 1, 2027)',
        'bilt_multiplier' => $is_post_2027 ? ( 4.0 / 3.0 ) : 1.0,
        'primary_ratio'   => $is_post_2027 ? '1:1 (CSR) / 4:3 (CSP & Bilt)' : '1:1 (CSR & Bilt in 2026) / 4:3 (CSP)',
        'partner_badge'   => $is_post_2027
            ? 'Chase (1:1 CSR / 4:3 CSP) & Bilt 4:3 → World of Hyatt'
            : 'Chase (1:1 CSR / 4:3 CSP) & Bilt → World of Hyatt',
        'sweet_spot_note' => $is_post_2027
            ? 'Gold-standard hotel sweet spot: Chase Sapphire Reserve® transfers 1:1 to World of Hyatt, while Chase Sapphire Preferred® and Bilt Rewards transfer at 4:3—all with $0 resort fees on award stays.'
            : 'Gold-standard hotel sweet spot: Chase Sapphire Reserve® transfers 1:1 (Sapphire Preferred® transfers at 4:3 as of Oct 1, 2026), and Bilt transfers 1:1 through Dec 31, 2026 (4:3 starting Jan 1, 2027)—with $0 resort fees on award stays.',
    );
}

function funna_normalize_destination_type_label( $raw_label ) {
    $lbl = trim( (string) $raw_label );
    $low = strtolower( $lbl );
    if ( $low === 'family & theme park' || $low === 'family-theme-park' || $low === 'family & kids' ) {
        return 'Family Favorite';
    }
    if ( $low === 'national park & nature' || $low === 'national-park-nature' || $low === 'outdoor & nature' ) {
        return 'Nature & Parks';
    }
    if ( $low === 'city & urban' || $low === 'urban & city' ) {
        return 'Major City';
    }
    return $lbl;
}

function funna_flush_all_funna_caches() {
    global $wpdb;
    $known_keys = array(
        'funna_global_search_index_v1', 'funna_global_search_index_v2', 'funna_global_search_index_v3', 'funna_global_search_index_v4', 'funna_global_search_index_v5',
        'funna_global_top10_v1', 'funna_global_top10_v2', 'funna_global_top10_v3_pre2027', 'funna_global_top10_v3_post2027',
        'funna_pf_dataset_v2', 'funna_pf_dataset_v3', 'funna_pf_dataset_v4', 'funna_pf_dataset_v5', 'funna_pf_dataset_v6_pre2027', 'funna_pf_dataset_v6_post2027',
        'funna_transfer_hub_v1', 'funna_transfer_hub_v2', 'funna_transfer_hub_v3_pre2027', 'funna_transfer_hub_v3_post2027',
        'funna_elite_perks_v1', 'funna_elite_perks_v2',
        'funna_compare_hotels_v1', 'funna_compare_hotels_v2', 'funna_compare_hotels_v3', 'funna_compare_hotels_v4',
        'funna_trip_cards_v1', 'funna_trip_cards_v2', 'funna_trip_cards_v3',
        'funna_llms_txt_v1_pre2027', 'funna_llms_txt_v1_post2027',
        'funna_sitemap_lastmod_v1',
    );
    foreach ( $known_keys as $k ) {
        delete_transient( $k );
    }
    if ( isset( $wpdb ) && $wpdb instanceof wpdb ) {
        $wpdb->query(
            "DELETE FROM {$wpdb->options} WHERE option_name LIKE '\\_transient\\_funna\\_%' OR option_name LIKE '\\_transient\\_timeout\\_funna\\_%'"
        );
    }
}

add_action( 'rest_api_init', function () {
    register_rest_route( 'funna/v1', '/cache-flush', array(
        'methods'             => 'POST',
        'callback'            => function () {
            funna_flush_all_funna_caches();
            flush_rewrite_rules( false );
            update_option( 'funna_rewrite_ver', '20261208_v4' );
            return new WP_REST_Response( array( 'status' => 'flushed', 'timestamp' => current_time( 'mysql' ) ), 200 );
        },
        'permission_callback' => function () {
            return current_user_can( 'edit_posts' );
        },
    ) );
} );

/**
 * GLOBAL INSTANT TYPEAHEAD SEARCH INDEX (/wp-json/funna/v1/search-index) & MODAL
 */
function funna_flush_search_index_cache( $post_id ) {
    $pt = get_post_type( $post_id );
    if ( in_array( $pt, array( 'destinations', 'accommodations', 'dining', 'activities', 'flight_routes', 'credit_cards', 'airlines' ), true ) ) {
        funna_flush_all_funna_caches();
    }
}
add_action( 'save_post', 'funna_flush_search_index_cache' );
add_action( 'deleted_post', 'funna_flush_search_index_cache' );
add_action( 'created_term', 'funna_flush_all_funna_caches' );
add_action( 'edited_term', 'funna_flush_all_funna_caches' );
add_action( 'delete_term', 'funna_flush_all_funna_caches' );

/**
 * Geographic Aliases, Sub-Region / U.S. State Clusters & Higher-Level Hub Resolver
 * Powers hierarchical discovery across Cmd+K Instant Search, /?s=..., and /explore/... hubs.
 */
function funna_get_geo_alias_and_state_config() {
    return array(
        'dest_extra_keywords' => array(
            'maui'          => 'hawaii hi hawaiian islands valley isle',
            'kauai'         => 'hawaii hi hawaiian islands garden isle',
            'honolulu'      => 'hawaii hi oahu waikiki hawaiian islands',
            'san-francisco' => 'california ca norcal bay area west coast',
            'los-angeles'   => 'california ca socal southern california hollywood beverly hills santa monica west coast',
            'big-sur'       => 'california ca central coast carmel monterey pacific coast highway pch',
            'orlando'       => 'florida fl central florida theme parks disney universal',
            'miami'         => 'florida fl south florida south beach miami beach',
            'pigeon-forge'  => 'tennessee tn great smoky mountains smokies gatlinburg sevierville dollywood',
            'atlanta'       => 'georgia ga',
            'austin'        => 'texas tx hill country',
            'chicago'       => 'illinois il midwest',
            'new-york-city' => 'new york ny nyc manhattan brooklyn',
            'washington'    => 'washington dc d.c. district of columbia',
            'london'        => 'england uk great britain united kingdom',
            'edinburgh'     => 'scotland uk great britain united kingdom',
            'toronto'       => 'ontario canada',
            'vancouver'     => 'british columbia bc canada',
            'auckland'      => 'north island new zealand nz aotearoa',
            'rotorua'       => 'north island new zealand nz aotearoa',
            'wellington'    => 'north island new zealand nz aotearoa',
            'queenstown'    => 'south island new zealand nz aotearoa',
            'christchurch'  => 'south island new zealand nz aotearoa',
            'cancun'        => 'quintana roo yucatan riviera maya mexico',
            'los-cabos'     => 'baja california cabo san lucas san jose del cabo mexico',
            'mexico-city'   => 'cdmx mexico',
            'bora-bora'     => 'tahiti society islands french polynesia south pacific',
            'hong-kong'     => 'greater china hk',
            'shanghai'      => 'mainland china',
            'tokyo'         => 'japan honshu kanto',
            'kyoto'         => 'japan honshu kansai',
            'osaka'         => 'japan honshu kansai',
            'bangkok'       => 'thailand siam',
            'seoul'         => 'south korea korea',
            'dubai'         => 'uae united arab emirates middle east',
            'amsterdam'     => 'netherlands holland',
        ),
        'term_aliases' => array(
            'japan'                   => 'nippon nihon jpn honshu kansai kanto',
            'united-kingdom'          => 'uk britain great britain england scotland',
            'united-states'           => 'usa us america domestic u.s.',
            'united-arab-emirates'    => 'uae emirates',
            'new-zealand'             => 'nz aotearoa north island south island',
            'south-pacific'           => 'oceania australasia polynesia',
            'french-polynesia'        => 'tahiti society islands',
            'south-korea'             => 'korea rok',
            'netherlands'             => 'holland',
            'caribbean-latin-america' => 'caribbean latin america central america',
            'middle-east-africa'      => 'middle east africa',
        ),
        'virtual_state_hubs' => array(
            'hawaii' => array(
                'title'   => 'Hawaii',
                'badge'   => 'U.S. State & Islands Hub',
                'parent'  => 'United States • North America',
                'slugs'   => array( 'maui', 'kauai', 'honolulu' ),
                'aliases' => 'hawaii hi hawaiian islands oahu waikiki',
            ),
            'california' => array(
                'title'   => 'California',
                'badge'   => 'U.S. State Hub',
                'parent'  => 'United States • North America',
                'slugs'   => array( 'san-francisco', 'los-angeles', 'big-sur' ),
                'aliases' => 'california ca west coast socal norcal pch pacific coast',
            ),
            'florida' => array(
                'title'   => 'Florida',
                'badge'   => 'U.S. State Hub',
                'parent'  => 'United States • North America',
                'slugs'   => array( 'miami', 'orlando' ),
                'aliases' => 'florida fl south beach theme parks',
            ),
            'tennessee' => array(
                'title'   => 'Tennessee & Smoky Mountains',
                'badge'   => 'U.S. State & Park Hub',
                'parent'  => 'United States • North America',
                'slugs'   => array( 'pigeon-forge' ),
                'aliases' => 'tennessee tn great smoky mountains smokies gatlinburg dollywood',
            ),
        ),
        'query_to_slugs_or_country' => array(
            'hawaii'          => array( 'location_slug' => array( 'maui', 'kauai', 'honolulu' ) ),
            'oahu'            => array( 'location_slug' => array( 'honolulu' ) ),
            'california'      => array( 'location_slug' => array( 'san-francisco', 'los-angeles', 'big-sur' ) ),
            'florida'         => array( 'location_slug' => array( 'miami', 'orlando' ) ),
            'tennessee'       => array( 'location_slug' => array( 'pigeon-forge' ) ),
            'smoky mountains' => array( 'location_slug' => array( 'pigeon-forge' ) ),
            'smokies'         => array( 'location_slug' => array( 'pigeon-forge' ) ),
            'gatlinburg'      => array( 'location_slug' => array( 'pigeon-forge' ) ),
            'georgia'         => array( 'location_slug' => array( 'atlanta' ) ),
            'texas'           => array( 'location_slug' => array( 'austin' ) ),
            'illinois'        => array( 'location_slug' => array( 'chicago' ) ),
            'dc'              => array( 'location_slug' => array( 'washington' ) ),
            'washington dc'   => array( 'location_slug' => array( 'washington' ) ),
            'england'         => array( 'location_slug' => array( 'london' ) ),
            'scotland'        => array( 'location_slug' => array( 'edinburgh' ) ),
            'uk'              => array( 'country'       => array( 'United Kingdom' ) ),
            'britain'         => array( 'country'       => array( 'United Kingdom' ) ),
            'great britain'   => array( 'country'       => array( 'United Kingdom' ) ),
            'usa'             => array( 'country'       => array( 'United States' ) ),
            'uae'             => array( 'country'       => array( 'United Arab Emirates' ) ),
            'nz'              => array( 'country'       => array( 'New Zealand' ) ),
            'korea'           => array( 'country'       => array( 'South Korea' ) ),
            'holland'         => array( 'country'       => array( 'Netherlands' ) ),
            'tahiti'          => array( 'country'       => array( 'French Polynesia' ) ),
            'oceania'         => array( 'region'        => array( 'South Pacific' ) ),
        ),
    );
}

/**
 * Build Higher-Level Discovery Hubs (Regions, Countries, Multi-City States, Trip Collections, Activity Types & Loyalty Hubs)
 * Reused by both Cmd+K Instant Search Index and native /?s=... search directory.
 */
function funna_build_higher_level_hubs( $dest_map = null, $slug_counts = null ) {
    $cfg             = funna_get_geo_alias_and_state_config();
    $term_aliases    = $cfg['term_aliases'];
    $virtual_states  = $cfg['virtual_state_hubs'];
    $default_hub_img = 'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=400&q=75';

    if ( ! is_array( $dest_map ) || ! is_array( $slug_counts ) ) {
        $dest_map    = array();
        $slug_counts = array();
        $dq = new WP_Query( array(
            'post_type'      => array( 'destinations', 'accommodations', 'dining', 'activities' ),
            'post_status'    => 'publish',
            'posts_per_page' => 1500,
            'no_found_rows'  => true,
            'orderby'        => 'title',
            'order'          => 'ASC',
        ) );
        foreach ( $dq->posts as $p ) {
            $pid   = (int) $p->ID;
            $geo   = funna_get_post_geo_meta( $pid );
            $lslug = strtolower( trim( (string) get_post_meta( $pid, 'location_slug', true ) ) );
            $dslug = ! empty( $geo['dest_slug'] ) ? strtolower( (string) $geo['dest_slug'] ) : ( $lslug !== '' ? $lslug : $p->post_name );
            if ( $dslug !== '' ) {
                $slug_counts[ $dslug ] = isset( $slug_counts[ $dslug ] ) ? $slug_counts[ $dslug ] + 1 : 1;
            }
            if ( $p->post_type === 'destinations' ) {
                $dtitle = $geo['destination_name'] !== ''
                    ? $geo['destination_name']
                    : trim( preg_replace( '/\s*[:|–—].*$/u', '', html_entity_decode( wp_strip_all_tags( get_the_title( $pid ) ), ENT_QUOTES, 'UTF-8' ) ) );
                if ( $dslug !== '' ) {
                    $dest_map[ $dslug ] = array(
                        'name'         => $dtitle,
                        'slug'         => $dslug,
                        'url'          => wp_make_link_relative( get_permalink( $pid ) ) ?: get_permalink( $pid ),
                        'img'          => funna_image_or_fallback( get_post_meta( $pid, 'hero_image_url', true ), $default_hub_img ),
                        'region'       => $geo['region'],
                        'region_slug'  => $geo['region_slug'],
                        'country'      => $geo['country'],
                        'country_slug' => $geo['country_slug'],
                    );
                }
            }
        }
    }

    $hubs = array();

    // 1. Hierarchical Regions (depth 0) & Countries (depth 1) from geo_region taxonomy
    $geo_terms = get_terms( array(
        'taxonomy'   => 'geo_region',
        'hide_empty' => true,
        'orderby'    => 'name',
        'order'      => 'ASC',
    ) );
    if ( ! is_wp_error( $geo_terms ) && ! empty( $geo_terms ) ) {
        $terms_by_id = array();
        $children_of = array();
        foreach ( $geo_terms as $gt ) {
            if ( (int) $gt->count <= 0 ) {
                continue;
            }
            $terms_by_id[ $gt->term_id ] = $gt;
            $parent_id = (int) $gt->parent;
            if ( ! isset( $children_of[ $parent_id ] ) ) {
                $children_of[ $parent_id ] = array();
            }
            $children_of[ $parent_id ][] = $gt;
        }

        foreach ( $terms_by_id as $tid => $gt ) {
            $anc_ids = array_reverse( get_ancestors( $tid, 'geo_region', 'taxonomy' ) );
            $depth   = count( $anc_ids );
            if ( $depth > 1 ) {
                // Depth 2 leaf cities already have dedicated /destinations/<city>/ CPT guides
                continue;
            }

            $t_name = html_entity_decode( $gt->name, ENT_QUOTES, 'UTF-8' );
            $t_slug = $gt->slug;

            // Skip single-city countries whose name is identical to the destination itself (e.g. Singapore, Maldives)
            if ( $depth === 1 && isset( $dest_map[ $t_slug ] ) && empty( $children_of[ $tid ] ) ) {
                continue;
            }
            if ( $depth === 1 && isset( $dest_map[ $t_slug ] ) && count( $children_of[ $tid ] ) === 1 && strcasecmp( $children_of[ $tid ][0]->name, $t_name ) === 0 ) {
                continue;
            }

            $t_link = get_term_link( $gt, 'geo_region' );
            if ( is_wp_error( $t_link ) ) {
                continue;
            }
            $rel_link = wp_make_link_relative( $t_link ) ?: $t_link;

            $reg_slug     = $depth === 0 ? $t_slug : ( isset( $terms_by_id[ $anc_ids[0] ] ) ? $terms_by_id[ $anc_ids[0] ]->slug : '' );
            $reg_name     = $depth === 0 ? $t_name : ( isset( $terms_by_id[ $anc_ids[0] ] ) ? html_entity_decode( $terms_by_id[ $anc_ids[0] ]->name, ENT_QUOTES, 'UTF-8' ) : '' );
            $country_slug = $depth === 1 ? $t_slug : '';

            // Collect matching destinations under this region or country for thumbnails, counts, and 1-click sub-chips
            $matched_dests = array();
            $guide_total   = 0;
            foreach ( $dest_map as $dslug => $dinfo ) {
                $matches_term = ( $depth === 0 && $dinfo['region_slug'] === $t_slug )
                    || ( $depth === 1 && $dinfo['country_slug'] === $t_slug );
                if ( $matches_term ) {
                    $matched_dests[] = $dinfo;
                    $guide_total += isset( $slug_counts[ $dslug ] ) ? (int) $slug_counts[ $dslug ] : 1;
                }
            }
            if ( $guide_total <= 0 ) {
                $guide_total = (int) $gt->count;
            }

            $hero_img = ! empty( $matched_dests ) ? $matched_dests[0]['img'] : $default_hub_img;
            $sub_chips = array();
            $child_names = array();

            if ( $depth === 0 && ! empty( $children_of[ $tid ] ) ) {
                // Region Hub -> show clickable Country chips (or Destination Guide if country == city like Singapore/Maldives)
                foreach ( $children_of[ $tid ] as $ct ) {
                    $cname = html_entity_decode( $ct->name, ENT_QUOTES, 'UTF-8' );
                    $child_names[] = $cname;
                    if ( isset( $dest_map[ $ct->slug ] ) && ( empty( $children_of[ $ct->term_id ] ) || count( $children_of[ $ct->term_id ] ) <= 1 ) ) {
                        $curl = $dest_map[ $ct->slug ]['url'];
                    } else {
                        $cl = get_term_link( $ct, 'geo_region' );
                        $curl = ! is_wp_error( $cl ) ? ( wp_make_link_relative( $cl ) ?: $cl ) : '';
                    }
                    if ( $curl !== '' && count( $sub_chips ) < 6 ) {
                        $sub_chips[] = array( 'l' => $cname, 'u' => $curl );
                    }
                }
            } else {
                // Country Hub -> show clickable City Destination Guide chips (/destinations/tokyo/, /destinations/kyoto/, etc.)
                foreach ( $matched_dests as $md ) {
                    $child_names[] = $md['name'];
                    if ( count( $sub_chips ) < 6 ) {
                        $sub_chips[] = array( 'l' => $md['name'], 'u' => $md['url'] );
                    }
                }
            }

            // Append direct category filter links for this Region or Country
            $filter_qs = $depth === 0
                ? '?region=' . rawurlencode( $reg_slug )
                : '?region=' . rawurlencode( $reg_slug ) . '&country=' . rawurlencode( $country_slug );
            $action_chips = array(
                array( 'l' => 'Stays',      'u' => '/accommodations/' . $filter_qs ),
                array( 'l' => 'Dining',     'u' => '/dining/' . $filter_qs ),
                array( 'l' => 'Activities', 'u' => '/activities/' . $filter_qs ),
            );

            $city_preview = implode( ', ', array_slice( $child_names, 0, 5 ) );
            if ( count( $child_names ) > 5 ) {
                $city_preview .= ' +' . ( count( $child_names ) - 5 ) . ' more';
            }

            $subtitle = $depth === 0
                ? ( count( $child_names ) . ' ' . ( count( $child_names ) === 1 ? 'Country' : 'Countries' ) . ( $city_preview !== '' ? ' • ' . $city_preview : '' ) )
                : implode( ' • ', array_filter( array( $reg_name, $city_preview ) ) );

            $badge_lbl = ( $depth === 0 ? 'Region Hub' : 'Country Hub' ) . ' • ' . $guide_total . ' Guides';
            $alias_str = isset( $term_aliases[ $t_slug ] ) ? $term_aliases[ $t_slug ] : '';
            $kw_str    = strtolower( trim( implode( ' ', array(
                $t_name,
                $t_slug,
                $reg_name,
                $alias_str,
                implode( ' ', $child_names ),
                $depth === 0 ? 'region continent explore' : 'country explore',
            ) ) ) );

            $hubs[] = array(
                't'       => $t_name,
                'u'       => $rel_link,
                's'       => 'hub',
                'kind'    => $depth === 0 ? 'region' : 'country',
                'loc'     => $subtitle,
                'b'       => $badge_lbl,
                'k'       => $kw_str,
                'al'      => $alias_str,
                'img'     => $hero_img,
                'reg'     => $reg_slug,
                'cnt'     => $country_slug,
                'ch'      => $sub_chips,
                'act'     => $action_chips,
                'count'   => $guide_total,
            );
        }
    }

    // 2. Virtual U.S. State & Multi-City Sub-Region Hubs (Hawaii, California, Florida, Tennessee / Smokies)
    foreach ( $virtual_states as $st_key => $st_cfg ) {
        $st_dests = array();
        $st_total = 0;
        foreach ( $st_cfg['slugs'] as $dslug ) {
            if ( isset( $dest_map[ $dslug ] ) ) {
                $st_dests[] = $dest_map[ $dslug ];
                $st_total  += isset( $slug_counts[ $dslug ] ) ? (int) $slug_counts[ $dslug ] : 1;
            }
        }
        if ( empty( $st_dests ) ) {
            continue;
        }
        $sub_chips   = array();
        $child_names = array();
        foreach ( $st_dests as $sd ) {
            $child_names[] = $sd['name'];
            $sub_chips[]   = array( 'l' => $sd['name'], 'u' => $sd['url'] );
        }
        $hub_url = count( $st_dests ) === 1
            ? $st_dests[0]['url']
            : '/?s=' . rawurlencode( $st_cfg['title'] );

        $hubs[] = array(
            't'     => $st_cfg['title'],
            'u'     => $hub_url,
            's'     => 'hub',
            'kind'  => 'state',
            'loc'   => $st_cfg['parent'] . ' • ' . implode( ', ', $child_names ),
            'b'     => $st_cfg['badge'] . ' • ' . $st_total . ' Guides',
            'k'     => strtolower( $st_cfg['title'] . ' ' . $st_cfg['aliases'] . ' ' . implode( ' ', $child_names ) . ' united states north america' ),
            'al'    => $st_cfg['aliases'],
            'img'   => $st_dests[0]['img'],
            'reg'   => 'north-america',
            'cnt'   => 'united-states',
            'ch'    => $sub_chips,
            'act'   => array(
                array( 'l' => 'All ' . $st_cfg['title'] . ' Guides', 'u' => '/?s=' . rawurlencode( $st_key ) ),
            ),
            'count' => $st_total,
        );
    }

    // 3. Trip-Type Collection Hubs (/type/...)
    $dt_terms = get_terms( array(
        'taxonomy'   => 'destination_type',
        'hide_empty' => true,
        'orderby'    => 'count',
        'order'      => 'DESC',
    ) );
    $skip_legacy_dt = array( 'family-theme-park', 'national-park-nature' );
    $dt_aliases = array(
        'beach-island'      => 'beach beaches island islands ocean tropical lagoon coast overwater',
        'mountain-ski'      => 'mountain mountains ski skiing snow winter alpine hiking',
        'food-wine'         => 'food wine culinary dining gastronomy foodie michelin',
        'family-favorite'   => 'family kids children theme park resort vacation',
        'nature-parks'      => 'nature national park parks hiking outdoors scenic',
        'cultural-historic' => 'culture cultural history historic architecture heritage temples museums',
        'resort-wellness'   => 'resort wellness spa luxury relaxation retreat honeymoon',
        'major-city'        => 'city cities urban metropolitan nightlife shopping',
        'outdoor-adventure' => 'outdoor adventure thrill kayak glacier safari',
    );
    if ( ! is_wp_error( $dt_terms ) ) {
        foreach ( $dt_terms as $dt ) {
            if ( (int) $dt->count <= 0 || in_array( $dt->slug, $skip_legacy_dt, true ) ) {
                continue;
            }
            $dlink = get_term_link( $dt, 'destination_type' );
            if ( is_wp_error( $dlink ) ) {
                continue;
            }
            $dname = html_entity_decode( $dt->name, ENT_QUOTES, 'UTF-8' );
            $dal   = isset( $dt_aliases[ $dt->slug ] ) ? $dt_aliases[ $dt->slug ] : '';
            $hubs[] = array(
                't'     => $dname . ' Escapes',
                'u'     => wp_make_link_relative( $dlink ) ?: $dlink,
                's'     => 'hub',
                'kind'  => 'collection',
                'loc'   => 'Curated Trip Style Collection',
                'b'     => 'Trip Style • ' . (int) $dt->count . ' Guides',
                'k'     => strtolower( $dname . ' ' . $dt->slug . ' ' . $dal . ' trip type style collection' ),
                'al'    => $dal,
                'img'   => '',
                'ch'    => array(),
                'act'   => array(),
                'count' => (int) $dt->count,
            );
        }
    }

    // 4. Activity Category Hubs (/activity-type/...)
    $at_terms = get_terms( array(
        'taxonomy'   => 'activity_type',
        'hide_empty' => true,
        'orderby'    => 'count',
        'order'      => 'DESC',
    ) );
    if ( ! is_wp_error( $at_terms ) ) {
        foreach ( $at_terms as $at ) {
            if ( (int) $at->count <= 0 ) {
                continue;
            }
            $alink = get_term_link( $at, 'activity_type' );
            if ( is_wp_error( $alink ) ) {
                continue;
            }
            $aname = html_entity_decode( $at->name, ENT_QUOTES, 'UTF-8' );
            $hubs[] = array(
                't'     => $aname . ' (Activities)',
                'u'     => wp_make_link_relative( $alink ) ?: $alink,
                's'     => 'hub',
                'kind'  => 'activity_type',
                'loc'   => 'Global Experience Category',
                'b'     => 'Activities • ' . (int) $at->count . ' Guides',
                'k'     => strtolower( $aname . ' ' . $at->slug . ' activities tours experiences things to do' ),
                'al'    => '',
                'img'   => '',
                'ch'    => array(),
                'act'   => array(),
                'count' => (int) $at->count,
            );
        }
    }

    // 4b. Travel Style SEO Hubs (/travel-style/...)
    $ts_terms = get_terms( array(
        'taxonomy'   => 'travel_style',
        'hide_empty' => true,
        'orderby'    => 'count',
        'order'      => 'DESC',
    ) );
    if ( ! is_wp_error( $ts_terms ) ) {
        foreach ( $ts_terms as $ts ) {
            if ( (int) $ts->count <= 0 ) {
                continue;
            }
            $tslink = get_term_link( $ts, 'travel_style' );
            if ( is_wp_error( $tslink ) ) {
                continue;
            }
            $tsname  = html_entity_decode( $ts->name, ENT_QUOTES, 'UTF-8' );
            $ts_meta = function_exists( 'funna_get_travel_style_meta' ) ? funna_get_travel_style_meta( $ts->slug, $tsname, $ts->description ) : array( 'aliases' => '', 'hero_img' => '' );
            $hubs[]  = array(
                't'     => $tsname . ' Getaways',
                'u'     => wp_make_link_relative( $tslink ) ?: $tslink,
                's'     => 'hub',
                'kind'  => 'collection',
                'loc'   => 'Travel Style SEO Hub • Destinations & Ranked Points Stays',
                'b'     => 'Travel Style • ' . (int) $ts->count . ' Guides',
                'k'     => strtolower( $tsname . ' ' . $ts->slug . ' ' . ( $ts_meta['aliases'] ?? '' ) . ' travel style vacation trip points' ),
                'al'    => $ts_meta['aliases'] ?? '',
                'img'   => $ts_meta['hero_img'] ?? '',
                'ch'    => array(),
                'act'   => array(),
                'count' => (int) $ts->count,
            );
        }
    }

    // 5. Points Strategy & Hotel Loyalty Chain Hubs
    $strategy_hubs = array(
        array(
            't'    => 'Points Finder: Where Can My Points Take Me?',
            'u'    => '/points-finder/',
            'kind' => 'tool',
            'loc'  => 'Reverse-Search 350+ Bookable Stays & Award Flights by Balance',
            'b'    => 'Interactive Points Tool',
            'k'    => 'points finder calculator reverse search balance where can my points take me',
            'al'   => 'points finder calculator',
        ),
        array(
            't'    => 'Credit Card Transfer Partners Matrix',
            'u'    => '/transfer-partners/',
            'kind' => 'tool',
            'loc'  => 'Chase, Amex, Bilt, Capital One & Citi Airline + Hotel Transfer Ratios',
            'b'    => 'Transfer Ratios Hub',
            'k'    => 'transfer partners matrix ratios airlines hotels 1:1 4:3',
            'al'   => 'transfer partners',
        ),
        array(
            't'    => 'Hotel Elite Status & Waived Resort Fees Guide',
            'u'    => '/elite-status-perks/',
            'kind' => 'tool',
            'loc'  => 'Free Breakfast, 4pm Checkout, 5th Night Free & $0 Award Resort Fees',
            'b'    => 'Elite Perks Hub',
            'k'    => 'hotel elite status perks free breakfast suite upgrades waived resort fees 5th night free fhr',
            'al'   => 'elite status resort fees',
        ),
        array(
            't'    => 'Side-by-Side Hotel Comparison Tool',
            'u'    => '/compare/',
            'kind' => 'tool',
            'loc'  => 'Compare Nightly Points, Cash Rates, Cents-Per-Point & Perks Head-to-Head',
            'b'    => 'Compare Stays Tool',
            'k'    => 'compare hotels side by side head to head cpp points vs cash',
            'al'   => 'compare hotels',
        ),
        array(
            't'    => 'World of Hyatt Points Stays & Perks Hub',
            'u'    => '/elite-status-perks/?program=world-of-hyatt',
            'kind' => 'loyalty',
            'loc'  => '$0 Resort Fees on Award Stays • Park Hyatt, Alila, Andaz & Thompson',
            'b'    => 'Hotel Loyalty Hub',
            'k'    => 'world of hyatt points hotels resorts waived resort fees globalist park hyatt alila andaz',
            'al'   => 'hyatt world of hyatt',
            'ch'   => array(
                array( 'l' => 'Search Hyatt in Points Finder', 'u' => '/points-finder/?currency=hyatt' ),
                array( 'l' => 'Hyatt Cards', 'u' => '/credit-cards/?eco=hyatt' ),
            ),
        ),
        array(
            't'    => 'Marriott Bonvoy Points Stays & Perks Hub',
            'u'    => '/elite-status-perks/?program=marriott-bonvoy',
            'kind' => 'loyalty',
            'loc'  => '5th Night Free on Award Stays • St. Regis, Ritz-Carlton, EDITION & JW',
            'b'    => 'Hotel Loyalty Hub',
            'k'    => 'marriott bonvoy points hotels resorts 5th night free st regis ritz carlton edition platinum gold',
            'al'   => 'marriott bonvoy',
            'ch'   => array(
                array( 'l' => 'Search Marriott in Points Finder', 'u' => '/points-finder/?currency=marriott' ),
                array( 'l' => 'Marriott Cards (4)', 'u' => '/credit-cards/?eco=marriott' ),
            ),
        ),
        array(
            't'    => 'Hilton Honors Points Stays & Perks Hub',
            'u'    => '/elite-status-perks/?program=hilton-honors',
            'kind' => 'loyalty',
            'loc'  => '$0 Resort Fees on Award Stays + 5th Night Free • Waldorf Astoria, Conrad & LXR',
            'b'    => 'Hotel Loyalty Hub',
            'k'    => 'hilton honors points hotels resorts 5th night free diamond gold waldorf astoria conrad lxr',
            'al'   => 'hilton honors',
            'ch'   => array(
                array( 'l' => 'Search Hilton in Points Finder', 'u' => '/points-finder/?currency=hilton' ),
                array( 'l' => 'Hilton Cards (2)', 'u' => '/credit-cards/?eco=hilton' ),
            ),
        ),
        array(
            't'    => 'IHG One Rewards Points Stays & Perks Hub',
            'u'    => '/elite-status-perks/?program=ihg-one-rewards',
            'kind' => 'loyalty',
            'loc'  => '4th Night Free w/ IHG Premier • InterContinental, Kimpton, Regent & Six Senses',
            'b'    => 'Hotel Loyalty Hub',
            'k'    => 'ihg one rewards points hotels resorts 4th night free intercontinental kimpton regent six senses',
            'al'   => 'ihg intercontinental kimpton',
            'ch'   => array(
                array( 'l' => 'Search IHG in Points Finder', 'u' => '/points-finder/?currency=ihg' ),
                array( 'l' => 'IHG Card', 'u' => '/credit-cards/?eco=ihg' ),
            ),
        ),
    );
    foreach ( $strategy_hubs as $sh ) {
        $hubs[] = array(
            't'     => $sh['t'],
            'u'     => $sh['u'],
            's'     => 'hub',
            'kind'  => $sh['kind'],
            'loc'   => $sh['loc'],
            'b'     => $sh['b'],
            'k'     => $sh['k'],
            'al'    => $sh['al'],
            'img'   => '',
            'ch'    => isset( $sh['ch'] ) ? $sh['ch'] : array(),
            'act'   => array(),
            'count' => 0,
        );
    }

    return $hubs;
}

function funna_find_matching_higher_level_hubs( $raw_query, $limit = 6 ) {
    $q = strtolower( trim( preg_replace( '/\s+/', ' ', wp_strip_all_tags( (string) $raw_query ) ) ) );
    if ( $q === '' || strlen( $q ) < 2 ) {
        return array();
    }
    $tokens = array_values( array_filter( explode( ' ', $q ) ) );
    $hubs   = funna_build_higher_level_hubs();
    $scored = array();

    foreach ( $hubs as $h ) {
        $title_low = strtolower( $h['t'] );
        $al_low    = strtolower( isset( $h['al'] ) ? $h['al'] : '' );
        $loc_low   = strtolower( isset( $h['loc'] ) ? $h['loc'] : '' );
        $kw_low    = strtolower( isset( $h['k'] ) ? $h['k'] : '' );

        $score = 0;
        if ( $title_low === $q ) {
            $score += 300;
        } elseif ( strpos( $title_low, $q ) === 0 ) {
            $score += 220;
        } elseif ( preg_match( '/\b' . preg_quote( $q, '/' ) . '\b/', $title_low ) ) {
            $score += 180;
        } elseif ( $al_low !== '' && preg_match( '/\b' . preg_quote( $q, '/' ) . '\b/', $al_low ) ) {
            $score += 240;
        } else {
            $all_ok = true;
            foreach ( $tokens as $tk ) {
                $in_t  = preg_match( '/\b' . preg_quote( $tk, '/' ) . '/i', $title_low );
                $in_al = $al_low !== '' && preg_match( '/\b' . preg_quote( $tk, '/' ) . '\b/i', $al_low );
                $in_kw = strlen( $tk ) >= 3 && strpos( $kw_low, $tk ) !== false;
                if ( ! $in_t && ! $in_al && ! $in_kw ) {
                    $all_ok = false;
                    break;
                }
                if ( $in_t ) {
                    $score += 75;
                } elseif ( $in_al ) {
                    $score += 95;
                } elseif ( strpos( $loc_low, $tk ) !== false ) {
                    $score += 30;
                } else {
                    $score += 18;
                }
            }
            if ( ! $all_ok ) {
                $score = 0;
            }
        }

        // Prioritize geographic hubs (Region / Country / State) slightly ahead when scores tie
        if ( $score > 0 && in_array( $h['kind'], array( 'country', 'region', 'state' ), true ) ) {
            $score += 20;
        }
        if ( $score >= 45 ) {
            $scored[] = array( 'hub' => $h, 'score' => $score );
        }
    }

    usort( $scored, function ( $a, $b ) {
        if ( $b['score'] !== $a['score'] ) {
            return $b['score'] <=> $a['score'];
        }
        return strcmp( $a['hub']['t'], $b['hub']['t'] );
    } );

    $out = array();
    foreach ( array_slice( $scored, 0, $limit ) as $row ) {
        $out[] = $row['hub'];
    }
    return $out;
}

function funna_build_global_search_index() {
    $cache_key = 'funna_global_search_index_v10';
    $cached    = get_transient( $cache_key );
    if ( is_array( $cached ) ) {
        return $cached;
    }

    $geo_cfg        = funna_get_geo_alias_and_state_config();
    $dest_extra_kws = $geo_cfg['dest_extra_keywords'];

    $silo_map = array(
        'destinations'   => 'destination',
        'accommodations' => 'stay',
        'dining'         => 'dining',
        'activities'     => 'activity',
    );

    $silo_fallbacks = array(
        'destination' => 'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=400&q=75',
        'stay'        => 'https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=400&q=75',
        'dining'      => 'https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=400&q=75',
        'activity'    => 'https://images.unsplash.com/photo-1469474968028-56623f02e42e?auto=format&fit=crop&w=400&q=75',
    );

    $q = new WP_Query( array(
        'post_type'      => array_keys( $silo_map ),
        'post_status'    => 'publish',
        'posts_per_page' => 1500,
        'no_found_rows'  => true,
        'orderby'        => 'title',
        'order'          => 'ASC',
    ) );

    $dest_map    = array();
    $slug_counts = array();
    $leaf_items  = array();

    foreach ( $q->posts as $p ) {
        $pid  = (int) $p->ID;
        $pt   = $p->post_type;
        $silo = isset( $silo_map[ $pt ] ) ? $silo_map[ $pt ] : 'page';

        $raw_title   = html_entity_decode( wp_strip_all_tags( get_the_title( $pid ) ), ENT_QUOTES, 'UTF-8' );
        $short_title = trim( preg_replace( '/\s*[:|–—].*$/u', '', $raw_title ) ) ?: $raw_title;

        $geo      = funna_get_post_geo_meta( $pid );
        $dest_nm  = $geo['destination_name'];
        $country  = $geo['country'];
        $region   = $geo['region'];
        $loc_slug = strtolower( trim( (string) get_post_meta( $pid, 'location_slug', true ) ) );
        $d_key    = ! empty( $geo['dest_slug'] ) ? strtolower( (string) $geo['dest_slug'] ) : ( $loc_slug !== '' ? $loc_slug : $p->post_name );

        if ( $d_key !== '' ) {
            $slug_counts[ $d_key ] = isset( $slug_counts[ $d_key ] ) ? $slug_counts[ $d_key ] + 1 : 1;
        }

        if ( $silo === 'destination' ) {
            $title = $dest_nm !== '' ? $dest_nm : $short_title;
            $loc   = ( $country !== '' && strcasecmp( $country, $title ) !== 0 ) ? ( $region !== '' ? "{$country} • {$region}" : $country ) : $region;
            $badge = $region;
        } else {
            $title = $short_title;
            if ( $dest_nm !== '' && $country !== '' && strcasecmp( $dest_nm, $country ) !== 0 ) {
                $loc = "{$dest_nm}, {$country}";
            } else {
                $loc = $dest_nm !== '' ? $dest_nm : $country;
            }
            $badge = '';
        }

        $extra_geo_kw = ( $d_key !== '' && isset( $dest_extra_kws[ $d_key ] ) ) ? $dest_extra_kws[ $d_key ] : '';
        $kw_parts     = array( $raw_title, $loc_slug, $dest_nm, $country, $region, $extra_geo_kw );

        if ( $silo === 'stay' ) {
            $pts_low  = get_post_meta( $pid, 'points_cost_low', true );
            $loyalty  = strtolower( trim( (string) get_post_meta( $pid, 'loyalty_program_slug', true ) ) );
            $is_ind   = ( $loyalty === 'independent-cash' || $loyalty === 'independent-luxury' || ! is_numeric( $pts_low ) || (float) $pts_low <= 0 );
            $loy_lbl  = $is_ind ? 'Cash / Portal Stay' : funna_format_slug( $loyalty );
            $nbhd     = (string) get_post_meta( $pid, 'neighborhood_vibe', true );
            $partners = $is_ind ? array() : get_post_meta( $pid, 'transfer_partners', true );
            if ( ! $is_ind ) {
                $badge = funna_format_points_k( $pts_low ) . ' pts/nt';
            } else {
                $c_low = get_post_meta( $pid, 'cash_rate_low', true );
                $badge = ( is_numeric( $c_low ) && (float) $c_low > 0 ) ? 'From $' . number_format( (float) $c_low ) . '/nt' : 'Cash / Portal Stay';
            }
            $kw_parts[] = $loyalty;
            $kw_parts[] = $loy_lbl;
            $kw_parts[] = $nbhd;
            if ( is_array( $partners ) ) {
                $kw_parts = array_merge( $kw_parts, $partners );
            }
            if ( funna_meta_bool( $pid, 'waives_resort_fees_on_award' ) ) {
                $kw_parts[] = 'no resort fees waived';
            }
        } elseif ( $silo === 'dining' ) {
            $accolade = trim( (string) get_post_meta( $pid, 'accolade_badge', true ) );
            $price    = trim( (string) get_post_meta( $pid, 'price_tier', true ) );
            $nbhd     = trim( (string) get_post_meta( $pid, 'neighborhood', true ) );
            $cuisines = get_post_meta( $pid, 'cuisine_type', true );
            $dishes   = get_post_meta( $pid, 'must_try_dishes', true );
            if ( $accolade !== '' && strcasecmp( $accolade, 'Local Classic' ) !== 0 ) {
                $badge = $accolade;
            } elseif ( is_array( $cuisines ) && ! empty( $cuisines[0] ) ) {
                $badge = trim( (string) $cuisines[0] ) . ( $price !== '' ? ' • ' . $price : '' );
            } else {
                $badge = $price;
            }
            $kw_parts[] = $accolade;
            $kw_parts[] = $nbhd;
            if ( is_array( $cuisines ) ) {
                $kw_parts = array_merge( $kw_parts, $cuisines );
            }
            if ( is_array( $dishes ) ) {
                $kw_parts = array_merge( $kw_parts, array_slice( $dishes, 0, 3 ) );
            }
        } elseif ( $silo === 'activity' ) {
            $cost      = get_post_meta( $pid, 'cash_cost_adult', true );
            $act_types = get_post_meta( $pid, 'activity_type', true );
            $inten     = (string) get_post_meta( $pid, 'intensity_level', true );
            $is_free   = is_numeric( $cost ) && (int) $cost === 0;
            if ( $is_free ) {
                $badge      = 'Free';
                $kw_parts[] = 'free';
            } elseif ( is_array( $act_types ) && ! empty( $act_types[0] ) ) {
                $badge = (string) $act_types[0];
            }
            $kw_parts[] = $inten;
            if ( is_array( $act_types ) ) {
                $kw_parts = array_merge( $kw_parts, $act_types );
            }
            if ( funna_meta_bool( $pid, 'is_stroller_friendly' ) || funna_meta_bool( $pid, 'is_family_friendly' ) ) {
                $kw_parts[] = 'family kids stroller';
            }
        } elseif ( $silo === 'destination' ) {
            $dtypes = get_post_meta( $pid, 'destination_types', true );
            $airpts = get_post_meta( $pid, 'closest_airports', true );
            if ( is_array( $dtypes ) ) {
                $kw_parts = array_merge( $kw_parts, $dtypes );
            }
            if ( is_array( $airpts ) ) {
                $kw_parts = array_merge( $kw_parts, $airpts );
            }
        }

        $kw_clean = strtolower( trim( preg_replace( '/\s+/', ' ', implode( ' ', array_filter( array_map( 'strval', $kw_parts ) ) ) ) ) );
        $rel_url  = wp_make_link_relative( get_permalink( $pid ) ) ?: get_permalink( $pid );
        $hero_img = funna_image_or_fallback(
            get_post_meta( $pid, 'hero_image_url', true ),
            isset( $silo_fallbacks[ $silo ] ) ? $silo_fallbacks[ $silo ] : $silo_fallbacks['destination']
        );

        if ( $silo === 'destination' && $d_key !== '' ) {
            $dest_map[ $d_key ] = array(
                'name'         => $title,
                'slug'         => $d_key,
                'url'          => $rel_url,
                'img'          => $hero_img,
                'region'       => $region,
                'region_slug'  => $geo['region_slug'],
                'country'      => $country,
                'country_slug' => $geo['country_slug'],
            );
        }

        $leaf_items[] = array(
            't'    => $title,
            'u'    => $rel_url,
            's'    => $silo,
            'loc'  => $loc,
            'b'    => $badge,
            'k'    => $kw_clean,
            'img'  => $hero_img,
            'dest' => isset( $geo['dest_slug'] ) ? (string) $geo['dest_slug'] : '',
            'reg'  => isset( $geo['region_slug'] ) ? (string) $geo['region_slug'] : '',
            'cnt'  => isset( $geo['country_slug'] ) ? (string) $geo['country_slug'] : '',
        );
    }

    // Start index with Higher-Level Hubs (Regions, Countries, States, Collections, Loyalty & Tools) + Credit Cards Hub
    $items = funna_build_higher_level_hubs( $dest_map, $slug_counts );
    $items[] = array(
        't'   => 'Best Travel & Hotel Credit Card Offers (Value Rankings)',
        'u'   => '/credit-cards/',
        's'   => 'card',
        'loc' => 'Verified Welcome Offers • Net-Fee & Year-1 Value Math',
        'b'   => 'Best Value Guide',
        'k'   => 'credit cards offers best value welcome bonus $0 annual fee no annual fee rent mortgage chase sapphire preferred reserve freedom amex gold platinum hilton aspire bilt marriott hyatt ihg venture x citi',
    );
    $items = array_merge( $items, $leaf_items );

    // Index all active, external-referral credit cards for instant Cmd+K offer discovery
    $cc_q = new WP_Query( array(
        'post_type'      => 'credit_cards',
        'post_status'    => 'publish',
        'posts_per_page' => 50,
        'no_found_rows'  => true,
    ) );
    foreach ( $cc_q->posts as $cp ) {
        $cid = (int) $cp->ID;
        if ( ! funna_meta_bool( $cid, 'is_active' ) ) {
            continue;
        }
        $ref_url = trim( (string) get_post_meta( $cid, 'referral_url', true ) );
        if ( ! funna_is_external_referral_url( $ref_url ) ) {
            continue;
        }
        $sid      = strtolower( trim( (string) get_post_meta( $cid, 'bq_sync_id', true ) ) );
        $cname    = html_entity_decode( wp_strip_all_tags( get_post_meta( $cid, 'card_name', true ) ?: get_the_title( $cid ) ), ENT_QUOTES, 'UTF-8' );
        $issuer   = trim( (string) get_post_meta( $cid, 'issuer', true ) );
        $eco      = trim( (string) get_post_meta( $cid, 'points_ecosystem', true ) );
        $bonus    = trim( (string) get_post_meta( $cid, 'current_bonus', true ) );
        $best_for = trim( (string) get_post_meta( $cid, 'best_for_tag', true ) );
        $perk     = trim( (string) get_post_meta( $cid, 'highlight_perk', true ) );
        $fee_raw  = get_post_meta( $cid, 'annual_fee', true );
        $fee_num  = is_numeric( $fee_raw ) ? (int) $fee_raw : 0;
        $fee_lbl  = is_numeric( $fee_raw ) ? ( $fee_num === 0 ? '$0 Annual Fee' : '$' . number_format( $fee_num ) . '/yr' ) : 'See Terms';
        $partners = get_post_meta( $cid, 'transfer_partners', true );
        $vprof    = funna_get_credit_card_value_profile( $sid, $fee_num );

        $cc_kw = array(
            'credit card offer',
            $cname,
            $issuer,
            $eco,
            $bonus,
            $best_for,
            $perk,
            $fee_lbl,
            $vprof['tier_badge'],
            $vprof['sweet_spot'],
            $fee_num === 0 ? '$0 annual fee no annual fee free card' : '',
            in_array( 'best-value', $vprof['categories'], true ) ? 'best value top pick' : '',
        );
        if ( is_array( $partners ) ) {
            $cc_kw = array_merge( $cc_kw, $partners );
        }
        $anchor = $sid !== '' ? '/credit-cards/#' . rawurlencode( $sid ) : '/credit-cards/';

        $items[] = array(
            't'   => $cname,
            'u'   => $anchor,
            's'   => 'card',
            'loc' => implode( ' • ', array_filter( array( $fee_lbl, $bonus ) ) ),
            'b'   => $vprof['tier_badge'],
            'k'   => strtolower( trim( preg_replace( '/\s+/', ' ', implode( ' ', array_filter( array_map( 'strval', $cc_kw ) ) ) ) ) ),
        );
    }

    set_transient( $cache_key, $items, 4 * HOUR_IN_SECONDS );
    return $items;
}

/**
 * Expand WordPress Native Search (/?s=...) to include all Fun-na CPTs and custom post meta fields.
 */
function funna_enhance_native_wp_search( $query ) {
    if ( is_admin() || ! $query->is_main_query() || ! $query->is_search() ) {
        return;
    }
    $query->set( 'post_type', array( 'destinations', 'accommodations', 'dining', 'activities', 'flight_routes', 'credit_cards' ) );
    $query->set( 'posts_per_page', 48 );
}
add_action( 'pre_get_posts', 'funna_enhance_native_wp_search' );

function funna_native_search_meta_sql( $clauses, $query ) {
    global $wpdb;
    if ( is_admin() || ! $query->is_main_query() || ! $query->is_search() ) {
        return $clauses;
    }
    $term = trim( (string) $query->get( 's' ) );
    if ( $term === '' ) {
        return $clauses;
    }
    $like      = '%' . $wpdb->esc_like( $term ) . '%';
    $meta_keys = "'destination_name','location_slug','country','region','loyalty_program_slug','accolade_badge','neighborhood','neighborhood_vibe','content_intro_vibe','content_review','award_sweet_spot_notes','card_name','issuer','points_ecosystem','best_for_tag','highlight_perk'";
    $sub_sql   = $wpdb->prepare(
        "SELECT DISTINCT post_id FROM {$wpdb->postmeta} WHERE meta_key IN ({$meta_keys}) AND meta_value LIKE %s",
        $like
    );

    // Expand state / country / region aliases (e.g. "Hawaii" -> maui/kauai/honolulu, "UK" -> United Kingdom)
    $alias_or_sql = '';
    $geo_cfg      = funna_get_geo_alias_and_state_config();
    $q_norm       = strtolower( trim( preg_replace( '/\s+/', ' ', $term ) ) );
    if ( isset( $geo_cfg['query_to_slugs_or_country'][ $q_norm ] ) ) {
        foreach ( $geo_cfg['query_to_slugs_or_country'][ $q_norm ] as $m_key => $vals ) {
            if ( ! empty( $vals ) && is_array( $vals ) ) {
                $placeholders = implode( ',', array_fill( 0, count( $vals ), '%s' ) );
                $prep_args    = array_merge( array( $m_key ), $vals );
                $alias_sub    = $wpdb->prepare(
                    "SELECT DISTINCT post_id FROM {$wpdb->postmeta} WHERE meta_key = %s AND meta_value IN ({$placeholders})",
                    $prep_args
                );
                $alias_or_sql .= " OR {$wpdb->posts}.ID IN ({$alias_sub})";
            }
        }
    }

    $title_sql = $wpdb->prepare( "{$wpdb->posts}.post_title LIKE %s", $like );
    $clauses['where'] = preg_replace(
        '/\(\(\(' . preg_quote( $wpdb->posts, '/' ) . '\.post_title LIKE[^)]+\)\)\)/',
        "(( {$title_sql} OR {$wpdb->posts}.ID IN ({$sub_sql}){$alias_or_sql} ))",
        $clauses['where'],
        1,
        $replaced
    );
    if ( empty( $replaced ) ) {
        $clauses['where'] .= " OR ( {$wpdb->posts}.post_status = 'publish' AND {$wpdb->posts}.post_type IN ('destinations','accommodations','dining','activities','flight_routes','credit_cards') AND ( {$wpdb->posts}.ID IN ({$sub_sql}){$alias_or_sql} ) )";
    }
    $clauses['distinct'] = 'DISTINCT';

    // Always prioritize Destination Guides first so country/region searches ("Japan", "Europe", "Hawaii") surface their cities at the top
    $clauses['orderby'] = "CASE {$wpdb->posts}.post_type "
        . "WHEN 'destinations' THEN 1 "
        . "WHEN 'accommodations' THEN 2 "
        . "WHEN 'activities' THEN 3 "
        . "WHEN 'dining' THEN 4 "
        . "WHEN 'credit_cards' THEN 5 "
        . "ELSE 6 END ASC, {$wpdb->posts}.post_title ASC";

    return $clauses;
}
add_filter( 'posts_clauses', 'funna_native_search_meta_sql', 10, 2 );

function funna_rest_get_search_index() {
    $items = funna_build_global_search_index();
    $resp  = new WP_REST_Response( $items, 200 );
    $resp->header( 'Cache-Control', 'public, max-age=300' );
    return $resp;
}

add_action( 'rest_api_init', function () {
    register_rest_route( 'funna/v1', '/search-index', array(
        'methods'             => 'GET',
        'callback'            => 'funna_rest_get_search_index',
        'permission_callback' => '__return_true',
    ) );
} );

function funna_render_global_search_modal() {
    if ( is_admin() ) {
        return;
    }
    get_template_part( 'template-parts/global-search-modal' );
}
add_action( 'wp_footer', 'funna_render_global_search_modal', 5 );

/**
 * POINTS FINDER (/points-finder/) — Stateless Virtual Route, SEO & Dataset Builder
 */
function funna_register_points_finder_route() {
    add_rewrite_rule( '^points-finder/?$', 'index.php?funna_points_finder=1', 'top' );
    add_rewrite_rule( '^transfer-partners/?$', 'index.php?funna_transfer_partners=1', 'top' );
    add_rewrite_rule( '^elite-status-perks/?$', 'index.php?funna_elite_status_perks=1', 'top' );
    add_rewrite_rule( '^compare/?$', 'index.php?funna_compare=1', 'top' );
    add_rewrite_rule( '^privacy-policy/?$', 'index.php?funna_privacy_policy=1', 'top' );
    add_rewrite_rule( '^terms-of-service/?$', 'index.php?funna_terms_of_service=1', 'top' );
    add_rewrite_rule( '^advertising-policy/?$', 'index.php?funna_advertising_policy=1', 'top' );
}
add_action( 'init', 'funna_register_points_finder_route', 12 );

function funna_points_finder_query_vars( $vars ) {
    $vars[] = 'funna_points_finder';
    $vars[] = 'funna_transfer_partners';
    $vars[] = 'funna_elite_status_perks';
    $vars[] = 'funna_compare';
    $vars[] = 'funna_privacy_policy';
    $vars[] = 'funna_terms_of_service';
    $vars[] = 'funna_advertising_policy';
    return $vars;
}
add_filter( 'query_vars', 'funna_points_finder_query_vars' );

function funna_is_points_finder() {
    return ( get_query_var( 'funna_points_finder' ) == '1' ) || is_page( 'points-finder' );
}

function funna_is_transfer_partners() {
    return ( get_query_var( 'funna_transfer_partners' ) == '1' ) || is_page( 'transfer-partners' ) || is_page_template( 'page-transfer-partners.php' );
}

function funna_is_elite_status_perks() {
    return ( get_query_var( 'funna_elite_status_perks' ) == '1' ) || is_page( 'elite-status-perks' ) || is_page_template( 'page-elite-status-perks.php' );
}

function funna_is_compare() {
    return ( get_query_var( 'funna_compare' ) == '1' ) || is_page( 'compare' ) || is_page_template( 'page-compare.php' );
}

function funna_is_privacy_policy() {
    return ( get_query_var( 'funna_privacy_policy' ) == '1' ) || is_page( 'privacy-policy' ) || is_page_template( 'page-privacy-policy.php' );
}

function funna_is_terms_of_service() {
    return ( get_query_var( 'funna_terms_of_service' ) == '1' ) || is_page( 'terms-of-service' ) || is_page_template( 'page-terms-of-service.php' );
}

function funna_is_advertising_policy() {
    return ( get_query_var( 'funna_advertising_policy' ) == '1' ) || is_page( 'advertising-policy' ) || is_page_template( 'page-advertising-policy.php' );
}

function funna_points_finder_template_include( $template ) {
    $virtual_map = array(
        'funna_is_points_finder'      => '/page-points-finder.php',
        'funna_is_transfer_partners'  => '/page-transfer-partners.php',
        'funna_is_elite_status_perks' => '/page-elite-status-perks.php',
        'funna_is_compare'            => '/page-compare.php',
        'funna_is_privacy_policy'     => '/page-privacy-policy.php',
        'funna_is_terms_of_service'   => '/page-terms-of-service.php',
        'funna_is_advertising_policy' => '/page-advertising-policy.php',
    );
    foreach ( $virtual_map as $fn => $rel_tpl ) {
        if ( function_exists( $fn ) && call_user_func( $fn ) ) {
            status_header( 200 );
            global $wp_query;
            if ( $wp_query ) {
                $wp_query->is_404 = false;
            }
            $full_tpl = get_template_directory() . $rel_tpl;
            if ( file_exists( $full_tpl ) ) {
                return $full_tpl;
            }
        }
    }
    return $template;
}
add_filter( 'template_include', 'funna_points_finder_template_include', 99 );

function funna_points_finder_document_title( $parts ) {
    if ( funna_is_points_finder() ) {
        $parts['title'] = 'Points Finder: Where Can My Points Take Me?';
    } elseif ( funna_is_transfer_partners() ) {
        $parts['title'] = 'Credit Card Transfer Partners Matrix';
    } elseif ( funna_is_elite_status_perks() ) {
        $parts['title'] = 'Hotel Elite Status & Credit Card Perks Guide';
    } elseif ( funna_is_compare() ) {
        $parts['title'] = 'Compare Points & Luxury Stays Head-to-Head';
    } elseif ( funna_is_privacy_policy() ) {
        $parts['title'] = 'Privacy Policy';
    } elseif ( funna_is_terms_of_service() ) {
        $parts['title'] = 'Terms of Service';
    } elseif ( funna_is_advertising_policy() ) {
        $parts['title'] = 'Advertising Policy & Cents-Per-Point Valuation Methodology';
    }
    return $parts;
}
add_filter( 'document_title_parts', 'funna_points_finder_document_title' );

function funna_points_finder_body_class( $classes ) {
    if ( funna_is_points_finder() ) {
        $classes[] = 'funna-points-finder-page';
    }
    if ( funna_is_transfer_partners() ) {
        $classes[] = 'funna-transfer-partners-page';
    }
    if ( funna_is_elite_status_perks() ) {
        $classes[] = 'funna-elite-perks-page';
    }
    if ( funna_is_compare() ) {
        $classes[] = 'funna-compare-page';
    }
    return $classes;
}
add_filter( 'body_class', 'funna_points_finder_body_class' );

function funna_get_points_finder_dataset() {
    $hyatt_rules = funna_get_hyatt_transfer_rules();
    $cache_key   = 'funna_pf_dataset_v6_' . $hyatt_rules['era'];
    $cached      = get_transient( $cache_key );
    if ( is_array( $cached ) && isset( $cached['stays'], $cached['routes'], $cached['cards'] ) ) {
        return $cached;
    }

    // 1. Stays (accommodations)
    $stays   = array();
    $regions = array();
    $stays_q = new WP_Query( array(
        'post_type'      => 'accommodations',
        'post_status'    => 'publish',
        'posts_per_page' => 1000,
        'no_found_rows'  => true,
    ) );
    $stay_fallback = 'https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=800&q=75';
    foreach ( $stays_q->posts as $p ) {
        $pid     = (int) $p->ID;
        $pts_low = get_post_meta( $pid, 'points_cost_low', true );
        if ( ! is_numeric( $pts_low ) || (float) $pts_low <= 0 ) {
            continue;
        }
        $pts_high   = get_post_meta( $pid, 'points_cost_high', true );
        $cash_low   = get_post_meta( $pid, 'cash_rate_low', true );
        $cash_high  = get_post_meta( $pid, 'cash_rate_high', true );
        $resort_fee = get_post_meta( $pid, 'resort_fee_cash', true );
        $geo        = funna_get_post_geo_meta( $pid );
        $loc_slug   = strtolower( trim( (string) get_post_meta( $pid, 'location_slug', true ) ) );
        $loyalty    = trim( (string) get_post_meta( $pid, 'loyalty_program_slug', true ) );
        $raw_tp     = get_post_meta( $pid, 'transfer_partners', true );
        $partners   = array();
        if ( is_array( $raw_tp ) ) {
            foreach ( $raw_tp as $tp ) {
                $t = trim( (string) $tp );
                if ( $t !== '' && ! in_array( $t, $partners, true ) ) {
                    $partners[] = $t;
                }
            }
        }
        $max_occ = get_post_meta( $pid, 'max_room_occupancy', true );
        $is_family = funna_meta_bool( $pid, 'is_family_friendly' )
            || funna_meta_bool( $pid, 'kids_club_available' )
            || funna_meta_bool( $pid, 'has_connecting_rooms' )
            || funna_meta_bool( $pid, 'has_zero_entry_pool' )
            || ( is_numeric( $max_occ ) && (int) $max_occ >= 4 );

        $raw_title   = html_entity_decode( wp_strip_all_tags( get_the_title( $pid ) ), ENT_QUOTES, 'UTF-8' );
        $short_title = trim( preg_replace( '/\s*[:|–—].*$/u', '', $raw_title ) ) ?: $raw_title;
        $reg_val     = $geo['region'];
        if ( $reg_val !== '' && ! in_array( $reg_val, $regions, true ) ) {
            $regions[] = $reg_val;
        }

        $stays[] = array(
            'id'                 => $pid,
            'title'              => $short_title,
            'full_title'         => $raw_title,
            'url'                => get_permalink( $pid ),
            'image'              => funna_image_or_fallback( get_post_meta( $pid, 'hero_image_url', true ), $stay_fallback ),
            'destination_name'   => $geo['destination_name'] ?: (string) get_post_meta( $pid, 'city', true ),
            'location_slug'      => $loc_slug,
            'region'             => $reg_val,
            'region_slug'        => $geo['region_slug'],
            'country'            => $geo['country'],
            'loyalty_program'    => $loyalty,
            'loyalty_label'      => funna_format_slug( $loyalty ) ?: 'Points Partner',
            'points_low'         => (int) round( (float) $pts_low ),
            'points_high'        => ( is_numeric( $pts_high ) && (float) $pts_high > 0 ) ? (int) round( (float) $pts_high ) : (int) round( (float) $pts_low ),
            'cash_low'           => ( is_numeric( $cash_low ) && (float) $cash_low > 0 ) ? (int) round( (float) $cash_low ) : 0,
            'cash_high'          => ( is_numeric( $cash_high ) && (float) $cash_high > 0 ) ? (int) round( (float) $cash_high ) : ( ( is_numeric( $cash_low ) && (float) $cash_low > 0 ) ? (int) round( (float) $cash_low ) : 0 ),
            'resort_fee'         => ( is_numeric( $resort_fee ) && (float) $resort_fee > 0 ) ? (int) round( (float) $resort_fee ) : 0,
            'waives_resort_fee'  => funna_meta_bool( $pid, 'waives_resort_fees_on_award' ),
            'is_family_friendly' => $is_family,
            'transfer_partners'  => $partners,
            'stay22_url'         => funna_build_stay22_booking_url( $pid, 'stay' ),
        );
    }
    sort( $regions );

    // 2. Airlines lookup map
    $airlines_map = array();
    $air_q = new WP_Query( array(
        'post_type'      => 'airlines',
        'post_status'    => 'publish',
        'posts_per_page' => 50,
        'no_found_rows'  => true,
    ) );
    foreach ( $air_q->posts as $ap ) {
        $aid  = (int) $ap->ID;
        $sid  = trim( (string) get_post_meta( $aid, 'bq_sync_id', true ) );
        $code = strtoupper( trim( (string) get_post_meta( $aid, 'airline_code', true ) ) );
        $info = array(
            'name'     => (string) ( get_post_meta( $aid, 'airline_name', true ) ?: get_the_title( $aid ) ),
            'program'  => (string) get_post_meta( $aid, 'points_program_name', true ),
            'alliance' => (string) get_post_meta( $aid, 'alliance', true ),
            'partners' => is_array( get_post_meta( $aid, 'transfer_partners', true ) ) ? get_post_meta( $aid, 'transfer_partners', true ) : array(),
        );
        if ( $sid !== '' ) {
            $airlines_map[ $sid ] = $info;
        }
        if ( $code !== '' ) {
            $airlines_map[ $code ] = $info;
        }
    }

    // 3. Flight Routes & deduplicated Origin Airports
    $routes       = array();
    $airports_map = array();
    $routes_q = new WP_Query( array(
        'post_type'      => 'flight_routes',
        'post_status'    => 'publish',
        'posts_per_page' => 800,
        'no_found_rows'  => true,
    ) );
    foreach ( $routes_q->posts as $rp ) {
        $rid        = (int) $rp->ID;
        $orig_code  = strtoupper( trim( (string) get_post_meta( $rid, 'origin_airport_code', true ) ) );
        $orig_city  = trim( (string) get_post_meta( $rid, 'origin_city_name', true ) );
        $dest_code  = strtoupper( trim( (string) get_post_meta( $rid, 'destination_airport_code', true ) ) );
        $dest_city  = trim( (string) get_post_meta( $rid, 'destination_city_name', true ) );
        $air_sid    = trim( (string) get_post_meta( $rid, 'airline_sync_id', true ) );
        $air_info   = isset( $airlines_map[ $air_sid ] ) ? $airlines_map[ $air_sid ] : array( 'name' => '', 'program' => '', 'alliance' => '', 'partners' => array() );
        $best_pts   = get_post_meta( $rid, 'best_points_to_use', true );
        $merged_tp  = array();
        foreach ( array_merge( is_array( $best_pts ) ? $best_pts : array(), $air_info['partners'] ) as $tp ) {
            $t = trim( (string) $tp );
            if ( $t !== '' && ! in_array( $t, $merged_tp, true ) ) {
                $merged_tp[] = $t;
            }
        }
        if ( $orig_code !== '' && ! isset( $airports_map[ $orig_code ] ) ) {
            $airports_map[ $orig_code ] = $orig_city !== '' ? "{$orig_code} — {$orig_city}" : $orig_code;
        }
        $gf_query = trim( 'Flights from ' . ( $orig_code ?: $orig_city ) . ' to ' . ( $dest_code ?: $dest_city ) );
        $routes[] = array(
            'id'                => $rid,
            'title'             => html_entity_decode( wp_strip_all_tags( get_the_title( $rid ) ), ENT_QUOTES, 'UTF-8' ),
            'url'               => get_permalink( $rid ),
            'origin_code'       => $orig_code,
            'origin_city'       => $orig_city,
            'dest_code'         => $dest_code,
            'dest_city'         => $dest_city,
            'duration'          => (string) get_post_meta( $rid, 'flight_duration_hours', true ),
            'is_direct'         => funna_meta_bool( $rid, 'is_direct_flight' ),
            'airline'           => $air_info['name'],
            'program'           => $air_info['program'],
            'sweet_spot_notes'  => (string) get_post_meta( $rid, 'award_sweet_spot_notes', true ),
            'transfer_partners' => $merged_tp,
            'google_flights_url'=> 'https://www.google.com/travel/flights?q=' . rawurlencode( $gf_query ),
        );
    }
    ksort( $airports_map );
    $airports = array();
    foreach ( $airports_map as $code => $label ) {
        $airports[] = array( 'code' => $code, 'label' => $label );
    }

    // 4. Active Credit Cards
    $cards = array();
    $cards_q = new WP_Query( array(
        'post_type'      => 'credit_cards',
        'post_status'    => 'publish',
        'posts_per_page' => 50,
        'no_found_rows'  => true,
    ) );
    foreach ( $cards_q->posts as $cp ) {
        $cid = (int) $cp->ID;
        if ( ! funna_meta_bool( $cid, 'is_active' ) ) {
            continue;
        }
        $ref_url = trim( (string) get_post_meta( $cid, 'referral_url', true ) );
        if ( ! funna_is_external_referral_url( $ref_url ) ) {
            continue;
        }
        $raw_tp  = get_post_meta( $cid, 'transfer_partners', true );
        $fee     = get_post_meta( $cid, 'annual_fee', true );
        $issuer  = (string) get_post_meta( $cid, 'issuer', true );
        $cname   = (string) ( get_post_meta( $cid, 'card_name', true ) ?: get_the_title( $cid ) );
        $cards[] = array(
            'id'        => $cid,
            'sync_id'   => (string) get_post_meta( $cid, 'bq_sync_id', true ),
            'name'      => $cname,
            'issuer'    => $issuer,
            'is_amex'   => funna_is_amex_card( $issuer, $cname ),
            'ecosystem' => (string) get_post_meta( $cid, 'points_ecosystem', true ),
            'bonus'     => (string) get_post_meta( $cid, 'current_bonus', true ),
            'spend'     => (string) get_post_meta( $cid, 'spend_requirement', true ),
            'fee'       => is_numeric( $fee ) ? '$' . number_format( (float) $fee ) . '/yr' : 'See Terms',
            'fee_num'   => is_numeric( $fee ) ? (int) $fee : 0,
            'perk'      => (string) get_post_meta( $cid, 'highlight_perk', true ),
            'best_for'  => (string) ( get_post_meta( $cid, 'best_for_tag', true ) ?: 'Top Points Pick' ),
            'url'       => $ref_url,
            'partners'  => is_array( $raw_tp ) ? array_values( array_map( 'strval', $raw_tp ) ) : array(),
        );
    }

    $dataset = array(
        'stays'            => $stays,
        'routes'           => $routes,
        'airports'         => $airports,
        'regions'          => $regions,
        'cards'            => $cards,
        'bilt_hyatt_mult'  => $hyatt_rules['bilt_multiplier'],
        'bilt_hyatt_ratio' => $hyatt_rules['bilt_ratio'],
        'chase_hyatt_ratio'=> $hyatt_rules['chase_ratio'],
    );
    set_transient( $cache_key, $dataset, HOUR_IN_SECONDS );
    return $dataset;
}

/**
 * Google Analytics 4 (GA4) Measurement ID & gtag.js injection on public front-end pages.
 * Skipped for WP Admin and logged-in administrators so editorial sessions don't pollute metrics.
 */
if ( ! defined( 'FUNNA_GA4_ID' ) ) {
    define( 'FUNNA_GA4_ID', 'G-GFN0FPBXH1' );
}

function funna_output_ga4_script() {
    if ( is_admin() || current_user_can( 'manage_options' ) ) {
        return;
    }
    $ga4_id = FUNNA_GA4_ID;
    if ( empty( $ga4_id ) ) {
        return;
    }
    ?>
<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=<?php echo esc_attr( $ga4_id ); ?>"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
  gtag('config', '<?php echo esc_js( $ga4_id ); ?>');
</script>
    <?php
}
add_action('wp_head', 'funna_output_ga4_script', 1);

/**
 * Microsoft Clarity Heatmaps & Session Replay (Priority 4)
 * Reads getenv('FUNNA_CLARITY_ID') ?: 'YOUR_CLARITY_PROJECT_ID'.
 * Skips injection if empty, placeholder 'YOUR_CLARITY_PROJECT_ID', WP Admin, or logged-in admins.
 */
if ( ! defined( 'FUNNA_CLARITY_ID' ) ) {
    $funna_env_clarity = getenv( 'FUNNA_CLARITY_ID' );
    define(
        'FUNNA_CLARITY_ID',
        ( is_string( $funna_env_clarity ) && trim( $funna_env_clarity ) !== '' )
            ? trim( $funna_env_clarity )
            : 'YOUR_CLARITY_PROJECT_ID'
    );
}

function funna_output_clarity_script() {
    if ( is_admin() || current_user_can( 'manage_options' ) ) {
        return;
    }
    $clarity_id = trim( (string) FUNNA_CLARITY_ID );
    if ( $clarity_id === '' || $clarity_id === 'YOUR_CLARITY_PROJECT_ID' ) {
        return;
    }
    ?>
<!-- Microsoft Clarity -->
<script type="text/javascript">
    (function(c,l,a,r,i,t,y){
        c[a]=c[a]||function(){(c[a].q=c[a].q||[]).push(arguments)};
        t=l.createElement(r);t.async=1;t.src="https://www.clarity.ms/tag/"+i;
        y=l.getElementsByTagName(r)[0];y.parentNode.insertBefore(t,y);
    })(window, document, "clarity", "script", "<?php echo esc_js( $clarity_id ); ?>");
</script>
    <?php
}
add_action( 'wp_head', 'funna_output_clarity_script', 2 );

/**
 * Stay22 Affiliate ID & native Allez deep-link builder for stays and activities.
 */
if ( ! defined( 'FUNNA_STAY22_AID' ) ) {
    define( 'FUNNA_STAY22_AID', 'funna' );
}

function funna_build_stay22_booking_url($post_id, $type = 'stay') {
    $raw_affiliate = trim((string) get_post_meta($post_id, 'booking_affiliate_url', true));
    if ($raw_affiliate !== '' && stripos($raw_affiliate, 'https://') === 0 && filter_var($raw_affiliate, FILTER_VALIDATE_URL)) {
        $host = strtolower((string) wp_parse_url($raw_affiliate, PHP_URL_HOST));
        $is_self_or_placeholder = (
            $host === '' ||
            strpos($host, 'fun-na.com') !== false ||
            strpos($host, 'example.com') !== false ||
            strpos($host, 'localhost') !== false ||
            strpos(strtolower($raw_affiliate), 'placeholder') !== false ||
            strpos(strtolower($raw_affiliate), 'example-') !== false
        );
        if (!$is_self_or_placeholder) {
            return $raw_affiliate;
        }
    }

    $raw_title   = html_entity_decode(wp_strip_all_tags(get_the_title($post_id)), ENT_QUOTES, 'UTF-8');
    $clean_title = trim(preg_replace('/\s*[:|–—].*$/u', '', $raw_title));
    if ($clean_title === '') {
        $clean_title = trim($raw_title);
    }

    $geo     = funna_get_post_geo_meta($post_id);
    $street  = trim((string) get_post_meta($post_id, 'street_address', true));
    $dest    = !empty($geo['destination_name']) ? trim((string) $geo['destination_name']) : trim((string) get_post_meta($post_id, 'city', true));
    $country = !empty($geo['country']) ? trim((string) $geo['country']) : '';

    $parts = array();
    if ($clean_title !== '') {
        $parts[] = $clean_title;
    }

    if ($type === 'stay') {
        $loc_parts = array();
        if ($street !== '' && stripos($clean_title, $street) === false) {
            $loc_parts[] = $street;
        }
        if ($dest !== '') {
            $loc_parts[] = $dest;
        }
        if ($country !== '' && strcasecmp($country, $dest) !== 0) {
            $loc_parts[] = $country;
        }
        $address = implode(', ', array_filter($loc_parts));
        if ($address === '') {
            $address = $clean_title;
        }
        // Use Stay22's native /allez/booking + hotelname= resolver so Booking.com lands directly
        // on the exact property ID (dest_type=hotel&dest_id=...) or /hotel/{cc}/{slug}.html page.
        return 'https://www.stay22.com/allez/booking?aid=' . rawurlencode(FUNNA_STAY22_AID)
            . '&hotelname=' . rawurlencode($clean_title)
            . '&address=' . rawurlencode($address);
    }

    // Activity -> clean landmark query routed through Stay22 Allez GetYourGuide
    $landmark_q = preg_replace('/^(conquering|exploring|discovering|experiencing|visiting|inside|walking|strolling|touring)\s+(the\s+)?/iu', '', $clean_title);
    $landmark_q = trim((string) $landmark_q) ?: $clean_title;
    $q_parts    = array($landmark_q);
    if ($dest !== '' && stripos($landmark_q, $dest) === false) {
        $q_parts[] = $dest;
    }
    $gyg_target = 'https://www.getyourguide.com/s/?q=' . rawurlencode(implode(' ', array_filter($q_parts)));
    return 'https://www.stay22.com/allez/getyourguide?aid=' . rawurlencode(FUNNA_STAY22_AID) . '&link=' . rawurlencode($gyg_target);
}

/**
 * Stay22 Script (Nova, Spark, and automatic link conversion) on all public front-end pages.
 */
function funna_output_stay22_script() {
    if (is_admin()) {
        return;
    }
    ?>
<script>
  (function (s, t, a, y, twenty, two) {
    s.Stay22 = s.Stay22 || {};
    s.Stay22.params = { lmaID: '6b10a7761f26c40d5f3b76c7' };
    twenty = t.createElement(a);
    two = t.getElementsByTagName(a)[0];
    twenty.async = 1;
    twenty.src = y;
    two.parentNode.insertBefore(twenty, two);
  })(window, document, 'script', 'https://lma.stay22.com/letmeallez.js');
</script>
    <?php
}
add_action('wp_head', 'funna_output_stay22_script', 20);

/**
 * BEST PARTNERS TO USE & TOP 10 REDEMPTIONS HELPERS (Destinations + Homepage)
 */
function funna_get_partner_ecosystem_details( $partner_name ) {
    $hyatt = funna_get_hyatt_transfer_rules();
    $low   = strtolower( trim( (string) $partner_name ) );
    if ( strpos( $low, 'chase' ) !== false || strpos( $low, 'ultimate' ) !== false ) {
        return array(
            'code'       => 'chase',
            'name'       => 'Chase Ultimate Rewards',
            'short'      => 'Chase',
            'badge'      => 'UR',
            'ratio_note' => 'Hyatt 1:1 (Reserve) / 4:3 (Preferred) • 1:1 United, Aeroplan, BA & Flying Blue',
        );
    }
    if ( strpos( $low, 'amex' ) !== false || strpos( $low, 'american express' ) !== false || strpos( $low, 'membership' ) !== false ) {
        return array(
            'code'       => 'amex',
            'name'       => 'Amex Membership Rewards',
            'short'      => 'Amex',
            'badge'      => 'MR',
            'ratio_note' => '1:2 Hilton / 1:1 Air → Hilton, Marriott, Delta, ANA, Aeroplan & BA',
        );
    }
    if ( strpos( $low, 'bilt' ) !== false ) {
        $bilt_hyatt_short = $hyatt['is_post_2027'] ? 'Hyatt 4:3' : 'Hyatt 1:1 (thru Dec 31, 2026; 4:3 Jan 1, 2027)';
        return array(
            'code'       => 'bilt',
            'name'       => 'Bilt Rewards',
            'short'      => 'Bilt',
            'badge'      => 'BT',
            'ratio_note' => $bilt_hyatt_short . ' • 1:1 Atmos Rewards, United, Aeroplan, JAL & IHG',
        );
    }
    if ( strpos( $low, 'capital one' ) !== false || strpos( $low, 'capone' ) !== false ) {
        return array(
            'code'       => 'capital_one',
            'name'       => 'Capital One Miles',
            'short'      => 'Capital One',
            'badge'      => 'C1',
            'ratio_note' => '1:1 Instant → Wyndham, Choice, Aeroplan, BA, JAL & Flying Blue',
        );
    }
    if ( strpos( $low, 'citi' ) !== false || strpos( $low, 'thankyou' ) !== false ) {
        return array(
            'code'       => 'citi',
            'name'       => 'Citi ThankYou Points',
            'short'      => 'Citi',
            'badge'      => 'TY',
            'ratio_note' => '1:2 Choice / 1:1 Air → American Airlines, Choice, Wyndham & Flying Blue',
        );
    }
    return array(
        'code'       => 'all',
        'name'       => trim( (string) $partner_name ),
        'short'      => trim( (string) $partner_name ),
        'badge'      => strtoupper( substr( preg_replace( '/[^a-zA-Z]/', '', (string) $partner_name ), 0, 2 ) ?: 'PT' ),
        'ratio_note' => '1:1 Transfer Partner',
    );
}

function funna_loyalty_partner_meta( $loyalty_slug ) {
    $hyatt = funna_get_hyatt_transfer_rules();
    $slug  = strtolower( trim( (string) $loyalty_slug ) );
    $map   = array(
        'world-of-hyatt'       => array( 'badge' => $hyatt['partner_badge'],                             'eco' => array( 'chase', 'bilt' ),                      'tag' => '$0 Resort Fee Sweet Spot' ),
        'hilton-honors'        => array( 'badge' => 'Amex 1:2 → Hilton Honors (5th Night Free)',         'eco' => array( 'amex' ),                               'tag' => '5th Night Free Play' ),
        'marriott-bonvoy'      => array( 'badge' => 'Chase / Amex 1:1 → Marriott (5th Night Free)',      'eco' => array( 'chase', 'amex' ),                      'tag' => 'Stay 5, Pay 4 Value' ),
        'ihg-one-rewards'      => array( 'badge' => 'Chase / Bilt 1:1 → IHG (4th Night Free w/ Card)',   'eco' => array( 'chase', 'bilt' ),                      'tag' => 'IHG 4th Night Sweet Spot' ),
        'choice-privileges'    => array( 'badge' => 'Citi 1:2 / CapOne & Amex 1:1 → Choice Privileges',  'eco' => array( 'citi', 'capital_one', 'amex' ),        'tag' => 'Citi 1:2 Sweet Spot' ),
        'wyndham-rewards'      => array( 'badge' => 'Capital One / Citi 1:1 → Wyndham Rewards',          'eco' => array( 'capital_one', 'citi' ),                'tag' => 'Fixed-Tier Redemption' ),
        'accor-live-limitless' => array( 'badge' => 'Bilt 3:2 / CapOne & Citi 2:1 → Accor ALL',          'eco' => array( 'bilt', 'capital_one', 'citi' ),        'tag' => 'Fixed Euro Value' ),
        'independent-luxury'   => array( 'badge' => 'Amex FHR / Chase The Edit / Citi LHW',              'eco' => array( 'amex', 'chase', 'citi', 'capital_one' ), 'tag' => 'Luxury Portal Perks' ),
    );
    return isset( $map[ $slug ] ) ? $map[ $slug ] : $map['independent-luxury'];
}

function funna_hydrate_redemption_stay_card( $stay_post_id, $rank, $override = array() ) {
    $pid = (int) $stay_post_id;
    $pts_low  = (float) get_post_meta( $pid, 'points_cost_low', true );
    $pts_high = (float) get_post_meta( $pid, 'points_cost_high', true );
    if ( $pts_low <= 0 ) {
        return null;
    }
    if ( $pts_high < $pts_low ) {
        $pts_high = $pts_low;
    }
    $cash_low   = (float) get_post_meta( $pid, 'cash_rate_low', true );
    $cash_high  = (float) get_post_meta( $pid, 'cash_rate_high', true );
    if ( $cash_high < $cash_low ) {
        $cash_high = $cash_low;
    }
    $resort_fee = max( 0.0, (float) get_post_meta( $pid, 'resort_fee_cash', true ) );
    $waives     = funna_meta_bool( $pid, 'waives_resort_fees_on_award' );
    $mid_pts    = ( $pts_low + $pts_high ) / 2.0;
    $mid_cash   = ( ( $cash_low + $cash_high ) / 2.0 ) + ( $waives ? $resort_fee : 0.0 );
    $cpp        = ( $mid_pts > 0 && $mid_cash > 0 ) ? round( ( $mid_cash / $mid_pts ) * 100.0, 2 ) : 0.0;

    $loyalty_slug = strtolower( trim( (string) get_post_meta( $pid, 'loyalty_program_slug', true ) ) );
    $lmeta        = funna_loyalty_partner_meta( $loyalty_slug );
    $geo          = funna_get_post_geo_meta( $pid );
    $raw_title    = html_entity_decode( wp_strip_all_tags( get_the_title( $pid ) ), ENT_QUOTES, 'UTF-8' );
    $short_title  = trim( preg_replace( '/\s*[:|–—].*$/u', '', $raw_title ) ) ?: $raw_title;
    $nbhd         = trim( (string) get_post_meta( $pid, 'neighborhood_vibe', true ) );
    $dest_name    = $geo['destination_name'] ?: (string) get_post_meta( $pid, 'city', true );
    $country      = $geo['country'];

    $stay_fb = 'https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=900&q=80';

    if ( $pts_high > $pts_low ) {
        $pts_label = funna_format_points_k( $pts_low ) . '–' . funna_format_points_k( $pts_high ) . ' pts/nt';
    } else {
        $pts_label = funna_format_points_k( $pts_low ) . ' pts/nt';
    }
    if ( $cash_low > 0 && $cash_high > $cash_low ) {
        $cash_label = '$' . number_format( $cash_low ) . '–$' . number_format( $cash_high ) . '/nt';
    } elseif ( $cash_low > 0 ) {
        $cash_label = 'From $' . number_format( $cash_low ) . '/nt';
    } else {
        $cash_label = 'Rates Vary';
    }

    $ecosystems = ( ! empty( $override['ecosystems'] ) && is_array( $override['ecosystems'] ) )
        ? array_values( array_unique( array_map( 'strtolower', array_map( 'strval', $override['ecosystems'] ) ) ) )
        : $lmeta['eco'];

    $default_why = sprintf(
        'Delivers ~%s¢ per point against %s cash rates via %s%s.',
        number_format( $cpp, 2 ),
        $cash_label,
        $lmeta['badge'],
        $waives ? ', with resort/destination fees waived on award nights' : ''
    );

    return array(
        'rank'             => (int) $rank,
        'post_id'          => $pid,
        'bq_sync_id'       => (string) get_post_meta( $pid, 'bq_sync_id', true ),
        'title'            => $short_title,
        'full_title'       => $raw_title,
        'url'              => get_permalink( $pid ),
        'image'            => funna_image_or_fallback( get_post_meta( $pid, 'hero_image_url', true ), $stay_fb ),
        'destination_name' => $dest_name,
        'country'          => $country,
        'neighborhood'     => $nbhd,
        'loyalty_slug'     => $loyalty_slug,
        'loyalty_label'    => funna_format_slug( $loyalty_slug ) ?: 'Points Partner',
        'tier'             => (string) get_post_meta( $pid, 'category_tier', true ),
        'partner_badge'    => ( $loyalty_slug === 'world-of-hyatt' ) ? $lmeta['badge'] : ( ! empty( $override['partner_badge'] ) ? (string) $override['partner_badge'] : $lmeta['badge'] ),
        'ecosystems'       => $ecosystems,
        'sweet_spot_tag'   => ! empty( $override['sweet_spot_tag'] ) ? (string) $override['sweet_spot_tag'] : $lmeta['tag'],
        'points_low'       => (int) round( $pts_low ),
        'points_high'      => (int) round( $pts_high ),
        'points_label'     => $pts_label,
        'cash_low'         => (int) round( $cash_low ),
        'cash_high'        => (int) round( $cash_high ),
        'cash_label'       => $cash_label,
        'cpp'              => $cpp,
        'cpp_label'        => $cpp > 0 ? number_format( $cpp, 2 ) . '¢/pt' : 'Sweet Spot',
        'waives_fees'      => $waives,
        'resort_fee'       => (int) round( $resort_fee ),
        'why_it_wins'      => ! empty( $override['why_it_wins'] ) ? (string) $override['why_it_wins'] : $default_why,
        'stay22_url'       => funna_build_stay22_booking_url( $pid, 'stay' ),
    );
}

function funna_hydrate_boutique_cash_stay_card( $stay_post_id ) {
    $pid          = (int) $stay_post_id;
    $loyalty_slug = strtolower( trim( (string) get_post_meta( $pid, 'loyalty_program_slug', true ) ) );
    $pts_low      = (float) get_post_meta( $pid, 'points_cost_low', true );
    if ( $loyalty_slug !== '' && $loyalty_slug !== 'independent-cash' && $loyalty_slug !== 'independent-luxury' && $pts_low > 0 ) {
        return null;
    }
    $cash_low  = (float) get_post_meta( $pid, 'cash_rate_low', true );
    $cash_high = (float) get_post_meta( $pid, 'cash_rate_high', true );
    if ( $cash_high < $cash_low ) {
        $cash_high = $cash_low;
    }
    if ( $cash_low > 0 && $cash_high > $cash_low ) {
        $cash_label = '$' . number_format( $cash_low ) . '–$' . number_format( $cash_high ) . '/nt';
    } elseif ( $cash_low > 0 ) {
        $cash_label = 'From $' . number_format( $cash_low ) . '/nt';
    } else {
        $cash_label = 'Check Live Rates';
    }

    $geo         = funna_get_post_geo_meta( $pid );
    $raw_title   = html_entity_decode( wp_strip_all_tags( get_the_title( $pid ) ), ENT_QUOTES, 'UTF-8' );
    $short_title = trim( preg_replace( '/\s*[:|–—].*$/u', '', $raw_title ) ) ?: $raw_title;
    $nbhd        = trim( (string) get_post_meta( $pid, 'neighborhood_vibe', true ) );
    $dest_name   = $geo['destination_name'] ?: (string) get_post_meta( $pid, 'city', true );
    $stay_fb     = 'https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=900&q=80';
    $vibe_snip   = funna_seo_clean_text( (string) get_post_meta( $pid, 'content_intro_vibe', true ), 165 );

    return array(
        'rank'             => 0,
        'is_independent'   => true,
        'post_id'          => $pid,
        'bq_sync_id'       => (string) get_post_meta( $pid, 'bq_sync_id', true ),
        'title'            => $short_title,
        'full_title'       => $raw_title,
        'url'              => get_permalink( $pid ),
        'image'            => funna_image_or_fallback( get_post_meta( $pid, 'hero_image_url', true ), $stay_fb ),
        'destination_name' => $dest_name,
        'country'          => $geo['country'],
        'neighborhood'     => $nbhd,
        'loyalty_slug'     => 'independent-cash',
        'loyalty_label'    => 'Boutique / Cash & Portal Stay',
        'tier'             => 'Boutique / Cash & Portal Stay',
        'partner_badge'    => 'Boutique / Cash & Portal Stay',
        'ecosystems'       => array(),
        'sweet_spot_tag'   => 'Boutique / Cash & Portal Stay',
        'points_low'       => 0,
        'points_high'      => 0,
        'points_label'     => 'Cash / Portal Stay',
        'cash_low'         => (int) round( $cash_low ),
        'cash_high'        => (int) round( $cash_high ),
        'cash_label'       => $cash_label,
        'cpp'              => 0.0,
        'cpp_label'        => 'Boutique / Cash & Portal Stay',
        'waives_fees'      => false,
        'resort_fee'       => 0,
        'why_it_wins'      => $vibe_snip !== ''
            ? $vibe_snip
            : 'Independent boutique property—book directly with cash or via luxury credit card travel portals (Amex Fine Hotels + Resorts® / Chase Travel℠).',
        'stay22_url'       => funna_build_stay22_booking_url( $pid, 'stay' ),
    );
}

function funna_resolve_top_redemptions( $dest_post_id = 0 ) {
    // 1. Per-Destination Ranked Cents-Per-Point Stays (+ Curated Boutique Cash/Portal Stays placed after ranked points properties)
    if ( $dest_post_id > 0 ) {
        $raw_json  = get_post_meta( $dest_post_id, 'top_redemptions_json', true );
        $decoded   = is_string( $raw_json ) ? json_decode( $raw_json, true ) : ( is_array( $raw_json ) ? $raw_json : null );
        $overrides = array();
        if ( is_array( $decoded ) ) {
            foreach ( $decoded as $entry ) {
                if ( is_array( $entry ) && ! empty( $entry['bq_sync_id'] ) ) {
                    $overrides[ trim( (string) $entry['bq_sync_id'] ) ] = $entry;
                }
            }
        }

        $loc_slug = trim( (string) get_post_meta( $dest_post_id, 'location_slug', true ) );
        $top_acc  = get_post_meta( $dest_post_id, 'top_accommodation_ids', true );
        $clauses  = array();
        if ( $loc_slug !== '' ) {
            $clauses[] = array( 'key' => 'location_slug', 'value' => $loc_slug, 'compare' => '=' );
        }
        $sync_pool = array_values( array_unique( array_filter( array_merge(
            array_keys( $overrides ),
            is_array( $top_acc ) ? array_map( 'strval', $top_acc ) : array()
        ) ) ) );
        if ( ! empty( $sync_pool ) ) {
            $clauses[] = array( 'key' => 'bq_sync_id', 'value' => $sync_pool, 'compare' => 'IN' );
        }
        if ( empty( $clauses ) ) {
            return array();
        }
        $meta_query = count( $clauses ) > 1 ? array_merge( array( 'relation' => 'OR' ), $clauses ) : $clauses;

        $fq = new WP_Query( array(
            'post_type'      => 'accommodations',
            'post_status'    => 'publish',
            'posts_per_page' => 50,
            'no_found_rows'  => true,
            'meta_query'     => $meta_query,
        ) );

        $points_pool   = array();
        $boutique_pool = array();
        $seen_titles   = array();

        foreach ( $fq->posts as $fp ) {
            $sid = trim( (string) get_post_meta( $fp->ID, 'bq_sync_id', true ) );
            $ovr = ( $sid !== '' && isset( $overrides[ $sid ] ) ) ? $overrides[ $sid ] : array();
            $pts_card = funna_hydrate_redemption_stay_card( $fp->ID, 99, $ovr );
            if ( $pts_card ) {
                $tk = strtolower( $pts_card['title'] );
                if ( isset( $seen_titles[ $tk ] ) ) {
                    continue;
                }
                $seen_titles[ $tk ]    = true;
                $pts_card['is_independent'] = false;
                $points_pool[]         = $pts_card;
            } else {
                $ind_card = funna_hydrate_boutique_cash_stay_card( $fp->ID );
                if ( $ind_card ) {
                    $tk = strtolower( $ind_card['title'] );
                    if ( isset( $seen_titles[ $tk ] ) ) {
                        continue;
                    }
                    $seen_titles[ $tk ] = true;
                    $boutique_pool[]    = $ind_card;
                }
            }
        }

        // Strictly sort points-bookable properties highest CPP first, then highest cash rate
        usort( $points_pool, function ( $a, $b ) {
            if ( abs( $b['cpp'] - $a['cpp'] ) > 0.005 ) {
                return $b['cpp'] <=> $a['cpp'];
            }
            return $b['cash_low'] <=> $a['cash_low'];
        } );
        $items_out = array();
        foreach ( array_slice( $points_pool, 0, 10 ) as $idx => $pcard ) {
            $pcard['rank'] = $idx + 1;
            $items_out[]   = $pcard;
        }

        // Place curated Boutique / Cash & Portal stays cleanly AFTER ranked points properties (up to 4)
        usort( $boutique_pool, function ( $a, $b ) {
            return $b['cash_low'] <=> $a['cash_low'];
        } );
        foreach ( array_slice( $boutique_pool, 0, 4 ) as $bcard ) {
            $items_out[] = $bcard;
        }

        return $items_out;
    }

    // 2. Sitewide Global Hall-of-Fame Top 10 Redemptions (Homepage)
    $hyatt_rules = funna_get_hyatt_transfer_rules();
    $top10_key   = 'funna_global_top10_v3_' . $hyatt_rules['era'];
    $cached      = get_transient( $top10_key );
    if ( is_array( $cached ) && count( $cached ) >= 8 ) {
        return $cached;
    }

    $hyatt_verb = $hyatt_rules['is_post_2027']
        ? 'Chase (1:1 Reserve / 4:3 Preferred) & Bilt (4:3) transfers'
        : 'Chase (1:1 Reserve / 4:3 Preferred) & Bilt (1:1 through Dec 31, 2026) transfers';

    $hall_of_fame_specs = array(
        array(
            'kw'             => 'Alila Ventana Big Sur',
            'sweet_spot_tag' => 'All-Inclusive Hyatt Legend',
            'why_it_wins'    => 'Our #1 domestic points sweet spot: ' . $hyatt_verb . ' cover gourmet breakfast, lunch, dinner, and Big Sur redwood experiences against $1,800–$2,500/night cash rates with $0 resort fees.',
        ),
        array(
            'kw'             => 'Park Hyatt Kyoto',
            'sweet_spot_tag' => '#1 Global Hyatt Gem',
            'why_it_wins'    => 'Tucked into historic Higashiyama steps from Yasaka Pagoda, cash rates routinely top $1,800–$2,800/night while ' . $hyatt_verb . ' unlock standard rooms from 35k–45k World of Hyatt points.',
        ),
        array(
            'kw'             => 'Park Hyatt Maldives Hadahaa',
            'sweet_spot_tag' => 'Bucket-List Island Value',
            'why_it_wins'    => 'Private-island villas above one of the Maldives\' healthiest house reefs from 25k–35k Hyatt points/night via ' . $hyatt_verb . '—frequently topping 4.0¢+ per point.',
        ),
        array(
            'kw'             => 'Waldorf Astoria Maldives Ithaafushi',
            'sweet_spot_tag' => 'Hilton 5th Night Free Icon',
            'why_it_wins'    => 'Massive 2,500+ sq. ft. reef & overwater pool villas command $2,500–$4,000/night in cash; stack Amex transfers, Hilton Free Night Certificates, or Elite 5th Night Free for unrivaled luxury.',
        ),
        array(
            'kw'             => 'Al Maha',
            'sweet_spot_tag' => 'Full-Board + Desert Safaris',
            'why_it_wins'    => 'Marriott Bonvoy\'s crown-jewel desert reserve includes three daily gourmet meals, a private heated infinity pool Bedouin suite, and two daily desert excursions (camel treks, falconry, dune drives) on points.',
        ),
        array(
            'kw'             => 'Conrad Bora Bora Nui',
            'sweet_spot_tag' => '5th Night Free Overwater',
            'why_it_wins'    => 'Iconic Mount Otemanu lagoon views where Hilton Silver+ elites stretch 4 nights of points into 5 nights with $0 resort fees via Amex Membership Rewards or Hilton Aspire certificates.',
        ),
        array(
            'kw'             => 'Park Hyatt Paris-Vendôme',
            'sweet_spot_tag' => 'Palace-Rated Paris Icon',
            'why_it_wins'    => 'Official French "Palace" distinction steps from Place Vendôme and the Louvre; ' . $hyatt_verb . ' save $1,200–$2,100/night in cash, with complimentary Pur\'/Café Jeanne breakfast for Globalists.',
        ),
        array(
            'kw'             => 'Impression Isla Mujeres',
            'sweet_spot_tag' => 'Ultra-Luxe All-Inclusive',
            'why_it_wins'    => 'Arrive via private catamaran from Cancún to an adults-only cliffside sanctuary with unlimited top-shelf dining, spirits, and oceanfront infinity pools via ' . $hyatt_verb . ' to Hyatt.',
        ),
        array(
            'kw'             => 'Andaz Maui',
            'sweet_spot_tag' => 'Wailea Waived-Fee Favorite',
            'why_it_wins'    => 'Tiered infinity pools on Mokapu Beach in Wailea where World of Hyatt awards waive hefty Hawaiian resort fees and beat $900–$1,500/night cash rates via ' . $hyatt_verb . '.',
        ),
        array(
            'kw'             => 'Park Hyatt New York',
            'sweet_spot_tag' => 'Billionaires\' Row Flagship',
            'why_it_wins'    => 'Soaring Manhattan suites across from Carnegie Hall with an indoor lap pool playing underwater Carnegie acoustics—unlocked via ' . $hyatt_verb . ' with $0 destination fees.',
        ),
    );

    $all_q = new WP_Query( array(
        'post_type'      => 'accommodations',
        'post_status'    => 'publish',
        'posts_per_page' => 1000,
        'no_found_rows'  => true,
    ) );

    $global_items = array();
    $used_pids    = array();

    foreach ( $hall_of_fame_specs as $spec ) {
        $kw_low = strtolower( $spec['kw'] );
        foreach ( $all_q->posts as $sp ) {
            if ( in_array( (int) $sp->ID, $used_pids, true ) ) {
                continue;
            }
            $t_low = strtolower( wp_strip_all_tags( get_the_title( $sp->ID ) ) );
            if ( strpos( $t_low, $kw_low ) !== false ) {
                $card = funna_hydrate_redemption_stay_card( $sp->ID, count( $global_items ) + 1, $spec );
                if ( $card ) {
                    $global_items[] = $card;
                    $used_pids[]    = (int) $sp->ID;
                    break;
                }
            }
        }
    }

    set_transient( $top10_key, $global_items, HOUR_IN_SECONDS );
    return $global_items;
}

/**
 * MY TRIP / SAVED ITINERARY HELPERS & /wp-json/funna/v1/trip-hydrate ENDPOINT
 * 100% client-side (localStorage) — zero PHP sessions or cookies so Cloudflare edge cache stays intact.
 */
function funna_dining_price_tier_estimate( $price_tier ) {
    $raw   = trim( (string) $price_tier );
    $count = substr_count( $raw, '$' );
    if ( $count <= 0 ) {
        return 55;
    }
    if ( $count === 1 ) {
        return 25;
    }
    if ( $count === 2 ) {
        return 55;
    }
    if ( $count === 3 ) {
        return 110;
    }
    return 220;
}

function funna_build_trip_item_payload( $post_id ) {
    $pid = (int) $post_id;
    if ( $pid <= 0 || get_post_status( $pid ) !== 'publish' ) {
        return null;
    }

    $pt       = get_post_type( $pid );
    $silo_map = array(
        'accommodations' => 'stay',
        'dining'         => 'dining',
        'activities'     => 'activity',
    );
    if ( ! isset( $silo_map[ $pt ] ) ) {
        return null;
    }
    $silo = $silo_map[ $pt ];

    $fallbacks = array(
        'stay'     => 'https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=800&q=75',
        'dining'   => 'https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=800&q=75',
        'activity' => 'https://images.unsplash.com/photo-1469474968028-56623f02e42e?auto=format&fit=crop&w=800&q=75',
    );

    $raw_title = html_entity_decode( wp_strip_all_tags( get_the_title( $pid ) ), ENT_QUOTES, 'UTF-8' );
    $title     = trim( preg_replace( '/\s*[:|–—].*$/u', '', $raw_title ) );
    if ( $title === '' ) {
        $title = trim( $raw_title );
    }

    $permalink = get_permalink( $pid );
    $rel_url   = $permalink ? ( wp_make_link_relative( $permalink ) ?: $permalink ) : '';
    $img       = funna_image_or_fallback( get_post_meta( $pid, 'hero_image_url', true ), $fallbacks[ $silo ] );

    $geo      = funna_get_post_geo_meta( $pid );
    $loc_slug = strtolower( trim( (string) get_post_meta( $pid, 'location_slug', true ) ) );
    $city     = trim( (string) ( $geo['destination_name'] ?: get_post_meta( $pid, 'city', true ) ) );
    if ( $city === '' && $loc_slug !== '' ) {
        $city = funna_format_slug( $loc_slug );
    }
    $country = trim( (string) $geo['country'] );
    if ( $city !== '' && $country !== '' && strcasecmp( $city, $country ) !== 0 ) {
        $loc = $city . ', ' . $country;
    } else {
        $loc = $city !== '' ? $city : $country;
    }

    $payload = array(
        'id'    => $pid,
        'silo'  => $silo,
        'title' => $title,
        'url'   => $rel_url,
        'img'   => $img,
        'loc'   => $loc,
        'city'  => $city,
        'slug'  => $loc_slug,
    );

    if ( $silo === 'stay' ) {
        $prog           = strtolower( trim( (string) get_post_meta( $pid, 'loyalty_program_slug', true ) ) );
        $pts_raw        = get_post_meta( $pid, 'points_cost_low', true );
        $is_independent = ( $prog === 'independent-cash' || $prog === 'independent-luxury' || ! is_numeric( $pts_raw ) || (float) $pts_raw <= 0 );
        $cash_raw       = get_post_meta( $pid, 'cash_rate_low', true );
        $raw_tp         = get_post_meta( $pid, 'transfer_partners', true );
        $partners       = array();
        if ( ! $is_independent && is_array( $raw_tp ) ) {
            $partners = array_values( array_unique( array_filter( array_map( 'trim', array_map( 'strval', $raw_tp ) ) ) ) );
        }

        $payload['pts']      = $is_independent ? 0 : (int) round( (float) $pts_raw );
        $payload['cash']     = ( is_numeric( $cash_raw ) && (float) $cash_raw > 0 ) ? (int) round( (float) $cash_raw ) : 0;
        $payload['prog']     = $prog !== '' ? $prog : ( $is_independent ? 'independent-cash' : '' );
        $payload['partners'] = $partners;
        $payload['book_url'] = funna_build_stay22_booking_url( $pid, 'stay' );
    } elseif ( $silo === 'dining' ) {
        $price_tier = trim( (string) get_post_meta( $pid, 'price_tier', true ) ) ?: '$$';
        $accolade   = trim( (string) get_post_meta( $pid, 'accolade_badge', true ) );
        $cuisines   = get_post_meta( $pid, 'cuisine_type', true );
        $badge      = '';
        if ( $accolade !== '' && strcasecmp( $accolade, 'Local Classic' ) !== 0 ) {
            $badge = $accolade;
        } elseif ( is_array( $cuisines ) && ! empty( $cuisines[0] ) ) {
            $badge = trim( (string) $cuisines[0] );
        } else {
            $badge = 'Curated Dining';
        }

        $payload['price'] = $price_tier;
        $payload['cash']  = funna_dining_price_tier_estimate( $price_tier );
        $payload['badge'] = $badge;
    } else {
        $cost_raw = get_post_meta( $pid, 'cash_cost_adult', true );
        $dur_raw  = get_post_meta( $pid, 'duration_hours', true );
        $dur_fmt  = ( is_numeric( $dur_raw ) && (float) $dur_raw > 0 )
            ? rtrim( rtrim( number_format( (float) $dur_raw, 1 ), '0' ), '.' ) . ' hrs'
            : '';

        $payload['cash']     = ( is_numeric( $cost_raw ) && (float) $cost_raw > 0 ) ? (int) round( (float) $cost_raw ) : 0;
        $payload['dur']      = $dur_fmt;
        $payload['book_url'] = funna_build_stay22_booking_url( $pid, 'activity' );
    }

    return $payload;
}

function funna_render_save_button( $post_id, $variant = 'card', $extra_classes = '' ) {
    $payload = funna_build_trip_item_payload( $post_id );
    if ( ! $payload ) {
        return '';
    }

    $json      = wp_json_encode( $payload, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE );
    $title_lbl = 'Save ' . $payload['title'] . ' to My Trip for later';
    $heart_svg = '<svg data-trip-heart class="w-4 h-4 shrink-0 text-funna-red transition-transform" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/></svg>';
    $heart_sm  = '<svg data-trip-heart class="w-3.5 h-3.5 shrink-0 text-funna-red transition-transform" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/></svg>';

    if ( $variant === 'hero' ) {
        $cls = trim( 'funna-save-btn inline-flex items-center gap-2 px-4 py-1.5 rounded-full border border-white bg-white hover:bg-funna-navy text-funna-navy hover:text-white font-black text-xs md:text-sm transition-all cursor-pointer shadow-md ' . $extra_classes );
        return '<button type="button" data-nosnippet'
            . ' class="' . esc_attr( $cls ) . '"'
            . ' data-trip-variant="hero"'
            . ' data-trip-id="' . esc_attr( $payload['id'] ) . '"'
            . ' data-trip-item="' . esc_attr( $json ) . '"'
            . ' aria-pressed="false"'
            . ' aria-label="' . esc_attr( $title_lbl ) . '"'
            . ' title="' . esc_attr( $title_lbl ) . '">'
            . $heart_svg
            . '<span data-trip-btn-label>Save to My Trip</span>'
            . '</button>';
    }

    if ( $variant === 'sidebar' ) {
        $cls = trim( 'funna-save-btn w-full inline-flex items-center justify-center gap-2 px-5 py-3 rounded-full border-2 border-funna-navy/15 bg-funna-cream hover:bg-funna-navy hover:border-funna-navy text-funna-navy hover:text-white font-black text-xs uppercase tracking-wider transition-all cursor-pointer shadow-xs ' . $extra_classes );
        return '<button type="button" data-nosnippet'
            . ' class="' . esc_attr( $cls ) . '"'
            . ' data-trip-variant="sidebar"'
            . ' data-trip-id="' . esc_attr( $payload['id'] ) . '"'
            . ' data-trip-item="' . esc_attr( $json ) . '"'
            . ' aria-pressed="false"'
            . ' aria-label="' . esc_attr( $title_lbl ) . '"'
            . ' title="' . esc_attr( $title_lbl ) . '">'
            . $heart_svg
            . '<span data-trip-btn-label>Save to My Trip &bull; Plan for Later</span>'
            . '</button>';
    }

    if ( $variant === 'inline' ) {
        $cls = trim( 'funna-save-btn inline-flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-full border border-funna-navy/15 bg-funna-cream hover:bg-funna-navy hover:border-funna-navy text-funna-navy hover:text-white text-[10px] font-black uppercase tracking-wider transition-all cursor-pointer shrink-0 ' . $extra_classes );
        return '<button type="button" data-nosnippet'
            . ' class="' . esc_attr( $cls ) . '"'
            . ' data-trip-variant="inline"'
            . ' data-trip-id="' . esc_attr( $payload['id'] ) . '"'
            . ' data-trip-item="' . esc_attr( $json ) . '"'
            . ' aria-pressed="false"'
            . ' aria-label="' . esc_attr( $title_lbl ) . '"'
            . ' title="' . esc_attr( $title_lbl ) . '">'
            . $heart_sm
            . '<span data-trip-btn-label>Save to Trip</span>'
            . '</button>';
    }

    $cls = trim( 'funna-save-btn inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-white/95 hover:bg-funna-navy text-funna-navy hover:text-white border border-funna-navy/15 backdrop-blur-md shadow-md text-[10px] font-black uppercase tracking-wider transition-all cursor-pointer ' . $extra_classes );
    return '<button type="button" data-nosnippet'
        . ' class="' . esc_attr( $cls ) . '"'
        . ' data-trip-variant="card"'
        . ' data-trip-id="' . esc_attr( $payload['id'] ) . '"'
        . ' data-trip-item="' . esc_attr( $json ) . '"'
        . ' aria-pressed="false"'
        . ' aria-label="' . esc_attr( $title_lbl ) . '"'
        . ' title="' . esc_attr( $title_lbl ) . '">'
        . $heart_sm
        . '<span data-trip-btn-label>Save</span>'
        . '</button>';
}

function funna_get_active_cards_summary() {
    $cache_key = 'funna_trip_cards_v2';
    $cached    = get_transient( $cache_key );
    if ( is_array( $cached ) ) {
        return $cached;
    }

    $cards   = array();
    $cards_q = new WP_Query( array(
        'post_type'      => 'credit_cards',
        'post_status'    => 'publish',
        'posts_per_page' => 50,
        'no_found_rows'  => true,
    ) );

    foreach ( $cards_q->posts as $cp ) {
        $cid = (int) $cp->ID;
        if ( ! funna_meta_bool( $cid, 'is_active' ) ) {
            continue;
        }
        $ref_url = trim( (string) get_post_meta( $cid, 'referral_url', true ) );
        if ( ! funna_is_external_referral_url( $ref_url ) ) {
            continue;
        }
        $raw_tp  = get_post_meta( $cid, 'transfer_partners', true );
        $fee     = get_post_meta( $cid, 'annual_fee', true );
        $issuer  = (string) get_post_meta( $cid, 'issuer', true );
        $cname   = (string) ( get_post_meta( $cid, 'card_name', true ) ?: get_the_title( $cid ) );
        $cards[] = array(
            'id'        => $cid,
            'sync_id'   => (string) get_post_meta( $cid, 'bq_sync_id', true ),
            'name'      => $cname,
            'issuer'    => $issuer,
            'is_amex'   => funna_is_amex_card( $issuer, $cname ),
            'ecosystem' => (string) get_post_meta( $cid, 'points_ecosystem', true ),
            'bonus'     => (string) get_post_meta( $cid, 'current_bonus', true ),
            'spend'     => (string) get_post_meta( $cid, 'spend_requirement', true ),
            'fee'       => is_numeric( $fee ) ? '$' . number_format( (float) $fee ) . '/yr' : 'See Terms',
            'fee_num'   => is_numeric( $fee ) ? (int) $fee : 0,
            'perk'      => (string) get_post_meta( $cid, 'highlight_perk', true ),
            'best_for'  => (string) ( get_post_meta( $cid, 'best_for_tag', true ) ?: 'Top Points Pick' ),
            'url'       => $ref_url,
            'partners'  => is_array( $raw_tp ) ? array_values( array_map( 'strval', $raw_tp ) ) : array(),
        );
    }

    set_transient( $cache_key, $cards, HOUR_IN_SECONDS );
    return $cards;
}

function funna_rest_trip_hydrate( WP_REST_Request $request ) {
    $raw_ids = (string) $request->get_param( 'ids' );
    $parts   = array_filter( array_map( 'absint', explode( ',', $raw_ids ) ), function ( $n ) {
        return $n > 0;
    } );
    $ids = array_slice( array_values( array_unique( $parts ) ), 0, 25 );

    if ( empty( $ids ) ) {
        $resp = new WP_REST_Response( array(), 200 );
        $resp->header( 'Cache-Control', 'public, max-age=3600' );
        return $resp;
    }

    $sorted = $ids;
    sort( $sorted, SORT_NUMERIC );
    $cache_key = 'funna_trip_hyd_' . md5( implode( ',', $sorted ) );
    $cached    = get_transient( $cache_key );

    if ( is_array( $cached ) ) {
        $by_id = array();
        foreach ( $cached as $row ) {
            if ( ! empty( $row['id'] ) ) {
                $by_id[ (int) $row['id'] ] = $row;
            }
        }
    } else {
        $q = new WP_Query( array(
            'post_type'      => array( 'accommodations', 'dining', 'activities' ),
            'post_status'    => 'publish',
            'post__in'       => $sorted,
            'posts_per_page' => 25,
            'no_found_rows'  => true,
        ) );
        $by_id = array();
        foreach ( $q->posts as $p ) {
            $item = funna_build_trip_item_payload( $p->ID );
            if ( $item ) {
                $by_id[ (int) $p->ID ] = $item;
            }
        }
        set_transient( $cache_key, array_values( $by_id ), HOUR_IN_SECONDS );
    }

    $ordered = array();
    foreach ( $ids as $id ) {
        if ( isset( $by_id[ $id ] ) ) {
            $ordered[] = $by_id[ $id ];
        }
    }

    $resp = new WP_REST_Response( $ordered, 200 );
    $resp->header( 'Cache-Control', 'public, max-age=3600' );
    return $resp;
}

add_action( 'rest_api_init', function () {
    register_rest_route( 'funna/v1', '/trip-hydrate', array(
        'methods'             => 'GET',
        'callback'            => 'funna_rest_trip_hydrate',
        'permission_callback' => '__return_true',
    ) );
} );

function funna_render_trip_drawer() {
    if ( is_admin() ) {
        return;
    }
    get_template_part( 'template-parts/trip-drawer' );
}
add_action( 'wp_footer', 'funna_render_trip_drawer', 6 );

/**
 * TRANSFER PARTNERS HUB (/transfer-partners/) & ELITE STATUS PERKS HUB (/elite-status-perks/) DATASETS
 */
function funna_map_partner_name_to_eco_code( $raw ) {
    $low = strtolower( trim( (string) $raw ) );
    if ( strpos( $low, 'chase' ) !== false || strpos( $low, 'ultimate' ) !== false ) {
        return 'chase';
    }
    if ( strpos( $low, 'amex' ) !== false || strpos( $low, 'american express' ) !== false || strpos( $low, 'membership' ) !== false ) {
        return 'amex';
    }
    if ( strpos( $low, 'bilt' ) !== false ) {
        return 'bilt';
    }
    if ( strpos( $low, 'capital one' ) !== false || strpos( $low, 'capone' ) !== false ) {
        return 'capital_one';
    }
    if ( strpos( $low, 'citi' ) !== false || strpos( $low, 'thankyou' ) !== false ) {
        return 'citi';
    }
    return '';
}

function funna_get_transfer_partners_dataset() {
    $hyatt_rules = funna_get_hyatt_transfer_rules();
    $cache_key   = 'funna_transfer_hub_v3_' . $hyatt_rules['era'];
    $cached      = get_transient( $cache_key );
    if ( is_array( $cached ) && isset( $cached['partners'], $cached['totals'] ) ) {
        $cached['cards'] = funna_get_active_cards_summary();
        return $cached;
    }

    $eco_catalog = array(
        'chase'       => array( 'code' => 'chase',       'label' => 'Chase',       'full' => 'Chase Ultimate Rewards' ),
        'amex'        => array( 'code' => 'amex',        'label' => 'Amex',        'full' => 'Amex Membership Rewards' ),
        'bilt'        => array( 'code' => 'bilt',        'label' => 'Bilt',        'full' => 'Bilt Rewards' ),
        'capital_one' => array( 'code' => 'capital_one', 'label' => 'Capital One', 'full' => 'Capital One Miles' ),
        'citi'        => array( 'code' => 'citi',        'label' => 'Citi',        'full' => 'Citi ThankYou Points' ),
    );

    // 1. Aggregate synced accommodations per hotel loyalty chain
    $stays_by_prog = array();
    $total_stays   = 0;
    $stays_q = new WP_Query( array(
        'post_type'      => 'accommodations',
        'post_status'    => 'publish',
        'posts_per_page' => 1000,
        'no_found_rows'  => true,
    ) );

    foreach ( $stays_q->posts as $sp ) {
        $pid     = (int) $sp->ID;
        $prog    = strtolower( trim( (string) get_post_meta( $pid, 'loyalty_program_slug', true ) ) );
        $pts_low = get_post_meta( $pid, 'points_cost_low', true );
        if ( $prog === '' || $prog === 'independent-cash' || $prog === 'independent-luxury' || ! is_numeric( $pts_low ) || (float) $pts_low <= 0 ) {
            continue;
        }
        $total_stays++;
        $cash_low = (float) get_post_meta( $pid, 'cash_rate_low', true );
        $cpp      = ( $cash_low > 0 && (float) $pts_low > 0 ) ? ( $cash_low / (float) $pts_low ) * 100.0 : 0.0;
        $geo      = funna_get_post_geo_meta( $pid );
        $city     = $geo['destination_name'] ?: (string) get_post_meta( $pid, 'city', true );
        $raw_t    = html_entity_decode( wp_strip_all_tags( get_the_title( $pid ) ), ENT_QUOTES, 'UTF-8' );
        $short_t  = trim( preg_replace( '/\s*[:|–—].*$/u', '', $raw_t ) ) ?: $raw_t;

        if ( ! isset( $stays_by_prog[ $prog ] ) ) {
            $stays_by_prog[ $prog ] = array();
        }
        $stays_by_prog[ $prog ][] = array(
            'title' => $short_t,
            'meta'  => trim( ( $city !== '' ? $city . ' • ' : '' ) . funna_format_points_k( $pts_low ) . ' pts/nt' ),
            'url'   => get_permalink( $pid ),
            'cpp'   => $cpp,
            'cash'  => $cash_low,
        );
    }

    foreach ( $stays_by_prog as $pk => $list ) {
        usort( $list, function ( $a, $b ) {
            if ( abs( $b['cpp'] - $a['cpp'] ) > 0.05 ) {
                return $b['cpp'] <=> $a['cpp'];
            }
            return $b['cash'] <=> $a['cash'];
        } );
        $stays_by_prog[ $pk ] = $list;
    }

    $hotel_specs = array(
        array(
            'id'              => 'world-of-hyatt',
            'name'            => 'World of Hyatt',
            'subtitle'        => 'Park Hyatt • Alila • Andaz • Grand Hyatt • Thompson',
            'pf_currency'     => 'hyatt',
            'primary_ratio'   => $hyatt_rules['primary_ratio'],
            'typical_speed'   => 'Instant',
            'is_sweet_spot'   => true,
            'sweet_spot_note' => $hyatt_rules['sweet_spot_note'],
            'ecos'            => array(
                array( 'code' => 'chase', 'ratio' => $hyatt_rules['chase_ratio'], 'speed' => 'Instant', 'highlight' => true ),
                array( 'code' => 'bilt',  'ratio' => $hyatt_rules['bilt_ratio'],  'speed' => 'Instant', 'highlight' => true ),
            ),
        ),
        array(
            'id'              => 'hilton-honors',
            'name'            => 'Hilton Honors',
            'subtitle'        => 'Waldorf Astoria • Conrad • LXR • Curio • Hilton',
            'pf_currency'     => 'hilton',
            'primary_ratio'   => '1:2',
            'typical_speed'   => 'Instant',
            'is_sweet_spot'   => true,
            'sweet_spot_note' => 'Amex transfers 1:2 into Hilton Honors; stack with Silver+ 5th Night Free and $0 award resort fees at Waldorf Astoria & Conrad resorts.',
            'ecos'            => array(
                array( 'code' => 'amex', 'ratio' => '1:2', 'speed' => 'Instant', 'highlight' => true ),
            ),
        ),
        array(
            'id'              => 'marriott-bonvoy',
            'name'            => 'Marriott Bonvoy',
            'subtitle'        => 'St. Regis • Ritz-Carlton • Edition • JW Marriott • Luxury Collection',
            'pf_currency'     => 'marriott',
            'primary_ratio'   => '1:1',
            'typical_speed'   => 'Instant',
            'is_sweet_spot'   => false,
            'sweet_spot_note' => 'Largest global luxury footprint with Stay for 5, Pay for 4 on 5-night point stays; best used to top off high-value 5-night redemptions.',
            'ecos'            => array(
                array( 'code' => 'chase', 'ratio' => '1:1', 'speed' => 'Instant', 'highlight' => false ),
                array( 'code' => 'amex',  'ratio' => '1:1', 'speed' => 'Instant', 'highlight' => false ),
            ),
        ),
        array(
            'id'              => 'ihg-one-rewards',
            'name'            => 'IHG One Rewards',
            'subtitle'        => 'Six Senses • Regent • InterContinental • Kimpton • Hotel Indigo',
            'pf_currency'     => 'ihg',
            'primary_ratio'   => '1:1',
            'typical_speed'   => 'Instant',
            'is_sweet_spot'   => false,
            'sweet_spot_note' => '1:1 Chase & Bilt transfers unlock Regent, Kimpton, and select Six Senses properties when off-peak dynamic pricing dips.',
            'ecos'            => array(
                array( 'code' => 'chase', 'ratio' => '1:1', 'speed' => 'Instant', 'highlight' => false ),
                array( 'code' => 'bilt',  'ratio' => '1:1', 'speed' => 'Instant', 'highlight' => false ),
            ),
        ),
        array(
            'id'              => 'accor-live-limitless',
            'name'            => 'Accor Live Limitless (ALL)',
            'subtitle'        => 'Raffles • Fairmont • Sofitel • Banyan Tree • Pullman',
            'pf_currency'     => 'accor',
            'primary_ratio'   => '3:2 / 2:1',
            'typical_speed'   => 'Instant–2 Days',
            'is_sweet_spot'   => true,
            'sweet_spot_note' => 'Fixed Euro-pegged redemptions (2,000 ALL pts = €40 off); Bilt 3:2 transfers deliver strong floor value at Fairmont and Sofitel.',
            'ecos'            => array(
                array( 'code' => 'bilt',        'ratio' => '3:2', 'speed' => 'Instant',           'highlight' => true ),
                array( 'code' => 'capital_one', 'ratio' => '2:1', 'speed' => '1–2 Business Days', 'highlight' => false ),
                array( 'code' => 'citi',        'ratio' => '2:1', 'speed' => '1–2 Business Days', 'highlight' => false ),
            ),
        ),
        array(
            'id'              => 'choice-privileges',
            'name'            => 'Choice Privileges',
            'subtitle'        => 'Preferred Hotels • Cambria • Nordic & European Sweet Spots',
            'pf_currency'     => 'choice',
            'primary_ratio'   => '1:2 / 1:1',
            'typical_speed'   => 'Instant',
            'is_sweet_spot'   => true,
            'sweet_spot_note' => 'Citi 1:2 transfers shine in Scandinavia, Japan, and European city centers where boutique Choice hotels include complimentary breakfast.',
            'ecos'            => array(
                array( 'code' => 'citi',        'ratio' => '1:2', 'speed' => 'Instant', 'highlight' => true ),
                array( 'code' => 'capital_one', 'ratio' => '1:1', 'speed' => 'Instant', 'highlight' => false ),
                array( 'code' => 'amex',        'ratio' => '1:1', 'speed' => 'Instant', 'highlight' => false ),
            ),
        ),
        array(
            'id'              => 'wyndham-rewards',
            'name'            => 'Wyndham Rewards',
            'subtitle'        => 'Registry Collection • Wyndham Grand • Vacation Rentals',
            'pf_currency'     => 'wyndham',
            'primary_ratio'   => '1:1',
            'typical_speed'   => 'Instant',
            'is_sweet_spot'   => false,
            'sweet_spot_note' => 'Fixed 7,500 / 15,000 / 30,000 pts/night chart via Capital One & Citi 1:1 transfers for national park gateways and family resorts.',
            'ecos'            => array(
                array( 'code' => 'capital_one', 'ratio' => '1:1', 'speed' => 'Instant', 'highlight' => false ),
                array( 'code' => 'citi',        'ratio' => '1:1', 'speed' => 'Instant', 'highlight' => false ),
            ),
        ),
    );

    $partners_out = array();
    foreach ( $hotel_specs as $hs ) {
        $prog_stays = isset( $stays_by_prog[ $hs['id'] ] ) ? $stays_by_prog[ $hs['id'] ] : array();
        $samples    = array();
        $seen_t     = array();
        foreach ( $prog_stays as $st ) {
            $tk = strtolower( $st['title'] );
            if ( isset( $seen_t[ $tk ] ) ) {
                continue;
            }
            $seen_t[ $tk ] = true;
            $samples[]     = array(
                'title' => $st['title'],
                'meta'  => $st['meta'],
                'url'   => $st['url'],
            );
            if ( count( $samples ) >= 3 ) {
                break;
            }
        }
        $ecos_hydrated = array();
        foreach ( $hs['ecos'] as $er ) {
            $ec = $eco_catalog[ $er['code'] ];
            $ecos_hydrated[] = array(
                'code'      => $er['code'],
                'label'     => $ec['label'],
                'full'      => $ec['full'],
                'ratio'     => $er['ratio'],
                'speed'     => $er['speed'],
                'highlight' => $er['highlight'],
            );
        }
        $partners_out[] = array(
            'id'              => $hs['id'],
            'code'            => '',
            'name'            => $hs['name'],
            'program_name'    => $hs['name'],
            'subtitle'        => $hs['subtitle'],
            'alliance'        => '',
            'partner_type'    => 'hotels',
            'primary_ratio'   => $hs['primary_ratio'],
            'typical_speed'   => $hs['typical_speed'],
            'is_sweet_spot'   => $hs['is_sweet_spot'],
            'sweet_spot_note' => $hs['sweet_spot_note'],
            'ecosystems'      => $ecos_hydrated,
            'bookable_count'  => count( $prog_stays ),
            'samples'         => $samples,
            'pf_currency'     => $hs['pf_currency'],
        );
    }

    // 2. Aggregate synced airlines & flight_routes
    $routes_by_air = array();
    $total_routes  = 0;
    $routes_q = new WP_Query( array(
        'post_type'      => 'flight_routes',
        'post_status'    => 'publish',
        'posts_per_page' => 800,
        'no_found_rows'  => true,
    ) );

    foreach ( $routes_q->posts as $rp ) {
        $rid       = (int) $rp->ID;
        $air_sid   = trim( (string) get_post_meta( $rid, 'airline_sync_id', true ) );
        if ( $air_sid === '' ) {
            continue;
        }
        $total_routes++;
        $orig_c    = strtoupper( trim( (string) get_post_meta( $rid, 'origin_airport_code', true ) ) );
        $dest_c    = strtoupper( trim( (string) get_post_meta( $rid, 'destination_airport_code', true ) ) );
        $dest_city = trim( preg_replace( '/\s*\(.*$/', '', (string) get_post_meta( $rid, 'destination_city_name', true ) ) );
        $is_dir    = funna_meta_bool( $rid, 'is_direct_flight' );

        if ( ! isset( $routes_by_air[ $air_sid ] ) ) {
            $routes_by_air[ $air_sid ] = array();
        }
        $routes_by_air[ $air_sid ][] = array(
            'title'     => ( $orig_c !== '' && $dest_c !== '' ) ? "{$orig_c} → {$dest_c}" . ( $dest_city !== '' ? " ({$dest_city})" : '' ) : get_the_title( $rid ),
            'meta'      => $is_dir ? 'Nonstop' : '1-Stop Award',
            'url'       => get_permalink( $rid ),
            'is_direct' => $is_dir,
        );
    }

    $airline_notes = array(
        'AC' => array( 'sweet' => true,  'speed' => 'Instant',             'note' => 'Star Alliance powerhouse with zero fuel surcharges on partner business class and 5,000-point stopovers.' ),
        'AF' => array( 'sweet' => true,  'speed' => 'Instant',             'note' => 'Transfers 1:1 from all 5 major bank currencies; monthly Promo Rewards slash transatlantic & Tahiti rates by 25%.' ),
        'BA' => array( 'sweet' => true,  'speed' => 'Instant',             'note' => 'Avios hub unlocking Qatar Qsuites, short-haul American/Alaska domestic hops, and frequent 20%–30% transfer bonuses.' ),
        'VS' => array( 'sweet' => true,  'speed' => 'Instant',             'note' => 'Sweet-spot partner for ANA First/Business to Tokyo, Delta nonstop hubs, and SkyTeam partner awards.' ),
        'NH' => array( 'sweet' => true,  'speed' => '1–2 Business Days',   'note' => 'Iconic Amex 1:1 transfer sweet spot for roundtrip business class to Japan and Star Alliance partners.' ),
        'JL' => array( 'sweet' => true,  'speed' => 'Instant–1 Bus. Day',  'note' => 'Transfer Bilt Rewards or Capital One Miles to JAL Mileage Bank for flagship A350-1000 suites to Tokyo and Osaka.' ),
        'UA' => array( 'sweet' => true,  'speed' => 'Instant',             'note' => '1:1 Chase & Bilt transfers with zero carrier surcharges, Excursionist Perk, and free award cancellations.' ),
        'AS' => array( 'sweet' => true,  'speed' => 'Instant',             'note' => 'Atmos Rewards (unified Alaska & Hawaiian program): 1:1 Bilt transfers unlock high-value Oneworld, STARLUX & Tahiti awards.' ),
        'HA' => array( 'sweet' => true,  'speed' => 'Instant',             'note' => 'Atmos Rewards (unified Hawaiian & Alaska program): 1:1 Bilt transfers unlock nonstop mainland-to-Hawaii & South Pacific routes.' ),
        'AA' => array( 'sweet' => true,  'speed' => 'Instant',             'note' => '1:1 Citi ThankYou transfer partner with a coveted Oneworld chart for JAL, Qatar Qsuites, and Air Tahiti Nui.' ),
        'DL' => array( 'sweet' => false, 'speed' => 'Instant',             'note' => 'Direct 1:1 Amex Membership Rewards partner across major U.S. hubs (also compare Virgin Atlantic & Flying Blue for SkyTeam space).' ),
        'QR' => array( 'sweet' => true,  'speed' => 'Instant',             'note' => 'Book World\'s Best Business Class (Qsuites) to Maldives, Doha, Dubai, and Cape Town via Avios.' ),
        'SQ' => array( 'sweet' => false, 'speed' => 'Instant–1 Bus. Day',  'note' => 'Best award seat access on Singapore Airlines Suites & long-haul Business Class to Asia and Europe.' ),
        'CX' => array( 'sweet' => false, 'speed' => 'Instant–1 Bus. Day',  'note' => 'Key Oneworld portal for Cathay Pacific transpacific cabins and British Airways/JAL partner space.' ),
        'NZ' => array( 'sweet' => true,  'speed' => 'Instant',             'note' => 'Book Air New Zealand nonstops to Auckland (JFK, LAX, SFO, IAH) & South Island hops via United MileagePlus or Air Canada Aeroplan.' ),
        'QF' => array( 'sweet' => true,  'speed' => 'Instant',             'note' => '1:1 transfers from Amex, Citi & Capital One plus Oneworld partner awards (Atmos Rewards, AA, Avios) to Sydney, Auckland & Queenstown.' ),
    );

    $air_q = new WP_Query( array(
        'post_type'      => 'airlines',
        'post_status'    => 'publish',
        'posts_per_page' => 50,
        'no_found_rows'  => true,
    ) );

    $airline_entries = array();
    foreach ( $air_q->posts as $ap ) {
        $aid      = (int) $ap->ID;
        $sid      = trim( (string) get_post_meta( $aid, 'bq_sync_id', true ) );
        $acode    = strtoupper( trim( (string) get_post_meta( $aid, 'airline_code', true ) ) );
        $aname    = trim( (string) ( get_post_meta( $aid, 'airline_name', true ) ?: get_the_title( $aid ) ) );
        $prog_nm  = trim( (string) get_post_meta( $aid, 'points_program_name', true ) );
        $alliance = trim( (string) get_post_meta( $aid, 'alliance', true ) );
        $raw_tps  = get_post_meta( $aid, 'transfer_partners', true );

        $eco_codes = array();
        if ( is_array( $raw_tps ) ) {
            foreach ( $raw_tps as $rtp ) {
                $mapped = funna_map_partner_name_to_eco_code( $rtp );
                if ( $mapped !== '' && ! in_array( $mapped, $eco_codes, true ) ) {
                    $eco_codes[] = $mapped;
                }
            }
        }
        if ( empty( $eco_codes ) ) {
            continue;
        }

        $meta_cfg = isset( $airline_notes[ $acode ] ) ? $airline_notes[ $acode ] : array(
            'sweet' => false,
            'speed' => 'Instant',
            'note'  => "1:1 transferable points partner across {$aname}" . ( $alliance !== '' ? " ({$alliance})" : '' ) . ' routes.',
        );

        $ecos_hydrated = array();
        foreach ( $eco_codes as $ec_code ) {
            $ec = $eco_catalog[ $ec_code ];
            $ratio = '1:1';
            if ( $acode === 'B6' && $ec_code === 'amex' ) {
                $ratio = '250:200';
            } elseif ( $acode === 'EK' && $ec_code === 'citi' ) {
                $ratio = '5:4';
            }
            $ecos_hydrated[] = array(
                'code'      => $ec_code,
                'label'     => $ec['label'],
                'full'      => $ec['full'],
                'ratio'     => $ratio,
                'speed'     => $meta_cfg['speed'],
                'highlight' => ( $meta_cfg['sweet'] && $ratio === '1:1' ),
            );
        }

        $air_routes = isset( $routes_by_air[ $sid ] ) ? $routes_by_air[ $sid ] : array();
        usort( $air_routes, function ( $a, $b ) {
            return ( $b['is_direct'] <=> $a['is_direct'] );
        } );
        $samples = array_slice( array_map( function ( $r ) {
            return array( 'title' => $r['title'], 'meta' => $r['meta'], 'url' => $r['url'] );
        }, $air_routes ), 0, 3 );

        $subtitle_parts = array_filter( array( $prog_nm, $alliance ) );
        $airline_entries[] = array(
            'id'              => 'airline-' . strtolower( $acode ?: $sid ),
            'code'            => $acode,
            'name'            => $aname,
            'program_name'    => $prog_nm,
            'subtitle'        => implode( ' • ', $subtitle_parts ),
            'alliance'        => $alliance,
            'partner_type'    => 'airlines',
            'primary_ratio'   => '1:1',
            'typical_speed'   => $meta_cfg['speed'],
            'is_sweet_spot'   => $meta_cfg['sweet'],
            'sweet_spot_note' => $meta_cfg['note'],
            'ecosystems'      => $ecos_hydrated,
            'bookable_count'  => count( $air_routes ),
            'samples'         => $samples,
            'pf_currency'     => $eco_codes[0],
        );
    }

    usort( $airline_entries, function ( $a, $b ) {
        if ( $a['is_sweet_spot'] !== $b['is_sweet_spot'] ) {
            return $b['is_sweet_spot'] <=> $a['is_sweet_spot'];
        }
        if ( $a['bookable_count'] !== $b['bookable_count'] ) {
            return $b['bookable_count'] <=> $a['bookable_count'];
        }
        return strcmp( $a['name'], $b['name'] );
    } );

    $all_partners = array_merge( $partners_out, $airline_entries );

    $payload = array(
        'ecosystems'       => $eco_catalog,
        'partners'         => $all_partners,
        'pointsFinderBase' => home_url( '/points-finder/' ),
        'totals'           => array(
            'hotel_partners'   => count( $partners_out ),
            'airline_partners' => count( $airline_entries ),
            'bookable_stays'   => $total_stays,
            'bookable_routes'  => $total_routes,
        ),
    );

    set_transient( $cache_key, $payload, 4 * HOUR_IN_SECONDS );
    $payload['cards'] = funna_get_active_cards_summary();
    return $payload;
}

function funna_get_elite_perks_dataset() {
    $cache_key = 'funna_elite_perks_v2';
    $cached    = get_transient( $cache_key );

    if ( ! is_array( $cached ) || ! isset( $cached['stays'], $cached['card_urls'] ) ) {
        $stay_fb = 'https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=900&q=80';
        $sq = new WP_Query( array(
            'post_type'      => 'accommodations',
            'post_status'    => 'publish',
            'posts_per_page' => 1000,
            'no_found_rows'  => true,
        ) );

        $stays = array();
        foreach ( $sq->posts as $p ) {
            $pid    = (int) $p->ID;
            $l_slug = strtolower( trim( (string) get_post_meta( $pid, 'loyalty_program_slug', true ) ) );
            if ( $l_slug === '' || $l_slug === 'independent-cash' || $l_slug === 'independent-luxury' ) {
                continue;
            }
            $perks_raw  = trim( (string) get_post_meta( $pid, 'elite_status_perks', true ) );
            $waives     = funna_meta_bool( $pid, 'waives_resort_fees_on_award' );
            $resort_fee = (float) get_post_meta( $pid, 'resort_fee_cash', true );

            if ( $perks_raw === '' && ! $waives ) {
                continue;
            }

            $pts_low  = (float) get_post_meta( $pid, 'points_cost_low', true );
            $cash_low = (float) get_post_meta( $pid, 'cash_rate_low', true );
            $geo      = funna_get_post_geo_meta( $pid );
            $city     = trim( (string) ( $geo['destination_name'] ?: get_post_meta( $pid, 'city', true ) ) );
            $country  = trim( (string) $geo['country'] );
            $loc      = ( $city !== '' && $country !== '' && strcasecmp( $city, $country ) !== 0 ) ? "{$city}, {$country}" : ( $city ?: $country );

            $raw_t   = html_entity_decode( wp_strip_all_tags( get_the_title( $pid ) ), ENT_QUOTES, 'UTF-8' );
            $short_t = trim( preg_replace( '/\s*[:|–—].*$/u', '', $raw_t ) ) ?: $raw_t;

            $waiver_label = '';
            if ( $waives ) {
                $waiver_label = ( $resort_fee > 0 )
                    ? 'Waives $' . number_format( $resort_fee, 0 ) . '/nt Resort Fee on Points'
                    : '$0 Resort Fees on Points';
            }

            $perks_text = $perks_raw !== ''
                ? $perks_raw
                : ( $l_slug === 'world-of-hyatt'
                    ? 'Award nights automatically waive mandatory resort/destination fees; Globalists enjoy suite upgrades, 4pm checkout, and daily breakfast.'
                    : 'Standard point stays waive daily resort fees and qualify for 5th Night Free with Hilton Silver+ status.' );

            $priority = ( $perks_raw !== '' ? 50 : 0 ) + ( $waives && $resort_fee > 0 ? 40 : ( $waives ? 20 : 0 ) ) + min( 35, (int) round( $cash_low / 50.0 ) );

            $stays[] = array(
                'id'            => $pid,
                'title'         => $short_t,
                'url'           => get_permalink( $pid ),
                'image'         => funna_image_or_fallback( get_post_meta( $pid, 'hero_image_url', true ), $stay_fb ),
                'loc'           => $loc,
                'loyalty_slug'  => $l_slug,
                'loyalty_label' => funna_format_slug( $l_slug ) ?: 'Points Partner',
                'points_label'  => $pts_low > 0 ? 'From ' . funna_format_points_k( $pts_low ) . ' pts/nt' : '',
                'cash_label'    => $cash_low > 0 ? 'Cash $' . number_format( $cash_low ) . '+/nt' : '',
                'waives_fees'   => $waives,
                'resort_fee'    => (int) round( $resort_fee ),
                'waiver_label'  => $waiver_label,
                'perks_text'    => $perks_text,
                'stay22_url'    => funna_build_stay22_booking_url( $pid, 'stay' ),
                'priority'      => $priority,
            );
        }

        usort( $stays, function ( $a, $b ) {
            if ( $b['priority'] !== $a['priority'] ) {
                return $b['priority'] <=> $a['priority'];
            }
            return strcmp( $a['title'], $b['title'] );
        } );

        $card_urls = array();
        $cq = new WP_Query( array(
            'post_type'      => 'credit_cards',
            'post_status'    => 'publish',
            'posts_per_page' => 50,
            'no_found_rows'  => true,
        ) );
        foreach ( $cq->posts as $cp ) {
            if ( ! funna_meta_bool( $cp->ID, 'is_active' ) ) {
                continue;
            }
            $ref = trim( (string) get_post_meta( $cp->ID, 'referral_url', true ) );
            $sid = trim( (string) get_post_meta( $cp->ID, 'bq_sync_id', true ) );
            if ( $sid !== '' && funna_is_external_referral_url( $ref ) ) {
                $card_urls[ $sid ] = $ref;
            }
        }

        $cached = array(
            'stays'     => $stays,
            'card_urls' => $card_urls,
        );
        set_transient( $cache_key, $cached, 4 * HOUR_IN_SECONDS );
    }

    // Hydrate top active WP_Post credit cards for template-parts/credit-card-matches.php
    $preferred_order = array(
        'card_amex_platinum',
        'card_hilton_honors_aspire',
        'card_chase_sapphire_reserve',
        'card_chase_sapphire_preferred',
        'card_bilt_blue',
        'card_hilton_honors_amex',
    );
    $cq_live = new WP_Query( array(
        'post_type'      => 'credit_cards',
        'post_status'    => 'publish',
        'posts_per_page' => 50,
        'no_found_rows'  => true,
    ) );
    $by_sid = array();
    foreach ( $cq_live->posts as $cp ) {
        if ( ! funna_meta_bool( $cp->ID, 'is_active' ) ) {
            continue;
        }
        $ref = trim( (string) get_post_meta( $cp->ID, 'referral_url', true ) );
        $sid = trim( (string) get_post_meta( $cp->ID, 'bq_sync_id', true ) );
        if ( $sid !== '' && funna_is_external_referral_url( $ref ) ) {
            $by_sid[ $sid ] = $cp;
        }
    }
    $matched_posts = array();
    foreach ( $preferred_order as $psid ) {
        if ( isset( $by_sid[ $psid ] ) ) {
            $matched_posts[] = $by_sid[ $psid ];
        }
    }

    $cached['cards'] = $matched_posts;
    return $cached;
}

/**
 * SIDE-BY-SIDE HOTEL COMPARISON (/compare/), + COMPARE BUTTON & FLOATING DOCK
 * 100% client-side (localStorage + URL params) — zero PHP sessions or cookies.
 */
function funna_build_compare_item_summary( $post_id ) {
    $pid = (int) $post_id;
    if ( $pid <= 0 || get_post_type( $pid ) !== 'accommodations' || get_post_status( $pid ) !== 'publish' ) {
        return null;
    }
    $stay_fb   = 'https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=800&q=75';
    $raw_title = html_entity_decode( wp_strip_all_tags( get_the_title( $pid ) ), ENT_QUOTES, 'UTF-8' );
    $title     = trim( preg_replace( '/\s*[:|–—].*$/u', '', $raw_title ) ) ?: $raw_title;
    $geo       = funna_get_post_geo_meta( $pid );
    $city      = trim( (string) ( $geo['destination_name'] ?: get_post_meta( $pid, 'city', true ) ) );
    $img       = funna_image_or_fallback( get_post_meta( $pid, 'hero_image_url', true ), $stay_fb );
    $permalink = get_permalink( $pid );
    $rel_url   = $permalink ? ( wp_make_link_relative( $permalink ) ?: $permalink ) : '';

    return array(
        'id'    => $pid,
        'title' => $title,
        'city'  => $city,
        'img'   => $img,
        'url'   => $rel_url,
    );
}

function funna_render_compare_button( $post_id, $variant = 'card', $extra_classes = '' ) {
    $summary = funna_build_compare_item_summary( $post_id );
    if ( ! $summary ) {
        return '';
    }
    $json      = wp_json_encode( $summary, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE );
    $aria_lbl  = 'Compare ' . $summary['title'] . ' side-by-side';
    $icon_svg  = '<svg class="w-3.5 h-3.5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="18" cy="18" r="3"/><circle cx="6" cy="6" r="3"/><path d="M13 6h3a2 2 0 0 1 2 2v7"/><path d="M11 18H8a2 2 0 0 1-2-2V9"/></svg>';

    if ( $variant === 'hero' ) {
        $cls = trim( 'funna-compare-btn inline-flex items-center gap-1.5 px-4 py-1.5 rounded-full border border-white/30 bg-white/15 hover:bg-white/25 backdrop-blur-md text-white font-black text-xs md:text-sm transition-all cursor-pointer shadow-sm ' . $extra_classes );
        return '<button type="button"'
            . ' class="' . esc_attr( $cls ) . '"'
            . ' data-compare-variant="hero"'
            . ' data-compare-id="' . esc_attr( $summary['id'] ) . '"'
            . ' data-compare-item="' . esc_attr( $json ) . '"'
            . ' aria-pressed="false"'
            . ' aria-label="' . esc_attr( $aria_lbl ) . '">'
            . $icon_svg
            . '<span data-compare-btn-label>+ Compare</span>'
            . '</button>';
    }

    $cls = trim( 'funna-compare-btn inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-white/90 hover:bg-white text-funna-navy border border-funna-navy/15 backdrop-blur-md shadow-md text-[10px] font-black uppercase tracking-wider transition-all cursor-pointer ' . $extra_classes );
    return '<button type="button"'
        . ' class="' . esc_attr( $cls ) . '"'
        . ' data-compare-variant="card"'
        . ' data-compare-id="' . esc_attr( $summary['id'] ) . '"'
        . ' data-compare-item="' . esc_attr( $json ) . '"'
        . ' aria-pressed="false"'
        . ' aria-label="' . esc_attr( $aria_lbl ) . '"'
        . ' title="' . esc_attr( $aria_lbl ) . '">'
        . $icon_svg
        . '<span data-compare-btn-label>+ Compare</span>'
        . '</button>';
}

function funna_get_peer_stay_compare_url( $post_id ) {
    $pid      = (int) $post_id;
    $loc_slug = strtolower( trim( (string) get_post_meta( $pid, 'location_slug', true ) ) );
    $ids      = array( $pid );

    if ( $loc_slug !== '' ) {
        $peers_q = new WP_Query( array(
            'post_type'      => 'accommodations',
            'post_status'    => 'publish',
            'posts_per_page' => 12,
            'post__not_in'   => array( $pid ),
            'no_found_rows'  => true,
            'meta_query'     => array(
                array( 'key' => 'location_slug', 'value' => $loc_slug, 'compare' => '=' ),
            ),
        ) );
        $candidates = array();
        foreach ( $peers_q->posts as $pp ) {
            $pts = (float) get_post_meta( $pp->ID, 'points_cost_low', true );
            $csh = (float) get_post_meta( $pp->ID, 'cash_rate_low', true );
            $candidates[] = array(
                'id'    => (int) $pp->ID,
                'score' => ( $pts > 0 ? 1000 : 0 ) + $csh,
            );
        }
        usort( $candidates, function ( $a, $b ) {
            return $b['score'] <=> $a['score'];
        } );
        foreach ( array_slice( $candidates, 0, 2 ) as $cand ) {
            $ids[] = $cand['id'];
        }
    }

    return home_url( '/compare/?ids=' . implode( ',', $ids ) );
}

function funna_score_accommodation_cards_fast( $loyalty_norm, $target_norms, $pinned_sync_ids, $cards_pool ) {
    if ( empty( $cards_pool ) ) {
        return array();
    }
    if ( ! empty( $pinned_sync_ids ) ) {
        $pinned = array();
        foreach ( $pinned_sync_ids as $psid ) {
            $k = strtolower( trim( (string) $psid ) );
            foreach ( $cards_pool as $c ) {
                if ( $c['sync_id_low'] === $k ) {
                    $pinned[] = $c['id'];
                    if ( count( $pinned ) >= 2 ) {
                        return $pinned;
                    }
                }
            }
        }
        if ( ! empty( $pinned ) ) {
            return $pinned;
        }
    }

    $is_ind = ( $loyalty_norm === '' || $loyalty_norm === 'independent cash' || $loyalty_norm === 'independent luxury' );
    $scored = array();

    foreach ( $cards_pool as $c ) {
        $score = 0;
        if ( $is_ind ) {
            $is_flex = in_array( $c['eco_norm'], array( 'chase ultimate rewards', 'amex membership rewards', 'bilt rewards', 'capital one miles' ), true );
            if ( $is_flex && ( strpos( $c['name_low'], 'sapphire reserve' ) !== false || strpos( $c['name_low'], 'platinum' ) !== false ) ) {
                $score += 140;
            } elseif ( $is_flex && strpos( $c['name_low'], 'sapphire preferred' ) !== false ) {
                $score += 125;
            } elseif ( $is_flex && strpos( $c['name_low'], 'bilt' ) !== false ) {
                $score += 95;
            } elseif ( $c['is_freedom'] ) {
                $score += 75;
            }
        } else {
            if ( $c['eco_norm'] === $loyalty_norm ) {
                $score += ( $c['fee_num'] > 0 ) ? 210 : 195;
            } elseif ( in_array( $loyalty_norm, $c['partner_norms'], true ) ) {
                $score += $c['is_dining_card'] ? 75 : 135;
            } elseif ( ! empty( $target_norms ) ) {
                if ( ! $c['is_freedom'] && in_array( $c['eco_norm'], $target_norms, true ) ) {
                    $score += $c['is_dining_card'] ? 70 : 110;
                } elseif ( $c['is_freedom'] && in_array( 'chase ultimate rewards', $target_norms, true ) ) {
                    $score += 70;
                } elseif ( ! empty( array_intersect( $c['partner_norms'], $target_norms ) ) ) {
                    $score += $c['is_dining_card'] ? 35 : 65;
                }
            }
        }
        $scored[] = array( 'id' => $c['id'], 'score' => $score, 'tie' => $c['tie'] );
    }

    $qual = array_values( array_filter( $scored, function ( $r ) {
        return $r['score'] >= 65;
    } ) );
    if ( empty( $qual ) ) {
        $qual = $scored;
    }
    usort( $qual, function ( $a, $b ) {
        if ( $b['score'] !== $a['score'] ) {
            return $b['score'] <=> $a['score'];
        }
        return $b['tie'] <=> $a['tie'];
    } );

    return array_map( function ( $r ) {
        return $r['id'];
    }, array_slice( $qual, 0, 2 ) );
}

function funna_get_hotel_comparison_dataset() {
    $cache_key = 'funna_compare_hotels_v3';
    $cached    = get_transient( $cache_key );
    if ( is_array( $cached ) && isset( $cached['hotels'], $cached['cards'], $cached['presets'] ) ) {
        return $cached;
    }

    // 1. Preload active external-referral credit cards once
    $raw_cards  = funna_get_active_cards_summary();
    $cards_map  = array();
    $cards_pool = array();

    foreach ( $raw_cards as $rc ) {
        $cid      = (int) $rc['id'];
        $sid_low  = strtolower( trim( (string) $rc['sync_id'] ) );
        $name_low = strtolower( (string) $rc['name'] );
        $eco_norm = funna_normalize_program_token( $rc['ecosystem'] );
        $p_norms  = array();
        if ( ! empty( $rc['partners'] ) && is_array( $rc['partners'] ) ) {
            foreach ( $rc['partners'] as $cp ) {
                $n = funna_normalize_program_token( $cp );
                if ( $n !== '' ) {
                    $p_norms[] = $n;
                }
            }
        }
        $tie = 0;
        if ( strpos( $sid_low, 'sapphire_preferred' ) !== false )      { $tie = 9; }
        elseif ( strpos( $sid_low, 'sapphire_reserve' ) !== false )    { $tie = 8; }
        elseif ( strpos( $sid_low, 'amex_platinum' ) !== false )       { $tie = 7; }
        elseif ( strpos( $sid_low, 'amex_gold' ) !== false )           { $tie = 6; }
        elseif ( strpos( $sid_low, 'bilt_blue' ) !== false )           { $tie = 5; }
        elseif ( strpos( $sid_low, 'hilton_honors_aspire' ) !== false ){ $tie = 4; }
        elseif ( strpos( $sid_low, 'hilton_honors_amex' ) !== false )  { $tie = 3; }
        elseif ( strpos( $sid_low, 'freedom_unlimited' ) !== false )   { $tie = 2; }
        elseif ( strpos( $sid_low, 'freedom_flex' ) !== false )        { $tie = 1; }

        $cards_map[ (string) $cid ] = array(
            'id'       => $cid,
            'name'     => $rc['name'],
            'issuer'   => $rc['issuer'],
            'is_amex'  => ! empty( $rc['is_amex'] ),
            'bonus'    => $rc['bonus'],
            'spend'    => $rc['spend'],
            'fee'      => $rc['fee'],
            'best_for' => $rc['best_for'],
            'url'      => $rc['url'],
        );

        $cards_pool[] = array(
            'id'             => $cid,
            'sync_id_low'    => $sid_low,
            'name_low'       => $name_low,
            'eco_norm'       => $eco_norm,
            'partner_norms'  => $p_norms,
            'fee_num'        => isset( $rc['fee_num'] ) ? (int) $rc['fee_num'] : 0,
            'is_freedom'     => ( strpos( $sid_low, 'freedom' ) !== false || strpos( $name_low, 'freedom' ) !== false ),
            'is_dining_card' => ( strpos( $sid_low, 'amex_gold' ) !== false || strpos( $name_low, 'gold card' ) !== false ),
            'tie'            => $tie,
        );
    }

    // 2. Load all published accommodations (points chains + independent-cash stays)
    $stay_fb = 'https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=900&q=80';
    $sq = new WP_Query( array(
        'post_type'      => 'accommodations',
        'post_status'    => 'publish',
        'posts_per_page' => 1000,
        'no_found_rows'  => true,
        'orderby'        => 'title',
        'order'          => 'ASC',
    ) );

    $hotels = array();
    foreach ( $sq->posts as $p ) {
        $pid          = (int) $p->ID;
        $loyalty_slug = strtolower( trim( (string) get_post_meta( $pid, 'loyalty_program_slug', true ) ) );
        $pts_low_raw  = get_post_meta( $pid, 'points_cost_low', true );
        $pts_high_raw = get_post_meta( $pid, 'points_cost_high', true );
        $cash_low_raw = get_post_meta( $pid, 'cash_rate_low', true );
        $cash_hi_raw  = get_post_meta( $pid, 'cash_rate_high', true );

        $is_ind = ( $loyalty_slug === '' || $loyalty_slug === 'independent-cash' || $loyalty_slug === 'independent-luxury' || ! is_numeric( $pts_low_raw ) || (float) $pts_low_raw <= 0 );

        $pts_low   = $is_ind ? 0 : (int) round( (float) $pts_low_raw );
        $pts_high  = $is_ind ? 0 : ( ( is_numeric( $pts_high_raw ) && (float) $pts_high_raw >= $pts_low ) ? (int) round( (float) $pts_high_raw ) : $pts_low );
        $cash_low  = ( is_numeric( $cash_low_raw ) && (float) $cash_low_raw > 0 ) ? (int) round( (float) $cash_low_raw ) : 0;
        $cash_high = ( is_numeric( $cash_hi_raw ) && (float) $cash_hi_raw >= $cash_low ) ? (int) round( (float) $cash_hi_raw ) : $cash_low;

        $resort_raw = get_post_meta( $pid, 'resort_fee_cash', true );
        $resort_fee = ( is_numeric( $resort_raw ) && (float) $resort_raw > 0 ) ? (int) round( (float) $resort_raw ) : 0;
        $waives     = ! $is_ind && funna_meta_bool( $pid, 'waives_resort_fees_on_award' );

        $raw_tp   = $is_ind ? array() : get_post_meta( $pid, 'transfer_partners', true );
        $partners = array();
        $t_norms  = array();
        if ( is_array( $raw_tp ) ) {
            foreach ( $raw_tp as $tp ) {
                $clean_tp = funna_clean_partner_display( $tp );
                if ( $clean_tp !== '' && ! in_array( $clean_tp, $partners, true ) ) {
                    $partners[] = $clean_tp;
                }
                $tn = funna_normalize_program_token( $tp );
                if ( $tn !== '' && ! in_array( $tn, $t_norms, true ) ) {
                    $t_norms[] = $tn;
                }
            }
        }

        $geo      = funna_get_post_geo_meta( $pid );
        $loc_slug = strtolower( trim( (string) get_post_meta( $pid, 'location_slug', true ) ) );
        $city     = trim( (string) ( $geo['destination_name'] ?: get_post_meta( $pid, 'city', true ) ) );
        $country  = trim( (string) $geo['country'] );
        $loc      = ( $city !== '' && $country !== '' && strcasecmp( $city, $country ) !== 0 ) ? "{$city}, {$country}" : ( $city ?: $country );

        $raw_title = html_entity_decode( wp_strip_all_tags( get_the_title( $pid ) ), ENT_QUOTES, 'UTF-8' );
        $title     = trim( preg_replace( '/\s*[:|–—].*$/u', '', $raw_title ) ) ?: $raw_title;
        $vibe      = (string) get_post_meta( $pid, 'content_intro_vibe', true );
        $tier      = trim( (string) get_post_meta( $pid, 'category_tier', true ) );

        $amenities_raw = get_post_meta( $pid, 'amenity_highlights', true );
        $amenities     = array();
        if ( is_array( $amenities_raw ) ) {
            foreach ( array_slice( $amenities_raw, 0, 5 ) as $am ) {
                $am_c = trim( (string) $am );
                if ( $am_c !== '' ) {
                    $amenities[] = $am_c;
                }
            }
        }

        $hay_policy = strtolower( $raw_title . ' ' . $tier . ' ' . $vibe . ' ' . implode( ' ', $amenities ) );
        $is_adults_only = (
            strpos( $hay_policy, 'adults-only' ) !== false ||
            strpos( $hay_policy, 'adults only' ) !== false ||
            strpos( $hay_policy, 'adult-only' ) !== false ||
            strpos( $hay_policy, 'adult retreat' ) !== false ||
            strpos( $hay_policy, 'hyatt zilara' ) !== false ||
            strpos( $hay_policy, 'secrets ' ) !== false
        );
        $is_all_inc = (
            funna_meta_bool( $pid, 'is_all_inclusive' ) ||
            strpos( $hay_policy, 'all-inclusive' ) !== false ||
            strpos( $hay_policy, 'all inclusive' ) !== false ||
            strpos( $hay_policy, 'hyatt ziva' ) !== false ||
            strpos( $hay_policy, 'hyatt zilara' ) !== false ||
            strpos( $hay_policy, 'secrets ' ) !== false ||
            strpos( $hay_policy, 'dreams ' ) !== false ||
            strpos( $hay_policy, 'alila ventana' ) !== false ||
            strpos( $hay_policy, 'full-board' ) !== false
        );

        $max_occ_raw = get_post_meta( $pid, 'max_room_occupancy', true );
        $max_occ     = ( is_numeric( $max_occ_raw ) && (int) $max_occ_raw > 0 ) ? (int) $max_occ_raw : 0;
        $kids_club   = funna_meta_bool( $pid, 'kids_club_available' );
        $conn_rooms  = funna_meta_bool( $pid, 'has_connecting_rooms' );
        $zero_pool   = funna_meta_bool( $pid, 'has_zero_entry_pool' );
        $club_lounge = funna_meta_bool( $pid, 'has_club_lounge' );
        $spa         = funna_meta_bool( $pid, 'has_dedicated_spa' );

        $is_family = ! $is_adults_only && (
            funna_meta_bool( $pid, 'is_family_friendly' ) ||
            $kids_club ||
            $conn_rooms ||
            $zero_pool ||
            $max_occ >= 4
        );

        $dist_raw  = get_post_meta( $pid, 'distance_from_airport_mins', true );
        $dist_mins = ( is_numeric( $dist_raw ) && (int) $dist_raw > 0 ) ? (int) $dist_raw : 0;
        $perks     = trim( (string) get_post_meta( $pid, 'elite_status_perks', true ) );
        $verified  = funna_format_verified_date( get_post_meta( $pid, 'last_verified_timestamp', true ) );

        $pinned_raw = get_post_meta( $pid, 'recommended_card_ids', true );
        $pinned_ids = is_array( $pinned_raw ) ? $pinned_raw : array();
        $l_norm     = funna_normalize_program_token( $loyalty_slug );
        $card_ids   = funna_score_accommodation_cards_fast( $l_norm, $t_norms, $pinned_ids, $cards_pool );

        $permalink = get_permalink( $pid );
        $rel_url   = $permalink ? ( wp_make_link_relative( $permalink ) ?: $permalink ) : '';
        $book_url  = funna_build_stay22_booking_url( $pid, 'stay' );

        $hotels[] = array(
            'id'         => $pid,
            'title'      => $title,
            'url'        => $rel_url,
            'img'        => funna_image_or_fallback( get_post_meta( $pid, 'hero_image_url', true ), $stay_fb ),
            'city'       => $city,
            'country'    => $country,
            'region'     => $geo['region'],
            'loc'        => $loc,
            'slug'       => $loc_slug,
            'prog'       => $is_ind ? 'independent-cash' : $loyalty_slug,
            'prog_label' => $is_ind ? 'Boutique / Cash & Portal Stay' : ( funna_format_slug( $loyalty_slug ) ?: 'Points Partner' ),
            'is_ind'     => $is_ind,
            'tier'       => $tier,
            'partners'   => $partners,
            'pts_low'    => $pts_low,
            'pts_high'   => $pts_high,
            'cash_low'   => $cash_low,
            'cash_high'  => $cash_high,
            'fee'        => $resort_fee,
            'waives'     => $waives,
            'occ'        => $max_occ,
            'adults'     => $is_adults_only,
            'family'     => $is_family,
            'all_inc'    => $is_all_inc,
            'kids_club'  => $kids_club,
            'conn'       => $conn_rooms,
            'zero_pool'  => $zero_pool,
            'lounge'     => $club_lounge,
            'spa'        => $spa,
            'air_mins'   => $dist_mins,
            'perks'      => $perks,
            'amenities'  => $amenities,
            'verified'   => $verified,
            'book_url'   => $book_url,
            'cids'       => $card_ids,
        );
    }

    // 3. Build 3 Curated Quick-Compare Presets from real live hotel IDs
    $find_hotel_id = function ( $keywords, $exclude = array() ) use ( $hotels ) {
        foreach ( $keywords as $kw ) {
            $kw_low = strtolower( $kw );
            foreach ( $hotels as $h ) {
                if ( in_array( $h['id'], $exclude, true ) ) {
                    continue;
                }
                if ( strpos( strtolower( $h['title'] . ' ' . $h['city'] ), $kw_low ) !== false ) {
                    return $h['id'];
                }
            }
        }
        return 0;
    };

    $preset_defs = array(
        array(
            'label' => 'Big Sur & Coastal Icons (Points vs. Cash)',
            'specs' => array(
                array( 'Alila Ventana Big Sur' ),
                array( 'Post Ranch Inn' ),
                array( 'Andaz Maui', 'Carmel Valley Ranch', 'Waldorf Astoria Monarch Beach' ),
            ),
        ),
        array(
            'label' => 'Tokyo Luxury Showdown (Hyatt vs. Hilton vs. Marriott)',
            'specs' => array(
                array( 'Park Hyatt Tokyo', 'Andaz Tokyo', 'Grand Hyatt Tokyo' ),
                array( 'Conrad Tokyo', 'Hilton Tokyo' ),
                array( 'Tokyo EDITION', 'The Ritz-Carlton, Tokyo', 'Ritz-Carlton Tokyo', 'Prince Gallery' ),
            ),
        ),
        array(
            'label' => 'Overwater Bucket List (Bora Bora & Maldives)',
            'specs' => array(
                array( 'Conrad Bora Bora Nui' ),
                array( 'The St. Regis Bora Bora', 'St. Regis Bora Bora' ),
                array( 'Park Hyatt Maldives', 'Waldorf Astoria Maldives' ),
            ),
        ),
    );

    $presets = array();
    foreach ( $preset_defs as $pd ) {
        $p_ids = array();
        foreach ( $pd['specs'] as $kw_group ) {
            $found = $find_hotel_id( $kw_group, $p_ids );
            if ( $found > 0 ) {
                $p_ids[] = $found;
            }
        }
        if ( count( $p_ids ) >= 2 ) {
            $presets[] = array(
                'label' => $pd['label'],
                'ids'   => $p_ids,
            );
        }
    }

    // Guarantee at least 1 preset even if titles shift
    if ( empty( $presets ) && count( $hotels ) >= 3 ) {
        $presets[] = array(
            'label' => 'Top Points Sweet Spots',
            'ids'   => array( $hotels[0]['id'], $hotels[1]['id'], $hotels[2]['id'] ),
        );
    }

    $dataset = array(
        'hotels'  => $hotels,
        'cards'   => $cards_map,
        'presets' => $presets,
    );

    set_transient( $cache_key, $dataset, 4 * HOUR_IN_SECONDS );
    return $dataset;
}

function funna_render_compare_dock() {
    if ( is_admin() ) {
        return;
    }
    get_template_part( 'template-parts/compare-dock' );
}
add_action( 'wp_footer', 'funna_render_compare_dock', 7 );

/**
 * ============================================================================
 * PRIORITY 3: SHOPPABLE GEAR CAROUSELS, DINING RESY/TOCK + AMEX CREDIT BADGES,
 * 12-MONTH DESTINATION SEASONALITY STRIP & STATELESS LEAD CAPTURE
 * ============================================================================
 */

function funna_get_amazon_associate_tag() {
    if ( defined( 'FUNNA_AMAZON_TAG' ) && trim( (string) FUNNA_AMAZON_TAG ) !== '' ) {
        return trim( (string) FUNNA_AMAZON_TAG );
    }
    $env_tag = getenv( 'FUNNA_AMAZON_TAG' );
    if ( is_string( $env_tag ) && trim( $env_tag ) !== '' ) {
        return trim( $env_tag );
    }
    return '';
}

function funna_build_amazon_affiliate_url( $query_or_url, $asin = '' ) {
    $tag  = funna_get_amazon_associate_tag();
    $asin = preg_replace( '/[^A-Z0-9]/i', '', strtoupper( trim( (string) $asin ) ) );
    $raw  = trim( (string) $query_or_url );

    if ( stripos( $raw, 'https://' ) === 0 || stripos( $raw, 'http://' ) === 0 ) {
        if ( $tag !== '' && stripos( $raw, 'amazon.' ) !== false && stripos( $raw, 'tag=' ) === false ) {
            return add_query_arg( 'tag', $tag, $raw );
        }
        return $raw;
    }

    if ( strlen( $asin ) === 10 ) {
        $url = 'https://www.amazon.com/dp/' . rawurlencode( $asin );
        return $tag !== '' ? add_query_arg( 'tag', $tag, $url ) : $url;
    }

    $q   = $raw !== '' ? $raw : 'travel packing essentials';
    $url = 'https://www.amazon.com/s?k=' . rawurlencode( $q );
    return $tag !== '' ? add_query_arg( 'tag', $tag, $url ) : $url;
}

function funna_get_curated_gear_catalog() {
    return array(
        'prod_walking_shoes' => array(
            'name'        => 'Cushioned All-Day Travel Walking Sneakers',
            'category'    => 'Footwear',
            'icon'        => 'footprints',
            'why_pack'    => 'Saves your knees across 18,000+ step cobblestone, museum, and temple walking days.',
            'query'       => 'lightweight cushioned travel walking sneakers',
            'amazon_asin' => '',
        ),
        'prod_hiking_boots' => array(
            'name'        => 'Waterproof Trail & Canyon Hiking Shoes',
            'category'    => 'Trail Gear',
            'icon'        => 'mountain',
            'why_pack'    => 'Essential grip and ankle support for damp coastal redwoods, misty ridge trails, and rocky overlooks.',
            'query'       => 'waterproof lightweight hiking shoes vibram sole',
            'amazon_asin' => '',
        ),
        'prod_adapter' => array(
            'name'        => 'Universal GaN 65W Fast-Charge Travel Adapter',
            'category'    => 'Tech & Power',
            'icon'        => 'plug-zap',
            'why_pack'    => 'Charges laptops, cameras, and two phones simultaneously across EU, UK, Japan, and South Pacific outlets.',
            'query'       => 'universal travel power adapter 65W GaN USB-C',
            'amazon_asin' => '',
        ),
        'prod_reef_safe_sunscreen' => array(
            'name'        => 'Mineral Reef-Safe SPF 50 Travel Sunscreen',
            'category'    => 'Sun & Reef',
            'icon'        => 'sun',
            'why_pack'    => 'Non-nano zinc formula compliant with Hawaii, U.S. Virgin Islands, and marine-sanctuary reef laws.',
            'query'       => 'mineral reef safe sunscreen SPF 50 travel size',
            'amazon_asin' => '',
        ),
        'prod_snorkel_gear' => array(
            'name'        => 'Tempered-Glass Dry-Top Travel Snorkel Set',
            'category'    => 'Lagoon & Reef',
            'icon'        => 'waves',
            'why_pack'    => 'Skip $45/day resort rental fees and drop straight into house reefs whenever calm morning tide hits.',
            'query'       => 'compact travel dry top snorkel mask set tempered glass',
            'amazon_asin' => '',
        ),
        'prod_water_shoes' => array(
            'name'        => 'Quick-Dry Reef & Cenote Water Shoes',
            'category'    => 'Water Gear',
            'icon'        => 'droplets',
            'why_pack'    => 'Protects feet on sharp coral entries, limestone cenote ladders, and slick boat decks.',
            'query'       => 'quick dry amphibious reef water shoes travel',
            'amazon_asin' => '',
        ),
        'prod_gopro' => array(
            'name'        => 'Waterproof 4K Action Camera + Floating Grip',
            'category'    => 'Photography',
            'icon'        => 'camera',
            'why_pack'    => 'Captures crystal-clear lagoon snorkeling, boat excursions, and waterfall swims down to 33ft.',
            'query'       => 'waterproof 4k action camera floating hand grip bundle',
            'amazon_asin' => '',
        ),
        'prod_sun_hat' => array(
            'name'        => 'Packable UPF 50+ Wide-Brim Travel Sun Hat',
            'category'    => 'Sun Protection',
            'icon'        => 'sun-medium',
            'why_pack'    => 'Crushes flat into a carry-on and rebounds cleanly for open-deck catamaran sails and desert heat.',
            'query'       => 'packable UPF 50 wide brim travel sun hat',
            'amazon_asin' => '',
        ),
        'prod_swim_shirt' => array(
            'name'        => 'UPF 50+ Breathable Rash Guard Swim Shirt',
            'category'    => 'Water & Sun',
            'icon'        => 'shirt',
            'why_pack'    => 'All-day equatorial and tropical UV protection during whale-watching boats and reef drifts.',
            'query'       => 'UPF 50 lightweight travel swim shirt rash guard',
            'amazon_asin' => '',
        ),
        'prod_kids_goggles' => array(
            'name'        => 'Anti-Fog Wide-View Kids Swim & Cenote Goggles',
            'category'    => 'Family Gear',
            'icon'        => 'glasses',
            'why_pack'    => 'No-tangle fabric strap and wide peripheral lenses keep young swimmers comfortable in pools and lagoons.',
            'query'       => 'anti fog kids swim goggles fabric strap travel',
            'amazon_asin' => '',
        ),
        'prod_travel_stroller' => array(
            'name'        => 'Overhead-Bin Compact Fold Travel Stroller',
            'category'    => 'Family Gear',
            'icon'        => 'baby',
            'why_pack'    => 'Folds one-handed to fit airplane overhead bins and narrow Parisian cafés, metros, and museum elevators.',
            'query'       => 'ultra compact overhead bin travel stroller lightweight',
            'amazon_asin' => '',
        ),
        'prod_daypack' => array(
            'name'        => 'Packable 20L Weather-Resistant Daypack',
            'category'    => 'Carry-On Gear',
            'icon'        => 'backpack',
            'why_pack'    => 'Zips into its own palm-sized pouch inside your suitcase, then unfolds for day tours and park days.',
            'query'       => 'packable lightweight waterproof 20L travel daypack',
            'amazon_asin' => '',
        ),
        'prod_power_bank' => array(
            'name'        => '10,000mAh MagSafe / USB-C Pocket Power Bank',
            'category'    => 'Tech & Power',
            'icon'        => 'battery-charging',
            'why_pack'    => 'Keeps mobile boarding passes, digital museum tickets, and navigation maps alive through 14-hour days.',
            'query'       => '10000mAh slim USB-C magnetic travel power bank',
            'amazon_asin' => '',
        ),
        'prod_rain_shell' => array(
            'name'        => 'Ultralight Packable Breathable Rain Shell',
            'category'    => 'Outerwear',
            'icon'        => 'cloud-rain',
            'why_pack'    => 'Blocks sudden alpine squalls, misty waterfalls, and coastal gusts without adding bulk.',
            'query'       => 'ultralight packable waterproof breathable travel rain jacket',
            'amazon_asin' => '',
        ),
        'prod_packing_cubes' => array(
            'name'        => 'Compression Carry-On Packing Cube Set',
            'category'    => 'Luggage Strategy',
            'icon'        => 'luggage',
            'why_pack'    => 'Compresses 5–7 days of resort or city outfits into a single carry-on so you avoid checked-bag waits.',
            'query'       => 'compression travel packing cubes carry on set',
            'amazon_asin' => '',
        ),
    );
}

function funna_resolve_post_gear_items( $post_id ) {
    $pid = (int) $post_id;
    if ( $pid <= 0 ) {
        return array();
    }

    $catalog  = funna_get_curated_gear_catalog();
    $raw_list = array();
    $meta_keys = array(
        'required_gear_product_ids',
        'packing_list_product_ids',
        'location_packing_list_ids',
        'packing_list_amazon_links',
    );

    foreach ( $meta_keys as $mk ) {
        $val = get_post_meta( $pid, $mk, true );
        if ( empty( $val ) ) {
            continue;
        }
        if ( is_string( $val ) ) {
            $trimmed = trim( $val );
            if ( $trimmed === '' ) {
                continue;
            }
            if ( $trimmed[0] === '[' || $trimmed[0] === '{' ) {
                $decoded = json_decode( $trimmed, true );
                if ( is_array( $decoded ) ) {
                    $val = isset( $decoded['name'] ) || isset( $decoded['url'] ) ? array( $decoded ) : $decoded;
                } else {
                    $val = array( $trimmed );
                }
            } else {
                $val = array_map( 'trim', explode( ',', $trimmed ) );
            }
        }
        if ( is_array( $val ) ) {
            foreach ( $val as $entry ) {
                if ( ! empty( $entry ) ) {
                    $raw_list[] = $entry;
                }
            }
        }
    }

    if ( empty( $raw_list ) ) {
        return array();
    }

    $items    = array();
    $seen_ids = array();

    foreach ( $raw_list as $raw ) {
        if ( is_string( $raw ) ) {
            $str = trim( $raw );
            if ( $str === '' ) {
                continue;
            }
            if ( $str[0] === '{' ) {
                $obj = json_decode( $str, true );
                if ( is_array( $obj ) ) {
                    $raw = $obj;
                }
            }
        }

        if ( is_array( $raw ) ) {
            $name = trim( (string) ( $raw['name'] ?? $raw['title'] ?? '' ) );
            $asin = trim( (string) ( $raw['amazon_asin'] ?? $raw['asin'] ?? '' ) );
            $url  = trim( (string) ( $raw['url'] ?? '' ) );
            $tip  = trim( (string) ( $raw['why_pack'] ?? $raw['tip'] ?? 'Editor-recommended travel essential for this trip.' ) );
            $cat  = trim( (string) ( $raw['category'] ?? 'Travel Essential' ) );
            $icon = trim( (string) ( $raw['icon'] ?? 'shopping-bag' ) );
            if ( $name === '' && $asin === '' ) {
                continue;
            }
            $dedupe = strtolower( $name !== '' ? $name : $asin );
            if ( isset( $seen_ids[ $dedupe ] ) ) {
                continue;
            }
            $seen_ids[ $dedupe ] = true;
            $items[] = array(
                'id'          => sanitize_title( $dedupe ),
                'name'        => $name !== '' ? $name : 'Recommended Gear (' . $asin . ')',
                'category'    => $cat,
                'icon'        => $icon,
                'why_pack'    => $tip,
                'amazon_asin' => $asin,
                'url'         => funna_build_amazon_affiliate_url( $url !== '' ? $url : $name, $asin ),
            );
            continue;
        }

        $token = trim( (string) $raw );
        $key   = strtolower( $token );
        if ( $key === '' || isset( $seen_ids[ $key ] ) ) {
            continue;
        }
        $seen_ids[ $key ] = true;

        if ( isset( $catalog[ $key ] ) ) {
            $spec    = $catalog[ $key ];
            $items[] = array(
                'id'          => $key,
                'name'        => $spec['name'],
                'category'    => $spec['category'],
                'icon'        => $spec['icon'],
                'why_pack'    => $spec['why_pack'],
                'amazon_asin' => $spec['amazon_asin'],
                'url'         => funna_build_amazon_affiliate_url( $spec['query'], $spec['amazon_asin'] ),
            );
        } elseif ( stripos( $token, 'https://' ) === 0 || stripos( $token, 'http://' ) === 0 ) {
            // Direct Amazon link string (optionally "Title | https://amazon.com/...")
            $asin_m = '';
            if ( preg_match( '#/(?:dp|gp/product)/([A-Z0-9]{10})#i', $token, $m ) ) {
                $asin_m = strtoupper( $m[1] );
            }
            $items[] = array(
                'id'          => sanitize_title( $asin_m ?: md5( $token ) ),
                'name'        => 'Curated Packing Essential',
                'category'    => 'Travel Gear',
                'icon'        => 'shopping-bag',
                'why_pack'    => 'Vetted gear pick to keep your day comfortable and hands-free.',
                'amazon_asin' => $asin_m,
                'url'         => funna_build_amazon_affiliate_url( $token, $asin_m ),
            );
        } elseif ( strpos( $token, '|' ) !== false ) {
            $parts = array_map( 'trim', explode( '|', $token ) );
            $pname = $parts[0] ?? '';
            $purl  = $parts[1] ?? '';
            $ptip  = $parts[2] ?? 'Editor-vetted packing pick for smoother travel logistics.';
            if ( $pname !== '' ) {
                $items[] = array(
                    'id'          => sanitize_title( $pname ),
                    'name'        => $pname,
                    'category'    => 'Packing Pick',
                    'icon'        => 'luggage',
                    'why_pack'    => $ptip,
                    'amazon_asin' => '',
                    'url'         => funna_build_amazon_affiliate_url( $purl !== '' ? $purl : $pname ),
                );
            }
        } else {
            $clean_label = ucwords( str_replace( array( 'prod_', '_', '-' ), ' ', $token ) );
            if ( $clean_label !== '' ) {
                $items[] = array(
                    'id'          => sanitize_title( $clean_label ),
                    'name'        => $clean_label,
                    'category'    => 'Packing Pick',
                    'icon'        => 'backpack',
                    'why_pack'    => 'Recommended gear to pack ahead so you don\'t overpay at resort gift shops.',
                    'amazon_asin' => '',
                    'url'         => funna_build_amazon_affiliate_url( $clean_label ),
                );
            }
        }
    }

    return array_slice( $items, 0, 8 );
}

/**
 * Resolve Dining Reservation CTA & Verified Late-2026 U.S. Amex Resy / Tock Credit Eligibility
 */
function funna_get_dining_reservation_meta( $post_id ) {
    $pid      = (int) $post_id;
    $platform = strtolower( trim( (string) get_post_meta( $pid, 'reservation_platform', true ) ) );
    $url      = trim( (string) get_post_meta( $pid, 'reservation_url', true ) );
    $res_req  = funna_meta_bool( $pid, 'reservation_required' );

    $geo         = funna_get_post_geo_meta( $pid );
    $raw_country = trim( (string) ( get_post_meta( $pid, 'country', true ) ?: ( $geo['country'] ?? '' ) ) );
    $is_us_venue = in_array( strtoupper( $raw_country ), array( 'UNITED STATES', 'USA', 'US', 'UNITED STATES OF AMERICA' ), true );

    // Auto-detect platform from URL if platform meta was blank
    if ( $platform === '' && $url !== '' ) {
        if ( stripos( $url, 'resy.com' ) !== false ) {
            $platform = 'resy';
        } elseif ( stripos( $url, 'exploretock.com' ) !== false || stripos( $url, 'tock.com' ) !== false ) {
            $platform = 'tock';
        } elseif ( stripos( $url, 'opentable.' ) !== false ) {
            $platform = 'opentable';
        } else {
            $platform = 'direct';
        }
    }

    // Fallback Google Maps reservation lookup when reservation_required = TRUE and no explicit URL is stored yet
    if ( $url === '' && $res_req ) {
        $raw_title   = html_entity_decode( wp_strip_all_tags( get_the_title( $pid ) ), ENT_QUOTES, 'UTF-8' );
        $short_title = trim( preg_replace( '/\s*[:|–—].*$/u', '', $raw_title ) ) ?: $raw_title;
        $city        = trim( (string) ( $geo['destination_name'] ?: get_post_meta( $pid, 'city', true ) ) );
        $q_str       = trim( $short_title . ( $city !== '' ? ' ' . $city : '' ) . ( $raw_country !== '' ? ' ' . $raw_country : '' ) );
        if ( $platform === 'resy' ) {
            $url = 'https://resy.com/cities/?query=' . rawurlencode( trim( $short_title . ' ' . $city ) );
        } elseif ( $platform === 'tock' ) {
            $url = 'https://www.exploretock.com/search?query=' . rawurlencode( trim( $short_title . ' ' . $city ) );
        } elseif ( $platform === 'opentable' ) {
            $url = 'https://www.opentable.com/s?term=' . rawurlencode( trim( $short_title . ' ' . $city ) );
        } else {
            $platform = 'direct';
            $url      = 'https://www.google.com/maps/search/?api=1&query=' . rawurlencode( $q_str );
        }
    }

    $cta_label = 'Book a Table';
    if ( $platform === 'resy' ) {
        $cta_label = 'Reserve on Resy';
    } elseif ( $platform === 'tock' ) {
        $cta_label = 'Reserve on Tock';
    } elseif ( $platform === 'opentable' ) {
        $cta_label = 'Reserve on OpenTable';
    }

    $amex_credit_eligible = ( $is_us_venue && in_array( $platform, array( 'resy', 'tock' ), true ) );

    return array(
        'platform'             => $platform,
        'url'                  => $url,
        'has_cta'              => ( $url !== '' ),
        'cta_label'            => $cta_label,
        'is_us_venue'          => $is_us_venue,
        'amex_credit_eligible' => $amex_credit_eligible,
    );
}

/**
 * Build 12-Month Destination Seasonality & Award Availability Profile (Jan–Dec)
 */
function funna_get_destination_seasonality_profile( $dest_id, $top_redemptions = array() ) {
    $pid          = (int) $dest_id;
    $month_abbrs  = array(
        1 => 'Jan', 2 => 'Feb', 3 => 'Mar', 4 => 'Apr', 5 => 'May', 6 => 'Jun',
        7 => 'Jul', 8 => 'Aug', 9 => 'Sep', 10 => 'Oct', 11 => 'Nov', 12 => 'Dec',
    );
    $month_names  = array(
        1 => 'January', 2 => 'February', 3 => 'March', 4 => 'April', 5 => 'May', 6 => 'June',
        7 => 'July', 8 => 'August', 9 => 'September', 10 => 'October', 11 => 'November', 12 => 'December',
    );
    $token_to_num = array(
        'jan' => 1, 'january' => 1,
        'feb' => 2, 'february' => 2,
        'mar' => 3, 'march' => 3,
        'apr' => 4, 'april' => 4,
        'may' => 5,
        'jun' => 6, 'june' => 6,
        'jul' => 7, 'july' => 7,
        'aug' => 8, 'august' => 8,
        'sep' => 9, 'sept' => 9, 'september' => 9,
        'oct' => 10, 'october' => 10,
        'nov' => 11, 'november' => 11,
        'dec' => 12, 'december' => 12,
    );

    $lat_raw = get_post_meta( $pid, 'latitude', true );
    $lat     = is_numeric( $lat_raw ) ? (float) $lat_raw : 34.0;
    $weather = strtolower( trim( (string) get_post_meta( $pid, 'weather_vibe', true ) ) );
    $geo     = funna_get_post_geo_meta( $pid );
    $country = strtolower( trim( (string) ( get_post_meta( $pid, 'country', true ) ?: ( $geo['country'] ?? '' ) ) ) );
    $dtypes  = get_post_meta( $pid, 'destination_types', true );
    $dt_blob = strtolower( is_array( $dtypes ) ? implode( ' ', $dtypes ) : (string) $dtypes );

    $is_southern = ( $lat < -8.0 );
    $is_tropical = ( abs( $lat ) <= 23.8 || strpos( $weather, 'tropical' ) !== false || strpos( $weather, 'monsoon' ) !== false || strpos( $weather, 'lagoon' ) !== false );
    $is_ski_mtn  = ( strpos( $dt_blob, 'ski' ) !== false || strpos( $weather, 'alpine' ) !== false || strpos( $weather, 'snow' ) !== false );

    // Parse best_months_to_visit / best_travel_months into explicit month integers (1..12)
    $raw_best = get_post_meta( $pid, 'best_months_to_visit', true );
    if ( empty( $raw_best ) ) {
        $raw_best = get_post_meta( $pid, 'best_travel_months', true );
    }
    $best_strings = array();
    if ( is_array( $raw_best ) ) {
        $best_strings = array_map( 'strval', $raw_best );
    } elseif ( is_string( $raw_best ) && trim( $raw_best ) !== '' ) {
        $best_strings = array( $raw_best );
    }

    $sweet_set = array();
    foreach ( $best_strings as $bs ) {
        $low = strtolower( trim( $bs ) );
        // Handle ranges like "April-June", "Nov–Mar", "September to November"
        if ( preg_match_all( '/\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t|tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b\s*(?:-|–|—|to|through)\s*\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t|tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b/i', $low, $rm, PREG_SET_ORDER ) ) {
            foreach ( $rm as $pair ) {
                $m1 = $token_to_num[ strtolower( $pair[1] ) ] ?? 0;
                $m2 = $token_to_num[ strtolower( $pair[2] ) ] ?? 0;
                if ( $m1 > 0 && $m2 > 0 ) {
                    $cur = $m1;
                    for ( $step = 0; $step < 12; $step++ ) {
                        $sweet_set[ $cur ] = true;
                        if ( $cur === $m2 ) {
                            break;
                        }
                        $cur = ( $cur % 12 ) + 1;
                    }
                }
            }
        }
        // Individual month mentions
        if ( preg_match_all( '/\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t|tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b/i', $low, $mm ) ) {
            foreach ( $mm[1] as $tok ) {
                $tk = strtolower( $tok );
                if ( isset( $token_to_num[ $tk ] ) ) {
                    $sweet_set[ $token_to_num[ $tk ] ] = true;
                }
            }
        }
        // Season words fallback
        if ( strpos( $low, 'spring' ) !== false ) {
            foreach ( $is_southern ? array( 9, 10, 11 ) : array( 4, 5 ) as $sm ) {
                $sweet_set[ $sm ] = true;
            }
        }
        if ( strpos( $low, 'fall' ) !== false || strpos( $low, 'autumn' ) !== false ) {
            foreach ( $is_southern ? array( 3, 4, 5 ) : array( 9, 10 ) as $fm ) {
                $sweet_set[ $fm ] = true;
            }
        }
    }

    // Climate-derived Peak Award vs Sweet Spot defaults so every destination has a balanced 3-tier 12-month bar
    if ( $is_southern ) {
        // Southern Hemisphere (New Zealand, Australia, French Polynesia / Bora Bora)
        if ( strpos( $country, 'french polynesia' ) !== false || abs( $lat ) < 22.0 ) {
            // South Pacific dry trade-wind season (May–Oct); Jul–Aug peak, May/Jun/Sep/Oct sweet spots
            $default_peak  = array( 7, 8, 12 );
            $default_sweet = array( 5, 6, 9, 10 );
        } else {
            // Temperate Southern Hemisphere (NZ / Sydney): Dec–Feb peak summer, Mar–Apr & Oct–Nov sweet spots
            $default_peak  = array( 12, 1, 2 );
            $default_sweet = array( 3, 4, 10, 11 );
        }
    } elseif ( $is_tropical ) {
        // Northern Tropics (Hawaii, Mexico, Caribbean, Thailand, Singapore, Maldives)
        $default_peak  = array( 12, 1, 2, 3, 7 );
        $default_sweet = array( 4, 5, 10, 11 );
    } elseif ( $is_ski_mtn && $lat > 36.0 ) {
        $default_peak  = array( 1, 2, 7, 8, 12 );
        $default_sweet = array( 5, 6, 9, 10 );
    } else {
        // Northern Hemisphere cities & coasts (Paris, Tokyo, Atlanta, Austin, NYC, Big Sur, Pigeon Forge)
        $default_peak  = array( 6, 7, 8, 12 );
        $default_sweet = array( 4, 5, 9, 10 );
    }

    if ( empty( $sweet_set ) ) {
        foreach ( $default_sweet as $ds ) {
            $sweet_set[ $ds ] = true;
        }
    }

    // If best_months_to_visit covered 6+ months, promote core high-holiday tourist months into Peak Award so Sweet Spot highlights true shoulder months
    $peak_set = array();
    foreach ( $default_peak as $dp ) {
        if ( ! isset( $sweet_set[ $dp ] ) || count( $sweet_set ) >= 5 ) {
            $peak_set[ $dp ] = true;
            if ( count( $sweet_set ) > 3 ) {
                unset( $sweet_set[ $dp ] );
            }
        }
    }
    // Guarantee at least 2 Peak months and at least 2 Sweet Spot months
    if ( count( $peak_set ) < 2 ) {
        foreach ( $default_peak as $dp ) {
            if ( ! isset( $sweet_set[ $dp ] ) ) {
                $peak_set[ $dp ] = true;
            }
            if ( count( $peak_set ) >= 2 ) {
                break;
            }
        }
    }

    // Compute hotel points low–high spread across linked points-bookable stays
    $min_pts = 0;
    $max_pts = 0;
    if ( is_array( $top_redemptions ) ) {
        foreach ( $top_redemptions as $tr ) {
            if ( ! empty( $tr['is_independent'] ) ) {
                continue;
            }
            $pl = isset( $tr['points_low'] ) ? (int) $tr['points_low'] : 0;
            $ph = isset( $tr['points_high'] ) ? (int) $tr['points_high'] : $pl;
            if ( $pl > 0 ) {
                $min_pts = ( $min_pts === 0 ) ? $pl : min( $min_pts, $pl );
                $max_pts = max( $max_pts, $ph );
            }
        }
    }

    // Build 12 month records with tier + weather Lucide icon
    $months_out   = array();
    $sweet_labels = array();
    for ( $m = 1; $m <= 12; $m++ ) {
        if ( isset( $sweet_set[ $m ] ) ) {
            $tier       = 'sweet';
            $tier_label = 'Sweet Spot';
            $sweet_labels[] = $month_names[ $m ];
        } elseif ( isset( $peak_set[ $m ] ) ) {
            $tier       = 'peak';
            $tier_label = 'Peak Award';
        } else {
            $tier       = 'offpeak';
            $tier_label = 'Off-Peak Value';
        }

        // Weather icon heuristic (`sun`, `cloud-sun`, `cloud-rain`, `snowflake`)
        $icon = 'cloud-sun';
        if ( $is_tropical ) {
            if ( $is_southern ) {
                // South Pacific wet season Dec–Mar, dry trade winds May–Oct
                $icon = in_array( $m, array( 12, 1, 2, 3 ), true ) ? 'cloud-rain' : ( in_array( $m, array( 5, 6, 7, 8, 9, 10 ), true ) ? 'sun' : 'cloud-sun' );
            } else {
                // Northern tropics: dry winter/spring, wetter late-summer/early-fall
                $icon = in_array( $m, array( 8, 9 ), true ) ? 'cloud-rain' : ( in_array( $m, array( 12, 1, 2, 3, 4, 5 ), true ) ? 'sun' : 'cloud-sun' );
            }
        } elseif ( $is_southern ) {
            if ( in_array( $m, array( 12, 1, 2 ), true ) ) {
                $icon = 'sun';
            } elseif ( in_array( $m, array( 6, 7, 8 ), true ) ) {
                $icon = ( $lat <= -41.0 || $is_ski_mtn ) ? 'snowflake' : 'cloud-rain';
            } else {
                $icon = 'cloud-sun';
            }
        } else {
            if ( in_array( $m, array( 6, 7, 8 ), true ) ) {
                $icon = 'sun';
            } elseif ( in_array( $m, array( 12, 1, 2 ), true ) ) {
                $icon = ( $lat >= 39.5 || $is_ski_mtn ) ? 'snowflake' : 'cloud-sun';
            } elseif ( $m === 11 || $m === 3 ) {
                $icon = ( $lat >= 46.0 && $is_ski_mtn ) ? 'snowflake' : 'cloud-sun';
            } else {
                $icon = 'cloud-sun';
            }
        }

        $months_out[] = array(
            'num'        => $m,
            'abbr'       => $month_abbrs[ $m ],
            'name'       => $month_names[ $m ],
            'tier'       => $tier,
            'tier_label' => $tier_label,
            'icon'       => $icon,
        );
    }

    // Format compact sweet-spot month summary (e.g. "April, May, September & October")
    $dest_name = trim( (string) get_post_meta( $pid, 'destination_name', true ) );
    if ( $dest_name === '' ) {
        $raw_t     = html_entity_decode( wp_strip_all_tags( get_the_title( $pid ) ), ENT_QUOTES, 'UTF-8' );
        $dest_name = trim( preg_replace( '/\s*[:|–—].*$/u', '', $raw_t ) ) ?: $raw_t;
    }

    $shown_sweet = array_slice( $sweet_labels, 0, 4 );
    if ( count( $shown_sweet ) >= 2 ) {
        $last_m     = array_pop( $shown_sweet );
        $sweet_str  = implode( ', ', $shown_sweet ) . ' & ' . $last_m;
    } elseif ( count( $shown_sweet ) === 1 ) {
        $sweet_str  = $shown_sweet[0];
    } else {
        $sweet_str  = 'April, May & October';
    }

    $spread_bit = '';
    if ( $min_pts > 0 && $max_pts > $min_pts ) {
        $spread_bit = ' (local award rooms range from ' . funna_format_points_k( $min_pts ) . ' off-peak to ' . funna_format_points_k( $max_pts ) . ' peak pts/nt)';
    } elseif ( $min_pts > 0 ) {
        $spread_bit = ' (standard award stays start from ' . funna_format_points_k( $min_pts ) . ' pts/nt)';
    }

    $concierge_tip = 'Target ' . $sweet_str . ' in ' . $dest_name . ' for ideal shoulder-season weather and the widest standard-room points availability' . $spread_bit . '—or book Peak Award dates 9–11 months out when calendars open.';

    return array(
        'dest_name'     => $dest_name,
        'months'        => $months_out,
        'sweet_summary' => $sweet_str,
        'min_pts'       => $min_pts,
        'max_pts'       => $max_pts,
        'concierge_tip' => $concierge_tip,
    );
}

/**
 * Stateless Lead Capture Table (`wp_funna_leads`) & REST Endpoint (`POST /wp-json/funna/v1/subscribe-trip`)
 * Zero PHP sessions, zero Set-Cookie headers, transient-based IP hash rate limiting.
 */
function funna_ensure_leads_table( $force = false ) {
    if ( ! $force && get_option( 'funna_leads_db_ver' ) === '20261209_v1' ) {
        return;
    }
    global $wpdb;
    $table_name      = $wpdb->prefix . 'funna_leads';
    $charset_collate = $wpdb->get_charset_collate();
    $sql             = "CREATE TABLE {$table_name} (
        id bigint(20) unsigned NOT NULL AUTO_INCREMENT,
        email varchar(190) NOT NULL,
        source varchar(40) NOT NULL DEFAULT 'trip_drawer',
        share_url text NULL,
        trip_json longtext NULL,
        created_at datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY  (id),
        KEY email_idx (email),
        KEY source_idx (source)
    ) {$charset_collate};";

    require_once ABSPATH . 'wp-admin/includes/upgrade.php';
    dbDelta( $sql );
    update_option( 'funna_leads_db_ver', '20261209_v1' );
}
add_action( 'init', 'funna_ensure_leads_table', 19 );

function funna_get_client_ip_hash() {
    $raw_ip = '';
    if ( ! empty( $_SERVER['HTTP_CF_CONNECTING_IP'] ) ) {
        $raw_ip = (string) $_SERVER['HTTP_CF_CONNECTING_IP'];
    } elseif ( ! empty( $_SERVER['HTTP_X_FORWARDED_FOR'] ) ) {
        $parts  = explode( ',', (string) $_SERVER['HTTP_X_FORWARDED_FOR'] );
        $raw_ip = trim( (string) $parts[0] );
    } elseif ( ! empty( $_SERVER['REMOTE_ADDR'] ) ) {
        $raw_ip = (string) $_SERVER['REMOTE_ADDR'];
    }
    return substr( wp_hash( $raw_ip . '|funna_lead_rl_2026' ), 0, 24 );
}

function funna_build_trip_lead_email_html( $source, $items, $nights, $guests, $total_points, $total_cash, $share_url, $dest_summary ) {
    $is_trip = ( $source === 'trip_drawer' && ! empty( $items ) );
    $heading = $is_trip
        ? ( $dest_summary !== '' ? 'Your Saved ' . esc_html( $dest_summary ) . ' Points Itinerary' : 'Your Saved Fun-na Travel Points Itinerary' )
        : 'Welcome to Fun-na Travel Award Alerts';

    ob_start();
    ?>
    <!doctype html>
    <html>
    <body style="margin:0;padding:24px;background-color:#f9f8f4;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:#0b3252;">
        <div style="max-width:600px;margin:0 auto;background:#ffffff;border-radius:16px;overflow:hidden;border:1px solid #e5e7eb;">
            <div style="background:#0b3252;padding:24px 28px;color:#ffffff;">
                <div style="font-size:11px;font-weight:800;letter-spacing:0.18em;text-transform:uppercase;color:#6bb1a6;margin-bottom:6px;">Fun-na Travel &bull; Points Concierge</div>
                <h1 style="margin:0;font-size:22px;line-height:1.3;color:#ffffff;"><?php echo $heading; ?></h1>
            </div>
            <div style="padding:24px 28px;">
                <?php if ( $is_trip ) : ?>
                    <p style="margin:0 0 16px;font-size:14px;line-height:1.6;color:#374151;">
                        Here is your saved shortlist from <strong>Fun-na Travel</strong> (configured for <strong><?php echo (int) $nights; ?> <?php echo (int) $nights === 1 ? 'night' : 'nights'; ?></strong> &bull; <strong><?php echo (int) $guests; ?> <?php echo (int) $guests === 1 ? 'traveler' : 'travelers'; ?></strong>), plus award-sweet-spot alerts when transfer bonuses drop.
                    </p>
                    <table style="width:100%;border-collapse:collapse;background:#f9f8f4;border-radius:12px;margin-bottom:20px;">
                        <tr>
                            <td style="padding:14px 16px;border-right:1px solid #e5e7eb;">
                                <div style="font-size:10px;font-weight:800;text-transform:uppercase;letter-spacing:0.12em;color:#6bb1a6;">Est. Points Needed</div>
                                <div style="font-size:20px;font-weight:900;color:#0b3252;margin-top:2px;"><?php echo esc_html( number_format( max( 0, (int) $total_points ) ) ); ?> pts</div>
                            </td>
                            <td style="padding:14px 16px;">
                                <div style="font-size:10px;font-weight:800;text-transform:uppercase;letter-spacing:0.12em;color:#6b7280;">Est. Out-of-Pocket Cash</div>
                                <div style="font-size:20px;font-weight:900;color:#0b3252;margin-top:2px;">$<?php echo esc_html( number_format( max( 0, (int) $total_cash ) ) ); ?></div>
                            </td>
                        </tr>
                    </table>

                    <div style="margin-bottom:22px;">
                        <?php foreach ( $items as $it ) : ?>
                            <div style="padding:12px 0;border-bottom:1px solid #f3f4f6;">
                                <div style="font-size:10px;font-weight:800;text-transform:uppercase;letter-spacing:0.12em;color:#6bb1a6;">
                                    <?php echo esc_html( strtoupper( $it['silo'] ?? 'PICK' ) . ( ! empty( $it['loc'] ) ? ' • ' . $it['loc'] : '' ) ); ?>
                                </div>
                                <a href="<?php echo esc_url( $it['url'] ); ?>" style="font-size:15px;font-weight:800;color:#0b3252;text-decoration:none;display:inline-block;margin-top:2px;">
                                    <?php echo esc_html( $it['title'] ); ?> &rarr;
                                </a>
                                <?php if ( ! empty( $it['summary'] ) ) : ?>
                                    <div style="font-size:12px;color:#6b7280;margin-top:2px;"><?php echo esc_html( $it['summary'] ); ?></div>
                                <?php endif; ?>
                            </div>
                        <?php endforeach; ?>
                    </div>

                    <?php if ( $share_url !== '' ) : ?>
                        <div style="text-align:center;margin:24px 0 12px;">
                            <a href="<?php echo esc_url( $share_url ); ?>" style="display:inline-block;background:#d82823;color:#ffffff;font-size:12px;font-weight:800;letter-spacing:0.1em;text-transform:uppercase;text-decoration:none;padding:13px 24px;border-radius:9999px;">
                                Reopen &amp; Edit Saved Trip &rarr;
                            </a>
                        </div>
                    <?php endif; ?>
                <?php else : ?>
                    <p style="margin:0 0 16px;font-size:14px;line-height:1.6;color:#374151;">
                        You are on the list for <strong>Fun-na Travel</strong> points sweet spots, 1:1 bank transfer bonus alerts, and new destination guides.
                    </p>
                    <div style="text-align:center;margin:22px 0 12px;">
                        <a href="<?php echo esc_url( home_url( '/points-finder/' ) ); ?>" style="display:inline-block;background:#0b3252;color:#ffffff;font-size:12px;font-weight:800;letter-spacing:0.1em;text-transform:uppercase;text-decoration:none;padding:13px 24px;border-radius:9999px;">
                            Explore Points Finder &rarr;
                        </a>
                    </div>
                <?php endif; ?>
            </div>
            <div style="background:#f9f8f4;padding:16px 28px;font-size:11px;color:#6b7280;line-height:1.5;border-top:1px solid #e5e7eb;">
                Award pricing and transfer ratios are subject to live airline, hotel, and issuer availability. Questions? Reply to <a href="mailto:travel@fun-na.com" style="color:#0b3252;font-weight:700;">travel@fun-na.com</a> &bull; <a href="<?php echo esc_url( home_url( '/privacy-policy/' ) ); ?>" style="color:#0b3252;">Privacy Policy</a>
            </div>
        </div>
    </body>
    </html>
    <?php
    return (string) ob_get_clean();
}

function funna_rest_subscribe_trip( WP_REST_Request $request ) {
    $params = $request->get_json_params();
    if ( ! is_array( $params ) || empty( $params ) ) {
        $params = $request->get_params();
    }

    // 1. Honeypot check: reject non-empty hp_field
    $hp = isset( $params['hp_field'] ) ? trim( (string) $params['hp_field'] ) : '';
    if ( $hp !== '' ) {
        $rej = new WP_REST_Response( array(
            'ok'      => false,
            'message' => 'Submission rejected.',
        ), 400 );
        $rej->header( 'Cache-Control', 'no-store, private' );
        return $rej;
    }

    // 2. Validate email format
    $raw_email = isset( $params['email'] ) ? trim( (string) $params['email'] ) : '';
    $email     = sanitize_email( $raw_email );
    if ( $email === '' || ! is_email( $email ) ) {
        $err = new WP_REST_Response( array(
            'ok'      => false,
            'message' => 'Please enter a valid email address.',
        ), 400 );
        $err->header( 'Cache-Control', 'no-store, private' );
        return $err;
    }

    // 3. Transient-based IP hash rate limiting (max 5 submissions/hour per IP hash — zero cookies/sessions)
    $ip_hash = funna_get_client_ip_hash();
    $rl_key  = 'funna_lead_rl_' . $ip_hash;
    $rl_cnt  = (int) get_transient( $rl_key );
    if ( $rl_cnt >= 5 ) {
        $rl_resp = new WP_REST_Response( array(
            'ok'      => false,
            'message' => 'Too many requests from this network. Please wait an hour and try again.',
        ), 429 );
        $rl_resp->header( 'Cache-Control', 'no-store, private' );
        return $rl_resp;
    }
    set_transient( $rl_key, $rl_cnt + 1, HOUR_IN_SECONDS );

    $raw_source = isset( $params['source'] ) ? strtolower( trim( (string) $params['source'] ) ) : 'trip_drawer';
    $source     = in_array( $raw_source, array( 'trip_drawer', 'footer' ), true ) ? $raw_source : 'trip_drawer';

    $nights       = isset( $params['nights'] ) ? max( 0, min( 30, (int) $params['nights'] ) ) : 3;
    $guests       = isset( $params['guests'] ) ? max( 0, min( 12, (int) $params['guests'] ) ) : 2;
    $total_points = isset( $params['total_points'] ) ? max( 0, (int) $params['total_points'] ) : 0;
    $total_cash   = isset( $params['total_cash'] ) ? max( 0, (int) $params['total_cash'] ) : 0;
    $dest_summary = isset( $params['destination_summary'] ) ? sanitize_text_field( substr( (string) $params['destination_summary'], 0, 140 ) ) : '';
    $raw_share    = isset( $params['share_url'] ) ? esc_url_raw( trim( (string) $params['share_url'] ) ) : '';

    // Parse & hydrate up to 25 saved post IDs
    $raw_ids = isset( $params['trip_ids'] ) ? $params['trip_ids'] : array();
    if ( is_string( $raw_ids ) ) {
        $raw_ids = explode( ',', $raw_ids );
    }
    $clean_ids = array();
    if ( is_array( $raw_ids ) ) {
        foreach ( $raw_ids as $rid ) {
            $nid = (int) $rid;
            if ( $nid > 0 && ! in_array( $nid, $clean_ids, true ) && count( $clean_ids ) < 25 ) {
                $clean_ids[] = $nid;
            }
        }
    }

    $hydrated_items = array();
    $cities_found   = array();
    foreach ( $clean_ids as $pid ) {
        $p = get_post( $pid );
        if ( ! $p || $p->post_status !== 'publish' ) {
            continue;
        }
        $payload = function_exists( 'funna_build_trip_item_payload' ) ? funna_build_trip_item_payload( $pid ) : null;
        if ( is_array( $payload ) && ! empty( $payload['title'] ) ) {
            $summary = '';
            if ( ( $payload['silo'] ?? '' ) === 'stay' ) {
                $summary = ( (int) ( $payload['pts'] ?? 0 ) > 0 )
                    ? number_format( (int) $payload['pts'] ) . ' pts/night'
                    : ( (int) ( $payload['cash'] ?? 0 ) > 0 ? '$' . number_format( (int) $payload['cash'] ) . '/night (Cash/Portal)' : 'Boutique / Cash & Portal Stay' );
            } elseif ( ( $payload['silo'] ?? '' ) === 'activity' ) {
                $summary = ( (int) ( $payload['cash'] ?? 0 ) > 0 ) ? '$' . number_format( (int) $payload['cash'] ) . '/adult' : 'Free Public Access';
            } else {
                $summary = trim( implode( ' • ', array_filter( array( $payload['price'] ?? '', $payload['badge'] ?? '' ) ) ) );
            }
            if ( ! empty( $payload['city'] ) && ! in_array( $payload['city'], $cities_found, true ) ) {
                $cities_found[] = $payload['city'];
            }
            $hydrated_items[] = array(
                'id'      => (int) $pid,
                'silo'    => (string) ( $payload['silo'] ?? 'pick' ),
                'title'   => (string) $payload['title'],
                'loc'     => (string) ( $payload['loc'] ?? '' ),
                'url'     => get_permalink( $pid ),
                'summary' => $summary,
            );
        }
    }

    if ( $dest_summary === '' && ! empty( $cities_found ) ) {
        $dest_summary = implode( ', ', array_slice( $cities_found, 0, 3 ) );
    }
    if ( $raw_share === '' && ! empty( $clean_ids ) ) {
        $raw_share = add_query_arg(
            array(
                'trip'   => implode( ',', $clean_ids ),
                'nights' => max( 1, $nights ),
                'guests' => max( 1, $guests ),
            ),
            home_url( '/' )
        );
    }

    $trip_payload = array(
        'trip_ids'            => $clean_ids,
        'nights'              => $nights,
        'guests'              => $guests,
        'total_points'        => $total_points,
        'total_cash'          => $total_cash,
        'destination_summary' => $dest_summary,
        'items'               => $hydrated_items,
    );

    // 4. Persist lead in wp_funna_leads
    funna_ensure_leads_table();
    global $wpdb;
    $table_name = $wpdb->prefix . 'funna_leads';
    $inserted   = $wpdb->insert(
        $table_name,
        array(
            'email'      => $email,
            'source'     => $source,
            'share_url'  => $raw_share,
            'trip_json'  => wp_json_encode( $trip_payload, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE ),
            'created_at' => current_time( 'mysql' ),
        ),
        array( '%s', '%s', '%s', '%s', '%s' )
    );
    if ( $inserted === false ) {
        // Retry once after forcing dbDelta in case table was freshly dropped/missing
        funna_ensure_leads_table( true );
        $inserted = $wpdb->insert(
            $table_name,
            array(
                'email'      => $email,
                'source'     => $source,
                'share_url'  => $raw_share,
                'trip_json'  => wp_json_encode( $trip_payload, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE ),
                'created_at' => current_time( 'mysql' ),
            ),
            array( '%s', '%s', '%s', '%s', '%s' )
        );
    }
    $lead_id = $inserted ? (int) $wpdb->insert_id : 0;

    // 5. Optional webhook forwarder (Kit / Beehiiv / Make / Zapier)
    $webhook_url = getenv( 'FUNNA_LEAD_WEBHOOK_URL' );
    if ( is_string( $webhook_url ) && stripos( trim( $webhook_url ), 'https://' ) === 0 ) {
        wp_remote_post(
            trim( $webhook_url ),
            array(
                'timeout'  => 4,
                'blocking' => false,
                'headers'  => array( 'Content-Type' => 'application/json' ),
                'body'     => wp_json_encode( array(
                    'lead_id'    => $lead_id,
                    'email'      => $email,
                    'source'     => $source,
                    'share_url'  => $raw_share,
                    'trip'       => $trip_payload,
                    'created_at' => current_time( 'c' ),
                ) ),
            )
        );
    }

    // 6. Send branded HTML itinerary / confirmation email via wp_mail() (gracefully tolerant if Cloud Run SMTP isn't attached yet)
    $subject = ( $source === 'trip_drawer' && ! empty( $hydrated_items ) )
        ? ( $dest_summary !== '' ? 'Your Saved ' . $dest_summary . ' Points Itinerary – Fun-na Travel' : 'Your Saved Points Itinerary – Fun-na Travel' )
        : 'Welcome to Fun-na Travel Award Alerts';
    $html_body = funna_build_trip_lead_email_html( $source, $hydrated_items, $nights, $guests, $total_points, $total_cash, $raw_share, $dest_summary );
    $headers   = array(
        'Content-Type: text/html; charset=UTF-8',
        'From: Fun-na Travel <travel@fun-na.com>',
        'Reply-To: travel@fun-na.com',
    );
    $mail_sent = false;
    try {
        $mail_sent = @wp_mail( $email, $subject, $html_body, $headers );
    } catch ( Throwable $e ) {
        $mail_sent = false;
    }

    $msg = ( $source === 'trip_drawer' && ! empty( $hydrated_items ) )
        ? 'Itinerary saved! We queued your trip summary & award alerts for ' . $email . '.'
        : 'You\'re subscribed! Watch ' . $email . ' for high-value award alerts.';

    $resp = new WP_REST_Response( array(
        'ok'          => true,
        'lead_id'     => $lead_id,
        'source'      => $source,
        'saved_count' => count( $hydrated_items ),
        'mail_sent'   => (bool) $mail_sent,
        'message'     => $msg,
    ), 200 );
    $resp->header( 'Cache-Control', 'no-store, private' );
    return $resp;
}

add_action( 'rest_api_init', function () {
    register_rest_route( 'funna/v1', '/subscribe-trip', array(
        'methods'             => 'POST',
        'callback'            => 'funna_rest_subscribe_trip',
        'permission_callback' => '__return_true',
    ) );
} );

/**
 * ============================================================================
 * PRIORITY 4: CANONICAL `travel_style` (9) & `activity_type` (6) SEO METADATA
 * ============================================================================
 */
function funna_get_canonical_travel_styles() {
    return array(
        'beach-tropical' => array(
            'name'     => 'Beach & Tropical',
            'headline' => 'Beach & Tropical Getaways on Points',
            'intro'    => 'Overwater bungalows, coral-reef lagoons, and oceanfront luxury resorts where Hyatt, Hilton, and Marriott points unlock $1,000+ cash suites with $0 award resort fees.',
            'seo_desc' => 'Compare top Beach & Tropical destinations and oceanfront points resorts ranked by Cents-Per-Point value, waived resort fees, and 1:1 flight sweet spots.',
            'hero_img' => 'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1800&q=80',
            'icon'     => 'waves',
            'aliases'  => 'beach tropical island ocean lagoon overwater hawaii caribbean maldives bora bora',
        ),
        'outdoors-adventure' => array(
            'name'     => 'Outdoors & Adventure',
            'headline' => 'Outdoors & Adventure Escapes on Points',
            'intro'    => 'National park gateways, dramatic coastal redwoods, alpine fjords, and reef expeditions paired with high-value award lodges and basecamp hotels.',
            'seo_desc' => 'Plan Outdoors & Adventure trips on points: national park gateways, coastal redwood retreats, fjord lodges, and ranked Cents-Per-Point basecamp stays.',
            'hero_img' => 'https://images.unsplash.com/photo-1469474968028-56623f02e42e?auto=format&fit=crop&w=1800&q=80',
            'icon'     => 'compass',
            'aliases'  => 'outdoors adventure hiking national parks mountains fjords trails nature',
        ),
        'ski-winter-sports' => array(
            'name'     => 'Ski & Winter Sports',
            'headline' => 'Ski & Winter Sports Gateways on Points',
            'intro'    => 'Powder-season alpine hubs and mountain resorts across the Rockies, European Alps, Japan, and New Zealand where award bookings beat peak winter cash surges.',
            'seo_desc' => 'Discover Ski & Winter Sports destinations and alpine points hotels ranked by Cents-Per-Point value across top North American, European, and Southern Alps hubs.',
            'hero_img' => 'https://images.unsplash.com/photo-1551524559-8af4e6624178?auto=format&fit=crop&w=1800&q=80',
            'icon'     => 'mountain-snow',
            'aliases'  => 'ski winter sports snow snowboarding alpine chalet powder mountains',
        ),
        'city-breaks' => array(
            'name'     => 'City Breaks',
            'headline' => 'World-Class City Breaks on Points',
            'intro'    => 'Flagship Park Hyatt, Conrad, St. Regis, and Kimpton stays in the world’s dining and cultural capitals—paired with nonstop alliance flight sweet spots.',
            'seo_desc' => 'Explore City Breaks on points: ranked Cents-Per-Point luxury hotels, Michelin dining, walkable neighborhoods, and nonstop award flights to global capitals.',
            'hero_img' => 'https://images.unsplash.com/photo-1502602898657-3e91760cbb34?auto=format&fit=crop&w=1800&q=80',
            'icon'     => 'building-2',
            'aliases'  => 'city breaks urban metropolitan downtown weekend nightlife shopping capitals',
        ),
        'romantic-getaways' => array(
            'name'     => 'Romantic Getaways',
            'headline' => 'Romantic Getaways & Honeymoons on Points',
            'intro'    => 'Adults-only cliffside sanctuaries, Palace-rated Parisian suites, and private-pool villas designed for anniversaries, honeymoons, and couples escapes.',
            'seo_desc' => 'Book Romantic Getaways & honeymoons on points: overwater villas, adults-only resorts, palace hotels, and fine-dining destinations ranked by points value.',
            'hero_img' => 'https://images.unsplash.com/photo-1514282401047-d79a71a590e8?auto=format&fit=crop&w=1800&q=80',
            'icon'     => 'heart',
            'aliases'  => 'romantic getaways honeymoon couples anniversary adults only luxury villas',
        ),
        'family-vacations' => array(
            'name'     => 'Family Vacations',
            'headline' => 'Family Vacations & Kid-Ready Resorts on Points',
            'intro'    => 'Connecting rooms, zero-entry pools, complimentary kids clubs, and theme-park gateways vetted so families stretch transferable points further.',
            'seo_desc' => 'Plan Family Vacations on points: kid-friendly resorts with connecting rooms, zero-entry pools, kids clubs, theme-park access, and waived award resort fees.',
            'hero_img' => 'https://images.unsplash.com/photo-1511895426328-dc8714191300?auto=format&fit=crop&w=1800&q=80',
            'icon'     => 'users',
            'aliases'  => 'family vacations kids children theme parks suites pools stroller friendly',
        ),
        'wellness-retreats' => array(
            'name'     => 'Wellness & Retreats',
            'headline' => 'Wellness & Spa Retreats on Points',
            'intro'    => 'Geothermal hot springs, full-service destination spas, redwood sanctuaries, and restorative coastal retreats bookable with transferable bank points.',
            'seo_desc' => 'Compare Wellness & Retreats on points: luxury spa resorts, thermal hot-spring retreats, and tranquil sanctuaries ranked by real Cents-Per-Point value.',
            'hero_img' => 'https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=1800&q=80',
            'icon'     => 'sparkles',
            'aliases'  => 'wellness retreats spa thermal hot springs onsen relaxation mindfulness',
        ),
        'cultural-historical' => array(
            'name'     => 'Cultural & Historical',
            'headline' => 'Cultural & Historical Journeys on Points',
            'intro'    => 'UNESCO heritage quarters, ancient temples, royal palaces, and world-renowned museums paired with central points hotels steps from the landmarks.',
            'seo_desc' => 'Explore Cultural & Historical destinations on points: heritage capitals, temples, museums, and central luxury award hotels ranked by Cents-Per-Point value.',
            'hero_img' => 'https://images.unsplash.com/photo-1493976040374-85c8e12f0c0e?auto=format&fit=crop&w=1800&q=80',
            'icon'     => 'landmark',
            'aliases'  => 'cultural historical heritage museums temples palaces history architecture',
        ),
        'all-inclusive-cruises' => array(
            'name'     => 'All-Inclusive & Cruises',
            'headline' => 'All-Inclusive Resorts & Cruise Gateways on Points',
            'intro'    => 'Unlimited gourmet dining and spirits on World of Hyatt, Marriott, and Hilton points—plus top pre-cruise port hotels in Miami, Barcelona, Vancouver, and Sydney.',
            'seo_desc' => 'Maximize points on All-Inclusive Resorts & Cruise Gateways: full-board Hyatt/Marriott/Hilton awards and premier pre-cruise port hotels ranked by ¢/pt value.',
            'hero_img' => 'https://images.unsplash.com/photo-1540541338287-41700207dee6?auto=format&fit=crop&w=1800&q=80',
            'icon'     => 'ship',
            'aliases'  => 'all inclusive cruises full board hyatt ziva zilara secrets port hotels',
        ),
    );
}

function funna_get_travel_style_meta( $slug, $fallback_name = '', $fallback_desc = '' ) {
    $catalog = funna_get_canonical_travel_styles();
    $key     = sanitize_title( (string) $slug );
    if ( isset( $catalog[ $key ] ) ) {
        return $catalog[ $key ];
    }
    $lbl = $fallback_name !== '' ? $fallback_name : ucwords( str_replace( '-', ' ', $key ) );
    $dsc = $fallback_desc !== ''
        ? funna_seo_clean_text( $fallback_desc, 158 )
        : funna_seo_clean_text( 'Explore curated ' . $lbl . ' destinations and luxury points-bookable stays ranked by real Cents-Per-Point value on Fun-na Travel.', 158 );
    return array(
        'name'     => $lbl,
        'headline' => $lbl . ' Getaways on Points',
        'intro'    => $dsc,
        'seo_desc' => $dsc,
        'hero_img' => 'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1800&q=80',
        'icon'     => 'compass',
        'aliases'  => strtolower( $lbl ),
    );
}

function funna_get_canonical_activity_types() {
    return array(
        'active-adventure' => array(
            'name'     => 'Active & Adventure',
            'headline' => 'Active & Adventure Experiences',
            'intro'    => 'Scenic coastal hikes, coral-reef snorkeling, glacier excursions, canyon trails, and open-water sails with duration, intensity, and gear tips.',
            'seo_desc' => 'Discover Active & Adventure tours and outdoor experiences across global destinations with trail durations, intensity ratings, gear checklists, and ticket links.',
            'hero_img' => 'https://images.unsplash.com/photo-1469474968028-56623f02e42e?auto=format&fit=crop&w=1800&q=80',
            'icon'     => 'compass',
        ),
        'kids-family' => array(
            'name'     => 'Kids & Family',
            'headline' => 'Kids & Family Experiences',
            'intro'    => 'Stroller-ready attractions, interactive museums, wildlife encounters, theme parks, and dinner shows vetted for minimum ages and family pacing.',
            'seo_desc' => 'Plan stress-free Kids & Family activities with stroller accessibility, minimum-age notes, group ticket estimators, and nearby family-friendly dining.',
            'hero_img' => 'https://images.unsplash.com/photo-1511895426328-dc8714191300?auto=format&fit=crop&w=1800&q=80',
            'icon'     => 'baby',
        ),
        'wellness-relaxation' => array(
            'name'     => 'Wellness & Relaxation',
            'headline' => 'Wellness & Relaxation Experiences',
            'intro'    => 'Geothermal bathhouses, historic hammams, botanical gardens, sunset catamaran cruises, and unhurried coastal walks to recharge mid-trip.',
            'seo_desc' => 'Unwind with curated Wellness & Relaxation experiences—geothermal hot springs, hammams, serene gardens, and sunset sails across top travel destinations.',
            'hero_img' => 'https://images.unsplash.com/photo-1544161515-4ab6ce6db874?auto=format&fit=crop&w=1800&q=80',
            'icon'     => 'flower-2',
        ),
        'culture-history' => array(
            'name'     => 'Culture & History',
            'headline' => 'Culture & History Experiences',
            'intro'    => 'World-famous museums, ancient temples, royal palaces, architectural landmarks, and crowd-beating timed-entry strategies.',
            'seo_desc' => 'Explore Culture & History guides for iconic museums, temples, palaces, and UNESCO landmarks with crowd-skipping timing tips and skip-the-line tickets.',
            'hero_img' => 'https://images.unsplash.com/photo-1493976040374-85c8e12f0c0e?auto=format&fit=crop&w=1800&q=80',
            'icon'     => 'landmark',
        ),
        'food-nightlife' => array(
            'name'     => 'Food & Nightlife',
            'headline' => 'Food, Markets & Nightlife Experiences',
            'intro'    => 'Bustling night markets, street-food walks, vineyard tastings, rooftop cocktail lounges, and live evening performances.',
            'seo_desc' => 'Taste local culture with curated Food & Nightlife experiences: street-food markets, wine tastings, culinary tours, and iconic evening shows worldwide.',
            'hero_img' => 'https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=1800&q=80',
            'icon'     => 'utensils',
        ),
        'classes-lessons' => array(
            'name'     => 'Classes & Lessons',
            'headline' => 'Hands-On Classes & Local Workshops',
            'intro'    => ' Regional cooking classes, traditional tea ceremonies, artisan craft workshops, surf lessons, and guided tastings led by local masters.',
            'seo_desc' => 'Book memorable hands-on Classes & Lessons while traveling—authentic local cooking classes, artisan workshops, tea ceremonies, and beginner surf lessons.',
            'hero_img' => 'https://images.unsplash.com/photo-1556910103-1c02745aae4d?auto=format&fit=crop&w=1800&q=80',
            'icon'     => 'graduation-cap',
        ),
    );
}

function funna_get_activity_type_meta( $slug, $fallback_name = '', $fallback_desc = '' ) {
    $catalog = funna_get_canonical_activity_types();
    $key     = sanitize_title( (string) $slug );
    if ( isset( $catalog[ $key ] ) ) {
        return $catalog[ $key ];
    }
    $lbl = $fallback_name !== '' ? $fallback_name : ucwords( str_replace( '-', ' ', $key ) );
    $dsc = $fallback_desc !== ''
        ? funna_seo_clean_text( $fallback_desc, 158 )
        : funna_seo_clean_text( 'Explore curated ' . $lbl . ' activities, tours, pacing guides, and ticket tips across Fun-na Travel destinations.', 158 );
    return array(
        'name'     => $lbl,
        'headline' => $lbl . ' Experiences',
        'intro'    => $dsc,
        'seo_desc' => $dsc,
        'hero_img' => 'https://images.unsplash.com/photo-1469474968028-56623f02e42e?auto=format&fit=crop&w=1800&q=80',
        'icon'     => 'compass',
    );
}

function funna_normalize_activity_type_label( $raw_label ) {
    $low = strtolower( trim( (string) $raw_label ) );
    if ( $low === '' ) {
        return 'Culture & History';
    }
    if ( strpos( $low, 'class' ) !== false || strpos( $low, 'lesson' ) !== false || strpos( $low, 'workshop' ) !== false ) {
        return 'Classes & Lessons';
    }
    if ( strpos( $low, 'wellness' ) !== false || strpos( $low, 'relax' ) !== false || strpos( $low, 'spa' ) !== false || strpos( $low, 'onsen' ) !== false ) {
        return 'Wellness & Relaxation';
    }
    if ( strpos( $low, 'kid' ) !== false || strpos( $low, 'family' ) !== false ) {
        return 'Kids & Family';
    }
    if ( strpos( $low, 'food' ) !== false || strpos( $low, 'drink' ) !== false || strpos( $low, 'nightlife' ) !== false || strpos( $low, 'show' ) !== false || strpos( $low, 'culinary' ) !== false ) {
        return 'Food & Nightlife';
    }
    if ( strpos( $low, 'active' ) !== false || strpos( $low, 'adventure' ) !== false || strpos( $low, 'outdoor' ) !== false || strpos( $low, 'nature' ) !== false ) {
        return 'Active & Adventure';
    }
    return 'Culture & History';
}
