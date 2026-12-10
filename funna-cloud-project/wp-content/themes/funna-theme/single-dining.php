<?php get_header(); ?>

<?php
$dining_fallback = 'https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=1400&q=80';

if ( have_posts() ) : while ( have_posts() ) : the_post();
    $pid          = get_the_ID();
    $hero_url     = funna_image_or_fallback(get_post_meta($pid, 'hero_image_url', true), $dining_fallback);
    $location     = funna_format_slug(get_post_meta($pid, 'location_slug', true));
    $price_tier   = get_post_meta($pid, 'price_tier', true);
    $accolade     = trim((string) get_post_meta($pid, 'accolade_badge', true));
    $neighborhood = trim((string) get_post_meta($pid, 'neighborhood', true));
    $know_before  = trim((string) get_post_meta($pid, 'know_before_you_go', true));
    $must_try_raw = get_post_meta($pid, 'must_try_dishes', true);
    $vibe         = get_post_meta($pid, 'vibe', true);
    $address      = get_post_meta($pid, 'street_address', true);
    $review       = get_post_meta($pid, 'content_review', true);
    $cuisines     = get_post_meta($pid, 'cuisine_type', true);
    $dietary      = get_post_meta($pid, 'dietary_accommodations', true);
    $must_order   = get_post_meta($pid, 'must_order_items', true);
    $dishes_list  = (!empty($must_try_raw) && is_array($must_try_raw))
        ? array_values(array_filter(array_map('trim', $must_try_raw)))
        : ((!empty($must_order) && is_array($must_order)) ? array_values(array_filter(array_map('trim', $must_order))) : array());

    $is_michelin  = (stripos($accolade, 'Michelin') === 0 || strcasecmp($accolade, 'Bib Gourmand') === 0);
    $is_critic    = (strcasecmp($accolade, "Critic's Pick") === 0);
    $show_accolade = ($accolade !== '' && strcasecmp($accolade, 'Local Classic') !== 0);

    $res_required = funna_meta_bool($pid, 'reservation_required');
    $family_ok    = funna_meta_bool($pid, 'is_family_friendly');
    $kids_menu    = funna_meta_bool($pid, 'kids_menu_available');
    $res_meta     = function_exists('funna_get_dining_reservation_meta')
        ? funna_get_dining_reservation_meta($pid)
        : array('platform' => '', 'url' => '', 'has_cta' => false, 'cta_label' => 'Book a Table', 'is_us_venue' => false, 'amex_credit_eligible' => false);

    $cuisine_text  = (!empty($cuisines) && is_array($cuisines)) ? implode(' • ', $cuisines) : '';
    $eyebrow_parts = array_filter(array($neighborhood ?: $location, $price_tier));
?>

