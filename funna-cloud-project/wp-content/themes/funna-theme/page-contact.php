<?php
/**
 * Template Name: Contact Page
 */
get_header(); ?>

<main class="bg-funna-cream/30">
    <section class="relative min-h-[40vh] md:min-h-[46vh] flex items-end pt-28 md:pt-32 pb-10 md:pb-12 px-6 lg:px-10 bg-funna-navy overflow-hidden">
        <div class="absolute inset-0 z-0 pointer-events-none">
            <img <?php echo funna_responsive_image_attrs('https://images.unsplash.com/photo-1476514525535-07fb3b4ae5f1?auto=format&fit=crop&w=1800&q=80', 'hero'); ?>
                 alt="Alpine lake and mountains"
                 class="absolute inset-0 w-full h-full object-cover opacity-55">
            <div class="absolute inset-0 bg-gradient-to-t from-funna-navy via-funna-navy/50 to-transparent pointer-events-none"></div>
        </div>

        <div class="relative z-10 max-w-7xl mx-auto w-full reveal">
            <span class="eyebrow text-funna-teal">Editorial &amp; Partnerships</span>
            <h1 class="text-4xl sm:text-5xl md:text-6xl font-black text-white font-heading leading-tight mb-3">
                Connect with Fun-na Travel
            </h1>
            <p class="text-white/85 text-sm md:text-lg max-w-2xl">
                Questions about a points sweet spot, affiliate partnerships, or an editorial update? Reach our team directly.
            </p>
        </div>
    </section>

    <section class="max-w-5xl mx-auto px-6 py-10 md:py-12 space-y-6">
        <div class="bg-white rounded-2xl border border-gray-100 p-6 md:p-8 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-6 reveal">
            <div class="space-y-2">
                <span class="eyebrow">Official Contact Desk</span>
                <h2 class="text-2xl md:text-3xl font-black text-funna-navy font-heading">
                    Direct Email
                </h2>
                <p class="text-gray-500 text-sm md:text-base max-w-xl">
                    We read every note from readers, hotel and airline partners, and affiliate networks—typically responding within 1–2 business days.
                </p>
            </div>

            <a href="mailto:travel@fun-na.com"
               class="inline-flex items-center justify-center gap-2.5 bg-funna-red text-white px-7 py-3.5 rounded-full text-sm font-black tracking-wider hover:bg-funna-navy transition-all shadow-md shrink-0">
                <i data-lucide="mail" class="w-4 h-4"></i>
                travel@fun-na.com
            </a>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-3 gap-5">
            <div class="bg-white rounded-2xl border border-gray-100 p-6 shadow-sm reveal reveal-delay-1">
                <div class="w-10 h-10 rounded-xl bg-funna-cream flex items-center justify-center text-funna-navy mb-3">
                    <i data-lucide="credit-card" class="w-5 h-5 text-funna-red"></i>
                </div>
                <h3 class="text-lg font-black text-funna-navy font-heading mb-1.5">Card &amp; Affiliate Inquiries</h3>
                <p class="text-gray-500 text-xs md:text-sm leading-relaxed mb-3">
                    Issuer, network, and partner inquiries regarding travel rewards cards, booking links, and compliance disclosures.
                </p>
                <a href="mailto:travel@fun-na.com?subject=Affiliate%20%26%20Partnership%20Inquiry" class="text-xs font-black text-funna-teal hover:text-funna-red transition-colors">
                    travel@fun-na.com &rarr;
                </a>
            </div>

            <div class="bg-white rounded-2xl border border-gray-100 p-6 shadow-sm reveal reveal-delay-2">
                <div class="w-10 h-10 rounded-xl bg-funna-cream flex items-center justify-center text-funna-navy mb-3">
                    <i data-lucide="badge-check" class="w-5 h-5 text-funna-teal"></i>
                </div>
                <h3 class="text-lg font-black text-funna-navy font-heading mb-1.5">Points Data &amp; Editorial</h3>
                <p class="text-gray-500 text-xs md:text-sm leading-relaxed mb-3">
                    Spot an award chart change, resort fee update, or new transfer sweet spot? Send our analysts a quick heads-up.
                </p>
                <a href="mailto:travel@fun-na.com?subject=Editorial%20Data%20Update" class="text-xs font-black text-funna-teal hover:text-funna-red transition-colors">
                    travel@fun-na.com &rarr;
                </a>
            </div>

            <div class="bg-white rounded-2xl border border-gray-100 p-6 shadow-sm reveal reveal-delay-3">
                <div class="w-10 h-10 rounded-xl bg-funna-cream flex items-center justify-center text-funna-navy mb-3">
                    <i data-lucide="compass" class="w-5 h-5 text-funna-navy"></i>
                </div>
                <h3 class="text-lg font-black text-funna-navy font-heading mb-1.5">Destination &amp; Brand Collabs</h3>
                <p class="text-gray-500 text-xs md:text-sm leading-relaxed mb-3">
                    Tourism boards, luxury properties, and family travel brands interested in independent editorial coverage.
                </p>
                <a href="mailto:travel@fun-na.com?subject=Destination%20Collaboration" class="text-xs font-black text-funna-teal hover:text-funna-red transition-colors">
                    travel@fun-na.com &rarr;
                </a>
            </div>
        </div>

        <div class="bg-funna-teal/10 border-l-8 border-funna-navy rounded-r-2xl p-6 shadow-sm reveal">
            <h3 class="text-lg font-black text-funna-navy font-heading mb-1.5 flex items-center gap-2">
                <i data-lucide="shield-check" class="w-5 h-5 text-funna-teal"></i>
                Editorial Independence &amp; Transparency
            </h3>
            <p class="text-gray-700 text-xs md:text-sm leading-relaxed">
                All points valuations, property reviews, and card strategy guides on Fun-na Travel are written independently by our editorial team. Review our full <a href="#footer-disclosure" class="font-bold text-funna-navy underline hover:text-funna-red">Advertiser Disclosure</a> below for details on how partner links support our work.
            </p>
        </div>
    </section>
</main>

<?php get_footer(); ?>
