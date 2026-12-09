<?php
/**
 * Shared Editorial Legal & Methodology Shell
 * Renders dark-on-cream hero-aware top header, WebPage + BreadcrumbList JSON-LD,
 * sticky section anchors + travel@fun-na.com compliance desk card, and cross-links.
 *
 * Args:
 * - slug (string: 'privacy-policy' | 'terms-of-service' | 'advertising-policy')
 * - eyebrow (string)
 * - title (string)
 * - subtitle (string)
 * - last_updated (string)
 * - sections (array of ['id' => string, 'icon' => string, 'title' => string, 'html' => string])
 */
$slug         = isset($args['slug']) ? (string) $args['slug'] : 'advertising-policy';
$eyebrow      = isset($args['eyebrow']) ? (string) $args['eyebrow'] : 'Editorial Standards & Governance';
$title        = isset($args['title']) ? (string) $args['title'] : 'Policy & Methodology';
$subtitle     = isset($args['subtitle']) ? (string) $args['subtitle'] : '';
$last_updated = isset($args['last_updated']) ? (string) $args['last_updated'] : 'December 2026';
$sections     = isset($args['sections']) && is_array($args['sections']) ? $args['sections'] : array();

$page_url = home_url('/' . trim($slug, '/') . '/');
$schema   = array(
    '@context' => 'https://schema.org',
    '@graph'   => array(
        array(
            '@type'         => 'WebPage',
            '@id'           => $page_url . '#webpage',
            'url'           => $page_url,
            'name'          => $title . ' – Fun-na Travel',
            'description'   => $subtitle,
            'dateModified'  => '2026-12-09',
            'inLanguage'    => 'en-US',
            'isPartOf'      => array('@id' => 'https://fun-na.com/#website'),
            'about'         => array('@id' => 'https://fun-na.com/#organization'),
        ),
        array(
            '@type'           => 'BreadcrumbList',
            '@id'             => $page_url . '#breadcrumb',
            'itemListElement' => array(
                array('@type' => 'ListItem', 'position' => 1, 'name' => 'Home', 'item' => home_url('/')),
                array('@type' => 'ListItem', 'position' => 2, 'name' => $title, 'item' => $page_url),
            ),
        ),
    ),
);

$policy_tabs = array(
    array('slug' => 'advertising-policy', 'label' => 'Advertising Policy & CPP Methodology', 'icon' => 'calculator'),
    array('slug' => 'privacy-policy',     'label' => 'Privacy Policy',                       'icon' => 'shield-check'),
    array('slug' => 'terms-of-service',   'label' => 'Terms of Service',                     'icon' => 'file-text'),
);
?>
<script type="application/ld+json"><?php echo str_replace('</', '<\/', wp_json_encode($schema, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE)); ?></script>

