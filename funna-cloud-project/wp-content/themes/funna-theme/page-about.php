<?php 
/**
 * Template Name: About Page
 */
get_header(); ?>

<main class="bg-funna-cream/30">
    <section class="relative min-h-[70vh] flex items-end pt-40 md:pt-44 pb-24 px-6 lg:px-8 bg-funna-navy overflow-hidden">
        <div class="absolute inset-0 z-0">
            <img src="https://images.unsplash.com/photo-1483921020237-2ff51e8e4b22" 
                 class="w-full h-full object-cover opacity-50">
            <div class="absolute inset-0 bg-gradient-to-t from-funna-navy via-funna-navy/40 to-transparent"></div>
        </div>
        <div class="relative z-10 max-w-7xl mx-auto w-full reveal">
            <span class="eyebrow text-funna-teal">Our Story</span>
            <h1 class="text-6xl md:text-9xl font-black text-white font-heading leading-tight max-w-4xl">
                The Heart <br> of Fun-na.
            </h1>
        </div>
    </section>

    <section class="max-w-4xl mx-auto px-6 py-32 space-y-16">
        <div class="reveal">
            <h2 class="text-4xl font-black text-funna-navy border-b-4 border-funna-teal inline-block mb-12 font-heading">
                The Inspiration
            </h2>
            <div class="prose prose-2xl text-gray-600 leading-relaxed font-medium space-y-8">
                <p>Every great journey is fueled by a little inspiration. Ours began with a two-year-old girl who had her own special way of experiencing and describing the world. To her, fun wasn’t just a word—it was an exclamation. She pronounced it <span class="text-funna-navy font-black italic">"fun-na,"</span> always placing a joyful, heavy emphasis on the "na."</p>
                
                <p>Tragically, she passed away unexpectedly at just two years old. But the week before she left us, our family shared the most beautiful, perfect week together in <span class="text-funna-teal font-black">Vail, Colorado</span>. From playing in the snow to skiing with my son, we spent every single minute soaking in the joy of being together. That entire week was, in her own words, truly fun-na.</p>
                
                <p class="text-3xl font-black text-funna-navy font-heading italic border-l-8 border-funna-red pl-8 py-4 bg-white/50 rounded-r-2xl shadow-sm">
                    "That time together is etched into our hearts forever. It stands as a powerful reminder of how incredibly much our memories mean, and how fast the moments go."
                </p>
            </div>
        </div>

        <div class="bg-funna-teal/10 border-l-[12px] border-funna-navy rounded-r-[3rem] p-10 md:p-20 shadow-sm relative overflow-hidden reveal">
            <div class="absolute right-10 top-10 opacity-5">
                <i data-lucide="heart" class="w-64 h-64 text-funna-navy"></i>
            </div>
            
            <div class="relative z-10 max-w-2xl">
                <span class="eyebrow text-funna-navy mb-4">Our Purpose</span>
                <h3 class="text-4xl md:text-5xl font-black text-funna-navy mb-8 font-heading">Our Mission</h3>
                <div class="text-xl md:text-2xl text-gray-700 leading-relaxed space-y-6 font-bold">
                    <p>We know firsthand that the time you spend with the people you love is your most precious asset. Our mission at Fun-na is to help you <span class="text-funna-red underline decoration-4 underline-offset-8">unlock those types of forever memories.</span></p>
                    
                    <p>We built this platform to take the friction out of travel so you can focus on the joy of the journey. We are here to connect you with incredible destinations, making it effortlessly easy to discover your next spot and plan out the perfect adventure.</p>
                </div>
            </div>
        </div>
    </section>

    <section class="max-w-7xl mx-auto px-6 pb-32">
        <div class="grid grid-cols-1 md:grid-cols-2 gap-16 items-center">
            <div class="reveal">
                <p class="text-2xl text-gray-600 leading-relaxed font-medium mb-8">
                    When the logistics are seamless, you can focus entirely on what truly matters: <span class="text-funna-navy font-black">being present</span>, connecting with your loved ones, and making every moment <span class="italic font-black text-funna-teal uppercase tracking-brand">fun-na</span>.
                </p>
                <a href="/destinations" class="inline-flex items-center justify-center bg-funna-red text-white px-10 py-5 rounded-full font-black tracking-brand hover:bg-funna-navy transition-all shadow-xl shadow-funna-red/20 active:scale-95 group">
                    Let’s find your next adventure
                    <i data-lucide="arrow-right" class="w-6 h-6 ml-3 group-hover:translate-x-2 transition-transform"></i>
                </a>
            </div>
            
            <div class="relative h-[500px] rounded-[3rem] overflow-hidden shadow-2xl reveal reveal-delay-2">
                 <img src="https://images.unsplash.com/photo-1476514525535-07fb3b4ae5f1?auto=format&fit=crop&w=1000&q=80" 
                      alt="Scenic mountain lake"
                      class="w-full h-full object-cover">
                 <div class="absolute inset-0 bg-funna-navy/20 mix-blend-multiply"></div>
            </div>
        </div>
    </section>
</main>

<?php get_footer(); ?>