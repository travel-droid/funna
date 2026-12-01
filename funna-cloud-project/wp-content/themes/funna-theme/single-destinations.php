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

    // Dynamic Logistics
    $transfer_partners = get_post_meta($dest_id, 'transfer_partners', true);
    $visa_required     = funna_meta_bool($dest_id, 'visa_required_us_citizens');
?>

<article class="bg-funna-cream/30">
    <section class="relative min-h-[44vh] md:min-h-[52vh] flex items-end pt-28 md:pt-32 pb-10 md:pb-12 px-6 lg:px-10 bg-funna-navy overflow-hidden">
        <div class="absolute inset-0 z-0">
            <img src="<?php echo esc_url($hero_url); ?>" alt="<?php echo esc_attr($dest_title); ?>" class="w-full h-full object-cover opacity-70">
            <div class="absolute inset-0 bg-gradient-to-t from-funna-navy via-funna-navy/35 to-transparent"></div>
        </div>
        <div class="relative z-10 max-w-7xl mx-auto w-full">
            <div class="max-w-4xl reveal">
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
            </div>
        </div>
        <?php funna_render_photo_credit($dest_id); ?>
    </section>

    <div class="max-w-7xl mx-auto px-6 lg:px-10 py-10 md:py-12 grid grid-cols-1 lg:grid-cols-12 gap-8">

        <div class="lg:col-span-8 space-y-6">
            <div class="bg-white rounded-2xl border border-gray-100 p-6 md:p-7 shadow-sm reveal">
                <h2 class="text-2xl md:text-3xl font-black text-funna-navy border-b-2 border-funna-teal inline-block pb-1 mb-4 font-heading">The Vibe</h2>
                <p class="text-gray-600 text-base md:text-lg leading-relaxed font-medium border-l-4 border-funna-teal/30 pl-5"><?php echo esc_html($vibe); ?></p>
            </div>

            <div class="bg-funna-navy text-white rounded-2xl p-6 md:p-8 shadow-lg relative overflow-hidden reveal">
                <div class="absolute right-[-10px] top-[-10px] opacity-5 rotate-12"><i data-lucide="plane" class="w-40 h-40"></i></div>
                <div class="relative z-10 space-y-4">
                    <h3 class="text-2xl md:text-3xl font-black flex items-center gap-2.5 font-heading">
                        <i data-lucide="zap" class="w-6 h-6 text-funna-teal"></i> Award Sweet Spots
                    </h3>
                    <div class="text-gray-200 text-sm md:text-base leading-relaxed space-y-3"><?php echo wp_kses_post($sweet_spots); ?></div>
                    <?php if (!empty($hotel_spots)) : ?>
                        <div class="pt-3 border-t border-white/10 text-gray-300 text-sm md:text-base leading-relaxed">
                            <span class="block text-[10px] font-black uppercase tracking-widest text-funna-teal mb-1">Hotel Points Strategy</span>
                            <?php echo wp_kses_post($hotel_spots); ?>
                        </div>
                    <?php endif; ?>
                </div>
            </div>

            <div class="bg-white border border-gray-100 rounded-2xl p-6 md:p-7 shadow-sm reveal">
                <h3 class="text-xl md:text-2xl font-black text-funna-navy mb-3 flex items-center gap-2.5 font-heading">
                    <i data-lucide="shield-check" class="text-funna-red w-6 h-6"></i>
                    Insider Safety &amp; Logistics
                </h3>
                <div class="bg-funna-cream/50 rounded-xl p-5 text-gray-700 text-sm md:text-base leading-relaxed border border-funna-teal/20">
                    <?php echo wp_kses_post($safety); ?>
                </div>
            </div>
        </div>

        <div class="lg:col-span-4">
            <div class="lg:sticky lg:top-24 space-y-5">

                <div class="bg-white rounded-2xl p-6 shadow-sm border border-gray-100 reveal">
                    <span class="eyebrow text-funna-red mb-1 block">Points Strategy</span>
                    <h3 class="text-xl font-black text-funna-navy mb-4 font-heading leading-tight">Best Partners to Use</h3>

                    <div class="space-y-2.5">
                        <?php if (!empty($transfer_partners) && is_array($transfer_partners)) :
                            foreach ($transfer_partners as $partner) : ?>
                            <div class="flex items-center gap-3 bg-funna-cream/60 p-3 rounded-xl border border-funna-teal/10 group hover:bg-funna-teal transition-all duration-200">
                                <div class="w-9 h-9 bg-white rounded-lg flex items-center justify-center text-funna-navy font-black text-xs shadow-sm">
                                    <?php echo esc_html(strtoupper(substr($partner, 0, 2))); ?>
                                </div>
                                <div>
                                    <p class="font-black text-sm text-funna-navy group-hover:text-white transition-colors"><?php echo esc_html($partner); ?></p>
                                    <p class="text-[10px] text-funna-teal group-hover:text-white/80 uppercase font-black tracking-wider">1:1 Transfer</p>
                                </div>
                            </div>
                        <?php endforeach;
                        else : ?>
                            <p class="text-gray-500 text-xs leading-relaxed">Check the hotel and route cards below for program-specific transfer partners.</p>
                        <?php endif; ?>
                    </div>
                </div>

                <div class="bg-funna-teal rounded-2xl p-6 text-white shadow-md reveal">
                    <h4 class="font-black text-lg mb-2 font-heading leading-tight text-funna-navy">Maximize Your Escape</h4>
                    <p class="text-white/90 text-xs md:text-sm mb-4 leading-relaxed">The right card turns daily spend into your next <?php echo esc_html($dest_title); ?> adventure.</p>
                    <a href="<?php echo esc_url(home_url('/accommodations/')); ?>" class="block text-center bg-funna-navy text-white py-3 rounded-full font-black text-[10px] tracking-brand hover:bg-funna-red transition-all shadow-sm">Browse Points Stays</a>
                </div>

            </div>
        </div>
    </div>

    <div class="pb-6 overflow-hidden">
        <?php render_destination_carousel('flight_routes', 'Airlines & Routes', 'The most efficient ways to arrive on points.', $dest_title); ?>
        <?php render_destination_carousel('accommodations', 'Luxury Stays', 'Where to maximize your points and elite status.', $dest_title); ?>
        <?php render_destination_carousel('activities', 'Must-Do Activities', 'Experiences that make this trip unforgettable.', $dest_title); ?>
        <?php render_destination_carousel('dining', 'Local Flavors', 'Curated dining for the premium traveler.', $dest_title); ?>
    </div>
</article>

<?php endwhile; endif; ?>

<?php get_footer(); ?>
