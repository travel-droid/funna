<?php
/**
 * Best Partners to Use: Top 10 Points Redemptions Component
 *
 * Args:
 * - context ('destination' | 'global')
 * - dest_id (int, optional when context === 'destination')
 * - subject_name (string, optional destination short name)
 * - items (array, optional pre-resolved items from funna_resolve_top_redemptions)
 */
$context      = isset( $args['context'] ) ? (string) $args['context'] : 'global';
$dest_id      = isset( $args['dest_id'] ) ? (int) $args['dest_id'] : 0;
$subject_name = isset( $args['subject_name'] ) ? trim( (string) $args['subject_name'] ) : '';
$items        = ( isset( $args['items'] ) && is_array( $args['items'] ) )
    ? $args['items']
    : funna_resolve_top_redemptions( $context === 'destination' ? $dest_id : 0 );

if ( empty( $items ) ) {
    return;
}

$is_dest = ( $context === 'destination' );
$points_items_count   = 0;
$boutique_items_count = 0;
foreach ( $items as $_it ) {
    if ( ! empty( $_it['is_independent'] ) ) {
        $boutique_items_count++;
    } else {
        $points_items_count++;
    }
}

$eyebrow = $is_dest
    ? 'Best Partners to Use • Sweet-Spot Ranking'
    : 'Best Partners to Use • Hall of Fame';
if ( $is_dest && $subject_name !== '' ) {
    $heading = ( $points_items_count > 0 )
        ? "Top Points Redemptions in {$subject_name}"
        : "Curated Boutique Stays in {$subject_name}";
} else {
    $heading = 'Best Partners to Use: Top 10 Redemptions';
}
$subhead = $is_dest
    ? "Ranked #1–#{$points_items_count} by real cents-per-point value, transfer ratios, and waived resort fees" . ( $boutique_items_count > 0 ? ', followed by curated boutique cash & portal stays.' : '—filter by your points wallet and jump straight into any Stay guide.' )
    : "Our ten highest-conviction hotel award sweet spots across the globe—handpicked for outsized cents-per-point value, 1:1 transfer ratios, and waived resort fees.";

$all_tab_label = $is_dest
    ? ( $boutique_items_count > 0 ? 'All Stays (' . count( $items ) . ')' : 'All Top ' . count( $items ) )
    : 'All Top ' . count( $items );

$filter_tabs = array(
    array( 'code' => 'all',         'label' => $all_tab_label ),
    array( 'code' => 'chase',       'label' => 'Chase UR' ),
    array( 'code' => 'amex',        'label' => 'Amex MR' ),
    array( 'code' => 'bilt',        'label' => 'Bilt' ),
    array( 'code' => 'capital_one', 'label' => 'Capital One' ),
    array( 'code' => 'citi',        'label' => 'Citi ThankYou' ),
);

// Count matches per filter tab so we only show tabs with >= 1 match (or show count pill)
$tab_counts = array( 'all' => count( $items ) );
foreach ( array( 'chase', 'amex', 'bilt', 'capital_one', 'citi' ) as $ec ) {
    $c = 0;
    foreach ( $items as $it ) {
        if ( ! empty( $it['ecosystems'] ) && in_array( $ec, $it['ecosystems'], true ) ) {
            $c++;
        }
    }
    $tab_counts[ $ec ] = $c;
}
?>

