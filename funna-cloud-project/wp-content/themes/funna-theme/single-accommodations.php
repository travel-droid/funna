<?php get_header(); ?>

<?php if ( have_posts() ) : while ( have_posts() ) : the_post(); 
    // Fetching accommodation metadata
    $hero_url     = funna_image_or_fallback(
        get_post_meta(get_the_ID(), 'hero_image_url', true),
        'https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=1600&q=80'
    );
    $city         = get_post_meta(get_the_ID(), 'city', true);
    $loyalty      = funna_format_slug(get_post_meta(get_the_ID(), 'loyalty_program_slug', true));
    $tier         = get_post_meta(get_the_ID(), 'category_tier', true);
    $points_low   = get_post_meta(get_the_ID(), 'points_cost_low', true);
    $points_high  = get_post_meta(get_the_ID(), 'points_cost_high', true);
    $perks        = get_post_meta(get_the_ID(), 'elite_status_perks', true);
    $vibe         = get_post_meta(get_the_ID(), 'content_intro_vibe', true);
    
    // Boolean amenities for icon-based display
    $has_lounge   = funna_meta_bool(get_the_ID(), 'has_club_lounge');
    $has_spa      = funna_meta_bool(get_the_ID(), 'has_dedicated_spa');
    $waives_fees  = funna_meta_bool(get_the_ID(), 'waives_resort_fees_on_award');
?>

<article>
    <section class="relative min-h-[60vh] md:min-h-[75vh] flex items-end pt-40 md:pt-44 pb-16 px-6 lg:px-8 bg-funna-navy overflow-hidden">
        <div class="absolute inset-0 z-0">
            <img src="<?php echo $hero_url; ?>" 
                 alt="<?php the_title(); ?>" 
                 class="w-full h-full object-cover opacity-80">
            <div class="absolute inset-0 bg-gradient-to-t from-funna-navy via-funna-navy/40 to-transparent"></div>
        </div>

        <div class="relative z-10 max-w-7xl mx-auto w-full">
            <div class="max-w-4xl">
                <span class="inline-block text-funna-teal font-black uppercase tracking-[0.2em] text-xs mb-4">
                    Category <?php echo $tier; ?> &bull; <?php echo $loyalty; ?>
                </span>
                
                <h1 class="text-5xl md:text-8xl font-black text-white mb-8 leading-tight drop-shadow-md font-heading">
                    <?php the_title(); ?>
                </h1>

                <div class="flex flex-wrap gap-4 md:gap-8 text-sm md:text-base font-bold text-white/90">
                    <span class="flex items-center gap-2 bg-white/10 backdrop-blur-md px-4 py-2 rounded-full border border-white/20">
                        <i data-lucide="map-pin" class="w-5 h-5 text-funna-red"></i> 
                        <?php echo $city; ?>
                    </span>
                    <span class="flex items-center gap-2 bg-white/10 backdrop-blur-md px-4 py-2 rounded-full border border-white/20">
                        <i data-lucide="star" class="w-5 h-5 text-funna-teal"></i> 
                        <?php echo $loyalty; ?> Reward
                    </span>
                </div>
            </div>
        </div>
        <?php funna_render_photo_credit(get_the_ID()); ?>
    </section>

    <div class="max-w-4xl mx-auto px-6 py-20">
        
        <div class="prose prose-xl max-w-none mb-20 wp-content">
            <h2 class="text-4xl font-black text-funna-navy border-b-4 border-funna-teal inline-block mb-8 font-heading">
                The Property Vibe
            </h2>
            <p class="text-gray-600 text-xl leading-relaxed italic border-l-4 border-funna-teal/30 pl-8">
                <?php echo $vibe; ?>
            </p>
        </div>

        <div class="bg-funna-teal/10 border-l-[12px] border-funna-navy rounded-r-3xl p-10 md:p-14 mb-20 shadow-sm relative overflow-hidden">
            <div class="absolute right-6 top-6 opacity-10">
                <i data-lucide="credit-card" class="w-32 h-32 text-funna-navy"></i>
            </div>
            
            <div class="relative z-10">
                <h3 class="text-3xl font-black text-funna-navy mb-6 flex items-center gap-3 font-heading">
                    <i data-lucide="zap" class="text-funna-teal"></i> 
                    Points & Redemptions
                </h3>
                <div class="grid grid-cols-1 md:grid-cols-2 gap-8 text-gray-700">
                    <div class="bg-white/50 p-6 rounded-2xl border border-funna-teal/20">
                        <p class="text-xs uppercase tracking-widest font-black text-gray-400 mb-1">Standard Room Rate</p>
                        <p class="text-2xl font-black text-funna-navy"><?php echo $points_low; ?> - <?php echo $points_high; ?> <span class="text-sm font-bold text-gray-500 uppercase">Points</span></p>
                    </div>
                    <?php if($waives_fees): ?>
                    <div class="flex items-center gap-4 p-6">
                        <i data-lucide="check-circle" class="text-funna-teal w-8 h-8"></i>
                        <p class="font-bold text-funna-navy">Resort Fees Waived on Award Stays</p>
                    </div>
                    <?php endif; ?>
                </div>
            </div>
        </div>

        <div class="bg-white border-2 border-funna-navy rounded-[2.5rem] p-10 md:p-12 shadow-xl shadow-funna-navy/5 relative">
            <div class="absolute -top-6 left-10 bg-funna-red text-white px-6 py-2 rounded-full text-sm font-black uppercase tracking-widest">
                Elite Member Benefits
            </div>
            
            <h3 class="text-2xl font-black text-funna-navy mb-8 mt-4 flex items-center gap-3 font-heading">
                <i data-lucide="shield-check" class="text-funna-red w-7 h-7"></i>
                What to Expect with Status
            </h3>
            
            <div class="bg-funna-cream/50 rounded-2xl p-8 mb-8 text-gray-700 leading-relaxed border border-funna-teal/10">
                <?php echo $perks; ?>
            </div>

            <div class="grid grid-cols-2 md:grid-cols-3 gap-6 pt-4">
                <?php if($has_lounge): ?>
                <div class="flex items-center gap-3 text-sm font-bold text-funna-navy">
                    <i data-lucide="coffee" class="text-funna-teal w-5 h-5"></i> Club Lounge
                </div>
                <?php endif; ?>
                <?php if($has_spa): ?>
                <div class="flex items-center gap-3 text-sm font-bold text-funna-navy">
                    <i data-lucide="flower-2" class="text-funna-teal w-5 h-5"></i> Full Spa
                </div>
                <?php endif; ?>
                <div class="flex items-center gap-3 text-sm font-bold text-funna-navy">
                    <i data-lucide="utensils" class="text-funna-teal w-5 h-5"></i> Property Dining
                </div>
            </div>
        </div>

    </div>
</article>

<?php endwhile; endif; ?>

<?php get_footer(); ?>