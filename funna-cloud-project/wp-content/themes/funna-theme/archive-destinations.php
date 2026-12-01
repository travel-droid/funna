<?php get_header(); ?>

<main class="max-w-7xl mx-auto px-6 sm:px-8 lg:px-10 pt-24 md:pt-28 pb-12">

    <header class="mb-5 max-w-3xl reveal">
        <span class="eyebrow">The Collection</span>
        <h1 class="text-3xl md:text-5xl font-black text-funna-navy mb-2 font-heading leading-tight">
            Explore Destinations
        </h1>
        <p class="text-gray-500 text-sm md:text-base leading-relaxed">
            Curated points strategies and insider secrets for the world's most breathtaking spots.
        </p>
    </header>

    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5 md:gap-6">
        <?php
        $i = 1;
        if ( have_posts() ) : while ( have_posts() ) : the_post();
            $pid      = get_the_ID();
            $hero_url = funna_image_or_fallback(
                get_post_meta($pid, 'hero_image_url', true),
                'https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1000&q=80'
            );
            $weather = get_post_meta($pid, 'weather_vibe', true);
            if (empty($weather)) {
                $weather = 'Year-Round Escape';
            }
            $currency = get_post_meta($pid, 'currency_code', true);
            $vibe     = get_post_meta($pid, 'content_intro_vibe', true);
            $delay_class = 'reveal-delay-' . (($i % 3 == 0) ? 3 : ($i % 3));
        ?>
            <article class="group reveal <?php echo esc_attr($delay_class); ?> bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden hover:shadow-xl hover:shadow-funna-navy/10 hover:-translate-y-1 transition-all duration-300 flex flex-col">
                <div class="relative h-48 overflow-hidden bg-funna-navy">
                    <img src="<?php echo esc_url($hero_url); ?>"
                         class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500 ease-out"
                         alt="<?php echo esc_attr(get_the_title()); ?>">

                    <div class="absolute top-3.5 left-3.5 max-w-[calc(100%-1.75rem)] bg-funna-navy/85 backdrop-blur-md border border-white/20 px-3 py-1 rounded-full text-[10px] font-black text-white tracking-wider uppercase shadow-md">
                        <span class="flex items-center gap-1.5">
                            <i data-lucide="sun" class="w-3 h-3 text-funna-teal flex-shrink-0"></i>
                            <span class="truncate"><?php echo esc_html($weather); ?></span>
                        </span>
                    </div>
                </div>

                <div class="p-5 flex flex-col flex-grow">
                    <h2 class="text-xl md:text-2xl font-black text-funna-navy mb-2 font-heading leading-snug group-hover:text-funna-teal transition-colors">
                        <?php the_title(); ?>
                    </h2>

                    <?php if (!empty($vibe)) : ?>
                        <p class="text-gray-500 text-xs md:text-sm leading-relaxed line-clamp-2 mb-4">
                            <?php echo esc_html($vibe); ?>
                        </p>
                    <?php endif; ?>

                    <div class="mt-auto pt-3 border-t border-gray-100 flex items-center justify-between gap-3">
                        <?php if (!empty($currency)) : ?>
                            <span class="text-[10px] font-black uppercase tracking-wider text-funna-teal">
                                Currency &bull; <?php echo esc_html($currency); ?>
                            </span>
                        <?php else : ?>
                            <span></span>
                        <?php endif; ?>

                        <a href="<?php the_permalink(); ?>"
                           class="inline-flex items-center justify-center px-4 py-2 bg-funna-red text-white text-[10px] font-black tracking-brand rounded-full hover:bg-funna-navy transition-colors">
                            View Guide
                            <i data-lucide="arrow-right" class="w-3.5 h-3.5 ml-1.5 group-hover:translate-x-0.5 transition-transform"></i>
                        </a>
                    </div>
                </div>
            </article>
        <?php $i++; endwhile; endif; ?>
    </div>
</main>

<?php get_footer(); ?>