<section id="best-redemptions"
         data-best-redemptions
         class="scroll-mt-24 <?php echo $is_dest ? 'max-w-7xl mx-auto px-6 lg:px-10 mb-10' : 'bg-white border-t border-gray-100 py-12 md:py-14'; ?> reveal"
         aria-labelledby="best-redemptions-heading">
    <div class="<?php echo $is_dest ? 'bg-white rounded-2xl border border-funna-navy/10 p-5 md:p-8 shadow-sm' : 'max-w-7xl mx-auto px-6 sm:px-8 lg:px-10'; ?>">

        <!-- Header & Points Finder Link -->
        <div class="flex flex-col lg:flex-row lg:items-end justify-between gap-4 mb-5">
            <div class="max-w-3xl">
                <span class="eyebrow !text-funna-red"><?php echo esc_html( $eyebrow ); ?></span>
                <h2 id="best-redemptions-heading" class="text-2xl md:text-4xl font-black text-funna-navy font-heading leading-tight mb-1.5">
                    <?php echo esc_html( $heading ); ?>
                </h2>
                <p class="text-gray-500 text-xs md:text-sm leading-relaxed font-medium">
                    <?php echo esc_html( $subhead ); ?>
                </p>
            </div>

            <a href="<?php echo esc_url( home_url( '/points-finder/' ) ); ?>"
               class="inline-flex items-center gap-2 self-start lg:self-auto px-4 py-2.5 rounded-full bg-funna-navy text-white text-[10px] font-black uppercase tracking-widest hover:bg-funna-red transition-colors shrink-0 shadow-sm">
                <i data-lucide="compass" class="w-3.5 h-3.5 text-funna-teal"></i>
                Custom Balance Search
                <i data-lucide="arrow-right" class="w-3.5 h-3.5"></i>
            </a>
        </div>

        <!-- Transfer Partner Filter Pills -->
        <div class="flex items-center gap-2 overflow-x-auto no-scrollbar pb-2 mb-6" role="group" aria-label="Filter Top 10 redemptions by transfer partner">
            <?php foreach ( $filter_tabs as $tab ) :
                $code  = $tab['code'];
                $cnt   = isset( $tab_counts[ $code ] ) ? (int) $tab_counts[ $code ] : 0;
                if ( $code !== 'all' && $cnt === 0 ) {
                    continue;
                }
                $is_active = ( $code === 'all' );
            ?>
                <button type="button"
                        data-redemption-tab="<?php echo esc_attr( $code ); ?>"
                        aria-pressed="<?php echo $is_active ? 'true' : 'false'; ?>"
                        class="px-3.5 py-1.5 rounded-full text-xs font-black border transition-all cursor-pointer shrink-0 inline-flex items-center gap-1.5 <?php echo $is_active ? 'bg-funna-red text-white border-funna-red shadow-sm shadow-funna-red/20' : 'bg-funna-cream text-funna-navy border-funna-navy/10 hover:border-funna-teal hover:text-funna-teal'; ?>">
                    <span><?php echo esc_html( $tab['label'] ); ?></span>
                    <?php if ( $code !== 'all' ) : ?>
                        <span class="text-[10px] px-1.5 py-0.2 rounded-full bg-white/80 text-funna-navy font-black"><?php echo esc_html( $cnt ); ?></span>
                    <?php endif; ?>
                </button>
            <?php endforeach; ?>
        </div>

        <!-- Ranked Top Points Stays (+ Curated Boutique Cash/Portal Stays after ranked points properties) -->
        <div data-redemption-grid class="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <?php foreach ( $items as $item ) :
                $is_ind   = ! empty( $item['is_independent'] );
                $eco_attr = $is_ind ? '' : implode( ',', (array) $item['ecosystems'] );
                $loc_bits = array_filter( array(
                    !$is_dest ? $item['destination_name'] : $item['neighborhood'],
                    !$is_dest ? $item['country'] : '',
                ) );
                $loc_str = implode( ', ', $loc_bits );
                $rank_bg = ( ! $is_ind && $item['rank'] <= 3 ) ? 'bg-funna-red text-white border-white/30' : 'bg-funna-navy text-white border-white/25';

                $tier_raw   = isset( $item['tier'] ) ? trim( (string) $item['tier'] ) : '';
                $tier_clean = ( ! $is_ind && $tier_raw !== '' && stripos( $tier_raw, 'boutique' ) === false && stripos( $tier_raw, 'independent' ) === false )
                    ? $tier_raw
                    : '';
                $meta_badges = array();
                if ( $tier_clean !== '' ) {
                    $meta_badges[] = $tier_clean;
                }
                if ( ! $is_ind && ! empty( $item['waives_fees'] ) ) {
                    $meta_badges[] = '$0 Resort Fee on Points';
                }
                $meta_badge_line = implode( ' • ', $meta_badges );
            ?>
                <article data-redemption-card
                         data-ecosystems="<?php echo esc_attr( $eco_attr ); ?>"
                         data-stay-type="<?php echo $is_ind ? 'independent-cash' : 'points'; ?>"
                         class="group bg-funna-cream/45 hover:bg-white rounded-2xl border border-funna-navy/10 overflow-hidden shadow-sm hover:shadow-xl hover:shadow-funna-navy/10 transition-all duration-300 flex flex-col sm:flex-row">

                    <!-- Left / Top Thumbnail -->
                    <div class="relative sm:w-52 md:w-56 h-48 sm:h-auto shrink-0 overflow-hidden bg-funna-navy">
                        <a href="<?php echo esc_url( $item['url'] ); ?>" class="block w-full h-full">
                            <img src="<?php echo esc_url( $item['image'] ); ?>"
                                 alt="<?php echo esc_attr( $item['title'] ); ?>"
                                 loading="lazy"
                                 class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500 ease-out">
                            <div class="absolute inset-0 bg-gradient-to-t from-funna-navy/75 via-transparent to-funna-navy/20"></div>
                        </a>

                        <!-- Rank Medal + CPP Badge (or Boutique / Cash & Portal Stay Pill) -->
                        <div class="absolute top-3 left-3 flex items-center gap-1.5 pointer-events-none max-w-[calc(100%-4rem)]">
                            <?php if ( $is_ind ) : ?>
                                <div class="px-2.5 py-1 rounded-full bg-funna-navy/90 border border-white/25 text-white text-[10px] font-black uppercase tracking-wider shadow-md truncate">
                                    Boutique / Cash &amp; Portal Stay
                                </div>
                            <?php else : ?>
                                <div class="px-2.5 py-1 rounded-full border text-xs font-black tracking-wider shadow-md <?php echo esc_attr( $rank_bg ); ?>">
                                    #<?php echo esc_html( $item['rank'] ); ?>
                                </div>
                                <div class="px-2.5 py-1 rounded-full bg-funna-teal text-white text-[11px] font-black shadow-md">
                                    <?php echo esc_html( $item['cpp_label'] ); ?>
                                </div>
                            <?php endif; ?>
                        </div>

                        <?php echo funna_render_save_button( $item['post_id'], 'card', 'absolute top-3 right-3 z-20' ); ?>

                        <!-- Sweet-Spot / Boutique Tag -->
                        <div class="absolute bottom-3 left-3 right-3 pointer-events-none">
                            <?php if ( $is_ind ) : ?>
                                <span class="inline-flex items-center gap-1 bg-funna-navy/85 backdrop-blur-md border border-white/20 text-white/90 text-[10px] font-black uppercase tracking-wider px-2.5 py-1 rounded-full max-w-full truncate">
                                    <i data-lucide="building-2" class="w-3 h-3 text-funna-teal shrink-0"></i>
                                    <span class="truncate">Boutique / Cash &amp; Portal Stay</span>
                                </span>
                            <?php else : ?>
                                <span class="inline-flex items-center gap-1 bg-funna-navy/85 backdrop-blur-md border border-white/20 text-funna-teal text-[10px] font-black uppercase tracking-wider px-2.5 py-1 rounded-full max-w-full truncate">
                                    <i data-lucide="zap" class="w-3 h-3 shrink-0"></i>
                                    <span class="truncate"><?php echo esc_html( $item['sweet_spot_tag'] ); ?></span>
                                </span>
                            <?php endif; ?>
                        </div>
                    </div>

                    <!-- Right / Body Content -->
                    <div class="p-4 md:p-5 flex flex-col flex-grow min-w-0">
                        <div class="flex flex-wrap items-center justify-between gap-2 mb-1">
                            <?php if ( $loc_str !== '' ) : ?>
                                <span class="text-[10px] font-black uppercase tracking-widest text-funna-navy/60 flex items-center gap-1 truncate">
                                    <i data-lucide="map-pin" class="w-3 h-3 text-funna-red shrink-0"></i>
                                    <span class="truncate"><?php echo esc_html( $loc_str ); ?></span>
                                </span>
                            <?php endif; ?>
                            <?php if ( $meta_badge_line !== '' ) : ?>
                                <span class="text-[10px] font-black uppercase tracking-wider text-funna-teal shrink-0">
                                    <?php echo esc_html( $meta_badge_line ); ?>
                                </span>
                            <?php endif; ?>
                        </div>

                        <h3 class="text-lg md:text-xl font-black text-funna-navy font-heading leading-snug mb-2 group-hover:text-funna-teal transition-colors">
                            <a href="<?php echo esc_url( $item['url'] ); ?>">
                                <?php echo esc_html( $item['title'] ); ?>
                            </a>
                        </h3>

                        <!-- Partner Path Pill (or Boutique Cash/Portal Pill — zero transferable points claims on independents) -->
                        <div class="inline-flex items-center gap-1.5 self-start bg-funna-navy/5 border border-funna-navy/10 rounded-lg px-2.5 py-1 mb-2.5 max-w-full">
                            <?php if ( $is_ind ) : ?>
                                <i data-lucide="sparkles" class="w-3 h-3 text-funna-teal shrink-0"></i>
                                <span class="text-[11px] font-extrabold text-funna-navy truncate">
                                    Boutique / Cash &amp; Portal Stay
                                </span>
                            <?php else : ?>
                                <i data-lucide="arrow-left-right" class="w-3 h-3 text-funna-teal shrink-0"></i>
                                <span class="text-[11px] font-extrabold text-funna-navy truncate">
                                    <?php echo esc_html( $item['partner_badge'] ); ?>
                                </span>
                            <?php endif; ?>
                        </div>

                        <!-- Strategy Callout -->
                        <p class="text-gray-600 text-xs leading-relaxed mb-3 line-clamp-3">
                            <?php echo esc_html( $item['why_it_wins'] ); ?>
                        </p>

                        <!-- Points vs Cash + CTAs -->
                        <div class="mt-auto pt-3 border-t border-funna-navy/10 space-y-2.5">
                            <div class="grid grid-cols-2 gap-2">
                                <div class="bg-white rounded-xl px-2.5 py-1.5 border <?php echo $is_ind ? 'border-funna-navy/10' : 'border-funna-teal/25'; ?>">
                                    <span class="block text-[9px] font-black uppercase tracking-wider text-gray-400"><?php echo $is_ind ? 'Booking Path' : 'Award Rate'; ?></span>
                                    <span class="text-xs font-black text-funna-navy"><?php echo esc_html( $is_ind ? 'Cash / Portal Stay' : $item['points_label'] ); ?></span>
                                </div>
                                <div class="bg-white rounded-xl px-2.5 py-1.5 border border-gray-100">
                                    <span class="block text-[9px] font-black uppercase tracking-wider text-gray-400">Typical Cash</span>
                                    <span class="text-xs font-black text-gray-700"><?php echo esc_html( $item['cash_label'] ); ?></span>
                                </div>
                            </div>

                            <div class="flex flex-wrap items-center gap-2">
                                <?php echo funna_render_save_button( $item['post_id'], 'inline' ); ?>
                                <a href="<?php echo esc_url( $item['url'] ); ?>"
                                   class="flex-1 min-w-[125px] inline-flex items-center justify-center gap-1.5 py-2 px-3 rounded-full bg-funna-red text-white text-[10px] font-black uppercase tracking-wider hover:bg-funna-navy transition-colors">
                                    View Stay Guide
                                    <i data-lucide="arrow-right" class="w-3 h-3"></i>
                                </a>
                                <a href="<?php echo esc_url( $item['stay22_url'] ); ?>"
                                   target="_blank"
                                   rel="nofollow sponsored noopener"
                                   data-ga-event="stay22_outbound_click"
                                   data-item-title="<?php echo esc_attr( $item['title'] ); ?>"
                                   class="inline-flex items-center justify-center gap-1 py-2 px-3 rounded-full bg-white border border-funna-navy/15 text-funna-navy text-[10px] font-black uppercase tracking-wider hover:border-funna-teal hover:text-funna-teal transition-colors shrink-0">
                                    Cash Rates
                                    <i data-lucide="external-link" class="w-3 h-3"></i>
                                </a>
                            </div>
                        </div>
                    </div>
                </article>
            <?php endforeach; ?>
        </div>
    </div>
