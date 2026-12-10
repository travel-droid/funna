<?php get_header(); ?>

<?php if ( have_posts() ) : while ( have_posts() ) : the_post();
    $pid      = get_the_ID();
    $hero_url = funna_image_or_fallback(
        get_post_meta($pid, 'hero_image_url', true),
        'https://images.unsplash.com/photo-1469474968028-56623f02e42e?auto=format&fit=crop&w=1600&q=80'
    );

    $duration     = get_post_meta($pid, 'duration_hours', true);
    $dur_fmt      = (is_numeric($duration) && (float) $duration > 0)
        ? rtrim(rtrim(number_format((float) $duration, 1), '0'), '.') . ' Hours'
        : 'Flexible';
    $intensity    = trim((string) get_post_meta($pid, 'intensity_level', true)) ?: 'Relaxed';
    $best_time    = trim((string) get_post_meta($pid, 'best_time_of_day', true)) ?: 'Anytime';
    $min_age_raw  = get_post_meta($pid, 'minimum_age', true);
    $min_age_lbl  = (is_numeric($min_age_raw) && (int) $min_age_raw > 0) ? 'Ages ' . (int) $min_age_raw . '+' : 'All Ages';
    $stroller     = funna_meta_bool($pid, 'is_stroller_friendly');
    $book_ahead   = funna_meta_bool($pid, 'needs_advance_booking');

    $cost_adult   = get_post_meta($pid, 'cash_cost_adult', true);
    $cost_child   = get_post_meta($pid, 'cash_cost_child', true);
    $adult_num    = is_numeric($cost_adult) ? max(0, (int) round((float) $cost_adult)) : 0;
    $child_num    = is_numeric($cost_child) ? max(0, (int) round((float) $cost_child)) : $adult_num;
    $is_free      = is_numeric($cost_adult) && $adult_num === 0;

    $included_raw = get_post_meta($pid, 'included_in_cost', true);
    $included     = is_array($included_raw) ? array_values(array_filter(array_map('trim', array_map('strval', $included_raw)))) : array();
    $tips         = get_post_meta($pid, 'insider_tips', true);
    $review       = get_post_meta($pid, 'content_review', true);
    $street       = trim((string) get_post_meta($pid, 'street_address', true));
    $raw_aff_url  = trim((string) get_post_meta($pid, 'booking_affiliate_url', true));
    $has_explicit_aff = ($raw_aff_url !== '' && stripos($raw_aff_url, 'https://') === 0 && stripos($raw_aff_url, 'fun-na.com') === false);
    $cta_href     = funna_build_stay22_booking_url($pid, 'activity');
    $cta_label    = ($is_free && !$has_explicit_aff) ? 'Find Guided Tours Nearby' : 'Check Ticket Availability';

    // Activity Type pills (prefer taxonomy terms with links, fallback to meta strings)
    $type_pills = array();
    $act_terms  = wp_get_post_terms($pid, 'activity_type');
    if (!is_wp_error($act_terms) && !empty($act_terms)) {
        foreach ($act_terms as $tm) {
            $tlink = get_term_link($tm, 'activity_type');
            $type_pills[] = array(
                'label' => $tm->name,
                'url'   => !is_wp_error($tlink) ? $tlink : '',
            );
        }
    } else {
        $raw_types = get_post_meta($pid, 'activity_type', true);
        if (is_array($raw_types)) {
            foreach ($raw_types as $rt) {
                $lbl = trim((string) $rt);
                if ($lbl !== '') {
                    $type_pills[] = array(
                        'label' => $lbl,
                        'url'   => add_query_arg('type', sanitize_title($lbl), get_post_type_archive_link('activities')),
                    );
                }
            }
        }
    }

    $nearby = funna_get_nearby_places_for_activity($pid, 3);
    $has_nearby = !empty($nearby['dining']) || !empty($nearby['stays']);
?>

