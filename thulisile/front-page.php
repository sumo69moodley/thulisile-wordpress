<?php
/**
 * Pages: the content holds the full page layout (sections) from the original site.
 *
 * @package Thulisile
 */
get_header();
while ( have_posts() ) :
	the_post();
	the_content();
endwhile;
get_footer();
