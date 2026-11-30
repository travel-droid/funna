<?php get_header(); ?>

<main class="max-w-7xl mx-auto px-6 sm:px-8 lg:px-12 py-32">
    
    <header class="mb-16 max-w-3xl reveal">
        <span class="eyebrow">Experience More</span>
        <h1 class="text-5xl md:text-7xl font-black text-funna-navy mb-6 font-heading leading-tight">
            Things to Do
        </h1>
        <p class="text-gray-500 text-xl leading-relaxed">
            From hidden local gems to iconic bucket-list adventures, discover the best activities for your next journey.
        </p>
    </header>
    
    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-12">
        <?php $i = 1; if ( have_posts() ) : while ( have_posts() ) : the_post(); 
            $hero = funna_image_or_fallback(
                get_post_meta(get_the_ID(), 'hero_image_url', true),
                'https://images.unsplash.com/photo-1469474968028-56623f02e42e?auto=format&fit=crop&w=1000&q=80'
            );
            $intensity = get_post_meta(get_the_ID(), 'intensity_level', true);
            $intensity_label = !empty($intensity) ? $intensity . ' Intensity' : 'Verified Experience';
            $delay_class = 'reveal-delay-' . (($i % 3 == 0) ? 3 : ($i % 3));
        ?>
            <div class="group reveal <?php echo esc_attr($delay_class); ?> bg-white rounded-[2.5rem] shadow-sm border border-gray-100 overflow-hidden hover:shadow-2xl hover:shadow-funna-navy/10 hover:-translate-y-1.5 transition-all duration-500 flex flex-col">
                
                <div class="relative h-72 overflow-hidden bg-funna-navy">
                    <img src="<?php echo esc_url($hero); ?>" 
                         class="w-full h-full object-cover group-hover:scale-110 transition-transform duration-700 ease-out"
                         alt="<?php echo esc_attr(get_the_title()); ?>">
                    
                    <div class="absolute top-6 left-6 max-w-[calc(100%-3rem)] bg-funna-navy/85 backdrop-blur-md border border-white/20 px-4 py-2 rounded-full text-[10px] font-black text-white tracking-wider uppercase shadow-lg">
                        <span class="flex items-center gap-2">
                            <i data-lucide="zap" class="w-3.5 h-3.5 text-funna-teal flex-shrink-0"></i>
                            <span class="truncate"><?php echo esc_html($intensity_label); ?></span>
                        </span>
                    </div>
                </div>

                <div class="p-10 flex flex-col flex-grow">
                    <h2 class="text-3xl font-black text-funna-navy mb-8 font-heading group-hover:text-funna-teal transition-colors duration-300">
                        <?php the_title(); ?>
                    </h2>
                    
                    <div class="mt-auto">
                        <a href="<?php the_permalink(); ?>" 
                           class="inline-flex items-center justify-center px-8 py-3.5 bg-funna-red text-white text-[10px] font-black tracking-brand rounded-full hover:bg-funna-navy transition-all transform hover:-translate-y-1 shadow-xl shadow-funna-red/20 active:scale-95">
                            View Activity 
                            <i data-lucide="arrow-right" class="w-4 h-4 ml-2 group-hover:translate-x-1 transition-transform"></i>
                        </a>
                    </div>
                </div>
            </div>
        <?php $i++; endwhile; endif; ?>
    </div>
</main>

<?php get_footer(); ?>