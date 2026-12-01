<?php
get_header();
echo '<main class="max-w-7xl mx-auto px-6 pt-28 pb-10"><div class="wp-content">';
if ( have_posts() ) : while ( have_posts() ) : the_post();
    the_content();
endwhile; endif;
echo '</div></main>';
get_footer();
?>