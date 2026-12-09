<?php
/**
 * Visual 12-Month "When to Visit & Points Seasonality" Strip (Jan–Dec)
 * Rendered on single-destinations.php right above the #1–#N Ranked Points Stays section.
 *
 * Args:
 * - dest_id (int)
 * - top_redemptions (array)
 */
$dest_id         = isset( $args['dest_id'] ) ? (int) $args['dest_id'] : get_the_ID();
$top_redemptions = isset( $args['top_redemptions'] ) && is_array( $args['top_redemptions'] ) ? $args['top_redemptions'] : array();

if ( ! function_exists( 'funna_get_destination_seasonality_profile' ) ) {
    return;
}

$profile = funna_get_destination_seasonality_profile( $dest_id, $top_redemptions );
if ( empty( $profile['months'] ) || ! is_array( $profile['months'] ) ) {
    return;
}
?>
<section id="destination-seasonality"
         class="max-w-7xl mx-auto px-6 lg:px-10 mb-8 reveal"
         aria-labelledby="funna-seasonality-heading">
    <div class="bg-funna-cream/75 border border-funna-navy/10 rounded-2xl p-5 md:p-7 shadow-sm space-y-4">

        <!-- Header + Color Legend -->
        <div class="flex flex-col lg:flex-row lg:items-end justify-between gap-3">
            <div>
                <span class="eyebrow !mb-0.5">Award Timing &amp; Climate</span>
                <h2 id="funna-seasonality-heading" class="text-2xl md:text-3xl font-black text-funna-navy font-heading leading-tight">
                    When to Visit <?php echo esc_html( $profile['dest_name'] ); ?> &amp; Points Seasonality
                </h2>
            </div>

            <!-- 3-Tier Visual Legend -->
            <div class="flex flex-wrap items-center gap-2 text-[11px] font-black">
                <span class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-funna-teal text-white shadow-xs">
                    <span class="w-1.5 h-1.5 rounded-full bg-white"></span>
                    <span>Sweet Spot</span>
                </span>
                <span class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-funna-navy text-white shadow-xs">
                    <span class="w-1.5 h-1.5 rounded-full bg-funna-teal"></span>
                    <span>Peak Award (Book 9–11m Out)</span>
                </span>
                <span class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white border border-funna-navy/15 text-funna-navy">
                    <span class="w-1.5 h-1.5 rounded-full bg-funna-navy/40"></span>
                    <span>Off-Peak Value</span>
                </span>
            </div>
        </div>

        <!-- 1-Line Concierge Timing Tip -->
        <div class="bg-white rounded-xl border border-funna-teal/30 px-4 py-3 flex items-start sm:items-center gap-2.5 shadow-xs">
            <i data-lucide="sparkles" class="w-4 h-4 text-funna-teal shrink-0 mt-0.5 sm:mt-0"></i>
            <p class="text-xs sm:text-sm text-funna-navy leading-snug">
                <strong class="font-black uppercase tracking-wider text-[11px] text-funna-red mr-1.5">Concierge Timing Tip:</strong>
                <span class="font-semibold"><?php echo esc_html( $profile['concierge_tip'] ); ?></span>
            </p>
        </div>

        <!-- 12-Column Desktop Strip / Horizontal Scroll-Snap Pills on Mobile (0 Page Overflow) -->
        <div class="flex gap-2 overflow-x-auto pb-1.5 snap-x snap-mandatory scrollbar-hide md:grid md:grid-cols-12 md:gap-2 md:overflow-visible md:pb-0"
             role="list"
             aria-label="12-month climate and points seasonality breakdown">
            <?php foreach ( $profile['months'] as $m ) :
                $tier = $m['tier'];
                if ( $tier === 'sweet' ) {
                    $box_cls  = 'bg-funna-teal text-white border border-funna-teal shadow-sm';
                    $sub_cls  = 'text-white/95';
                    $icon_cls = 'text-white';
                } elseif ( $tier === 'peak' ) {
                    $box_cls  = 'bg-funna-navy text-white border border-funna-navy shadow-sm';
                    $sub_cls  = 'text-funna-teal';
                    $icon_cls = 'text-funna-teal';
                } else {
                    $box_cls  = 'bg-white border border-funna-navy/15 text-funna-navy';
                    $sub_cls  = 'text-funna-navy/60';
                    $icon_cls = 'text-funna-navy/70';
                }
            ?>
                <div role="listitem"
                     title="<?php echo esc_attr( $m['name'] . ': ' . $m['tier_label'] ); ?>"
                     class="snap-start shrink-0 w-[76px] md:w-auto rounded-xl px-2 py-2.5 flex flex-col items-center justify-between text-center relative transition-transform hover:-translate-y-0.5 <?php echo esc_attr( $box_cls ); ?>">

                    <?php if ( $tier === 'sweet' ) : ?>
                        <span class="absolute top-1.5 right-1.5 w-1.5 h-1.5 rounded-full bg-white" aria-hidden="true"></span>
                    <?php endif; ?>

                    <span class="text-xs font-black uppercase tracking-wider leading-none">
                        <?php echo esc_html( $m['abbr'] ); ?>
                    </span>

                    <i data-lucide="<?php echo esc_attr( $m['icon'] ); ?>" class="w-4 h-4 my-1.5 <?php echo esc_attr( $icon_cls ); ?>"></i>

                    <span class="text-[9px] font-extrabold uppercase tracking-tight leading-tight <?php echo esc_attr( $sub_cls ); ?>">
                        <?php echo esc_html( $tier === 'sweet' ? 'Sweet Spot' : ( $tier === 'peak' ? 'Peak' : 'Off-Peak' ) ); ?>
                    </span>
                </div>
            <?php endforeach; ?>
        </div>

    </div>
</section>
