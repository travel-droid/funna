<?php get_header(); ?>

<?php
$dining_fallback = 'https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=1400&q=80';

if ( have_posts() ) : while ( have_posts() ) : the_post();
    $pid          = get_the_ID();
    $hero_url     = funna_image_or_fallback(get_post_meta($pid, 'hero_image_url', true), $dining_fallback);
    $location     = funna_format_slug(get_post_meta($pid, 'location_slug', true));
    $price_tier   = get_post_meta($pid, 'price_tier', true);
    $vibe         = get_post_meta($pid, 'vibe', true);
    $address      = get_post_meta($pid, 'street_address', true);
    $review       = get_post_meta($pid, 'content_review', true);
    $cuisines     = get_post_meta($pid, 'cuisine_type', true);
    $dietary      = get_post_meta($pid, 'dietary_accommodations', true);
    $must_order   = get_post_meta($pid, 'must_order_items', true);

    $res_required = funna_meta_bool($pid, 'reservation_required');
    $family_ok    = funna_meta_bool($pid, 'is_family_friendly');
    $kids_menu    = funna_meta_bool($pid, 'kids_menu_available');

    $cuisine_text = (!empty($cuisines) && is_array($cuisines)) ? implode(' • ', $cuisines) : '';
    $eyebrow_parts = array_filter(array($location, $price_tier));
?>

