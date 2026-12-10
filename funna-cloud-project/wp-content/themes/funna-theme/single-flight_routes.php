<?php get_header(); ?>

<?php if ( have_posts() ) : while ( have_posts() ) : the_post();
    $pid         = get_the_ID();
    $origin_code = strtoupper(trim((string) get_post_meta($pid, 'origin_airport_code', true)));
    $dest_code   = strtoupper(trim((string) get_post_meta($pid, 'destination_airport_code', true)));
    $orig_meta   = function_exists('funna_get_airport_display_meta') ? funna_get_airport_display_meta($origin_code) : array('city' => $origin_code, 'airport' => '');
    $dest_meta   = function_exists('funna_get_airport_display_meta') ? funna_get_airport_display_meta($dest_code) : array('city' => $dest_code, 'airport' => '');

    $origin_city = trim((string) get_post_meta($pid, 'origin_city_name', true)) ?: $orig_meta['city'];
    $dest_city   = trim((string) get_post_meta($pid, 'destination_city_name', true)) ?: $dest_meta['city'];
    $dest_clean  = trim(preg_replace('/\s*\(.*$/', '', $dest_city));

    $hours       = get_post_meta($pid, 'flight_duration_hours', true);
    $hrs_fmt     = (is_numeric($hours) && (float) $hours > 0) ? rtrim(rtrim(number_format((float) $hours, 1), '0'), '.') . ' Hours' : '';
    $seasonality = trim((string) get_post_meta($pid, 'seasonality', true)) ?: 'Year-Round';
    $sweet_notes = get_post_meta($pid, 'award_sweet_spot_notes', true);
    $best_points = get_post_meta($pid, 'best_points_to_use', true);
    $is_direct   = funna_meta_bool($pid, 'is_direct_flight');

    // Resolve Airline details
    $air_sync     = trim((string) get_post_meta($pid, 'airline_sync_id', true));
    $airline_name = '';
    $airline_code = '';
    $program_name = '';
    $alliance     = '';
    if ($air_sync !== '') {
        $aq = new WP_Query(array(
            'post_type'      => 'airlines',
            'post_status'    => 'publish',
            'posts_per_page' => 1,
            'no_found_rows'  => true,
            'meta_query'     => array(array('key' => 'bq_sync_id', 'value' => $air_sync, 'compare' => '=')),
        ));
        if ($aq->have_posts()) {
            $aid          = $aq->posts[0]->ID;
            $airline_name = (string) (get_post_meta($aid, 'airline_name', true) ?: get_the_title($aid));
            $airline_code = strtoupper(trim((string) get_post_meta($aid, 'airline_code', true)));
            $program_name = (string) get_post_meta($aid, 'points_program_name', true);
            $alliance     = (string) get_post_meta($aid, 'alliance', true);
        }
    }

    // Resolve parent Destination guide link if available
    $dest_guide_url   = '';
    $dest_guide_label = $dest_clean;
    if ($dest_code !== '') {
        $dq = new WP_Query(array(
            'post_type'      => 'destinations',
            'post_status'    => 'publish',
            'posts_per_page' => 40,
            'no_found_rows'  => true,
        ));
        foreach ($dq->posts as $dp) {
            $ca = get_post_meta($dp->ID, 'closest_airports', true);
            if (is_array($ca) && in_array($dest_code, array_map('strtoupper', array_map('trim', $ca)), true)) {
                $dest_guide_url   = get_permalink($dp->ID);
                $dest_guide_label = trim((string) get_post_meta($dp->ID, 'destination_name', true)) ?: $dest_clean;
                break;
            }
        }
    }

    $gf_url = 'https://www.google.com/travel/flights?q=' . rawurlencode("Flights from {$origin_code} to {$dest_code}") . '&hl=en&gl=us&curr=USD';
?>

