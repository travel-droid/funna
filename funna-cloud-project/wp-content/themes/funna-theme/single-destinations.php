<?php get_header(); ?>

<?php if ( have_posts() ) : while ( have_posts() ) : the_post(); 
    $dest_id = get_the_ID();
    $dest_title = get_the_title();
    
    // Core Metadata from BigQuery
    $hero_url    = funna_image_or_fallback(
        get_post_meta($dest_id, 'hero_image_url', true),
        'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1600&q=80'
    );
    $weather     = get_post_meta($dest_id, 'weather_vibe', true);
    $currency    = get_post_meta($dest_id, 'currency_code', true);
    $vibe        = get_post_meta($dest_id, 'content_intro_vibe', true);
    $sweet_spots = get_post_meta($dest_id, 'flight_points_sweet_spots', true);
    $safety      = get_post_meta($dest_id, 'content_safety_tips', true);
    
    // Dynamic Logistics
    $transfer_partners = get_post_meta($dest_id, 'transfer_partners', true); 
    $visa_required     = funna_meta_bool($dest_id, 'visa_required_us_citizens');
?>

<article class="bg-funna-cream/30">
    <section class="relative min-h-[65vh] md:min-h-[85vh] flex items-end pt-40 md:pt-44 pb-20 md:pb-24 px-6 lg:px-8 bg-funna-navy overflow-hidden">
        <div class="absolute inset-0 z-0">
            <img src="<?php echo $hero_url; ?>" alt="<?php echo $dest_title; ?>" class="w-full h-full object-cover opacity-70">
            <div class="absolute inset-0 bg-gradient-to-t from-funna-navy via-funna-navy/20 to-transparent"></div>
        </div>
        <div class="relative z-10 max-w-7xl mx-auto w-full">
            <div class="max-w-4xl reveal">
                <h1 class="text-6xl md:text-9xl font-black text-white mb-8 leading-none drop-shadow-2xl font-heading"><?php echo $dest_title; ?></h1>
                <div class="flex flex-wrap gap-4 text-sm font-bold text-white">
                    <span class="flex items-center gap-2 bg-white/10 backdrop-blur-xl px-6 py-3 rounded-full border border-white/20">
                        <i data-lucide="thermometer" class="w-5 h-5 text-funna-teal"></i> <?php echo $weather; ?>
                    </span>
                    <span class="flex items-center gap-2 bg-white/10 backdrop-blur-xl px-6 py-3 rounded-full border border-white/20">
                        <i data-lucide="landmark" class="w-5 h-5 text-funna-teal"></i> <?php echo $currency; ?>
                    </span>
                    <?php if($visa_required): ?>
                    <span class="flex items-center gap-2 bg-funna-red/80 backdrop-blur-xl px-6 py-3 rounded-full border border-white/20">
                        <i data-lucide="alert-circle" class="w-5 h-5"></i> Visa Required (US)
                    </span>
                    <?php endif; ?>
                </div>
            </div>
        </div>
        <?php funna_render_photo_credit($dest_id); ?>
    </section>

    <div class="max-w-7xl mx-auto px-6 py-24 grid grid-cols-1 lg:grid-cols-12 gap-16">
        
        <div class="lg:col-span-8 space-y-24">
            <div class="prose prose-xl max-w-none reveal">
                <h2 class="text-4xl font-black text-funna-navy border-b-4 border-funna-teal inline-block mb-10 font-heading tracking-tight">The Vibe</h2>
                <p class="text-gray-600 text-2xl leading-relaxed font-medium italic border-l-8 border-funna-teal/20 pl-10"><?php echo $vibe; ?></p>
            </div>

            <div class="bg-funna-navy text-white rounded-[3rem] p-10 md:p-16 shadow-2xl relative overflow-hidden reveal">
                <div class="absolute right-[-20px] top-[-20px] opacity-5 rotate-12"><i data-lucide="plane" class="w-64 h-64"></i></div>
                <div class="relative z-10">
                    <h3 class="text-4xl font-black mb-8 flex items-center gap-4 font-heading"><i data-lucide="zap" class="text-funna-teal"></i> Award Sweet Spots</h3>
                    <div class="text-gray-300 text-xl leading-loose space-y-6"><?php echo $sweet_spots; ?></div>
                </div>
            </div>
            
            <div class="bg-white border border-gray-100 rounded-[3rem] p-12 shadow-xl shadow-funna-navy/5 reveal">
                <h3 class="text-3xl font-black text-funna-navy mb-8 flex items-center gap-4 font-heading">
                    <i data-lucide="shield-check" class="text-funna-red w-8 h-8"></i>
                    Insider Safety & Logistics
                </h3>
                <div class="bg-funna-cream/40 rounded-3xl p-10 text-gray-700 text-lg leading-relaxed italic border-2 border-dashed border-funna-teal/20">
                    <?php echo $safety; ?>
                </div>
            </div>
        </div>

        <div class="lg:col-span-4 space-y-12">
            <div class="lg:sticky lg:top-28 space-y-10">
                
                <div class="bg-white rounded-[2.5rem] p-10 shadow-xl border border-gray-50 reveal">
                    <span class="eyebrow text-funna-red mb-4 block uppercase tracking-widest text-[10px] font-black">Points Strategy</span>
                    <h3 class="text-2xl font-black text-funna-navy mb-8 font-heading leading-tight">Best Partners to Use</h3>
                    
                    <div class="space-y-4">
                        <?php if(!empty($transfer_partners) && is_array($transfer_partners)): 
                            foreach($transfer_partners as $partner): ?>
                            <div class="flex items-center gap-4 bg-funna-cream/50 p-4 rounded-2xl border border-funna-teal/5 group hover:bg-funna-teal transition-all duration-300">
                                <div class="w-12 h-12 bg-white rounded-xl flex items-center justify-center text-funna-navy font-black text-xs shadow-sm group-hover:scale-110 transition-transform">
                                    <?php echo strtoupper(substr($partner, 0, 2)); ?>
                                </div>
                                <div>
                                    <p class="font-black text-funna-navy group-hover:text-white transition-colors"><?php echo $partner; ?></p>
                                    <p class="text-[10px] text-funna-teal group-hover:text-white/80 uppercase font-black tracking-widest">1:1 Transfer</p>
                                </div>
                            </div>
                        <?php endforeach; 
                        else: ?>
                            <p class="text-gray-400 italic text-sm">Check specific hotel/airline cards below for partner details.</p>
                        <?php endif; ?>
                    </div>
                </div>

                <div class="bg-funna-teal rounded-[2.5rem] p-10 text-white shadow-2xl reveal">
                    <h4 class="font-black text-xl mb-6 font-heading leading-tight text-funna-navy">Maximize Your Escape</h4>
                    <p class="text-white/80 text-sm mb-8 leading-relaxed">The right card turns daily spend into your next <?php echo $dest_title; ?> adventure.</p>
                    <a href="#" class="block text-center bg-funna-navy text-white py-4 rounded-full font-black text-xs tracking-brand hover:bg-funna-red transition-all shadow-lg">View Card Offers</a>
                </div>

            </div>
        </div>
    </div>

    <div class="space-y-40 pb-40 overflow-hidden">
        <?php render_destination_carousel('flight_routes', 'Airlines & Routes', 'The most efficient ways to arrive on points.', $dest_title); ?>
        <?php render_destination_carousel('accommodations', 'Luxury Stays', 'Where to maximize your points and elite status.', $dest_title); ?>
        <?php render_destination_carousel('activities', 'Must-Do Activities', 'Experiences that make this trip unforgettable.', $dest_title); ?>
        <?php render_destination_carousel('dining', 'Local Flavors', 'Curated dining for the premium traveler.', $dest_title); ?>
    </div>
</article>

<?php endwhile; endif; ?>

<?php get_footer(); ?>