<main class="bg-funna-cream/30">
<article>
    <!-- Immersive Hero -->
    <section class="relative min-h-[44vh] md:min-h-[52vh] flex items-end pt-28 md:pt-32 pb-10 md:pb-12 px-6 lg:px-10 bg-funna-navy overflow-hidden">
        <div class="absolute inset-0 z-0 pointer-events-none">
            <img <?php echo funna_responsive_image_attrs($hero_url, 'hero'); ?>
                 alt="<?php echo esc_attr(get_the_title()); ?>"
                 class="absolute inset-0 w-full h-full object-cover opacity-75">
            <div class="absolute inset-0 bg-gradient-to-t from-funna-navy via-funna-navy/40 to-transparent pointer-events-none"></div>
        </div>

        <div class="relative z-10 max-w-7xl mx-auto w-full">
            <div class="max-w-4xl reveal">
                <?php funna_render_geo_breadcrumbs($pid, 'Activities', 'activities', true); ?>

                <?php if (!empty($type_pills)) : ?>
                    <div class="flex flex-wrap items-center gap-2 mb-2.5">
                        <?php foreach ($type_pills as $tp) : ?>
                            <?php if (!empty($tp['url'])) : ?>
                                <a href="<?php echo esc_url($tp['url']); ?>"
                                   class="inline-flex items-center px-3 py-1 rounded-full bg-funna-teal/20 border border-funna-teal/40 text-funna-teal hover:bg-funna-teal hover:text-white transition-colors text-[10px] font-black uppercase tracking-widest">
                                    <?php echo esc_html($tp['label']); ?>
                                </a>
                            <?php else : ?>
                                <span class="inline-flex items-center px-3 py-1 rounded-full bg-funna-teal/20 border border-funna-teal/40 text-funna-teal text-[10px] font-black uppercase tracking-widest">
                                    <?php echo esc_html($tp['label']); ?>
                                </span>
                            <?php endif; ?>
                        <?php endforeach; ?>
                    </div>
                <?php endif; ?>

                <h1 class="text-4xl sm:text-5xl md:text-6xl font-black text-white mb-4 leading-tight drop-shadow-md font-heading">
                    <?php the_title(); ?>
                </h1>

                <div class="flex flex-wrap gap-2 text-xs md:text-sm font-bold text-white/95">
                    <span class="inline-flex items-center gap-1.5 bg-white/10 backdrop-blur-md px-3.5 py-1.5 rounded-full border border-white/20">
                        <i data-lucide="clock" class="w-4 h-4 text-funna-teal"></i>
                        <?php echo esc_html($dur_fmt); ?>
                    </span>
                    <span class="inline-flex items-center gap-1.5 bg-white/10 backdrop-blur-md px-3.5 py-1.5 rounded-full border border-white/20">
                        <i data-lucide="activity" class="w-4 h-4 text-funna-teal"></i>
                        <?php echo esc_html($intensity); ?>
                    </span>
                    <span class="inline-flex items-center gap-1.5 bg-white/10 backdrop-blur-md px-3.5 py-1.5 rounded-full border border-white/20">
                        <i data-lucide="sun" class="w-4 h-4 text-funna-teal"></i>
                        <?php echo esc_html($best_time); ?>
                    </span>
                    <?php if ($book_ahead) : ?>
                        <span class="inline-flex items-center gap-1.5 bg-funna-red px-3.5 py-1.5 rounded-full border border-funna-red text-white shadow-sm">
                            <i data-lucide="calendar-check" class="w-4 h-4"></i>
                            Book Ahead
                        </span>
                    <?php endif; ?>
                    <?php echo funna_render_save_button($pid, 'hero'); ?>
                </div>
                <?php funna_render_editorial_byline($pid, false); ?>
            </div>
        </div>
        <?php funna_render_photo_credit($pid); ?>
    </section>

    <!-- Main 2-Column Content + Sticky Booking Sidebar -->
    <div class="max-w-7xl mx-auto px-6 lg:px-10 py-10 md:py-12 grid grid-cols-1 lg:grid-cols-12 gap-8">

        <!-- Left Column (8 cols) -->
        <div class="lg:col-span-8 space-y-6">

            <!-- Trip Logistics & Family-Readiness Card (2x3 Icon Grid) -->
            <section class="bg-white rounded-2xl border border-funna-navy/10 p-6 md:p-7 shadow-sm reveal" aria-labelledby="act-logistics-heading">
                <div class="flex flex-wrap items-center justify-between gap-2 mb-4">
                    <div>
                        <span class="eyebrow !mb-0.5">Know Before You Go</span>
                        <h2 id="act-logistics-heading" class="text-xl md:text-2xl font-black text-funna-navy font-heading">
                            Trip Logistics &amp; Family Readiness
                        </h2>
                    </div>
                    <?php if ($street !== '') : ?>
                        <span class="inline-flex items-center gap-1.5 text-xs font-bold text-funna-navy/70 bg-funna-cream px-3 py-1 rounded-full border border-funna-navy/10">
                            <i data-lucide="map-pin" class="w-3.5 h-3.5 text-funna-red shrink-0"></i>
                            <?php echo esc_html($street); ?>
                        </span>
                    <?php endif; ?>
                </div>

                <div class="grid grid-cols-2 sm:grid-cols-3 gap-3 md:gap-4">
                    <div class="bg-funna-cream/70 rounded-xl p-3.5 border border-funna-navy/5">
                        <div class="flex items-center gap-1.5 text-[10px] font-black uppercase tracking-wider text-gray-400 mb-1">
                            <i data-lucide="clock" class="w-3.5 h-3.5 text-funna-teal"></i>
                            Duration
                        </div>
                        <p class="text-sm font-black text-funna-navy"><?php echo esc_html($dur_fmt); ?></p>
                    </div>

                    <div class="bg-funna-cream/70 rounded-xl p-3.5 border border-funna-navy/5">
                        <div class="flex items-center gap-1.5 text-[10px] font-black uppercase tracking-wider text-gray-400 mb-1">
                            <i data-lucide="activity" class="w-3.5 h-3.5 text-funna-teal"></i>
                            Intensity
                        </div>
                        <p class="text-sm font-black text-funna-navy"><?php echo esc_html($intensity); ?></p>
                    </div>

                    <div class="bg-funna-cream/70 rounded-xl p-3.5 border border-funna-navy/5">
                        <div class="flex items-center gap-1.5 text-[10px] font-black uppercase tracking-wider text-gray-400 mb-1">
                            <i data-lucide="sun" class="w-3.5 h-3.5 text-funna-teal"></i>
                            Best Time
                        </div>
                        <p class="text-sm font-black text-funna-navy"><?php echo esc_html($best_time); ?></p>
                    </div>

                    <div class="bg-funna-cream/70 rounded-xl p-3.5 border border-funna-navy/5">
                        <div class="flex items-center gap-1.5 text-[10px] font-black uppercase tracking-wider text-gray-400 mb-1">
                            <i data-lucide="user-check" class="w-3.5 h-3.5 text-funna-teal"></i>
                            Minimum Age
                        </div>
                        <p class="text-sm font-black text-funna-navy"><?php echo esc_html($min_age_lbl); ?></p>
                    </div>

                    <div class="bg-funna-cream/70 rounded-xl p-3.5 border border-funna-navy/5">
                        <div class="flex items-center gap-1.5 text-[10px] font-black uppercase tracking-wider text-gray-400 mb-1">
                            <i data-lucide="baby" class="w-3.5 h-3.5 text-funna-teal"></i>
                            Stroller Access
                        </div>
                        <p class="text-sm font-black text-funna-navy"><?php echo $stroller ? 'Stroller-Friendly' : 'Carrier Recommended'; ?></p>
                    </div>

                    <div class="bg-funna-cream/70 rounded-xl p-3.5 border border-funna-navy/5">
                        <div class="flex items-center gap-1.5 text-[10px] font-black uppercase tracking-wider text-gray-400 mb-1">
                            <i data-lucide="calendar-check" class="w-3.5 h-3.5 text-funna-teal"></i>
                            Advance Booking
                        </div>
                        <p class="text-sm font-black <?php echo $book_ahead ? 'text-funna-red' : 'text-funna-navy'; ?>">
                            <?php echo $book_ahead ? 'Recommended' : 'Walk-In OK'; ?>
                        </p>
                    </div>
                </div>

                <!-- Clean Inline Mobile Ticket / Guided Tour CTA -->
                <div class="mt-4 pt-4 border-t border-gray-100 flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-2.5 lg:hidden">
                    <div class="text-xs font-bold text-funna-navy">
                        <?php if ($is_free && !$has_explicit_aff) : ?>
                            Free public access ($0 entry) &bull; Optional local guided tours
                        <?php elseif ($adult_num > 0) : ?>
                            From $<?php echo esc_html(number_format($adult_num)); ?> / adult &bull; Live calendar availability
                        <?php else : ?>
                            Check live tour schedules &amp; instant mobile tickets
                        <?php endif; ?>
                    </div>
                    <a href="<?php echo esc_url($cta_href); ?>"
                       target="_blank"
                       rel="nofollow sponsored noopener"
                       data-ga-event="stay22_booking_click"
                       data-booking-type="activity"
                       class="inline-flex items-center justify-center bg-funna-navy hover:bg-funna-teal text-white px-4 py-2.5 rounded-full text-xs font-black uppercase tracking-wider transition-all shadow-sm text-center">
                        <?php echo esc_html($cta_label); ?> &rarr;
                    </a>
                </div>
            </section>

            <?php
            get_template_part('template-parts/gear-carousel', null, array(
                'post_id' => $pid,
                'context' => 'activity',
            ));
            ?>

            <!-- Editorial Review + Included in Cost -->
            <section class="bg-white rounded-2xl border border-gray-100 p-6 md:p-7 shadow-sm reveal">
                <h2 class="text-2xl md:text-3xl font-black text-funna-navy border-b-2 border-funna-teal inline-block pb-1 mb-4 font-heading">
                    The Fun-na Review
                </h2>
                <div class="text-gray-600 text-base md:text-lg leading-relaxed border-l-4 border-funna-teal/30 pl-5 space-y-4">
                    <?php echo wpautop(wp_kses_post($review)); ?>
                </div>

                <?php if (!empty($included)) : ?>
                    <div class="mt-6 pt-5 border-t border-gray-100">
                        <h3 class="text-xs font-black uppercase tracking-[0.18em] text-funna-navy/60 mb-3">
                            Typically Included
                        </h3>
                        <div class="flex flex-wrap gap-2">
                            <?php foreach ($included as $inc_item) : ?>
                                <span class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-funna-cream border border-funna-teal/25 text-xs font-bold text-funna-navy">
                                    <i data-lucide="check-circle" class="w-3.5 h-3.5 text-funna-teal shrink-0"></i>
                                    <?php echo esc_html($inc_item); ?>
                                </span>
                            <?php endforeach; ?>
                        </div>
                    </div>
                <?php endif; ?>
            </section>

            <!-- Insider Secrets Callout -->
            <?php if (!empty($tips)) : ?>
                <section class="bg-funna-teal/10 border-l-4 border-funna-navy rounded-r-2xl p-6 md:p-7 shadow-sm relative overflow-hidden reveal">
                    <div class="relative z-10">
                        <h3 class="text-xl md:text-2xl font-black text-funna-navy mb-2.5 flex items-center gap-2 font-heading">
                            <i data-lucide="sparkles" class="w-5 h-5 text-funna-teal"></i>
                            Insider Secrets
                        </h3>
                        <div class="text-gray-700 text-sm md:text-base leading-relaxed space-y-3">
                            <?php echo wpautop(wp_kses_post($tips)); ?>
                        </div>
                    </div>
                </section>
            <?php endif; ?>

            <!-- Nearby Dining & Points Stays Pairing -->
            <?php if ($has_nearby) : ?>
                <section class="bg-white rounded-2xl border border-funna-navy/10 p-6 md:p-7 shadow-sm reveal space-y-6" aria-labelledby="act-nearby-heading">
                    <div>
                        <span class="eyebrow !mb-0.5">Make a Day of It</span>
                        <h2 id="act-nearby-heading" class="text-2xl font-black text-funna-navy font-heading leading-tight">
                            Pair It With Nearby Dining &amp; Stays
                        </h2>
                    </div>

                    <?php if (!empty($nearby['dining'])) : ?>
                        <div>
                            <h3 class="text-xs font-black uppercase tracking-[0.18em] text-funna-navy/60 mb-3 flex items-center gap-1.5">
                                <i data-lucide="utensils" class="w-3.5 h-3.5 text-funna-red"></i>
                                Closest Curated Dining
                            </h3>
                            <div class="grid grid-cols-1 sm:grid-cols-3 gap-3.5">
                                <?php foreach ($nearby['dining'] as $dn) : ?>
                                    <div class="relative group rounded-xl border border-gray-100 bg-funna-cream/40 overflow-hidden hover:border-funna-teal hover:shadow-md transition-all flex flex-col">
                                        <div class="relative h-28 bg-funna-navy overflow-hidden">
                                            <a href="<?php echo esc_url($dn['url']); ?>" class="block w-full h-full">
                                                <img <?php echo funna_responsive_image_attrs($dn['image'], 'card'); ?> alt="<?php echo esc_attr($dn['title']); ?>"
                                                     class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500">
                                            </a>
                                            <?php if (!empty($dn['id'])) : ?>
                                                <?php echo funna_render_save_button((int) $dn['id'], 'card', 'absolute top-2 right-2 z-20'); ?>
                                            <?php endif; ?>
                                            <?php if (!empty($dn['distance'])) : ?>
                                                <span class="absolute bottom-2 left-2 bg-funna-navy/85 text-white text-[9px] font-black uppercase px-2 py-0.5 rounded-full pointer-events-none">
                                                    <?php echo esc_html($dn['distance']); ?>
                                                </span>
                                            <?php endif; ?>
                                        </div>
                                        <a href="<?php echo esc_url($dn['url']); ?>" class="p-3 flex flex-col flex-grow">
                                            <?php if (!empty($dn['badge'])) : ?>
                                                <span class="text-[9px] font-black uppercase tracking-wider text-funna-red mb-0.5"><?php echo esc_html($dn['badge']); ?></span>
                                            <?php endif; ?>
                                            <h4 class="text-sm font-black text-funna-navy font-heading leading-snug group-hover:text-funna-teal transition-colors line-clamp-2 mb-1">
                                                <?php echo esc_html($dn['title']); ?>
                                            </h4>
                                            <?php if (!empty($dn['meta'])) : ?>
                                                <span class="text-[10px] font-bold text-gray-500 mt-auto"><?php echo esc_html($dn['meta']); ?></span>
                                            <?php endif; ?>
                                        </a>
                                    </div>
                                <?php endforeach; ?>
                            </div>
                        </div>
                    <?php endif; ?>

                    <?php if (!empty($nearby['stays'])) : ?>
                        <div>
                            <h3 class="text-xs font-black uppercase tracking-[0.18em] text-funna-navy/60 mb-3 flex items-center gap-1.5">
                                <i data-lucide="bed-double" class="w-3.5 h-3.5 text-funna-teal"></i>
                                Closest Points-Bookable Hotels
                            </h3>
                            <div class="grid grid-cols-1 sm:grid-cols-3 gap-3.5">
                                <?php foreach ($nearby['stays'] as $st) : ?>
                                    <div class="relative group rounded-xl border border-gray-100 bg-funna-cream/40 overflow-hidden hover:border-funna-teal hover:shadow-md transition-all flex flex-col">
                                        <div class="relative h-28 bg-funna-navy overflow-hidden">
                                            <a href="<?php echo esc_url($st['url']); ?>" class="block w-full h-full">
                                                <img <?php echo funna_responsive_image_attrs($st['image'], 'card'); ?> alt="<?php echo esc_attr($st['title']); ?>"
                                                     class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500">
                                            </a>
                                            <?php if (!empty($st['id'])) : ?>
                                                <?php echo funna_render_save_button((int) $st['id'], 'card', 'absolute top-2 right-2 z-20'); ?>
                                            <?php endif; ?>
                                            <?php if (!empty($st['distance'])) : ?>
                                                <span class="absolute bottom-2 left-2 bg-funna-navy/85 text-white text-[9px] font-black uppercase px-2 py-0.5 rounded-full pointer-events-none">
                                                    <?php echo esc_html($st['distance']); ?>
                                                </span>
                                            <?php endif; ?>
                                        </div>
                                        <a href="<?php echo esc_url($st['url']); ?>" class="p-3 flex flex-col flex-grow">
                                            <span class="text-[9px] font-black uppercase tracking-wider text-funna-teal mb-0.5 truncate"><?php echo esc_html($st['badge']); ?></span>
                                            <h4 class="text-sm font-black text-funna-navy font-heading leading-snug group-hover:text-funna-teal transition-colors line-clamp-2 mb-1">
                                                <?php echo esc_html($st['title']); ?>
                                            </h4>
                                            <span class="text-[10px] font-bold text-gray-500 mt-auto"><?php echo esc_html($st['meta']); ?></span>
                                        </a>
                                    </div>
                                <?php endforeach; ?>
                            </div>
                        </div>
                    <?php endif; ?>
                </section>
            <?php endif; ?>

        </div>

        <!-- Sticky Right Sidebar (4 cols): Group Cost Estimator + Stay22 CTA + Credit Cards -->
        <aside class="lg:col-span-4" aria-label="Activity cost estimator and booking">
            <div class="lg:sticky lg:top-24 space-y-4">

                <section class="bg-white rounded-2xl border border-funna-navy/15 p-5 shadow-sm reveal"
                         data-act-estimator
                         data-adult-cost="<?php echo esc_attr($adult_num); ?>"
                         data-child-cost="<?php echo esc_attr($child_num); ?>">

                    <div class="flex items-center justify-between gap-2 mb-3">
                        <div>
                            <span class="eyebrow !mb-0.5">Plan &amp; Book</span>
                            <h3 class="text-lg md:text-xl font-black text-funna-navy font-heading leading-tight">
                                <?php echo $adult_num > 0 ? 'Group Ticket Estimator' : 'Admission &amp; Tours'; ?>
                            </h3>
                        </div>
                        <div class="w-9 h-9 rounded-xl bg-funna-cream flex items-center justify-center text-funna-navy shrink-0">
                            <i data-lucide="ticket" class="w-4 h-4 text-funna-teal"></i>
                        </div>
                    </div>

                    <?php if ($adult_num > 0) :
                        $init_total = $adult_num * 2;
                        $init_pts   = $init_total * 100;
                    ?>
                        <div class="space-y-2.5 mb-4">
                            <div class="flex items-center justify-between bg-funna-cream/70 rounded-xl px-3 py-2 border border-funna-navy/10">
                                <div>
                                    <span class="block text-xs font-black text-funna-navy">Adults</span>
                                    <span class="text-[10px] font-bold text-gray-500">$<?php echo esc_html(number_format($adult_num)); ?> / person</span>
                                </div>
                                <div class="flex items-center gap-2">
                                    <button type="button" data-act-dec="adults" aria-label="Decrease adults"
                                            class="w-7 h-7 rounded-full bg-white border border-funna-navy/15 text-funna-navy font-black hover:bg-funna-navy hover:text-white transition-colors flex items-center justify-center cursor-pointer">&minus;</button>
                                    <span data-act-count="adults" class="w-5 text-center text-sm font-black text-funna-navy">2</span>
                                    <button type="button" data-act-inc="adults" aria-label="Increase adults"
                                            class="w-7 h-7 rounded-full bg-white border border-funna-navy/15 text-funna-navy font-black hover:bg-funna-navy hover:text-white transition-colors flex items-center justify-center cursor-pointer">+</button>
                                </div>
                            </div>

                            <div class="flex items-center justify-between bg-funna-cream/70 rounded-xl px-3 py-2 border border-funna-navy/10">
                                <div>
                                    <span class="block text-xs font-black text-funna-navy">Kids</span>
                                    <span class="text-[10px] font-bold text-gray-500">
                                        <?php echo $child_num === 0 ? 'Free' : '$' . esc_html(number_format($child_num)) . ' / child'; ?>
                                    </span>
                                </div>
                                <div class="flex items-center gap-2">
                                    <button type="button" data-act-dec="kids" aria-label="Decrease kids"
                                            class="w-7 h-7 rounded-full bg-white border border-funna-navy/15 text-funna-navy font-black hover:bg-funna-navy hover:text-white transition-colors flex items-center justify-center cursor-pointer">&minus;</button>
                                    <span data-act-count="kids" class="w-5 text-center text-sm font-black text-funna-navy">0</span>
                                    <button type="button" data-act-inc="kids" aria-label="Increase kids"
                                            class="w-7 h-7 rounded-full bg-white border border-funna-navy/15 text-funna-navy font-black hover:bg-funna-navy hover:text-white transition-colors flex items-center justify-center cursor-pointer">+</button>
                                </div>
                            </div>

                            <div class="grid grid-cols-2 gap-2 pt-1">
                                <div class="bg-funna-cream/80 rounded-xl p-2.5 border border-funna-navy/10">
                                    <span class="block text-[9px] font-black uppercase tracking-wider text-gray-400">Est. Group Total</span>
                                    <span data-act-total-cash class="text-base md:text-lg font-black text-funna-navy">$<?php echo esc_html(number_format($init_total)); ?></span>
                                </div>
                                <div class="bg-funna-cream/80 rounded-xl p-2.5 border border-funna-teal/25">
                                    <span class="block text-[9px] font-black uppercase tracking-wider text-gray-400">Travel Eraser</span>
                                    <span data-act-total-pts class="text-sm font-black text-funna-teal">~<?php echo esc_html(number_format($init_pts)); ?> miles</span>
                                </div>
                            </div>
                        </div>
                    <?php elseif ($is_free) : ?>
                        <div class="mb-4 rounded-xl bg-funna-teal/15 border border-funna-teal/30 p-3 flex items-center gap-2.5">
                            <i data-lucide="badge-check" class="w-5 h-5 text-funna-teal shrink-0"></i>
                            <div>
                                <p class="text-xs font-black text-funna-navy">Free Public Access ($0 Entry)</p>
                                <p class="text-[11px] text-gray-600">Optional guided tours &amp; skip-the-line experiences available below.</p>
                            </div>
                        </div>
                    <?php endif; ?>

                    <a href="<?php echo esc_url($cta_href); ?>"
                       target="_blank"
                       rel="nofollow sponsored noopener"
                       data-ga-event="stay22_booking_click"
                       data-booking-type="activity"
                       class="w-full inline-flex items-center justify-center bg-funna-navy text-white px-5 py-3 rounded-full text-xs font-black tracking-brand hover:bg-funna-teal transition-all shadow-sm whitespace-nowrap">
                        <?php echo esc_html($cta_label); ?> &rarr;
                    </a>
                    <?php if ($book_ahead) : ?>
                        <p class="text-[10px] text-gray-400 text-center font-semibold mt-2">
                            High-demand experience &bull; Book 48+ hours ahead
                        </p>
                    <?php endif; ?>

                    <div data-nosnippet class="mt-3 pt-3 border-t border-gray-100 space-y-1.5">
                        <?php echo funna_render_save_button($pid, 'sidebar'); ?>
                        <button type="button"
                                data-trip-open
                                class="w-full text-center text-[11px] font-extrabold text-funna-navy/70 hover:text-funna-red transition-colors cursor-pointer inline-flex items-center justify-center gap-1 py-0.5">
                            <span>View My Saved Trip Shortlist</span>
                            <span data-trip-badge class="hidden min-w-[16px] h-4 px-1 rounded-full bg-funna-red text-white text-[9px] font-black leading-none items-center justify-center">0</span>
                            <span aria-hidden="true">&rarr;</span>
                        </button>
                    </div>
                </section>

                <?php funna_render_best_card_box('activity', $pid, 'stack', 3); ?>

            </div>
        </aside>

    </div>