<main class="bg-funna-cream/30">
<article>
    <section class="relative min-h-[44vh] md:min-h-[52vh] flex items-end pt-28 md:pt-32 pb-10 md:pb-12 px-6 lg:px-10 bg-funna-navy overflow-hidden">
        <div class="absolute inset-0 z-0 pointer-events-none">
            <img <?php echo funna_responsive_image_attrs($hero_url, 'hero'); ?>
                 alt="<?php echo esc_attr(get_the_title()); ?>"
                 class="absolute inset-0 w-full h-full object-cover opacity-75">
            <div class="absolute inset-0 bg-gradient-to-t from-funna-navy via-funna-navy/45 to-transparent pointer-events-none"></div>
        </div>

        <div class="relative z-10 max-w-7xl mx-auto w-full">
            <div class="max-w-4xl reveal">
                <?php funna_render_geo_breadcrumbs($pid, 'Dining', 'dining', true); ?>
                <div class="flex flex-wrap items-center gap-2 mb-2">
                    <?php if ($show_accolade) : ?>
                        <span class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-[11px] font-black uppercase tracking-wider shadow-md border <?php echo $is_michelin ? 'bg-amber-400 text-funna-navy border-amber-200' : 'bg-funna-teal text-funna-navy border-white/30'; ?>">
                            <i data-lucide="award" class="w-3.5 h-3.5"></i>
                            <?php echo esc_html($accolade); ?>
                        </span>
                    <?php endif; ?>
                    <?php if (!empty($eyebrow_parts)) : ?>
                        <span class="inline-block text-funna-teal font-black uppercase tracking-[0.2em] text-xs">
                            <?php echo esc_html(implode(' • ', $eyebrow_parts)); ?>
                        </span>
                    <?php endif; ?>
                </div>

                <h1 class="text-4xl sm:text-5xl md:text-6xl font-black text-white mb-4 leading-tight drop-shadow-md font-heading">
                    <?php the_title(); ?>
                </h1>

                <div class="flex flex-wrap gap-2.5 text-xs md:text-sm font-bold text-white/95">
                    <?php if (!empty($neighborhood)) : ?>
                        <span class="flex items-center gap-1.5 bg-white/10 backdrop-blur-md px-4 py-1.5 rounded-full border border-white/20">
                            <i data-lucide="map-pin" class="w-4 h-4 text-funna-red"></i>
                            <?php echo esc_html($neighborhood); ?>
                        </span>
                    <?php endif; ?>
                    <?php if (!empty($cuisine_text)) : ?>
                        <span class="flex items-center gap-1.5 bg-white/10 backdrop-blur-md px-4 py-1.5 rounded-full border border-white/20">
                            <i data-lucide="utensils" class="w-4 h-4 text-funna-teal"></i>
                            <?php echo esc_html($cuisine_text); ?>
                        </span>
                    <?php endif; ?>

                    <?php if (!empty($vibe)) : ?>
                        <span class="flex items-center gap-1.5 bg-white/10 backdrop-blur-md px-4 py-1.5 rounded-full border border-white/20">
                            <i data-lucide="sparkles" class="w-4 h-4 text-funna-teal"></i>
                            <?php echo esc_html($vibe); ?>
                        </span>
                    <?php endif; ?>

                    <span class="flex items-center gap-1.5 bg-white/10 backdrop-blur-md px-4 py-1.5 rounded-full border border-white/20">
                        <i data-lucide="calendar-check" class="w-4 h-4 text-funna-red"></i>
                        <?php echo $res_required ? 'Reservations Recommended' : 'Walk-ins Welcome'; ?>
                    </span>
                    <?php if (!empty($res_meta['has_cta'])) : ?>
                        <a href="<?php echo esc_url($res_meta['url']); ?>"
                           target="_blank"
                           rel="noopener"
                           data-ga-event="dining_reservation_click"
                           data-reservation-platform="<?php echo esc_attr($res_meta['platform']); ?>"
                           class="inline-flex items-center gap-1.5 bg-funna-teal hover:bg-white text-funna-navy px-4 py-1.5 rounded-full font-black border border-funna-teal hover:border-white transition-colors shadow-md">
                            <i data-lucide="utensils-crossed" class="w-4 h-4"></i>
                            <span><?php echo esc_html($res_meta['cta_label']); ?> &rarr;</span>
                        </a>
                    <?php endif; ?>
                    <?php echo funna_render_save_button($pid, 'hero'); ?>
                </div>
                <?php funna_render_editorial_byline($pid, false); ?>
            </div>
        </div>
        <?php funna_render_photo_credit($pid); ?>
    </section>

    <div class="max-w-5xl mx-auto px-6 py-10 md:py-12 space-y-6">

        <?php if (!empty($res_meta['amex_credit_eligible'])) : ?>
            <!-- Verified Late-2026 Amex Resy / Tock Statement Credit Badge (U.S. Venues Only) -->
            <div data-amex-dining-credit-badge
                 class="border border-funna-teal/40 bg-white rounded-xl p-4 md:p-5 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4 reveal">
                <div class="space-y-1.5">
                    <div class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-funna-teal/15 border border-funna-teal/35 text-[10px] font-black uppercase tracking-[0.16em] text-funna-navy">
                        <i data-lucide="sparkles" class="w-3.5 h-3.5 text-funna-teal shrink-0"></i>
                        <i data-lucide="credit-card" class="w-3.5 h-3.5 text-funna-navy shrink-0"></i>
                        <span>AMEX DINING CREDIT ELIGIBLE</span>
                    </div>
                    <p class="text-xs md:text-sm text-gray-700 leading-relaxed">
                        Dine or book here with an enrolled <strong class="text-funna-navy font-extrabold">Amex Platinum</strong> (up to <strong class="text-funna-navy font-extrabold">$400/yr</strong> Resy credit &mdash; $100/quarter) or <strong class="text-funna-navy font-extrabold">Amex Gold</strong> (up to <strong class="text-funna-navy font-extrabold">$100/yr</strong> Resy credit &mdash; $50 semi-annually) to trigger statement credits at qualifying U.S. Resy &amp; Tock venues. Enrollment required; verify current eligibility on Resy/Tock. Terms apply.
                    </p>
                </div>
                <div class="shrink-0">
                    <a href="#credit-card-matches"
                       class="inline-flex items-center justify-center gap-1.5 px-4 py-2.5 rounded-full bg-funna-navy hover:bg-funna-teal text-white text-[11px] font-black uppercase tracking-wider transition-colors whitespace-nowrap shadow-xs">
                        <span>See Matching Amex Cards &darr;</span>
                    </a>
                </div>
            </div>
        <?php endif; ?>

        <!-- Reservations & Save This Restaurant for Later Shortlist Card -->
        <div data-nosnippet class="bg-white rounded-2xl border border-funna-navy/15 p-5 md:p-6 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4 reveal">
            <div class="flex items-start gap-3.5">
                <div class="w-10 h-10 rounded-xl bg-funna-cream border border-funna-navy/10 flex items-center justify-center shrink-0">
                    <i data-lucide="heart" class="w-5 h-5 text-funna-red"></i>
                </div>
                <div>
                    <span class="block text-[10px] font-black uppercase tracking-[0.18em] text-funna-teal mb-0.5">Reservations &amp; Trip Shortlist</span>
                    <h2 class="text-lg md:text-xl font-black text-funna-navy font-heading leading-snug">
                        <?php echo !empty($res_meta['has_cta']) ? 'Lock In a Table or Save This Spot for Later' : 'Planning a Trip? Save This Restaurant to Your Shortlist'; ?>
                    </h2>
                    <p class="text-xs md:text-sm text-gray-500 leading-relaxed mt-0.5">
                        Bookmark this spot alongside your favorite points hotels and activities so everything stays organized in one shareable itinerary.
                    </p>
                </div>
            </div>
            <div class="flex flex-col sm:flex-row md:flex-col items-stretch sm:items-center md:items-end gap-2 shrink-0 md:min-w-[245px]">
                <?php if (!empty($res_meta['has_cta'])) : ?>
                    <a href="<?php echo esc_url($res_meta['url']); ?>"
                       target="_blank"
                       rel="noopener"
                       data-ga-event="dining_reservation_click"
                       data-reservation-platform="<?php echo esc_attr($res_meta['platform']); ?>"
                       class="w-full inline-flex items-center justify-center gap-1.5 px-4 py-2.5 rounded-full bg-funna-navy hover:bg-funna-teal text-white text-xs font-black tracking-brand transition-colors shadow-sm whitespace-nowrap">
                        <span><?php echo esc_html($res_meta['cta_label']); ?> &rarr;</span>
                    </a>
                <?php endif; ?>
                <?php echo funna_render_save_button($pid, 'sidebar'); ?>
                <button type="button"
                        data-trip-open
                        class="text-[11px] font-extrabold text-funna-navy/75 hover:text-funna-red transition-colors cursor-pointer inline-flex items-center justify-center gap-1 py-0.5">
                    <span>Open My Saved Trip</span>
                    <span data-trip-badge class="hidden min-w-[16px] h-4 px-1 rounded-full bg-funna-red text-white text-[9px] font-black leading-none items-center justify-center">0</span>
                    <span aria-hidden="true">&rarr;</span>
                </button>
            </div>
        </div>

        <div class="bg-white rounded-2xl border border-gray-100 p-6 md:p-7 shadow-sm reveal">
            <h2 class="text-2xl md:text-3xl font-black text-funna-navy border-b-2 border-funna-teal inline-block pb-1 mb-4 font-heading">
                The Culinary Review
            </h2>
            <div class="text-gray-600 text-base md:text-lg leading-relaxed border-l-4 border-funna-teal/30 pl-5 space-y-4">
                <?php echo wpautop(wp_kses_post(!empty($review) ? $review : 'Curated local dining experience vetted by the Fun-na editorial team.')); ?>
            </div>
        </div>

        <?php if (!empty($dishes_list) || !empty($know_before)) : ?>
            <div class="bg-funna-teal/10 border-l-8 border-funna-navy rounded-r-2xl p-6 md:p-8 shadow-sm relative overflow-hidden reveal">
                <div class="absolute right-4 top-4 opacity-10">
                    <i data-lucide="chef-hat" class="w-24 h-24 text-funna-navy"></i>
                </div>

                <div class="relative z-10 space-y-5">
                    <h3 class="text-2xl font-black text-funna-navy flex items-center gap-2.5 font-heading">
                        <i data-lucide="sparkles" class="w-5 h-5 text-funna-teal"></i>
                        What to Order &amp; Know Before You Go
                    </h3>

                    <?php if (!empty($dishes_list)) : ?>
                        <div>
                            <span class="block text-[10px] font-black uppercase tracking-wider text-funna-navy/60 mb-2">Must-Try Dishes</span>
                            <div class="flex flex-wrap gap-2">
                                <?php foreach ($dishes_list as $dish) : ?>
                                    <span class="inline-flex items-center gap-1.5 bg-white/90 px-3.5 py-2 rounded-full border border-funna-teal/25 text-xs md:text-sm text-funna-navy font-bold shadow-xs">
                                        <i data-lucide="check-circle" class="w-3.5 h-3.5 text-funna-teal flex-shrink-0"></i>
                                        <?php echo esc_html($dish); ?>
                                    </span>
                                <?php endforeach; ?>
                            </div>
                        </div>
                    <?php endif; ?>

                    <?php if (!empty($know_before)) : ?>
                        <div class="bg-white/85 rounded-xl border border-funna-navy/10 p-4 flex items-start gap-3">
                            <i data-lucide="lightbulb" class="w-5 h-5 text-funna-red flex-shrink-0 mt-0.5"></i>
                            <div class="text-sm text-funna-navy font-medium leading-relaxed space-y-2">
                                <span class="block text-[10px] font-black uppercase tracking-wider text-funna-navy/60 mb-0.5">Know Before You Go</span>
                                <?php echo wpautop(wp_kses_post($know_before)); ?>
                            </div>
                        </div>
                    <?php endif; ?>
                </div>
            </div>
        <?php endif; ?>

        <div class="bg-white border border-funna-navy/20 rounded-2xl p-6 md:p-8 shadow-sm relative reveal">
            <div class="inline-block bg-funna-red text-white px-4 py-1 rounded-full text-[10px] font-black uppercase tracking-widest mb-4">
                Logistics &amp; Dietary
            </div>

            <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div class="space-y-3">
                    <h3 class="text-xl font-black text-funna-navy font-heading flex items-center gap-2">
                        <i data-lucide="map-pin" class="text-funna-red w-5 h-5"></i>
                        Location &amp; Family Fit
                    </h3>
                    <?php if (!empty($address)) : ?>
                        <p class="text-gray-600 text-sm font-medium leading-relaxed">
                            <?php echo esc_html($address); ?>
                        </p>
                    <?php endif; ?>

                    <div class="flex flex-wrap gap-2 pt-1">
                        <span class="inline-flex items-center gap-1.5 text-xs font-black px-3.5 py-1.5 rounded-full <?php echo $family_ok ? 'bg-funna-teal/15 text-funna-navy' : 'bg-gray-100 text-gray-500'; ?>">
                            <i data-lucide="users" class="w-3.5 h-3.5 text-funna-teal"></i>
                            <?php echo $family_ok ? 'Family Friendly' : 'Date-Night / Adult Vibe'; ?>
                        </span>
                        <?php if ($kids_menu) : ?>
                            <span class="inline-flex items-center gap-1.5 text-xs font-black px-3.5 py-1.5 rounded-full bg-funna-teal/15 text-funna-navy">
                                <i data-lucide="smile" class="w-3.5 h-3.5 text-funna-teal"></i>
                                Kids Menu Available
                            </span>
                        <?php endif; ?>
                    </div>
                </div>

                <div class="space-y-3">
                    <h3 class="text-xl font-black text-funna-navy font-heading flex items-center gap-2">
                        <i data-lucide="leaf" class="text-funna-teal w-5 h-5"></i>
                        Dietary Accommodations
                    </h3>
                    <?php if (!empty($dietary) && is_array($dietary)) : ?>
                        <div class="flex flex-wrap gap-2">
                            <?php foreach ($dietary as $option) : ?>
                                <span class="text-xs font-black bg-funna-cream text-funna-navy px-3.5 py-1.5 rounded-full border border-funna-teal/20">
                                    <?php echo esc_html($option); ?>
                                </span>
                            <?php endforeach; ?>
                        </div>
                    <?php else : ?>
                        <p class="text-gray-500 text-xs">Ask your server for current seasonal dietary options.</p>
                    <?php endif; ?>
                </div>
            </div>
        </div>

        <div id="credit-card-matches" class="scroll-mt-28">
            <?php funna_render_best_card_box('dining', $pid, 'grid', 3); ?>
        </div>
    </div>
</article>
</main>

<?php endwhile; endif; ?>

<?php get_footer(); ?>