<article class="bg-funna-cream/30">
    <section class="relative min-h-[60vh] md:min-h-[75vh] flex items-end pt-40 md:pt-44 pb-16 px-6 lg:px-8 bg-funna-navy overflow-hidden">
        <div class="absolute inset-0 z-0">
            <img src="<?php echo esc_url($hero_url); ?>"
                 alt="<?php echo esc_attr(get_the_title()); ?>"
                 class="w-full h-full object-cover opacity-75">
            <div class="absolute inset-0 bg-gradient-to-t from-funna-navy via-funna-navy/45 to-transparent"></div>
        </div>

        <div class="relative z-10 max-w-7xl mx-auto w-full">
            <div class="max-w-4xl reveal">
                <?php if (!empty($eyebrow_parts)) : ?>
                    <span class="inline-block text-funna-teal font-black uppercase tracking-[0.2em] text-xs mb-4">
                        <?php echo esc_html(implode(' • ', $eyebrow_parts)); ?>
                    </span>
                <?php endif; ?>

                <h1 class="text-5xl md:text-8xl font-black text-white mb-8 leading-tight drop-shadow-md font-heading">
                    <?php the_title(); ?>
                </h1>

                <div class="flex flex-wrap gap-3 md:gap-5 text-sm md:text-base font-bold text-white/95">
                    <?php if (!empty($cuisine_text)) : ?>
                        <span class="flex items-center gap-2 bg-white/10 backdrop-blur-md px-5 py-2.5 rounded-full border border-white/20">
                            <i data-lucide="utensils" class="w-4 h-4 text-funna-teal"></i>
                            <?php echo esc_html($cuisine_text); ?>
                        </span>
                    <?php endif; ?>

                    <?php if (!empty($vibe)) : ?>
                        <span class="flex items-center gap-2 bg-white/10 backdrop-blur-md px-5 py-2.5 rounded-full border border-white/20">
                            <i data-lucide="sparkles" class="w-4 h-4 text-funna-teal"></i>
                            <?php echo esc_html($vibe); ?>
                        </span>
                    <?php endif; ?>

                    <span class="flex items-center gap-2 bg-white/10 backdrop-blur-md px-5 py-2.5 rounded-full border border-white/20">
                        <i data-lucide="calendar-check" class="w-4 h-4 text-funna-red"></i>
                        <?php echo $res_required ? 'Reservations Recommended' : 'Walk-ins Welcome'; ?>
                    </span>
                </div>
            </div>
        </div>
        <?php funna_render_photo_credit($pid); ?>
    </section>

    <div class="max-w-5xl mx-auto px-6 py-20 space-y-16">
        <div class="prose prose-xl max-w-none reveal">
            <h2 class="text-4xl font-black text-funna-navy border-b-4 border-funna-teal inline-block mb-8 font-heading">
                The Culinary Review
            </h2>
            <p class="text-gray-600 text-xl leading-relaxed italic border-l-4 border-funna-teal/30 pl-8">
                <?php echo esc_html(!empty($review) ? $review : 'Curated local dining experience vetted by the Fun-na editorial team.'); ?>
            </p>
        </div>

        <?php if (!empty($must_order) && is_array($must_order)) : ?>
            <div class="bg-funna-teal/10 border-l-[12px] border-funna-navy rounded-r-3xl p-10 md:p-14 shadow-sm relative overflow-hidden reveal">
                <div class="absolute right-6 top-6 opacity-10">
                    <i data-lucide="chef-hat" class="w-32 h-32 text-funna-navy"></i>
                </div>

                <div class="relative z-10">
                    <h3 class="text-3xl font-black text-funna-navy mb-8 flex items-center gap-3 font-heading">
                        <i data-lucide="sparkles" class="text-funna-teal"></i>
                        Must-Order Dishes
                    </h3>
                    <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
                        <?php foreach ($must_order as $dish) : ?>
                            <div class="bg-white/80 px-6 py-4 rounded-2xl border border-funna-teal/20 flex items-center gap-3 text-funna-navy font-bold">
                                <i data-lucide="check-circle" class="w-5 h-5 text-funna-teal flex-shrink-0"></i>
                                <span><?php echo esc_html($dish); ?></span>
                            </div>
                        <?php endforeach; ?>
                    </div>
                </div>
            </div>
        <?php endif; ?>

        <div class="bg-white border-2 border-funna-navy rounded-[2.5rem] p-10 md:p-12 shadow-xl shadow-funna-navy/5 relative reveal">
            <div class="absolute -top-5 left-10 bg-funna-red text-white px-6 py-2 rounded-full text-xs font-black uppercase tracking-widest">
                Logistics &amp; Dietary
            </div>

            <div class="grid grid-cols-1 md:grid-cols-2 gap-10 mt-4">
                <div class="space-y-4">
                    <h3 class="text-2xl font-black text-funna-navy font-heading flex items-center gap-3">
                        <i data-lucide="map-pin" class="text-funna-red w-6 h-6"></i>
                        Location &amp; Family Fit
                    </h3>
                    <?php if (!empty($address)) : ?>
                        <p class="text-gray-600 font-medium leading-relaxed">
                            <?php echo esc_html($address); ?>
                        </p>
                    <?php endif; ?>

                    <div class="flex flex-wrap gap-3 pt-2">
                        <span class="inline-flex items-center gap-2 text-xs font-black px-4 py-2 rounded-full <?php echo $family_ok ? 'bg-funna-teal/15 text-funna-navy' : 'bg-gray-100 text-gray-500'; ?>">
                            <i data-lucide="users" class="w-4 h-4 text-funna-teal"></i>
                            <?php echo $family_ok ? 'Family Friendly' : 'Date-Night / Adult Vibe'; ?>
                        </span>
                        <?php if ($kids_menu) : ?>
                            <span class="inline-flex items-center gap-2 text-xs font-black px-4 py-2 rounded-full bg-funna-teal/15 text-funna-navy">
                                <i data-lucide="smile" class="w-4 h-4 text-funna-teal"></i>
                                Kids Menu Available
                            </span>
                        <?php endif; ?>
                    </div>
                </div>

                <div class="space-y-4">
                    <h3 class="text-2xl font-black text-funna-navy font-heading flex items-center gap-3">
                        <i data-lucide="leaf" class="text-funna-teal w-6 h-6"></i>
                        Dietary Accommodations
                    </h3>
                    <?php if (!empty($dietary) && is_array($dietary)) : ?>
                        <div class="flex flex-wrap gap-2">
                            <?php foreach ($dietary as $option) : ?>
                                <span class="text-xs font-black bg-funna-cream text-funna-navy px-4 py-2 rounded-full border border-funna-teal/20">
                                    <?php echo esc_html($option); ?>
                                </span>
                            <?php endforeach; ?>
                        </div>
                    <?php else : ?>
                        <p class="text-gray-500 text-sm">Ask your server for current seasonal dietary options.</p>
                    <?php endif; ?>
                </div>
            </div>
        </div>
    </div>
</article>

<?php endwhile; endif; ?>

<?php get_footer(); ?>