</article>
</main>

<script>
(function () {
    var box = document.querySelector('[data-act-estimator]');
    if (!box) return;
    var adultCost = parseInt(box.getAttribute('data-adult-cost') || '0', 10);
    var childCost = parseInt(box.getAttribute('data-child-cost') || '0', 10);
    if (!(adultCost > 0)) return;

    var adults = 2;
    var kids = 0;
    var elAdults = box.querySelector('[data-act-count="adults"]');
    var elKids = box.querySelector('[data-act-count="kids"]');
    var elCash = box.querySelector('[data-act-total-cash]');
    var elPts = box.querySelector('[data-act-total-pts]');

    function update() {
        var total = (adults * adultCost) + (kids * childCost);
        var pts = total * 100;
        if (elAdults) elAdults.textContent = String(adults);
        if (elKids) elKids.textContent = String(kids);
        if (elCash) elCash.textContent = '$' + total.toLocaleString('en-US');
        if (elPts) elPts.textContent = '~' + pts.toLocaleString('en-US') + ' miles';
    }

    box.addEventListener('click', function (e) {
        var dec = e.target.closest('[data-act-dec]');
        var inc = e.target.closest('[data-act-inc]');
        if (dec) {
            var k = dec.getAttribute('data-act-dec');
            if (k === 'adults' && adults > 1) adults--;
            if (k === 'kids' && kids > 0) kids--;
            update();
        } else if (inc) {
            var k2 = inc.getAttribute('data-act-inc');
            if (k2 === 'adults' && adults < 12) adults++;
            if (k2 === 'kids' && kids < 12) kids++;
            update();
        }
    });
})();
</script>

<?php endwhile; endif; ?>

<?php get_footer(); ?>