<main class="bg-funna-cream/30">
<article>
    <section class="relative min-h-[42vh] md:min-h-[48vh] flex items-end pt-28 md:pt-32 pb-10 md:pb-12 px-6 lg:px-10 bg-funna-navy overflow-hidden">
        <div class="absolute inset-0 z-0 pointer-events-none">
            <img <?php echo funna_responsive_image_attrs('https://images.unsplash.com/photo-1476514525535-07fb3b4ae5f1?auto=format&fit=crop&w=1600&q=80', 'hero'); ?>
                 alt="<?php echo esc_attr("$origin_city ($origin_code) to $dest_clean ($dest_code)"); ?>"
                 class="absolute inset-0 w-full h-full object-cover opacity-50">
            <div class="absolute inset-0 bg-gradient-to-t from-funna-navy via-funna-navy/55 to-transparent pointer-events-none"></div>
        </div>

        <div class="relative z-10 max-w-5xl mx-auto w-full reveal">
            <nav aria-label="Breadcrumb" class="mb-3 inline-flex max-w-full">
                <ol class="flex flex-wrap items-center gap-1.5 text-[11px] font-bold bg-funna-navy/55 backdrop-blur-sm border border-white/15 px-3 py-1 rounded-full text-white/80">
                    <li><a href="<?php echo esc_url(home_url('/')); ?>" class="hover:text-funna-teal transition-colors">Home</a></li>
                    <li aria-hidden="true" class="text-white/40">&rsaquo;</li>
                    <li><a href="<?php echo esc_url(home_url('/destinations/')); ?>" class="hover:text-funna-teal transition-colors">Destinations</a></li>
                    <?php if ($dest_guide_url !== '') : ?>
                        <li aria-hidden="true" class="text-white/40">&rsaquo;</li>
                        <li><a href="<?php echo esc_url($dest_guide_url); ?>" class="hover:text-funna-teal transition-colors"><?php echo esc_html($dest_guide_label); ?></a></li>
                    <?php endif; ?>
                    <li aria-hidden="true" class="text-white/40">&rsaquo;</li>
                    <li class="text-funna-teal font-mono font-black"><?php echo esc_html("$origin_code → $dest_code"); ?></li>
                </ol>
            </nav>

            <span class="eyebrow text-funna-teal block mb-2">
                Award Flight Route<?php echo $airline_name !== '' ? ' • ' . esc_html($airline_name) : ''; ?>
            </span>
            <h1 class="text-3xl sm:text-5xl md:text-6xl font-black text-white font-heading leading-tight mb-4">
                <?php echo esc_html(($origin_city && $dest_clean) ? "$origin_city ($origin_code) → $dest_clean ($dest_code)" : get_the_title()); ?>
            </h1>
            <div class="flex flex-wrap gap-2.5 text-xs md:text-sm font-bold text-white/95">
                <?php if ($airline_name !== '') : ?>
                    <span class="flex items-center gap-1.5 bg-white/15 backdrop-blur-md px-4 py-1.5 rounded-full border border-white/25">
                        <i data-lucide="award" class="w-4 h-4 text-funna-teal"></i>
                        <?php echo esc_html($airline_name . ($program_name !== '' ? " • $program_name" : '')); ?>
                    </span>
                <?php endif; ?>
                <?php if ($hrs_fmt !== '') : ?>
                    <span class="flex items-center gap-1.5 bg-white/10 backdrop-blur-md px-4 py-1.5 rounded-full border border-white/20">
                        <i data-lucide="clock" class="w-4 h-4 text-funna-teal"></i>
                        <?php echo esc_html($hrs_fmt); ?>
                    </span>
                <?php endif; ?>
                <span class="flex items-center gap-1.5 bg-white/10 backdrop-blur-md px-4 py-1.5 rounded-full border border-white/20">
                    <i data-lucide="plane" class="w-4 h-4 text-funna-teal"></i>
                    <?php echo $is_direct ? 'Nonstop Service' : '1-Stop Award Routing'; ?>
                </span>
                <?php if (!empty($seasonality)) : ?>
                    <span class="flex items-center gap-1.5 bg-white/10 backdrop-blur-md px-4 py-1.5 rounded-full border border-white/20">
                        <i data-lucide="calendar" class="w-4 h-4 text-funna-red"></i>
                        <?php echo esc_html($seasonality); ?>
                    </span>
                <?php endif; ?>
            </div>
            <?php funna_render_editorial_byline($pid, false); ?>
        </div>
    </section>

    <div class="max-w-5xl mx-auto px-6 py-10 md:py-12 space-y-6">

        <!-- Visual Boarding-Pass Summary Card -->
        <div class="bg-white rounded-2xl border border-funna-navy/10 p-6 md:p-8 shadow-sm reveal">
            <div class="grid grid-cols-1 md:grid-cols-11 gap-4 items-center pb-6 mb-6 border-b border-gray-100">
                <div class="md:col-span-4">
                    <span class="text-[10px] font-black uppercase tracking-widest text-funna-navy/50 block mb-1">Departure Gateway</span>
                    <div class="flex items-baseline gap-2.5">
                        <span class="font-mono text-3xl font-black text-funna-navy"><?php echo esc_html($origin_code); ?></span>
                        <span class="text-base font-black text-funna-navy font-heading"><?php echo esc_html($origin_city); ?></span>
                    </div>
                    <?php if (!empty($orig_meta['airport'])) : ?>
                        <p class="text-xs text-gray-500 font-semibold mt-0.5"><?php echo esc_html($orig_meta['airport']); ?></p>
                    <?php endif; ?>
                </div>

                <div class="md:col-span-3 flex flex-col items-center justify-center py-2">
                    <span class="px-3 py-0.5 rounded-full text-[10px] font-black uppercase tracking-wider <?php echo $is_direct ? 'bg-funna-teal/15 text-funna-navy border border-funna-teal/35' : 'bg-amber-50 text-amber-900 border border-amber-200'; ?> mb-2">
                        <?php echo $is_direct ? 'Nonstop' : '1-Stop'; ?><?php echo $hrs_fmt !== '' ? ' • ' . esc_html($hrs_fmt) : ''; ?>
                    </span>
                    <div class="w-full flex items-center gap-2 text-funna-teal">
                        <span class="h-px flex-1 bg-funna-navy/15"></span>
                        <i data-lucide="plane" class="w-4 h-4 shrink-0"></i>
                        <span class="h-px flex-1 bg-funna-navy/15"></span>
                    </div>
                    <?php if ($alliance !== '' && $alliance !== 'None' && $alliance !== 'Non-Alliance') : ?>
                        <span class="text-[10px] font-extrabold text-gray-400 uppercase tracking-wider mt-1.5"><?php echo esc_html($alliance); ?></span>
                    <?php endif; ?>
                </div>

                <div class="md:col-span-4 md:text-right">
                    <span class="text-[10px] font-black uppercase tracking-widest text-funna-navy/50 block mb-1">Arrival Gateway</span>
                    <div class="flex items-baseline md:justify-end gap-2.5">
                        <span class="font-mono text-3xl font-black text-funna-teal"><?php echo esc_html($dest_code); ?></span>
                        <span class="text-base font-black text-funna-navy font-heading"><?php echo esc_html($dest_clean); ?></span>
                    </div>
                    <?php if (!empty($dest_meta['airport'])) : ?>
                        <p class="text-xs text-gray-500 font-semibold mt-0.5"><?php echo esc_html($dest_meta['airport']); ?></p>
                    <?php endif; ?>
                </div>
            </div>

            <div class="flex flex-wrap items-center justify-between gap-3">
                <?php if ($dest_guide_url !== '') : ?>
                    <a href="<?php echo esc_url($dest_guide_url); ?>"
                       class="inline-flex items-center gap-2 px-5 py-2.5 rounded-full bg-funna-cream border border-funna-navy/15 text-funna-navy text-xs font-black uppercase tracking-wider hover:bg-funna-navy hover:text-white transition-colors">
                        <i data-lucide="compass" class="w-4 h-4 text-funna-teal"></i>
                        Explore <?php echo esc_html($dest_guide_label); ?> Destination Guide
                    </a>
                <?php else : ?>
                    <span></span>
                <?php endif; ?>

                <a href="<?php echo esc_url($gf_url); ?>"
                   target="_blank"
                   rel="noopener noreferrer"
                   class="inline-flex items-center gap-2 px-6 py-2.5 rounded-full bg-funna-red text-white text-xs font-black uppercase tracking-wider hover:bg-funna-navy transition-colors shadow-md">
                    Check Live Schedules (<?php echo esc_html("$origin_code → $dest_code"); ?>)
                    <i data-lucide="external-link" class="w-4 h-4"></i>
                </a>
            </div>
        </div>

        <?php if (!empty($sweet_notes)) : ?>
            <div class="bg-white rounded-2xl border border-gray-100 p-6 md:p-8 shadow-sm reveal">
                <h2 class="text-2xl font-black text-funna-navy border-b-2 border-funna-teal inline-block pb-1 mb-4 font-heading">
                    Award Sweet Spot Strategy
                </h2>
                <p class="text-gray-600 text-base md:text-lg leading-relaxed border-l-4 border-funna-teal/30 pl-5">
                    <?php echo esc_html($sweet_notes); ?>
                </p>
            </div>
        <?php endif; ?>

        <?php if (!empty($best_points) && is_array($best_points)) : ?>
            <div class="bg-funna-teal/10 border-l-8 border-funna-navy rounded-r-2xl p-6 md:p-8 shadow-sm reveal">
                <h3 class="text-xl md:text-2xl font-black text-funna-navy mb-4 font-heading flex items-center gap-2">
                    <i data-lucide="sparkles" class="w-5 h-5 text-funna-teal"></i>
                    1:1 Transfer Currencies to Book This Route
                </h3>
                <div class="flex flex-wrap gap-2.5">
                    <?php foreach ($best_points as $currency) : ?>
                        <span class="px-4 py-2 bg-white rounded-full text-xs font-black text-funna-navy border border-funna-teal/25 shadow-sm">
                            <?php echo esc_html(funna_clean_partner_display($currency)); ?>
                        </span>
                    <?php endforeach; ?>
                </div>
            </div>
        <?php endif; ?>

    </div>
</article>
</main>

<?php endwhile; endif; ?>

<?php get_footer(); ?>
