<?php
/**
 * Floating Bottom Compare Dock (100% client-side via localStorage `funna_compare_v1`).
 * Hidden on /compare/ itself and whenever 0 stays are queued.
 */
if ( function_exists( 'funna_is_compare' ) && funna_is_compare() ) {
    return;
}
?>
<div id="funna-compare-dock"
     data-nosnippet
     data-compare-base="<?php echo esc_url( home_url( '/compare/' ) ); ?>"
     role="region"
     aria-label="Hotel comparison tray"
     class="hidden fixed bottom-4 left-1/2 -translate-x-1/2 z-[9990] w-[calc(100%-1.5rem)] max-w-3xl bg-funna-navy text-white rounded-2xl shadow-2xl border border-white/15 px-4 py-3">

    <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div class="flex items-center gap-2 overflow-x-auto no-scrollbar min-w-0" id="funna-compare-dock-pills"></div>

        <div class="flex items-center justify-between sm:justify-end gap-2.5 shrink-0">
            <button type="button"
                    id="funna-compare-dock-clear"
                    class="text-[11px] font-bold text-white/65 hover:text-white transition-colors cursor-pointer px-2 py-1">
                Clear
            </button>
            <a id="funna-compare-dock-cta"
               href="<?php echo esc_url( home_url( '/compare/' ) ); ?>"
               class="inline-flex items-center gap-1.5 px-4 py-2 rounded-full bg-funna-teal text-funna-navy text-xs font-black uppercase tracking-wider hover:bg-white transition-colors shadow-md whitespace-nowrap">
                <span id="funna-compare-dock-cta-label">Compare Now (0)</span>
                <span aria-hidden="true">&rarr;</span>
            </a>
        </div>
    </div>
</div>
