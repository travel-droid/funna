<?php get_header(); ?>

<?php if ( have_posts() ) : while ( have_posts() ) : the_post();
    $dest_id    = get_the_ID();
    $dest_title = get_the_title();

    // Core Metadata from BigQuery
    $hero_url = funna_image_or_fallback(
        get_post_meta($dest_id, 'hero_image_url', true),
        'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1600&q=80'
    );
    $weather      = get_post_meta($dest_id, 'weather_vibe', true);
    $currency     = get_post_meta($dest_id, 'currency_code', true);
    $vibe         = get_post_meta($dest_id, 'content_intro_vibe', true);
    $sweet_spots  = get_post_meta($dest_id, 'flight_points_sweet_spots', true);
    $hotel_spots  = get_post_meta($dest_id, 'hotel_points_sweet_spots', true);
    $safety       = get_post_meta($dest_id, 'content_safety_tips', true);
    $getting_around = trim((string) get_post_meta($dest_id, 'getting_around_mode', true));
    $best_months_raw = get_post_meta($dest_id, 'best_months_to_visit', true);
    $best_months  = is_array($best_months_raw)
        ? array_values(array_filter(array_map('trim', array_map('strval', $best_months_raw))))
        : array();

    // Dynamic Logistics
    $transfer_partners = get_post_meta($dest_id, 'transfer_partners', true);
    $top_redemptions   = funna_resolve_top_redemptions($dest_id);
    if (empty($transfer_partners) || !is_array($transfer_partners)) {
        $transfer_partners = array(
            'Chase Ultimate Rewards',
            'Amex Membership Rewards',
            'Bilt Rewards',
            'Capital One Miles',
            'Citi ThankYou',
        );
    }
    $visa_required     = funna_meta_bool($dest_id, 'visa_required_us_citizens');
    $route_bundle      = funna_get_destination_routes_data($dest_id, $dest_title);
    $primary_iata      = $route_bundle['primary_iata'];
    $airport_codes     = $route_bundle['airport_codes'];
    $airport_details   = !empty($route_bundle['airport_details']) ? $route_bundle['airport_details'] : array();
    $dest_routes       = $route_bundle['routes'];
    $dest_short_name   = !empty($route_bundle['dest_clean_name'])
        ? $route_bundle['dest_clean_name']
        : (trim(preg_replace('/[:\-–].*$/u', '', (string) $dest_title)) ?: $dest_title);
    $dest_lat_raw      = get_post_meta($dest_id, 'latitude', true);
    $dest_lng_raw      = get_post_meta($dest_id, 'longitude', true);
    $has_dest_coords   = is_numeric($dest_lat_raw) && is_numeric($dest_lng_raw) && ((float) $dest_lat_raw != 0.0 || (float) $dest_lng_raw != 0.0);
    $map_pois          = funna_get_destination_map_pois($dest_id);
    $show_concierge_map = $has_dest_coords || !empty($map_pois);
    $poi_counts        = array('all' => count($map_pois), 'stay' => 0, 'dining' => 0, 'activity' => 0);
    foreach ($map_pois as $mp) {
        if (isset($poi_counts[$mp['type']])) {
            $poi_counts[$mp['type']]++;
        }
    }
?>