</section>

<script>
(function () {
    if (window.__funnaBestRedemptionsInit) return;
    window.__funnaBestRedemptionsInit = true;

    function activateRedemptionFilter(section, code) {
        if (!section) return;
        var tabs = section.querySelectorAll('[data-redemption-tab]');
        var cards = section.querySelectorAll('[data-redemption-card]');
        tabs.forEach(function (btn) {
            var active = btn.getAttribute('data-redemption-tab') === code;
            btn.setAttribute('aria-pressed', active ? 'true' : 'false');
            if (active) {
                btn.className = 'px-3.5 py-1.5 rounded-full text-xs font-black border transition-all cursor-pointer shrink-0 inline-flex items-center gap-1.5 bg-funna-red text-white border-funna-red shadow-sm shadow-funna-red/20';
            } else {
                btn.className = 'px-3.5 py-1.5 rounded-full text-xs font-black border transition-all cursor-pointer shrink-0 inline-flex items-center gap-1.5 bg-funna-cream text-funna-navy border-funna-navy/10 hover:border-funna-teal hover:text-funna-teal';
            }
        });
        cards.forEach(function (card) {
            if (code === 'all') {
                card.style.display = '';
                return;
            }
            var rawEcos = card.getAttribute('data-ecosystems') || '';
            var ecos = rawEcos ? rawEcos.split(',').filter(Boolean) : [];
            card.style.display = ecos.indexOf(code) !== -1 ? '' : 'none';
        });
    }

    document.addEventListener('click', function (e) {
        var tab = e.target.closest('[data-redemption-tab]');
        if (tab) {
            var sec = tab.closest('[data-best-redemptions]');
            activateRedemptionFilter(sec, tab.getAttribute('data-redemption-tab') || 'all');
            return;
        }
        var jump = e.target.closest('[data-partner-jump]');
        if (jump) {
            var targetSec = document.getElementById('best-redemptions');
            if (targetSec) {
                e.preventDefault();
                var pCode = jump.getAttribute('data-partner-jump') || 'all';
                // Check if a matching tab exists; if not, fall back to 'all'
                var hasTab = targetSec.querySelector('[data-redemption-tab="' + pCode + '"]');
                activateRedemptionFilter(targetSec, hasTab ? pCode : 'all');
                targetSec.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }
        }
    });
})();
</script>
