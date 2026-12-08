<?php
/**
 * Archive Template: Award Flight Routes (/flight-routes/)
 */
get_header();

$routes_q = new WP_Query(array(
    'post_type'      => 'flight_routes',
    'post_status'    => 'publish',
    'posts_per_page' => 500,
    'no_found_rows'  => true,
    'orderby'        => 'title',
    'order'          => 'ASC',
));
$route_posts = !empty($routes_q->posts) ? $routes_q->posts : array();

$air_map = array();
$air_q = new WP_Query(array(
    'post_type'      => 'airlines',
    'post_status'    => 'publish',
    'posts_per_page' => 50,
    'no_found_rows'  => true,
));
foreach ($air_q->posts as $ap) {
    $sid = trim((string) get_post_meta($ap->ID, 'bq_sync_id', true));
    if ($sid !== '') {
        $air_map[$sid] = array(
            'name'    => (string) (get_post_meta($ap->ID, 'airline_name', true) ?: get_the_title($ap->ID)),
            'code'    => strtoupper(trim((string) get_post_meta($ap->ID, 'airline_code', true))),
            'program' => (string) get_post_meta($ap->ID, 'points_program_name', true),
        );
    }
}
?>

<main class="max-w-7xl mx-auto px-6 lg:px-10 pt-32 md:pt-36 pb-16 min-h-screen">
    <header class="mb-8 md:mb-10 reveal">
        <span class="eyebrow">AWARD FLIGHT DIRECTORY</span>
        <h1 class="text-4xl md:text-6xl font-black text-funna-navy mb-3 font-heading leading-tight">
            Award Flight Route Guides
        </h1>
        <p class="text-gray-600 max-w-2xl text-base md:text-lg leading-relaxed">
            Explore <?php echo esc_html(number_format(count($route_posts))); ?> verified U.S. gateway award routes with deterministic bank transfer partners across Chase, Amex, Bilt, Capital One, and Citi.
        </p>
    </header>

    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        <?php foreach ($route_posts as $rp) :
            $rid        = (int) $rp->ID;
            $orig_code  = strtoupper(trim((string) get_post_meta($rid, 'origin_airport_code', true)));
            $orig_city  = trim((string) get_post_meta($rid, 'origin_city_name', true)) ?: $orig_code;
            $dest_code  = strtoupper(trim((string) get_post_meta($rid, 'destination_airport_code', true)));
            $dest_city  = trim(preg_replace('/\s*\(.*$/', '', (string) get_post_meta($rid, 'destination_city_name', true))) ?: $dest_code;
            $is_direct  = funna_meta_bool($rid, 'is_direct_flight');
            $hours      = get_post_meta($rid, 'flight_duration_hours', true);
            $hrs_fmt    = (is_numeric($hours) && (float) $hours > 0) ? rtrim(rtrim(number_format((float) $hours, 1), '0'), '.') . ' hrs' : '';
            $air_sid    = trim((string) get_post_meta($rid, 'airline_sync_id', true));
            $air_info   = isset($air_map[$air_sid]) ? $air_map[$air_sid] : array('name' => '', 'code' => '', 'program' => '');
            $best_pts   = get_post_meta($rid, 'best_points_to_use', true);
            $notes      = trim((string) get_post_meta($rid, 'award_sweet_spot_notes', true));
        ?>
            <article class="bg-white rounded-2xl border border-funna-navy/10 p-5 shadow-sm hover:shadow-md hover:border-funna-teal/50 transition-all flex flex-col justify-between gap-4">
                <div class="space-y-2.5">
                    <div class="flex items-center justify-between gap-2">
                        <span class="font-mono text-xs font-black text-funna-navy bg-funna-cream px-2.5 py-1 rounded-full border border-funna-navy/10">
                            <?php echo esc_html("$orig_code → $dest_code"); ?>
                        </span>
                        <span class="px-2.5 py-0.5 rounded-full text-[10px] font-black uppercase tracking-wider <?php echo $is_direct ? 'bg-funna-teal/15 text-funna-navy border border-funna-teal/35' : 'bg-amber-50 text-amber-900 border border-amber-200'; ?>">
                            <?php echo $is_direct ? 'Nonstop' : '1-Stop'; ?><?php echo $hrs_fmt !== '' ? ' • ' . esc_html($hrs_fmt) : ''; ?>
                        </span>
                    </div>

                    <h2 class="text-lg font-black text-funna-navy font-heading leading-snug">
                        <a href="<?php echo esc_url(get_permalink($rid)); ?>" class="hover:text-funna-teal transition-colors">
                            <?php echo esc_html(get_the_title($rid)); ?>
                        </a>
                    </h2>

                    <?php if ($air_info['name'] !== '') : ?>
                        <p class="text-xs font-bold text-funna-teal">
                            <?php echo esc_html($air_info['name'] . ($air_info['program'] !== '' ? ' • ' . $air_info['program'] : '')); ?>
                        </p>
                    <?php endif; ?>

                    <?php if ($notes !== '') : ?>
                        <p class="text-xs text-gray-600 leading-relaxed line-clamp-2">
                            <?php echo esc_html($notes); ?>
                        </p>
                    <?php endif; ?>
                </div>

                <div class="pt-3 border-t border-gray-100 space-y-2.5">
                    <?php if (is_array($best_pts) && !empty($best_pts)) : ?>
                        <div class="flex flex-wrap gap-1">
                            <?php foreach ($best_pts as $bp) : ?>
                                <span class="px-2 py-0.5 rounded-full bg-funna-cream text-[10px] font-black text-funna-navy border border-funna-navy/10">
                                    <?php echo esc_html(funna_clean_partner_display($bp)); ?>
                                </span>
                            <?php endforeach; ?>
                        </div>
                    <?php endif; ?>

                    <a href="<?php echo esc_url(get_permalink($rid)); ?>"
                       class="inline-flex items-center gap-1 text-[11px] font-black uppercase tracking-wider text-funna-navy hover:text-funna-red transition-colors">
                        Read Award Flight Guide &rarr;
                    </a>
                </div>
            </article>
        <?php endforeach; ?>
    </div>
</main>

<?php get_footer(); ?>
