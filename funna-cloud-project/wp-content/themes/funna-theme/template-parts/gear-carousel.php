<?php
/**
 * Reusable Horizontal Scroll-Snap Shoppable "What to Pack" Gear Carousel
 * Pulls from required_gear_product_ids, packing_list_product_ids, location_packing_list_ids,
 * or packing_list_amazon_links. Hides completely when 0 gear items exist.
 *
 * Args:
 * - post_id (int)
 * - context ('activity' | 'accommodation' | 'destination')
 * - subject_name (string)
 */
$post_id      = isset( $args['post_id'] ) ? (int) $args['post_id'] : get_the_ID();
$context      = isset( $args['context'] ) ? (string) $args['context'] : 'activity';
$subject_name = isset( $args['subject_name'] ) ? trim( (string) $args['subject_name'] ) : '';

$gear_items = function_exists( 'funna_resolve_post_gear_items' ) ? funna_resolve_post_gear_items( $post_id ) : array();
if ( empty( $gear_items ) ) {
    return;
}

$has_azonpress = shortcode_exists( 'azonpress' );
$track_id      = function_exists( 'wp_unique_id' ) ? wp_unique_id( 'funna-gear-' ) : 'funna-gear-' . (int) $post_id;

if ( $context === 'accommodation' ) {
    $eyebrow = 'Travel Essentials';
    $heading = $subject_name !== '' ? 'What to Pack for ' . $subject_name : 'What to Pack for Your Stay';
} elseif ( $context === 'destination' ) {
    $eyebrow = 'Destination Packing List';
    $heading = $subject_name !== '' ? 'What to Pack for ' . $subject_name : 'What to Pack for This Trip';
} else {
    $eyebrow = 'Gear & Prep';
    $heading = 'What to Pack for This Experience';
}
?>
<section class="bg-funna-teal/10 border border-funna-teal/25 rounded-2xl p-6 shadow-sm reveal"
         data-gear-carousel
         aria-label="<?php echo esc_attr( $heading ); ?>">

    <div class="flex flex-wrap items-end justify-between gap-3 mb-4">
        <div>
            <span class="eyebrow !mb-0.5"><?php echo esc_html( $eyebrow ); ?></span>
            <h3 class="text-xl md:text-2xl font-black text-funna-navy font-heading leading-tight flex items-center gap-2">
                <i data-lucide="luggage" class="w-5 h-5 text-funna-teal shrink-0"></i>
                <span><?php echo esc_html( $heading ); ?></span>
            </h3>
        </div>

        <?php if ( count( $gear_items ) > 2 ) : ?>
            <div class="hidden sm:flex items-center gap-1.5">
                <button type="button"
                        aria-label="Scroll gear picks left"
                        onclick="(function(el){if(el)el.scrollBy({left:-290,behavior:'smooth'});})(document.getElementById('<?php echo esc_attr( $track_id ); ?>'))"
                        class="w-8 h-8 rounded-full bg-white border border-funna-navy/15 text-funna-navy hover:bg-funna-navy hover:text-white transition-colors flex items-center justify-center cursor-pointer shadow-xs">
                    <i data-lucide="chevron-left" class="w-4 h-4"></i>
                </button>
                <button type="button"
                        aria-label="Scroll gear picks right"
                        onclick="(function(el){if(el)el.scrollBy({left:290,behavior:'smooth'});})(document.getElementById('<?php echo esc_attr( $track_id ); ?>'))"
                        class="w-8 h-8 rounded-full bg-white border border-funna-navy/15 text-funna-navy hover:bg-funna-red hover:text-white hover:border-funna-red transition-colors flex items-center justify-center cursor-pointer shadow-xs">
                    <i data-lucide="chevron-right" class="w-4 h-4"></i>
                </button>
            </div>
        <?php endif; ?>
    </div>

    <div id="<?php echo esc_attr( $track_id ); ?>"
         class="flex gap-4 overflow-x-auto pb-2 snap-x snap-mandatory scroll-smooth scrollbar-hide">
        <?php foreach ( $gear_items as $item ) :
            $asin = isset( $item['amazon_asin'] ) ? trim( (string) $item['amazon_asin'] ) : '';
            if ( $has_azonpress && $asin !== '' ) :
        ?>
                <div class="snap-start shrink-0 w-72 sm:w-80 bg-white rounded-xl p-4 border border-funna-navy/10 shadow-xs">
                    <?php echo do_shortcode( '[azonpress asin="' . esc_attr( $asin ) . '" template="box"]' ); ?>
                </div>
            <?php else : ?>
                <article class="snap-start shrink-0 w-64 sm:w-72 bg-white rounded-xl p-4 border border-funna-navy/10 shadow-xs flex flex-col justify-between gap-3">
                    <div class="space-y-2">
                        <div class="flex items-center justify-between gap-2">
                            <span class="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-funna-cream border border-funna-navy/10 text-[10px] font-black uppercase tracking-wider text-funna-navy">
                                <i data-lucide="<?php echo esc_attr( $item['icon'] ?: 'luggage' ); ?>" class="w-3 h-3 text-funna-teal"></i>
                                <?php echo esc_html( $item['category'] ?: 'Travel Gear' ); ?>
                            </span>
                        </div>

                        <h4 class="text-base font-black text-funna-navy font-heading leading-snug">
                            <?php echo esc_html( $item['name'] ); ?>
                        </h4>

                        <p class="text-xs text-gray-600 leading-relaxed">
                            <strong class="text-funna-navy font-extrabold">Why pack it:</strong>
                            <?php echo esc_html( $item['why_pack'] ); ?>
                        </p>
                    </div>

                    <a href="<?php echo esc_url( $item['url'] ); ?>"
                       target="_blank"
                       rel="nofollow sponsored noopener"
                       data-ga-event="affiliate_gear_click"
                       data-gear-item="<?php echo esc_attr( $item['name'] ); ?>"
                       class="inline-flex items-center justify-center gap-1.5 w-full py-2 px-3.5 rounded-full bg-funna-navy hover:bg-funna-teal text-white text-[11px] font-black uppercase tracking-wider transition-colors shadow-xs">
                        <span>Check Price on Amazon</span>
                        <span aria-hidden="true">&rarr;</span>
                    </a>
                </article>
            <?php endif; ?>
        <?php endforeach; ?>
    </div>

    <p class="mt-3 text-[10px] text-funna-navy/60 font-semibold flex flex-wrap items-center justify-between gap-2" data-nosnippet>
        <span>Curated packing picks &bull; As an Amazon Associate, Fun-na earns from qualifying purchases.</span>
        <a href="<?php echo esc_url( home_url( '/advertising-policy/' ) ); ?>" class="underline font-bold text-funna-navy hover:text-funna-red transition-colors">
            Advertising Policy
        </a>
    </p>
</section>
