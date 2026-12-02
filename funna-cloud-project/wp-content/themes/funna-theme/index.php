<?php get_header(); ?>

<main class="max-w-7xl mx-auto px-6 pt-28 pb-12 min-h-[60vh]">
    <?php if ( is_search() ) : ?>
        <header class="mb-6">
            <span class="eyebrow">Search Results</span>
            <h1 class="text-3xl md:text-5xl font-black text-funna-navy font-heading">
                Results for &ldquo;<?php echo esc_html( get_search_query() ); ?>&rdquo;
            </h1>
        </header>
    <?php elseif ( ! is_singular() ) : ?>
        <header class="mb-6">
            <span class="eyebrow">Fun-na Travel</span>
            <h1 class="text-3xl md:text-5xl font-black text-funna-navy font-heading">
                <?php echo esc_html( get_the_archive_title() ?: 'Explore Guides' ); ?>
            </h1>
        </header>
    <?php endif; ?>

    <div class="wp-content space-y-6">
        <?php if ( have_posts() ) : while ( have_posts() ) : the_post(); ?>
            <article class="bg-white rounded-2xl border border-gray-100 p-6 shadow-sm">
                <?php if ( is_singular() ) : ?>
                    <h1 class="text-3xl md:text-4xl font-black text-funna-navy font-heading mb-4"><?php the_title(); ?></h1>
                <?php else : ?>
                    <h2 class="text-xl md:text-2xl font-black text-funna-navy font-heading mb-2">
                        <a href="<?php the_permalink(); ?>" class="hover:text-funna-teal transition-colors"><?php the_title(); ?></a>
                    </h2>
                <?php endif; ?>
                <div class="text-gray-600 text-sm md:text-base leading-relaxed">
                    <?php is_singular() ? the_content() : the_excerpt(); ?>
                </div>
            </article>
        <?php endwhile; else : ?>
            <p class="text-gray-500">No matching guides found.</p>
        <?php endif; ?>
    </div>
</main>

<?php get_footer(); ?>
