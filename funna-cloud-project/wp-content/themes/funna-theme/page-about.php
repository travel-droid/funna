<?php 
/**
 * Template Name: About Page
 */
get_header(); ?>

<main class="bg-funna-cream/30">
    <section class="relative min-h-[46vh] md:min-h-[54vh] flex items-end pt-28 md:pt-32 pb-10 md:pb-12 px-6 lg:px-10 bg-funna-navy overflow-hidden">
        <div class="absolute inset-0 z-0 pointer-events-none">
            <img <?php echo funna_responsive_image_attrs('https://images.unsplash.com/photo-1483921020237-2ff51e8e4b22?auto=format&fit=crop&w=1600&q=80', 'hero'); ?>
                 alt="Snowy alpine mountains"
                 class="absolute inset-0 w-full h-full object-cover opacity-50">
            <div class="absolute inset-0 bg-gradient-to-t from-funna-navy via-funna-navy/40 to-transparent pointer-events-none"></div>
        </div>
        <div class="relative z-10 max-w-7xl mx-auto w-full reveal">
            <span class="eyebrow text-funna-teal">Our Story</span>
            <h1 class="text-4xl sm:text-5xl md:text-6xl font-black text-white font-heading leading-tight max-w-3xl">
                The Heart of Fun-na.
            </h1>
        </div>
    </section>

    <section class="max-w-5xl mx-auto px-6 py-10 md:py-12 space-y-8">
        <div class="bg-white rounded-2xl border border-gray-100 p-6 md:p-8 shadow-sm reveal">
            <h2 class="text-2xl md:text-3xl font-black text-funna-navy border-b-2 border-funna-teal inline-block pb-1 mb-5 font-heading">
                The Inspiration
            </h2>
            <div class="text-gray-600 text-base md:text-lg leading-relaxed font-medium space-y-4">
                <p>Every great journey is fueled by a little inspiration. Ours began with a two-year-old girl who had her own special way of experiencing and describing the world. To her, fun wasn’t just a word—it was an exclamation. She pronounced it <span class="text-funna-navy font-black italic">"fun-na,"</span> always placing a joyful, heavy emphasis on the "na."</p>

                <p>Tragically, she passed away unexpectedly at just two years old. But the week before she left us, our family shared the most beautiful, perfect week together in <span class="text-funna-teal font-black">Vail, Colorado</span>. From playing in the snow to skiing with my son, we spent every single minute soaking in the joy of being together. That entire week was, in her own words, truly fun-na.</p>

                <p class="text-xl md:text-2xl font-black text-funna-navy font-heading italic border-l-4 border-funna-red pl-5 py-3 bg-funna-cream/50 rounded-r-xl">
                    "That time together is etched into our hearts forever. It stands as a powerful reminder of how incredibly much our memories mean, and how fast the moments go."
                </p>
            </div>
        </div>

        <div class="bg-funna-teal/10 border-l-8 border-funna-navy rounded-r-2xl p-6 md:p-8 shadow-sm relative overflow-hidden reveal">
            <div class="absolute right-6 top-6 opacity-5">
                <i data-lucide="heart" class="w-36 h-36 text-funna-navy"></i>
            </div>

            <div class="relative z-10 max-w-3xl">
                <span class="eyebrow text-funna-navy mb-2">Our Purpose</span>
                <h3 class="text-2xl md:text-3xl font-black text-funna-navy mb-4 font-heading">Our Mission</h3>
                <div class="text-base md:text-lg text-gray-700 leading-relaxed space-y-3 font-semibold">
                    <p>We know firsthand that the time you spend with the people you love is your most precious asset. Our mission at Fun-na is to help you <span class="text-funna-red underline decoration-2 underline-offset-4">unlock those types of forever memories.</span></p>
                    <p>We built this platform to take the friction out of travel so you can focus on the joy of the journey—connecting you with incredible destinations and making it effortlessly easy to plan the perfect adventure.</p>
                </div>
            </div>
        </div>
    </section>

    <section class="max-w-5xl mx-auto px-6 pb-12">
        <div class="grid grid-cols-1 md:grid-cols-12 gap-6 items-center bg-white rounded-2xl border border-gray-100 p-6 md:p-8 shadow-sm">
            <div class="md:col-span-7 reveal">
                <p class="text-lg md:text-xl text-gray-600 leading-relaxed font-medium mb-5">
                    When the logistics are seamless, you can focus entirely on what truly matters: <span class="text-funna-navy font-black">being present</span>, connecting with your loved ones, and making every moment <span class="italic font-black text-funna-teal uppercase tracking-brand">fun-na</span>.
                </p>
                <a href="/destinations" class="inline-flex items-center justify-center bg-funna-red text-white px-6 py-3 rounded-full text-xs font-black tracking-brand hover:bg-funna-navy transition-all shadow-md active:scale-95 group">
                    Let’s find your next adventure
                    <i data-lucide="arrow-right" class="w-4 h-4 ml-2 group-hover:translate-x-1 transition-transform"></i>
                </a>
            </div>

            <div class="md:col-span-5 relative h-64 rounded-xl overflow-hidden shadow-md reveal reveal-delay-2">
                 <img <?php echo funna_responsive_image_attrs('https://images.unsplash.com/photo-1476514525535-07fb3b4ae5f1?auto=format&fit=crop&w=1000&q=80', 'card'); ?>
                      alt="Scenic mountain lake"
                      class="w-full h-full object-cover">
                 <div class="absolute inset-0 bg-funna-navy/15 mix-blend-multiply"></div>
            </div>
        </div>
    </section>
</main>

<?php get_footer(); ?>