<main class="bg-funna-cream/30">
<article>
    <section class="relative min-h-[44vh] md:min-h-[52vh] flex items-end pt-28 md:pt-32 pb-10 md:pb-12 px-6 lg:px-10 bg-funna-navy overflow-hidden">
        <div class="absolute inset-0 z-0">
            <img src="<?php echo esc_url($hero_url); ?>" alt="<?php echo esc_attr($dest_title); ?>" class="w-full h-full object-cover opacity-70">
            <div class="absolute inset-0 bg-gradient-to-t from-funna-navy via-funna-navy/35 to-transparent"></div>
        </div>
        <div class="relative z-10 max-w-7xl mx-auto w-full">
            <div class="max-w-4xl reveal">
                <?php funna_render_geo_breadcrumbs($dest_id, 'Destinations', 'destinations', true); ?>
                <span class="eyebrow text-funna-teal mb-2 block">Destination Guide</span>
                <h1 class="text-4xl sm:text-5xl md:text-6xl font-black text-white mb-4 leading-tight drop-shadow-xl font-heading"><?php echo esc_html($dest_title); ?></h1>
                <div class="flex flex-wrap gap-2.5 text-xs md:text-sm font-bold text-white">
                    <?php if (!empty($weather)) : ?>
                        <span class="flex items-center gap-1.5 bg-white/10 backdrop-blur-xl px-4 py-1.5 rounded-full border border-white/20">
                            <i data-lucide="thermometer" class="w-4 h-4 text-funna-teal"></i> <?php echo esc_html($weather); ?>
                        </span>
                    <?php endif; ?>
                    <?php if (!empty($currency)) : ?>
                        <span class="flex items-center gap-1.5 bg-white/10 backdrop-blur-xl px-4 py-1.5 rounded-full border border-white/20">
                            <i data-lucide="landmark" class="w-4 h-4 text-funna-teal"></i> <?php echo esc_html($currency); ?>
                        </span>
                    <?php endif; ?>
                    <?php if ($visa_required) : ?>
                        <span class="flex items-center gap-1.5 bg-funna-red/85 backdrop-blur-xl px-4 py-1.5 rounded-full border border-white/20">
                            <i data-lucide="alert-circle" class="w-4 h-4"></i> Visa Required (US)
                        </span>
                    <?php endif; ?>
                </div>
                <?php funna_render_editorial_byline($dest_id, false); ?>
            </div>
        </div>
        <?php funna_render_photo_credit($dest_id); ?>
    </section>

    <div class="max-w-7xl mx-auto px-6 lg:px-10 py-10 md:py-12 grid grid-cols-1 lg:grid-cols-12 gap-8">

        <div class="lg:col-span-8 space-y-6">
            <div class="bg-white rounded-2xl border border-gray-100 p-6 md:p-7 shadow-sm reveal">
                <h2 class="text-2xl md:text-3xl font-black text-funna-navy border-b-2 border-funna-teal inline-block pb-1 mb-4 font-heading">The Vibe</h2>
                <div class="text-gray-600 text-base md:text-lg leading-relaxed font-medium border-l-4 border-funna-teal/30 pl-5 space-y-4">
                    <?php echo wpautop(wp_kses_post($vibe)); ?>
                </div>
                <?php if (!empty($best_months)) : ?>
                    <div class="mt-5 pt-4 border-t border-gray-100 flex flex-wrap items-center gap-2">
                        <span class="inline-flex items-center gap-1.5 text-[10px] font-black uppercase tracking-[0.16em] text-funna-navy/60 mr-1">
                            <i data-lucide="calendar" class="w-3.5 h-3.5 text-funna-teal"></i>
                            Prime Months
                        </span>
                        <?php foreach ($best_months as $bm) : ?>
                            <span class="inline-flex items-center px-2.5 py-1 rounded-full bg-funna-cream border border-funna-teal/25 text-xs font-bold text-funna-navy">
                                <?php echo esc_html($bm); ?>
                            </span>
                        <?php endforeach; ?>
                    </div>
                <?php endif; ?>
            </div>

            <div class="bg-funna-navy text-white rounded-2xl p-6 md:p-8 shadow-lg relative overflow-hidden reveal">
                <div class="absolute right-[-10px] top-[-10px] opacity-5 rotate-12"><i data-lucide="plane" class="w-40 h-40"></i></div>
                <div class="relative z-10 space-y-4">
                    <h3 class="text-2xl md:text-3xl font-black flex items-center gap-2.5 font-heading">
                        <i data-lucide="zap" class="w-6 h-6 text-funna-teal"></i> Award Sweet Spots
                    </h3>
                    <div class="text-gray-200 text-sm md:text-base leading-relaxed space-y-3">
                        <span class="block text-[10px] font-black uppercase tracking-widest text-funna-teal mb-1">Flights &amp; Airport Strategy</span>
                        <?php echo wpautop(wp_kses_post($sweet_spots)); ?>
                    </div>
                    <?php if (!empty($hotel_spots)) : ?>
                        <div class="pt-3 border-t border-white/10 text-gray-300 text-sm md:text-base leading-relaxed space-y-3">
                            <span class="block text-[10px] font-black uppercase tracking-widest text-funna-teal mb-1">Hotel Points Strategy</span>
                            <?php echo wpautop(wp_kses_post($hotel_spots)); ?>
                        </div>
                    <?php endif; ?>
                </div>
            </div>

            <div class="bg-white border border-gray-100 rounded-2xl p-6 md:p-7 shadow-sm reveal space-y-4">
                <h3 class="text-xl md:text-2xl font-black text-funna-navy flex items-center gap-2.5 font-heading">
                    <i data-lucide="shield-check" class="text-funna-red w-6 h-6"></i>
                    Insider Safety &amp; Logistics
                </h3>
                <?php if ($getting_around !== '') : ?>
                    <div class="bg-funna-navy/5 rounded-xl p-4 border border-funna-navy/10 flex items-start gap-3">
                        <i data-lucide="compass" class="w-5 h-5 text-funna-teal shrink-0 mt-0.5"></i>
                        <div class="text-sm md:text-base text-funna-navy leading-relaxed">
                            <span class="block text-[10px] font-black uppercase tracking-widest text-funna-navy/60 mb-0.5">Getting Around</span>
                            <?php echo wp_kses_post($getting_around); ?>
                        </div>
                    </div>
                <?php endif; ?>
                <div class="bg-funna-cream/50 rounded-xl p-5 text-gray-700 text-sm md:text-base leading-relaxed border border-funna-teal/20 space-y-3.5">
                    <?php echo wpautop(wp_kses_post($safety)); ?>
                </div>
            </div>

            <?php funna_render_faq_section($dest_id, 'Destination FAQs'); ?>
        </div>

        <aside class="lg:col-span-4" aria-label="Transfer partners and top card pick">
            <div class="lg:sticky lg:top-24 space-y-5">

                <div class="bg-white rounded-2xl p-6 shadow-sm border border-gray-100 reveal">
                    <div class="flex items-center justify-between gap-2 mb-1">
                        <span class="eyebrow text-funna-red !mb-0">Points Strategy</span>
                        <?php if (!empty($top_redemptions)) : ?>
                            <span class="text-[10px] font-black uppercase tracking-wider text-funna-teal">Top <?php echo esc_html(count($top_redemptions)); ?> Ranked</span>
                        <?php endif; ?>
                    </div>
                    <h3 class="text-xl font-black text-funna-navy mb-1.5 font-heading leading-tight">Best Partners to Use</h3>
                    <p class="text-xs text-gray-500 mb-4 leading-relaxed">
                        Click a currency below to jump to its highest-value redemptions in <?php echo esc_html($dest_short_name); ?>.
                    </p>

                    <div class="space-y-2.5">
                        <?php foreach ($transfer_partners as $partner) :
                            $pinfo = funna_get_partner_ecosystem_details($partner);
                            $match_cnt = 0;
                            foreach ($top_redemptions as $tr) {
                                if (!empty($tr['ecosystems']) && in_array($pinfo['code'], $tr['ecosystems'], true)) {
                                    $match_cnt++;
                                }
                            }
                        ?>
                            <a href="#best-redemptions"
                               data-partner-jump="<?php echo esc_attr($pinfo['code']); ?>"
                               class="flex items-center justify-between gap-3 bg-funna-cream/65 p-3 rounded-xl border border-funna-teal/15 group hover:bg-funna-navy hover:border-funna-navy transition-all duration-200">
                                <div class="flex items-center gap-3 min-w-0">
                                    <div class="w-9 h-9 bg-white rounded-lg flex items-center justify-center text-funna-navy font-black text-xs shadow-sm shrink-0">
                                        <?php echo esc_html($pinfo['badge']); ?>
                                    </div>
                                    <div class="min-w-0">
                                        <p class="font-black text-sm text-funna-navy group-hover:text-white transition-colors truncate"><?php echo esc_html($pinfo['name']); ?></p>
                                        <p class="text-[10px] text-funna-teal group-hover:text-funna-teal uppercase font-extrabold tracking-wider truncate"><?php echo esc_html($pinfo['ratio_note']); ?></p>
                                    </div>
                                </div>
                                <?php if ($match_cnt > 0) : ?>
                                    <span class="text-[10px] font-black px-2 py-0.5 rounded-full bg-white text-funna-navy shrink-0 shadow-sm">
                                        <?php echo esc_html($match_cnt); ?> picks
                                    </span>
                                <?php endif; ?>
                            </a>
                        <?php endforeach; ?>
                    </div>

                    <?php if (!empty($top_redemptions)) : ?>
                        <a href="#best-redemptions"
                           data-partner-jump="all"
                           class="mt-4 w-full inline-flex items-center justify-center gap-1.5 py-2.5 px-4 rounded-full bg-funna-red text-white text-[10px] font-black uppercase tracking-widest hover:bg-funna-navy transition-colors shadow-sm">
                            See Top <?php echo esc_html(count($top_redemptions)); ?> Redemptions
                            <i data-lucide="arrow-down" class="w-3.5 h-3.5"></i>
                        </a>
                    <?php endif; ?>
                </div>

            </div>
        </aside>
    </div>

    <?php
    get_template_part('template-parts/best-partners-redemptions', null, array(
        'context'      => 'destination',
        'dest_id'      => $dest_id,
        'subject_name' => $dest_short_name,
        'items'        => $top_redemptions,
    ));
    ?>

    <div class="max-w-7xl mx-auto px-6 lg:px-10 mb-10">
        <?php funna_render_best_card_box('destination', $dest_id, 'grid', 6, $dest_short_name); ?>
    </div>

    <?php if ($show_concierge_map) :
        $map_pill_base     = 'px-3 py-1 text-[11px] font-semibold rounded-full border transition-all cursor-pointer shrink-0 whitespace-nowrap inline-flex items-center gap-1.5';
        $map_pill_active   = 'bg-funna-red text-white border-funna-red shadow-sm shadow-funna-red/20';
        $map_pill_inactive = 'bg-funna-cream text-funna-navy border-funna-navy/10 hover:border-funna-teal hover:text-funna-teal';
        $carto_key_val     = defined('FUNNA_CARTO_KEY') ? (string) FUNNA_CARTO_KEY : '';
    ?>
    <section class="reveal px-6 mb-10" aria-labelledby="concierge-map-heading">
        <style>
            #funna-concierge-map { isolation: isolate; }
            #funna-concierge-map .leaflet-tile-pane { filter: saturate(0.75) contrast(0.95); }
            #funna-concierge-map .funna-map-popup .leaflet-popup-content-wrapper {
                border-radius: 1rem;
                padding: 0;
                overflow: hidden;
                box-shadow: 0 14px 32px rgba(11, 50, 82, 0.18);
                border: 1px solid rgba(11, 50, 82, 0.10);
            }
            #funna-concierge-map .funna-map-popup .leaflet-popup-content {
                margin: 0;
                width: 240px !important;
            }
            #funna-concierge-map .funna-map-popup .leaflet-popup-tip {
                background: #ffffff;
            }
            #funna-concierge-map .leaflet-popup-close-button {
                color: #ffffff;
                background: rgba(11, 50, 82, 0.65);
                border-radius: 9999px;
                width: 22px;
                height: 22px;
                line-height: 20px;
                top: 8px;
                right: 8px;
                font-size: 14px;
                font-weight: 700;
            }
            #funna-concierge-map .leaflet-popup-close-button:hover {
                background: #d82823;
                color: #ffffff;
            }
        </style>
        <div class="max-w-7xl mx-auto">
            <div class="flex flex-col lg:flex-row lg:items-end justify-between gap-4 mb-4">
                <div>
                    <span class="eyebrow">Explore the Area</span>
                    <h2 id="concierge-map-heading" class="text-2xl md:text-3xl font-black text-funna-navy font-heading leading-tight">
                        Interactive Concierge Map
                    </h2>
                </div>

                <div class="flex flex-wrap items-center gap-2" data-map-controls>
                    <div class="max-w-full flex items-center gap-1.5 flex-nowrap overflow-x-auto no-scrollbar md:flex-wrap" role="group" aria-label="Filter map places">
                        <button type="button" data-map-filter="all" aria-pressed="true" class="<?php echo esc_attr("$map_pill_base $map_pill_active"); ?>">
                            All Places (<?php echo esc_html($poi_counts['all']); ?>)
                        </button>
                        <button type="button" data-map-filter="stay" aria-pressed="false" class="<?php echo esc_attr("$map_pill_base $map_pill_inactive"); ?>">
                            <span class="w-2 h-2 rounded-full bg-funna-navy inline-block" aria-hidden="true"></span>
                            Stays (<?php echo esc_html($poi_counts['stay']); ?>)
                        </button>
                        <button type="button" data-map-filter="dining" aria-pressed="false" class="<?php echo esc_attr("$map_pill_base $map_pill_inactive"); ?>">
                            <span class="w-2 h-2 rounded-full bg-funna-red inline-block" aria-hidden="true"></span>
                            Dining (<?php echo esc_html($poi_counts['dining']); ?>)
                        </button>
                        <button type="button" data-map-filter="activity" aria-pressed="false" class="<?php echo esc_attr("$map_pill_base $map_pill_inactive"); ?>">
                            <span class="w-2 h-2 rounded-full bg-funna-teal inline-block" aria-hidden="true"></span>
                            Activities (<?php echo esc_html($poi_counts['activity']); ?>)
                        </button>
                    </div>

                    <button type="button"
                            data-map-reset
                            class="px-3 py-1 text-[11px] font-bold rounded-full border border-funna-navy/15 bg-white text-funna-navy hover:border-funna-teal hover:text-funna-teal transition-colors cursor-pointer inline-flex items-center gap-1 ml-auto lg:ml-1 shrink-0">
                        <i data-lucide="locate-fixed" class="w-3.5 h-3.5"></i>
                        Reset View
                    </button>
                </div>
            </div>

            <div id="funna-concierge-map"
                 data-concierge-map
                 data-pois="<?php echo esc_attr(wp_json_encode($map_pois)); ?>"
                 data-center-lat="<?php echo esc_attr($has_dest_coords ? round((float) $dest_lat_raw, 6) : ''); ?>"
                 data-center-lng="<?php echo esc_attr($has_dest_coords ? round((float) $dest_lng_raw, 6) : ''); ?>"
                 data-carto-key="<?php echo esc_attr($carto_key_val); ?>"
                 class="h-[380px] md:h-[480px] rounded-2xl overflow-hidden border border-funna-navy/10 shadow-sm relative z-10 bg-funna-cream">
            </div>
        </div>
    </section>
    <?php endif; ?>

    <?php
        // Build ordered unique US origin hubs present in this destination's curated routes
        $origin_hubs_map = array();
        foreach ($dest_routes as $dr) {
            $oc = isset($dr['origin_code']) ? strtoupper(trim((string) $dr['origin_code'])) : '';
            if ($oc !== '' && !isset($origin_hubs_map[$oc])) {
                $origin_hubs_map[$oc] = array(
                    'code'  => $oc,
                    'city'  => !empty($dr['origin_city']) ? $dr['origin_city'] : $oc,
                    'count' => 0,
                );
            }
            if ($oc !== '') {
                $origin_hubs_map[$oc]['count']++;
            }
        }
        $preferred_hub_order = array('JFK', 'EWR', 'LGA', 'BOS', 'IAD', 'DCA', 'ATL', 'MIA', 'ORD', 'DFW', 'IAH', 'DEN', 'LAX', 'SFO', 'SEA', 'HNL');
        $ordered_origin_hubs = array();
        foreach ($preferred_hub_order as $ph) {
            if (isset($origin_hubs_map[$ph])) {
                $ordered_origin_hubs[] = $origin_hubs_map[$ph];
                unset($origin_hubs_map[$ph]);
            }
        }
        foreach ($origin_hubs_map as $rem_hub) {
            $ordered_origin_hubs[] = $rem_hub;
        }
        $nonstop_count = 0;
        foreach ($dest_routes as $dr) {
            if (!empty($dr['is_direct'])) {
                $nonstop_count++;
            }
        }
    ?>
    <div class="pb-6 overflow-hidden">
        <section id="flights" class="reveal px-6 mb-10 scroll-mt-24">
            <div class="max-w-7xl mx-auto">
                <div class="flex flex-col md:flex-row md:items-end justify-between gap-3 mb-4">
                    <div>
                        <span class="eyebrow">Airlines &amp; Award Flight Matrix</span>
                        <h2 class="text-2xl md:text-3xl font-black text-funna-navy font-heading leading-tight">
                            How to Fly to <?php echo esc_html($dest_short_name); ?> on Points
                        </h2>
                        <p class="text-gray-500 font-semibold text-sm">
                            Compare curated award sweet spots across major US gateways, filter nonstop schedules, or launch a live Google Flights search.
                        </p>
                    </div>
                    <?php if (!empty($dest_routes)) : ?>
                        <div class="flex items-center gap-2 shrink-0">
                            <span class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-funna-navy text-white text-[11px] font-black tracking-wider uppercase shadow-sm">
                                <i data-lucide="plane" class="w-3.5 h-3.5 text-funna-teal"></i>
                                <?php echo esc_html(count($dest_routes)); ?> Award Routes<?php echo $nonstop_count > 0 ? ' • ' . esc_html($nonstop_count) . ' Nonstop' : ''; ?>
                            </span>
                        </div>
                    <?php endif; ?>
                </div>

                <div data-fly-widget
                     data-routes="<?php echo esc_attr(wp_json_encode($dest_routes)); ?>"
                     data-dest-code="<?php echo esc_attr($primary_iata); ?>"
                     data-dest-fallback="<?php echo esc_attr($dest_short_name); ?>"
                     data-dest-short="<?php echo esc_attr($dest_short_name); ?>"
                     class="bg-white rounded-2xl border border-funna-navy/10 p-4 sm:p-5 md:p-6 shadow-sm space-y-4">

                    <?php if (!empty($airport_details)) : ?>
                        <div class="flex flex-wrap items-center gap-2 pb-3.5 border-b border-gray-100">
                            <span class="text-[10px] font-black uppercase tracking-[0.16em] text-funna-navy/60 mr-1 inline-flex items-center gap-1.5">
                                <i data-lucide="plane-landing" class="w-3.5 h-3.5 text-funna-teal"></i>
                                Arrival <?php echo count($airport_details) > 1 ? 'Gateways' : 'Gateway'; ?>
                            </span>
                            <?php foreach ($airport_details as $idx => $ad) : ?>
                                <div class="inline-flex items-center gap-2 px-3 py-1 rounded-xl <?php echo $idx === 0 ? 'bg-funna-navy text-white' : 'bg-funna-cream border border-funna-navy/10 text-funna-navy'; ?>">
                                    <span class="font-mono text-xs font-black tracking-wider <?php echo $idx === 0 ? 'text-funna-teal' : 'text-funna-red'; ?>">
                                        <?php echo esc_html($ad['code']); ?>
                                    </span>
                                    <span class="text-[11px] font-bold <?php echo $idx === 0 ? 'text-white/95' : 'text-funna-navy/85'; ?>">
                                        <?php echo esc_html($ad['city'] . ' · ' . $ad['airport']); ?>
                                    </span>
                                </div>
                            <?php endforeach; ?>
                        </div>
                    <?php endif; ?>

                    <!-- Quick Origin Hub Filter Pills -->
                    <?php if (!empty($ordered_origin_hubs)) : ?>
                        <div>
                            <span class="block text-[10px] font-black uppercase tracking-[0.16em] text-funna-navy/55 mb-2">
                                Filter by Departure Hub
                            </span>
                            <div class="flex items-center gap-1.5 overflow-x-auto no-scrollbar pb-1" role="group" aria-label="Filter routes by departure hub">
                                <button type="button"
                                        data-fly-hub=""
                                        aria-pressed="true"
                                        class="px-3 py-1.5 text-[11px] font-black rounded-full border transition-all cursor-pointer shrink-0 bg-funna-red text-white border-funna-red shadow-sm">
                                    All Gateways (<?php echo esc_html(count($dest_routes)); ?>)
                                </button>
                                <?php foreach ($ordered_origin_hubs as $hub) : ?>
                                    <button type="button"
                                            data-fly-hub="<?php echo esc_attr($hub['code']); ?>"
                                            title="<?php echo esc_attr($hub['city'] . ' (' . $hub['code'] . ')'); ?>"
                                            aria-pressed="false"
                                            class="px-3 py-1.5 text-[11px] font-black rounded-full border transition-all cursor-pointer shrink-0 bg-funna-cream text-funna-navy border-funna-navy/10 hover:border-funna-teal hover:text-funna-teal inline-flex items-center gap-1">
                                        <span class="font-mono tracking-wider"><?php echo esc_html($hub['code']); ?></span>
                                        <span class="text-[10px] font-semibold opacity-75 hidden sm:inline">&middot; <?php echo esc_html(preg_replace('/\s*\/.*$/', '', $hub['city'])); ?></span>
                                    </button>
                                <?php endforeach; ?>
                            </div>
                        </div>
                    <?php endif; ?>

                    <!-- Custom Origin + Dates + Cabin + Nonstop + Google Flights Bar -->
                    <div class="flex flex-wrap items-end gap-3 pt-1 bg-funna-cream/55 rounded-xl p-3 border border-funna-navy/5">
                        <div>
                            <label for="fly-origin-input" class="block text-[10px] font-black uppercase tracking-wider text-funna-navy/60 mb-1">Custom Origin (IATA)</label>
                            <div class="relative flex items-center">
                                <i data-lucide="plane-takeoff" class="w-3.5 h-3.5 text-funna-teal absolute left-3 pointer-events-none"></i>
                                <input id="fly-origin-input"
                                       type="text"
                                       maxlength="3"
                                       value=""
                                       placeholder="ANY"
                                       data-fly-origin
                                       class="w-24 pl-8 pr-2.5 py-1.5 text-xs font-mono font-black uppercase tracking-widest text-funna-navy bg-white rounded-full border border-funna-navy/15 focus:outline-none focus:border-funna-teal placeholder:text-gray-400">
                            </div>
                        </div>

                        <div class="flex flex-wrap items-end gap-2">
                            <div>
                                <label for="fly-depart-date" class="block text-[10px] font-black uppercase tracking-wider text-funna-navy/60 mb-1">Depart (Opt.)</label>
                                <input id="fly-depart-date" type="date" data-fly-depart class="px-2.5 py-1 text-xs font-bold text-funna-navy bg-white rounded-full border border-funna-navy/15 focus:outline-none focus:border-funna-teal">
                            </div>
                            <div>
                                <label for="fly-return-date" class="block text-[10px] font-black uppercase tracking-wider text-funna-navy/60 mb-1">Return (Opt.)</label>
                                <input id="fly-return-date" type="date" data-fly-return class="px-2.5 py-1 text-xs font-bold text-funna-navy bg-white rounded-full border border-funna-navy/15 focus:outline-none focus:border-funna-teal">
                            </div>
                        </div>

                        <div class="flex flex-wrap items-end gap-2">
                            <div>
                                <span class="block text-[10px] font-black uppercase tracking-wider text-funna-navy/60 mb-1">Cabin</span>
                                <div class="inline-grid grid-cols-2 bg-white p-0.5 rounded-full border border-funna-navy/15" role="group" aria-label="Cabin class">
                                    <button type="button" data-fly-cabin="economy" aria-pressed="true" class="px-3 py-1 text-[11px] font-black rounded-full transition-all bg-funna-navy text-white shadow-sm cursor-pointer">Economy</button>
                                    <button type="button" data-fly-cabin="business" aria-pressed="false" class="px-3 py-1 text-[11px] font-black rounded-full transition-all text-funna-navy/70 hover:text-funna-navy cursor-pointer">Business</button>
                                </div>
                            </div>

                            <button type="button"
                                    data-fly-direct
                                    aria-pressed="false"
                                    class="px-3 py-1.5 text-[11px] font-black rounded-full border transition-all cursor-pointer inline-flex items-center gap-1.5 bg-white text-funna-navy border-funna-navy/15 hover:border-funna-teal hover:text-funna-teal">
                                <i data-lucide="sparkles" class="w-3.5 h-3.5 text-funna-teal"></i>
                                Nonstop Only
                            </button>
                        </div>

                        <div class="w-full sm:w-auto sm:ml-auto">
                            <a href="<?php echo esc_url('https://www.google.com/travel/flights?q=' . rawurlencode('Flights to ' . ($primary_iata ?: $dest_short_name)) . '&hl=en&gl=us&curr=USD'); ?>"
                               target="_blank"
                               rel="noopener noreferrer"
                               data-fly-cta
                               class="inline-flex items-center justify-center w-full sm:w-auto gap-2 bg-funna-red text-white px-5 py-2.5 rounded-full text-[11px] font-black tracking-wider uppercase hover:bg-funna-navy transition-all shadow-sm">
                                <span data-fly-cta-label>Google Flights (To <?php echo esc_html($primary_iata ?: $dest_short_name); ?>)</span>
                                <i data-lucide="external-link" class="w-3.5 h-3.5 shrink-0"></i>
                            </a>
                        </div>
                    </div>

                    <div data-fly-results class="grid grid-cols-1 lg:grid-cols-2 gap-4 pt-1"></div>
                </div>
            </div>
        </section>

        <?php render_destination_carousel('accommodations', 'Luxury Stays', 'Where to maximize your points and elite status.', $dest_short_name); ?>
        <?php render_destination_carousel('activities', 'Must-Do Activities', 'Experiences that make this trip unforgettable.', $dest_short_name); ?>
        <?php render_destination_carousel('dining', 'Local Flavors', 'Curated dining for the premium traveler.', $dest_short_name); ?>
    </div>
</article>
</main>

<?php endwhile; endif; ?>

<?php get_footer(); ?>
