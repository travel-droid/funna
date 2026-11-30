<footer class="bg-white border-t border-gray-100 pt-24 pb-12">
    <div class="max-w-7xl mx-auto px-6 lg:px-8">
        
        <div class="grid grid-cols-1 md:grid-cols-12 gap-16 mb-20">
            
            <div class="md:col-span-4 space-y-8">
                <a href="<?php echo home_url(); ?>">
                    <img src="<?php echo get_template_directory_uri(); ?>/images/fun-na logo.png" 
                         alt="Fun-na Travel" class="h-12 w-auto brightness-100">
                </a>
                <p class="text-gray-500 text-lg leading-relaxed max-w-sm">
                    Navigating the world of premium travel through points strategy, luxury redemptions, and local discovery.
                </p>
                <div class="flex gap-4">
                    <a href="#" class="w-10 h-10 bg-funna-cream flex items-center justify-center rounded-full text-funna-navy hover:bg-funna-red hover:text-white transition-all">
                        <i data-lucide="instagram" class="w-5 h-5"></i>
                    </a>
                    <a href="#" class="w-10 h-10 bg-funna-cream flex items-center justify-center rounded-full text-funna-navy hover:bg-funna-red hover:text-white transition-all">
                        <i data-lucide="twitter" class="w-5 h-5"></i>
                    </a>
                </div>
            </div>

            <div class="md:col-span-2 space-y-6">
                <h4 class="text-xs font-black uppercase tracking-[0.2em] text-funna-navy">Explore</h4>
                <ul class="space-y-4 text-sm font-bold text-gray-500 uppercase tracking-widest">
                    <li><a href="/destinations" class="hover:text-funna-teal transition-colors">Destinations</a></li>
                    <li><a href="/accommodations" class="hover:text-funna-teal transition-colors">Dining & Stays</a></li>
                    <li><a href="/activities" class="hover:text-funna-teal transition-colors">Activities</a></li>
                </ul>
            </div>

            <div class="md:col-span-3 space-y-6">
                <h4 class="text-xs font-black uppercase tracking-[0.2em] text-funna-navy">Points Strategy</h4>
                <ul class="space-y-4 text-sm font-bold text-gray-500 uppercase tracking-widest">
                    <li><a href="#" class="hover:text-funna-red transition-colors">Transfer Partners</a></li>
                    <li><a href="#" class="hover:text-funna-red transition-colors">Credit Card Offers</a></li>
                    <li><a href="#" class="hover:text-funna-red transition-colors">Elite Status Perks</a></li>
                </ul>
            </div>

            <div class="md:col-span-3 space-y-6">
                <h4 class="text-xs font-black uppercase tracking-[0.2em] text-funna-navy">Join the Club</h4>
                <p class="text-sm text-gray-500">Get points-strategy alerts and destination guides twice a month.</p>
                <form class="relative group">
                    <input type="email" placeholder="Email Address" 
                           class="w-full bg-funna-cream border-none rounded-full px-6 py-4 text-sm focus:ring-2 focus:ring-funna-teal transition-all">
                    <button class="absolute right-2 top-2 bg-funna-navy text-white px-4 py-2 rounded-full text-xs font-bold hover:bg-funna-red transition-colors">
                        Join
                    </button>
                </form>
            </div>

        </div>

        <div id="footer-disclosure" class="mb-12 p-8 md:p-12 bg-funna-cream/40 rounded-[2.5rem] border border-gray-100 reveal">
            <div class="max-w-5xl">
                <h5 class="text-[10px] font-black uppercase tracking-[0.2em] text-funna-navy mb-6 flex items-center gap-2">
                    <i data-lucide="info" class="w-4 h-4 text-funna-teal"></i>
                    Advertiser Disclosure
                </h5>
                <div class="space-y-6 text-xs text-gray-500 leading-relaxed italic">
                    <p>
                        Fun-na Travel believes that strategic travel—whether through points, curated stays, or local discovery—has the power to transform lives by opening doors to experiences that might otherwise be out of reach. To support our mission of providing high-quality guides and independent analysis, we participate in various affiliate marketing programs.
                    </p>
                    <p>
                        This means we may earn compensation when you click on links to <strong>credit cards, travel activities, booking platforms (including Booking.com), and recommended gear or products</strong>, or when an account is opened with our partners. This compensation may impact how or where these products appear on our site, including the order in which they are listed. 
                    </p>
                    <p>
                        While we strive to feature the best options, our site does not cover every credit card, travel service, or product available on the market. All analysis and reviews are created and maintained by our editorial team and are not influenced, reviewed, or endorsed by any bank, partner, or third party prior to or after publication. Your support through these links helps keep our content free for all travelers.
                    </p>
                </div>
            </div>
        </div>

        <div class="border-t border-gray-100 pt-10 flex flex-col md:flex-row justify-between items-center gap-6">
            <p class="text-xs text-gray-400 font-bold tracking-brand">
                &copy; <?php echo date('Y'); ?> Fun-na Travel. All rights reserved.
            </p>
            <div class="flex gap-8 text-[10px] text-gray-400 font-black uppercase tracking-[0.2em]">
                <a href="#" class="hover:text-funna-navy transition-colors">Privacy Policy</a>
                <a href="#" class="hover:text-funna-navy transition-colors">Terms of Service</a>
                <a href="#" class="hover:text-funna-navy transition-colors">Advertising Policy</a>
            </div>
        </div>

    </div>
</footer>

<?php wp_footer(); ?>
<script>
    // Ensure Lucide icons render globally
    lucide.createIcons();
</script>
</body>
</html>