<main class="bg-funna-cream min-h-screen pt-28 md:pt-32 pb-16">
    <!-- Cream Editorial Header (Hero-Aware Dark-on-Cream Nav Contrast) -->
    <header class="max-w-6xl mx-auto px-6 lg:px-10 pb-8 border-b border-funna-navy/10">
        <nav aria-label="Breadcrumb" class="mb-3">
            <ol class="flex flex-wrap items-center gap-1.5 text-xs font-bold text-funna-navy/65">
                <li><a href="<?php echo esc_url(home_url('/')); ?>" class="hover:text-funna-teal transition-colors">Home</a></li>
                <li aria-hidden="true" class="text-funna-navy/35">&rsaquo;</li>
                <li class="text-funna-navy font-black"><?php echo esc_html($title); ?></li>
            </ol>
        </nav>

        <div class="flex flex-wrap items-center gap-2.5 mb-3">
            <span class="eyebrow !mb-0 !text-funna-red"><?php echo esc_html($eyebrow); ?></span>
            <span class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white border border-funna-navy/15 text-[11px] font-black text-funna-navy shadow-xs">
                <i data-lucide="calendar-check" class="w-3.5 h-3.5 text-funna-teal"></i>
                Last Updated: <?php echo esc_html($last_updated); ?>
            </span>
        </div>

        <h1 class="text-3xl sm:text-4xl md:text-5xl font-black text-funna-navy font-heading leading-tight max-w-4xl mb-3">
            <?php echo esc_html($title); ?>
        </h1>

        <?php if ($subtitle !== '') : ?>
            <p class="text-gray-600 text-base md:text-lg leading-relaxed max-w-3xl font-medium">
                <?php echo esc_html($subtitle); ?>
            </p>
        <?php endif; ?>

        <!-- Cross-Policy Switcher Pills -->
        <div class="flex flex-wrap items-center gap-2 mt-6">
            <?php foreach ($policy_tabs as $tab) :
                $is_cur = ($tab['slug'] === $slug);
            ?>
                <a href="<?php echo esc_url(home_url('/' . $tab['slug'] . '/')); ?>"
                   aria-current="<?php echo $is_cur ? 'page' : 'false'; ?>"
                   class="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-full text-xs font-black border transition-all <?php echo $is_cur ? 'bg-funna-navy text-white border-funna-navy shadow-sm' : 'bg-white text-funna-navy border-funna-navy/15 hover:border-funna-teal hover:text-funna-teal'; ?>">
                    <i data-lucide="<?php echo esc_attr($tab['icon']); ?>" class="w-3.5 h-3.5 <?php echo $is_cur ? 'text-funna-teal' : 'text-funna-navy/70'; ?>"></i>
                    <?php echo esc_html($tab['label']); ?>
                </a>
            <?php endforeach; ?>
        </div>
    </header>

    <!-- 2-Column Editorial Layout with Sticky Section Anchors -->
    <div class="max-w-6xl mx-auto px-6 lg:px-10 pt-8 md:pt-10 grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">

        <!-- Sticky Left Anchor Rail -->
        <aside class="lg:col-span-4 lg:sticky lg:top-28 space-y-4" aria-label="On this page">
            <div class="bg-white rounded-2xl border border-funna-navy/10 p-5 shadow-sm">
                <span class="block text-[10px] font-black uppercase tracking-[0.2em] text-funna-teal mb-3">
                    On This Page
                </span>
                <ul class="space-y-2 text-xs font-extrabold text-funna-navy">
                    <?php foreach ($sections as $idx => $sec) : ?>
                        <li>
                            <a href="#<?php echo esc_attr($sec['id']); ?>"
                               class="flex items-center gap-2 py-1 px-2 rounded-lg hover:bg-funna-cream hover:text-funna-red transition-colors">
                                <span class="text-[10px] font-mono font-black text-funna-teal"><?php echo esc_html(str_pad((string) ($idx + 1), 2, '0', STR_PAD_LEFT)); ?></span>
                                <span><?php echo esc_html($sec['title']); ?></span>
                            </a>
                        </li>
                    <?php endforeach; ?>
                </ul>
            </div>

            <div class="bg-funna-navy text-white rounded-2xl p-5 shadow-md border border-white/10 space-y-3">
                <div class="flex items-center gap-2">
                    <i data-lucide="mail" class="w-4 h-4 text-funna-teal shrink-0"></i>
                    <span class="text-[10px] font-black uppercase tracking-[0.18em] text-funna-teal">Compliance &amp; Editorial Desk</span>
                </div>
                <p class="text-xs text-white/85 leading-relaxed">
                    Questions about our data methodology, affiliate partnerships, or privacy practices? Reach our team directly.
                </p>
                <a href="mailto:travel@fun-na.com"
                   class="inline-flex items-center justify-center gap-2 w-full py-2.5 px-4 rounded-full bg-funna-red hover:bg-white text-white hover:text-funna-navy text-[11px] font-black uppercase tracking-wider transition-colors shadow-sm">
                    travel@fun-na.com
                    <i data-lucide="arrow-up-right" class="w-3.5 h-3.5"></i>
                </a>
            </div>
        </aside>

        <!-- Right Main Editorial Sections -->
        <div class="lg:col-span-8 space-y-6">
            <?php foreach ($sections as $sec) : ?>
                <section id="<?php echo esc_attr($sec['id']); ?>"
                         class="scroll-mt-28 bg-white rounded-2xl border border-funna-navy/10 p-6 md:p-8 shadow-sm space-y-4">
                    <div class="flex items-center gap-2.5 border-b border-gray-100 pb-3">
                        <?php if (!empty($sec['icon'])) : ?>
                            <div class="w-9 h-9 rounded-xl bg-funna-cream border border-funna-navy/10 flex items-center justify-center text-funna-navy shrink-0">
                                <i data-lucide="<?php echo esc_attr($sec['icon']); ?>" class="w-4 h-4 text-funna-teal"></i>
                            </div>
                        <?php endif; ?>
                        <h2 class="text-xl md:text-2xl font-black text-funna-navy font-heading leading-snug">
                            <?php echo esc_html($sec['title']); ?>
                        </h2>
                    </div>
                    <div class="text-gray-700 text-sm md:text-base leading-relaxed space-y-3.5">
                        <?php echo $sec['html']; // Controlled editorial template HTML ?>
                    </div>
                </section>
            <?php endforeach; ?>
        </div>

    </div>
</main>
