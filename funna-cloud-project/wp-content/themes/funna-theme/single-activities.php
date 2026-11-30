<?php get_header(); ?>

<?php if ( have_posts() ) : while ( have_posts() ) : the_post(); 
    // Fetching activity metadata
    $hero_url  = funna_image_or_fallback(
        get_post_meta(get_the_ID(), 'hero_image_url', true),
        'https://images.unsplash.com/photo-1469474968028-56623f02e42e?auto=format&fit=crop&w=1600&q=80'
    );
    $duration  = get_post_meta(get_the_ID(), 'duration_hours', true);
    $cost      = get_post_meta(get_the_ID(), 'cash_cost_adult', true);
    $tips      = get_post_meta(get_the_ID(), 'insider_tips', true);
    $review    = get_post_meta(get_the_ID(), 'content_review', true);
    $intensity = get_post_meta(get_the_ID(), 'intensity_level', true); // From functions.php
?>

<article>
    <section class="relative min-h-[60vh] md:min-h-[75vh] flex items-end pt-40 md:pt-44 pb-16 px-6 lg:px-8 bg-funna-navy overflow-hidden">
        <div class="absolute inset-0 z-0">
            <img src="<?php echo $hero_url; ?>" 
                 alt="<?php the_title(); ?>" 
                 class="w-full h-full object-cover opacity-70">
            <div class="absolute inset-0 bg-gradient-to-t from-funna-navy via-funna-navy/20 to-transparent"></div>
        </div>

        <div class="relative z-10 max-w-7xl mx-auto w-full">
            <div class="max-w-4xl">
                <span class="inline-block text-funna-teal font-black uppercase tracking-[0.2em] text-xs mb-4">
                    <?php echo $intensity; ?> Intensity &bull; Activity Guide
                </span>
                
                <h1 class="text-5xl md:text-8xl font-black text-white mb-8 leading-tight drop-shadow-md font-heading">
                    <?php the_title(); ?>
                </h1>

                <div class="flex flex-wrap gap-4 md:gap-8 text-sm md:text-base font-bold text-white/90">
                    <span class="flex items-center gap-2 bg-white/10 backdrop-blur-md px-5 py-2.5 rounded-full border border-white/20">
                        <i data-lucide="clock" class="w-5 h-5 text-funna-teal"></i> 
                        <?php echo $duration; ?> Hours
                    </span>
                    <span class="flex items-center gap-2 bg-white/10 backdrop-blur-md px-5 py-2.5 rounded-full border border-white/20">
                        <i data-lucide="ticket" class="w-5 h-5 text-funna-teal"></i> 
                        From $<?php echo $cost; ?>
                    </span>
                    <span class="flex items-center gap-2 bg-white/10 backdrop-blur-md px-5 py-2.5 rounded-full border border-white/20">
                        <i data-lucide="award" class="w-5 h-5 text-funna-red"></i> 
                        Fun-na Verified
                    </span>
                </div>
            </div>
        </div>
        <?php funna_render_photo_credit(get_the_ID()); ?>
    </section>

    <div class="max-w-4xl mx-auto px-6 py-20">
        
        <div class="prose prose-xl max-w-none mb-20 wp-content">
            <h2 class="text-4xl font-black text-funna-navy border-b-4 border-funna-teal inline-block mb-8 font-heading">
                The Fun-na Review
            </h2>
            <div class="text-gray-600 text-xl leading-relaxed italic border-l-4 border-funna-teal/30 pl-8">
                <?php echo $review; ?>
            </div>
        </div>

        <div class="bg-funna-teal/10 border-l-[12px] border-funna-navy rounded-r-3xl p-10 md:p-14 mb-20 shadow-sm relative overflow-hidden">
            <div class="absolute right-6 top-6 opacity-10">
                <i data-lucide="lightbulb" class="w-32 h-32 text-funna-navy"></i>
            </div>
            
            <div class="relative z-10">
                <h3 class="text-3xl font-black text-funna-navy mb-6 flex items-center gap-3 font-heading">
                    <i data-lucide="sparkles" class="text-funna-teal"></i> 
                    Insider Secrets
                </h3>
                <div class="text-gray-700 text-lg leading-loose space-y-4">
                    <?php echo $tips; ?>
                </div>
            </div>
        </div>

        <div class="bg-white border border-gray-100 rounded-[2.5rem] p-10 md:p-12 shadow-xl shadow-funna-navy/5 text-center">
            <h3 class="text-2xl font-black text-funna-navy mb-4 font-heading">Ready for Adventure?</h3>
            <p class="text-gray-500 mb-8 max-w-lg mx-auto">This activity is high-demand. We recommend booking at least 48 hours in advance for the best rates.</p>
            <a href="#" class="inline-flex items-center justify-center bg-funna-red text-white px-10 py-4 rounded-full font-bold hover:bg-funna-navy transition-all shadow-lg hover:shadow-funna-red/20 active:scale-95">
                Check Availability 
                <i data-lucide="calendar-days" class="w-5 h-5 ml-2"></i>
            </a>
        </div>

    </div>
</article>

<?php endwhile; endif; ?>

<?php get_footer(); ?>