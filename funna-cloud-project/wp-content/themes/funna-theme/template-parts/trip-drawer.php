<?php
/**
 * Slide-Out "My Trip" Saved Itinerary & Live Points/Cash Budget Drawer
 * 100% client-side persisted (localStorage) — rendered once in wp_footer above Leaflet panes.
 */
$trip_config = array(
    'hydrateUrl'      => rest_url( 'funna/v1/trip-hydrate' ),
    'pointsFinderUrl' => home_url( '/points-finder/' ),
    'destinationsUrl' => home_url( '/destinations/' ),
    'cards'           => function_exists( 'funna_get_active_cards_summary' ) ? funna_get_active_cards_summary() : array(),
);
$config_json = str_replace( '</', '<\/', wp_json_encode( $trip_config, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE ) );
?>
<script id="funna-trip-config" type="application/json"><?php echo $config_json; ?></script>

<div id="funna-trip-drawer"
     data-nosnippet
     role="dialog"
     aria-modal="true"
     aria-labelledby="funna-trip-title"
     aria-hidden="true"
     class="fixed inset-0 z-[9995] hidden">

    <!-- Backdrop -->
    <div id="funna-trip-backdrop"
         data-trip-close
         class="fixed inset-0 bg-funna-navy/55 backdrop-blur-sm opacity-0 transition-opacity duration-300 cursor-pointer"></div>

    <!-- Right Slide-Out Panel -->
    <div id="funna-trip-panel"
         class="relative z-10 ml-auto h-full w-full max-w-md bg-funna-cream shadow-2xl border-l border-funna-navy/10 flex flex-col transform translate-x-full transition-transform duration-300 ease-out">

        <!-- Drawer Header -->
        <div class="px-5 py-4 bg-white border-b border-funna-navy/10 flex items-center justify-between gap-3 shrink-0">
            <div>
                <span class="block text-[10px] font-black uppercase tracking-[0.2em] text-funna-teal leading-none mb-1">
                    Saved Itinerary
                </span>
                <div class="flex items-center gap-2">
                    <h2 id="funna-trip-title" class="text-xl sm:text-2xl font-black text-funna-navy font-heading leading-none">
                        My Trip
                    </h2>
                    <span id="funna-trip-subtitle"
                          class="px-2 py-0.5 rounded-full bg-funna-cream border border-funna-navy/10 text-[10px] font-black text-funna-navy/75 uppercase tracking-wider">
                        0 saved
                    </span>
                </div>
            </div>

            <button type="button"
                    id="funna-trip-close-btn"
                    data-trip-close
                    aria-label="Close My Trip drawer"
                    class="w-9 h-9 rounded-full bg-funna-cream border border-funna-navy/10 text-funna-navy hover:bg-funna-red hover:text-white hover:border-funna-red transition-colors flex items-center justify-center cursor-pointer shrink-0">
                <svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M18 6 6 18"/><path d="m6 6 12 12"/></svg>
            </button>
        </div>

        <!-- Status Toast / Banner (Shared trip loaded / Link Copied) -->
        <div id="funna-trip-banner"
             role="status"
             aria-live="polite"
             class="hidden px-5 py-2.5 bg-funna-teal text-funna-navy text-xs font-black tracking-wide flex items-center justify-between gap-2 shrink-0 border-b border-funna-navy/10">
            <span id="funna-trip-banner-text" class="inline-flex items-center gap-1.5"></span>
            <button type="button"
                    id="funna-trip-banner-dismiss"
                    aria-label="Dismiss message"
                    class="p-0.5 rounded hover:bg-funna-navy/10 cursor-pointer">
                <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18"/><path d="m6 6 12 12"/></svg>
            </button>
        </div>

        <!-- Destination Filter Tabs (shown automatically when items span 2+ cities) -->
        <div id="funna-trip-city-tabs"
             class="hidden px-5 py-2.5 bg-white/80 border-b border-funna-navy/10 flex items-center gap-1.5 overflow-x-auto no-scrollbar shrink-0"
             role="tablist"
             aria-label="Filter saved trip by destination"></div>

        <!-- Scrollable Body -->
        <div class="flex-1 overflow-y-auto p-4 sm:p-5 space-y-4">

            <!-- Empty State -->
            <div id="funna-trip-empty" class="bg-white rounded-2xl border border-funna-navy/10 p-6 text-center shadow-sm space-y-4 my-4">
                <div class="w-12 h-12 mx-auto rounded-full bg-funna-cream border border-funna-navy/10 flex items-center justify-center text-funna-red">
                    <svg class="w-6 h-6" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/></svg>
                </div>
                <div>
                    <h3 class="text-xl font-black text-funna-navy font-heading mb-1.5">
                        Build Your Dream Points Trip
                    </h3>
                    <p class="text-xs sm:text-sm text-gray-500 leading-relaxed">
                        Tap the heart icon on any hotel, curated restaurant, or activity across Fun-na Travel to calculate live points needed, out-of-pocket cash, and shareable itineraries.
                    </p>
                </div>
                <div class="flex flex-col sm:flex-row gap-2.5 pt-1">
                    <a href="<?php echo esc_url( home_url( '/destinations/' ) ); ?>"
                       class="flex-1 inline-flex items-center justify-center px-4 py-2.5 rounded-full bg-funna-cream border border-funna-navy/15 text-funna-navy text-[10px] font-black uppercase tracking-wider hover:bg-funna-navy hover:text-white transition-colors">
                        Explore Destinations
                    </a>
                    <a href="<?php echo esc_url( home_url( '/points-finder/' ) ); ?>"
                       class="flex-1 inline-flex items-center justify-center px-4 py-2.5 rounded-full bg-funna-red text-white text-[10px] font-black uppercase tracking-wider hover:bg-funna-navy transition-colors shadow-sm">
                        Points Finder &rarr;
                    </a>
                </div>
            </div>

            <!-- Populated Content -->
            <div id="funna-trip-content" class="hidden space-y-4">

                <!-- Live Trip Budget Summary Card -->
                <section class="bg-funna-navy text-white rounded-2xl p-4 sm:p-5 shadow-md border border-white/10 space-y-4" aria-label="Live trip budget summary">
                    <!-- Nights & Travelers Steppers -->
                    <div class="grid grid-cols-2 gap-2.5">
                        <div class="bg-white/10 rounded-xl px-3 py-2 border border-white/10 flex items-center justify-between gap-2">
                            <div>
                                <span class="block text-[9px] font-black uppercase tracking-wider text-white/65">Nights</span>
                                <span id="funna-trip-nights-val" class="text-sm font-black text-white">3</span>
                            </div>
                            <div class="flex items-center gap-1">
                                <button type="button" id="funna-trip-nights-dec" aria-label="Decrease nights"
                                        class="w-6 h-6 rounded-full bg-white/15 hover:bg-white hover:text-funna-navy text-white font-black text-xs flex items-center justify-center transition-colors cursor-pointer">&minus;</button>
                                <button type="button" id="funna-trip-nights-inc" aria-label="Increase nights"
                                        class="w-6 h-6 rounded-full bg-white/15 hover:bg-white hover:text-funna-navy text-white font-black text-xs flex items-center justify-center transition-colors cursor-pointer">+</button>
                            </div>
                        </div>

                        <div class="bg-white/10 rounded-xl px-3 py-2 border border-white/10 flex items-center justify-between gap-2">
                            <div>
                                <span class="block text-[9px] font-black uppercase tracking-wider text-white/65">Travelers</span>
                                <span id="funna-trip-guests-val" class="text-sm font-black text-white">2</span>
                            </div>
                            <div class="flex items-center gap-1">
                                <button type="button" id="funna-trip-guests-dec" aria-label="Decrease travelers"
                                        class="w-6 h-6 rounded-full bg-white/15 hover:bg-white hover:text-funna-navy text-white font-black text-xs flex items-center justify-center transition-colors cursor-pointer">&minus;</button>
                                <button type="button" id="funna-trip-guests-inc" aria-label="Increase travelers"
                                        class="w-6 h-6 rounded-full bg-white/15 hover:bg-white hover:text-funna-navy text-white font-black text-xs flex items-center justify-center transition-colors cursor-pointer">+</button>
                            </div>
                        </div>
                    </div>

                    <!-- Live Points & Cash Totals -->
                    <div class="grid grid-cols-2 gap-3 pt-1 border-t border-white/10">
                        <div>
                            <span class="block text-[9px] font-black uppercase tracking-wider text-funna-teal mb-0.5">
                                Est. Points Needed
                            </span>
                            <div id="funna-trip-pts-total" class="text-xl sm:text-2xl font-black text-white font-heading leading-tight">
                                0 pts
                            </div>
                            <div id="funna-trip-cash-saved" class="text-[11px] font-bold text-funna-teal mt-0.5 hidden"></div>
                        </div>

                        <div class="border-l border-white/10 pl-3">
                            <span class="block text-[9px] font-black uppercase tracking-wider text-white/70 mb-0.5">
                                Est. Out-of-Pocket
                            </span>
                            <div id="funna-trip-cash-total" class="text-xl sm:text-2xl font-black text-white font-heading leading-tight">
                                $0
                            </div>
                            <div class="text-[10px] font-semibold text-white/65 mt-0.5 leading-tight">
                                Cash stays, tickets &amp; dining
                            </div>
                        </div>
                    </div>
                </section>

                <!-- Grouped Saved Items -->
                <div id="funna-trip-groups" class="space-y-4"></div>

                <!-- Dynamic Smart Card Top-Up Box -->
                <div id="funna-trip-card-box" class="hidden"></div>

            </div>
        </div>

        <!-- Sticky Drawer Footer -->
        <div id="funna-trip-footer" class="hidden px-5 py-3.5 bg-white border-t border-funna-navy/10 space-y-2.5 shrink-0">
            <button type="button"
                    id="funna-trip-copy-link"
                    class="w-full inline-flex items-center justify-center gap-2 py-2.5 px-4 rounded-full bg-funna-red text-white text-[11px] font-black uppercase tracking-wider hover:bg-funna-navy transition-colors shadow-md cursor-pointer">
                <svg class="w-4 h-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
                <span id="funna-trip-copy-label">Copy Shareable Trip Link</span>
            </button>

            <div class="flex flex-wrap items-center justify-between gap-2 text-[11px] font-bold">
                <div class="flex flex-wrap items-center gap-3">
                    <a id="funna-trip-compare-link"
                       href="<?php echo esc_url( home_url( '/compare/' ) ); ?>"
                       class="hidden text-funna-teal hover:text-funna-navy transition-colors font-black">
                        Compare Stays &rarr;
                    </a>
                    <a href="<?php echo esc_url( home_url( '/points-finder/' ) ); ?>"
                       class="text-funna-navy hover:text-funna-teal transition-colors font-black">
                        Points Finder &rarr;
                    </a>
                </div>
                <button type="button"
                        id="funna-trip-clear"
                        class="text-gray-400 hover:text-funna-red transition-colors font-bold cursor-pointer">
                    Clear All
                </button>
            </div>
        </div>

    </div>
</div>
