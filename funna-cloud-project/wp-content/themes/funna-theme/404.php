<?php get_header(); ?>

<main class="bg-funna-cream/40 min-h-[70vh] pt-32 pb-16 px-6 flex items-center">
    <div class="max-w-2xl mx-auto text-center bg-white rounded-2xl border border-funna-navy/10 p-8 md:p-12 shadow-sm reveal">
        <span class="eyebrow text-funna-red">404 &bull; Off the Map</span>
        <h1 class="text-3xl md:text-5xl font-black text-funna-navy font-heading mb-3">
            That Page Took a Detour
        </h1>
        <p class="text-gray-500 text-sm md:text-base leading-relaxed mb-6">
            We couldn&rsquo;t find the guide or route you were looking for. Explore our curated destinations or luxury points stays instead.
        </p>
        <div class="flex flex-wrap justify-center gap-3">
            <a href="<?php echo esc_url(home_url('/destinations/')); ?>"
               class="inline-flex items-center gap-2 bg-funna-red text-white px-6 py-3 rounded-full text-xs font-black tracking-brand hover:bg-funna-navy transition-colors shadow-sm">
                Explore Destinations
            </a>
            <a href="<?php echo esc_url(home_url('/accommodations/')); ?>"
               class="inline-flex items-center gap-2 bg-funna-navy text-white px-6 py-3 rounded-full text-xs font-black tracking-brand hover:bg-funna-teal transition-colors shadow-sm">
                Browse Points Stays
            </a>
        </div>
    </div>
</main>

<?php get_footer(); ?>
