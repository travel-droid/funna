<?php
/**
 * Global Command-Palette Instant Typeahead Search Modal
 * Rendered once in wp_footer above all z-index layers (including Leaflet maps).
 */
$popular_dests_q = new WP_Query(array(
    'post_type'      => 'destinations',
    'post_status'    => 'publish',
    'posts_per_page' => 6,
    'no_found_rows'  => true,
    'orderby'        => 'title',
    'order'          => 'ASC',
));
$popular_dests = array();
foreach ($popular_dests_q->posts as $dp) {
    $did   = (int) $dp->ID;
    $dname = trim((string) get_post_meta($did, 'destination_name', true));
    if ($dname === '') {
        $dname = trim(preg_replace('/\s*[:|–—].*$/u', '', html_entity_decode(wp_strip_all_tags(get_the_title($did)), ENT_QUOTES, 'UTF-8')));
    }
    $popular_dests[] = array(
        'name' => $dname,
        'url'  => get_permalink($did),
    );
}
?>
<style>
#funna-search-input::-webkit-search-cancel-button,
#funna-search-input::-webkit-search-decoration {
    -webkit-appearance: none;
    appearance: none;
    display: none;
}
</style>
<div id="funna-search-modal"
     data-nosnippet
     data-index-url="<?php echo esc_url(rest_url('funna/v1/search-index')); ?>"
     role="dialog"
     aria-modal="true"
     aria-label="Global site search"
     aria-hidden="true"
     class="fixed inset-0 z-[9999] hidden items-start justify-center pt-16 sm:pt-24 px-4 pb-6 bg-funna-navy/60 backdrop-blur-sm">

    <div data-search-dialog
         class="w-full max-w-2xl bg-white rounded-2xl shadow-2xl border border-funna-navy/10 overflow-hidden flex flex-col max-h-[82vh]">

        <!-- Top Input Bar -->
        <div class="flex items-center gap-3 px-4 sm:px-5 py-3.5 border-b border-funna-navy/10 bg-white">
            <i data-lucide="search" class="w-5 h-5 text-funna-teal shrink-0"></i>
            <label for="funna-search-input" class="sr-only">Search regions, countries, cities, hotels, credit cards, dining, and activities</label>
            <input id="funna-search-input"
                   type="search"
                   autocomplete="off"
                   spellcheck="false"
                   placeholder="Search countries (Japan, NZ), regions, cities, hotels, cards..."
                   class="w-full bg-transparent text-sm sm:text-base font-bold text-funna-navy placeholder:text-gray-400 placeholder:font-semibold focus:outline-none">

            <button type="button"
                    id="funna-search-clear"
                    aria-label="Clear search query"
                    class="hidden p-1 rounded-full text-gray-400 hover:text-funna-navy hover:bg-funna-cream transition-colors cursor-pointer shrink-0">
                <i data-lucide="x-circle" class="w-4 h-4"></i>
            </button>

            <button type="button"
                    data-search-close
                    aria-label="Close search"
                    class="px-2 py-1 text-[10px] font-black uppercase tracking-wider rounded-lg border border-funna-navy/15 bg-funna-cream text-funna-navy/75 hover:bg-funna-navy hover:text-white transition-colors cursor-pointer shrink-0">
                ESC
            </button>
        </div>

        <!-- Scrollable Body -->
        <div id="funna-search-body" class="overflow-y-auto p-4 sm:p-5 space-y-5">

            <!-- Empty-Query Default View -->
            <div id="funna-search-empty-query" class="space-y-4">
                <div>
                    <span class="block text-[10px] font-black uppercase tracking-[0.18em] text-funna-navy/55 mb-2">
                        Explore Regions &amp; Countries
                    </span>
                    <div class="flex flex-wrap gap-1.5">
                        <?php
                        $quick_geo_hubs = array(
                            array('label' => 'Asia',        'url' => home_url('/explore/asia/')),
                            array('label' => 'Japan',       'url' => home_url('/explore/asia/japan/')),
                            array('label' => 'Europe',      'url' => home_url('/explore/europe/')),
                            array('label' => 'New Zealand', 'url' => home_url('/explore/south-pacific/new-zealand/')),
                            array('label' => 'Hawaii',      'url' => home_url('/?s=Hawaii')),
                            array('label' => 'Mexico',      'url' => home_url('/explore/caribbean-latin-america/mexico/')),
                            array('label' => 'United Kingdom', 'url' => home_url('/explore/europe/united-kingdom/')),
                            array('label' => 'Canada',      'url' => home_url('/explore/north-america/canada/')),
                        );
                        foreach ($quick_geo_hubs as $qgh) : ?>
                            <a href="<?php echo esc_url($qgh['url']); ?>"
                               class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-funna-teal/15 border border-funna-teal/35 text-xs font-black text-funna-navy hover:bg-funna-navy hover:text-white transition-colors">
                                <i data-lucide="globe" class="w-3 h-3 text-funna-teal shrink-0"></i>
                                <?php echo esc_html($qgh['label']); ?>
                            </a>
                        <?php endforeach; ?>
                    </div>
                </div>

                <?php if (!empty($popular_dests)) : ?>
                    <div>
                        <span class="block text-[10px] font-black uppercase tracking-[0.18em] text-funna-navy/55 mb-2">
                            Popular Cities &amp; Islands
                        </span>
                        <div class="flex flex-wrap gap-1.5">
                            <?php foreach ($popular_dests as $pd) : ?>
                                <a href="<?php echo esc_url($pd['url']); ?>"
                                   class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-funna-cream border border-funna-navy/10 text-xs font-black text-funna-navy hover:border-funna-teal hover:text-funna-teal transition-colors">
                                    <i data-lucide="map-pin" class="w-3 h-3 text-funna-red shrink-0"></i>
                                    <?php echo esc_html($pd['name']); ?>
                                </a>
                            <?php endforeach; ?>
                        </div>
                    </div>
                <?php endif; ?>

                <div>
                    <span class="block text-[10px] font-black uppercase tracking-[0.18em] text-funna-navy/55 mb-2">
                        Try Instant Searches
                    </span>
                    <div class="flex flex-wrap gap-1.5">
                        <?php foreach (array('Japan', 'Europe', 'Hawaii', 'New Zealand', 'World of Hyatt', 'Chase Sapphire', 'Michelin') as $chip) : ?>
                            <button type="button"
                                    data-search-suggest="<?php echo esc_attr($chip); ?>"
                                    class="px-2.5 py-1 rounded-full text-[11px] font-bold bg-white border border-funna-navy/15 text-funna-navy/80 hover:border-funna-teal hover:text-funna-teal transition-colors cursor-pointer">
                                &ldquo;<?php echo esc_html($chip); ?>&rdquo;
                            </button>
                        <?php endforeach; ?>
                    </div>
                </div>

                <!-- Highlighted Points Finder & Credit Card Value Shortcuts -->
                <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                    <a href="<?php echo esc_url(home_url('/points-finder/')); ?>"
                       class="group flex items-center justify-between gap-3 p-3.5 rounded-2xl bg-funna-navy text-white hover:bg-funna-navy/95 transition-all shadow-sm">
                        <div class="flex items-center gap-2.5 min-w-0">
                            <div class="w-9 h-9 rounded-xl bg-white/10 flex items-center justify-center text-funna-teal shrink-0">
                                <i data-lucide="compass" class="w-4 h-4"></i>
                            </div>
                            <div class="min-w-0">
                                <p class="text-xs sm:text-sm font-black font-heading leading-snug text-white">
                                    Points Finder Tool &rarr;
                                </p>
                                <p class="text-[11px] text-white/75 truncate">
                                    Reverse-search 350+ stays by balance
                                </p>
                            </div>
                        </div>
                    </a>

                    <a href="<?php echo esc_url(home_url('/credit-cards/')); ?>"
                       class="group flex items-center justify-between gap-3 p-3.5 rounded-2xl bg-funna-cream border border-funna-navy/15 text-funna-navy hover:border-funna-red transition-all shadow-sm">
                        <div class="flex items-center gap-2.5 min-w-0">
                            <div class="w-9 h-9 rounded-xl bg-funna-red/10 flex items-center justify-center text-funna-red shrink-0">
                                <i data-lucide="credit-card" class="w-4 h-4"></i>
                            </div>
                            <div class="min-w-0">
                                <p class="text-xs sm:text-sm font-black font-heading leading-snug text-funna-navy group-hover:text-funna-red transition-colors">
                                    Best Credit Card Offers &rarr;
                                </p>
                                <p class="text-[11px] text-gray-500 truncate">
                                    Ranked by Year-1 value &amp; net fee
                                </p>
                            </div>
                        </div>
                    </a>
                </div>
            </div>

            <!-- Loading Indicator (only shown briefly if index hasn't arrived yet) -->
            <div id="funna-search-loading" class="hidden py-8 text-center text-xs font-bold text-funna-navy/60">
                Loading instant search index&hellip;
            </div>

            <!-- Live Grouped Results -->
            <div id="funna-search-results" role="listbox" aria-label="Search results" class="hidden space-y-4"></div>

            <!-- Zero-Results State -->
            <div id="funna-search-zero" class="hidden py-6 text-center space-y-3">
                <div class="w-11 h-11 mx-auto rounded-full bg-funna-cream flex items-center justify-center text-funna-navy">
                    <i data-lucide="search-x" class="w-5 h-5 text-funna-teal"></i>
                </div>
                <div>
                    <p class="text-base font-black text-funna-navy font-heading">
                        No matches found for &ldquo;<span id="funna-search-zero-term"></span>&rdquo;
                    </p>
                    <p class="text-xs text-gray-500 mt-1">
                        Try searching by city, hotel brand (Hyatt, Marriott, Hilton), cuisine, or &ldquo;Michelin&rdquo;.
                    </p>
                </div>
                <div class="flex flex-wrap items-center justify-center gap-2.5 pt-1">
                    <a href="<?php echo esc_url(home_url('/destinations/')); ?>"
                       class="px-4 py-2 rounded-full bg-funna-cream border border-funna-navy/15 text-funna-navy text-[10px] font-black tracking-brand hover:bg-funna-navy hover:text-white transition-colors">
                        Explore Destinations
                    </a>
                    <a href="<?php echo esc_url(home_url('/points-finder/')); ?>"
                       class="px-4 py-2 rounded-full bg-funna-red text-white text-[10px] font-black tracking-brand hover:bg-funna-navy transition-colors">
                        Try Points Finder &rarr;
                    </a>
                </div>
            </div>

        </div>

        <!-- Subtle Keyboard Hint & Live Match Count Footer -->
        <div class="flex items-center justify-between px-4 sm:px-5 py-2.5 bg-funna-cream/70 border-t border-funna-navy/10 text-[10px] font-bold text-funna-navy/60">
            <span class="hidden sm:inline"><kbd class="px-1.5 py-0.5 bg-white border border-funna-navy/15 rounded font-black">&uarr;&darr;</kbd> Navigate &nbsp;&bull;&nbsp; <kbd class="px-1.5 py-0.5 bg-white border border-funna-navy/15 rounded font-black">&crarr;</kbd> Open &nbsp;&bull;&nbsp; <kbd class="px-1.5 py-0.5 bg-white border border-funna-navy/15 rounded font-black">ESC</kbd> Close</span>
            <span class="sm:hidden text-funna-navy/55 uppercase tracking-wider font-black">Instant Search</span>
            <span id="funna-search-count" class="text-funna-navy/75 font-black"></span>
        </div>
    </div>
</div>
