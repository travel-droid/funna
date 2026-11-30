<?php get_header(); ?>

<?php
$dining_fallback = 'https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=1000&q=80';
?>

<main class="max-w-7xl mx-auto px-6 sm:px-8 lg:px-12 py-32">

    <header class="mb-16 max-w-3xl reveal">
        <span class="eyebrow">Culinary Guide</span>
        <h1 class="text-5xl md:text-7xl font-black text-funna-navy mb-6 font-heading leading-tight">
            Curated Dining
        </h1>
        <p class="text-gray-500 text-xl leading-relaxed">
            Standout local tables, cliffside sunsets, and family-friendly favorites vetted for every itinerary.
        </p>
    </header>

    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-12">
        <?php
        $i = 1;
        if ( have_posts() ) : while ( have_posts() ) : the_post();
            $pid          = get_the_ID();
            $hero_url     = funna_image_or_fallback(get_post_meta($pid, 'hero_image_url', true), $dining_fallback);
            $price_tier   = get_post_meta($pid, 'price_tier', true);
            $vibe         = get_post_meta($pid, 'vibe', true);
            $location     = funna_format_slug(get_post_meta($pid, 'location_slug', true));
            $cuisines     = get_post_meta($pid, 'cuisine_type', true);
            $cuisine_text = (!empty($cuisines) && is_array($cuisines)) ? implode(' • ', array_slice($cuisines, 0, 2)) : 'Curated Kitchen';
            $badge_parts  = array_filter(array($price_tier, $cuisine_text));
            $badge_label  = !empty($badge_parts) ? implode(' • ', $badge_parts) : 'Verified Table';
            $delay_class  = 'reveal-delay-' . (($i % 3 == 0) ? 3 : ($i % 3));
        ?>
            <article class="group reveal <?php echo esc_attr($delay_class); ?> bg-white rounded-[2.5rem] shadow-sm border border-gray-100 overflow-hidden hover:shadow-2xl hover:shadow-funna-navy/10 hover:-translate-y-1.5 transition-all duration-500 flex flex-col">
                <div class="relative h-72 overflow-hidden bg-funna-navy">
                    <img src="<?php echo esc_url($hero_url); ?>"
                         class="w-full h-full object-cover group-hover:scale-110 transition-transform duration-700 ease-out"
                         alt="<?php echo esc_attr(get_the_title()); ?>">

                    <div class="absolute top-6 left-6 max-w-[calc(100%-3rem)] bg-funna-navy/85 backdrop-blur-md border border-white/20 px-4 py-2 rounded-full text-[10px] font-black text-white tracking-wider uppercase shadow-lg">
                        <span class="flex items-center gap-2">
                            <i data-lucide="utensils" class="w-3.5 h-3.5 text-funna-teal flex-shrink-0"></i>
                            <span class="truncate"><?php echo esc_html($badge_label); ?></span>
                        </span>
                    </div>
                </div>

                <div class="p-10 flex flex-col flex-grow">
                    <?php if (!empty($location)) : ?>
                        <p class="text-funna-teal font-black text-[10px] tracking-brand mb-3 flex items-center gap-2">
                            <i data-lucide="map-pin" class="w-3.5 h-3.5 text-funna-red flex-shrink-0"></i>
                            <?php echo esc_html($location); ?>
                        </p>
                    <?php endif; ?>

                    <h2 class="text-3xl font-black text-funna-navy mb-4 font-heading group-hover:text-funna-teal transition-colors duration-300">
                        <?php the_title(); ?>
                    </h2>

                    <?php if (!empty($vibe)) : ?>
                        <p class="text-gray-500 text-sm mb-8 line-clamp-2">
                            <?php echo esc_html($vibe); ?>
                        </p>
                    <?php endif; ?>

                    <div class="mt-auto">
                        <a href="<?php the_permalink(); ?>"
                           class="inline-flex items-center justify-center px-8 py-3.5 bg-funna-red text-white text-[10px] font-black tracking-brand rounded-full hover:bg-funna-navy transition-all transform hover:-translate-y-0.5 shadow-xl shadow-funna-red/20 active:scale-95">
                            View Restaurant
                            <i data-lucide="arrow-right" class="w-4 h-4 ml-2 group-hover:translate-x-1 transition-transform"></i>
                        </a>
                    </div>
                </div>
            </article>
        <?php $i++; endwhile; else : ?>
            <div class="col-span-full bg-white rounded-[2rem] p-12 text-center border border-gray-100 text-gray-500">
                No dining guides published yet.
            </div>
        <?php endif; ?>
    </div>
</main>

<?php get_footer(); ?>
