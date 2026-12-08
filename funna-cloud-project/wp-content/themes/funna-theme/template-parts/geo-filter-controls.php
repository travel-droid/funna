<?php
/**
 * Reusable Cascading Geography Filter Controls (Region -> Country -> Destination)
 * Works seamlessly with the shared [data-filter-bar] vanilla JS engine in footer.php.
 */
$posts_list = isset($args['posts']) && is_array($args['posts'])
    ? $args['posts']
    : (!empty($GLOBALS['wp_query']->posts) ? $GLOBALS['wp_query']->posts : array());

$regions   = array();
$countries = array();
$dests     = array();

foreach ($posts_list as $p) {
    $geo = funna_get_post_geo_meta($p->ID);
    if (!empty($geo['region_slug']) && !empty($geo['region'])) {
        $regions[$geo['region_slug']] = $geo['region'];
    }
    if (!empty($geo['country_slug']) && !empty($geo['country'])) {
        $countries[$geo['country_slug']] = $geo['country'];
    }
    if (!empty($geo['dest_slug']) && !empty($geo['destination_name'])) {
        $dests[$geo['dest_slug']] = $geo['destination_name'];
    }
}

asort($regions);
asort($countries);
asort($dests);

$select_cls = 'px-2.5 py-1 text-[11px] font-semibold rounded-full border border-funna-navy/15 bg-funna-cream text-funna-navy hover:border-funna-teal focus:outline-none focus:border-funna-teal cursor-pointer shrink-0 max-w-[165px]';
?>
<?php if (!empty($regions) || !empty($countries) || !empty($dests)) : ?>
<div class="flex flex-wrap items-center gap-1.5" data-geo-controls>
    <span class="text-[10px] uppercase tracking-wider font-bold text-funna-navy/50 shrink-0 mr-0.5 inline-flex items-center gap-1">
        <i data-lucide="globe" class="w-3 h-3 text-funna-teal"></i>
        Where
    </span>

    <label class="sr-only" for="geo-filter-region">Filter by Region</label>
    <select id="geo-filter-region" data-geo-select="region" class="<?php echo esc_attr($select_cls); ?>">
        <option value="all">All Regions</option>
        <?php foreach ($regions as $slug => $label) : ?>
            <option value="<?php echo esc_attr($slug); ?>"><?php echo esc_html($label); ?></option>
        <?php endforeach; ?>
    </select>

    <label class="sr-only" for="geo-filter-country">Filter by Country</label>
    <select id="geo-filter-country" data-geo-select="country" class="<?php echo esc_attr($select_cls); ?>">
        <option value="all">All Countries</option>
        <?php foreach ($countries as $slug => $label) : ?>
            <option value="<?php echo esc_attr($slug); ?>"><?php echo esc_html($label); ?></option>
        <?php endforeach; ?>
    </select>

    <label class="sr-only" for="geo-filter-dest">Filter by Destination</label>
    <select id="geo-filter-dest" data-geo-select="dest" class="<?php echo esc_attr($select_cls); ?>">
        <option value="all">All Destinations</option>
        <?php foreach ($dests as $slug => $label) : ?>
            <option value="<?php echo esc_attr($slug); ?>"><?php echo esc_html($label); ?></option>
        <?php endforeach; ?>
    </select>

    <div class="relative inline-flex items-center">
        <i data-lucide="search" class="w-3 h-3 text-funna-teal absolute left-2.5 pointer-events-none"></i>
        <label class="sr-only" for="archive-filter-query">Filter by keyword</label>
        <input id="archive-filter-query"
               type="text"
               inputmode="search"
               autocomplete="off"
               data-filter-query
               placeholder="Filter keyword..."
               class="pl-7 pr-2.5 py-1 text-[11px] font-semibold rounded-full border border-funna-navy/15 bg-funna-cream text-funna-navy placeholder:text-funna-navy/45 hover:border-funna-teal focus:outline-none focus:border-funna-teal focus:bg-white w-36 sm:w-44 transition-colors">
    </div>

    <button type="button"
            data-trip-open
            data-nosnippet
            aria-label="Open My Saved Trip shortlist"
            title="View items you saved for later"
            class="inline-flex items-center gap-1.5 px-3 py-1 text-[11px] font-extrabold rounded-full border border-funna-navy/15 bg-white text-funna-navy hover:border-funna-red hover:text-funna-red transition-colors cursor-pointer shrink-0">
        <i data-lucide="heart" class="w-3 h-3 text-funna-red"></i>
        <span>My Saved Trip</span>
        <span data-trip-badge class="hidden min-w-[16px] h-4 px-1 rounded-full bg-funna-red text-white text-[9px] font-black leading-none items-center justify-center">0</span>
    </button>
</div>
<?php endif; ?>
