<?php
/**
 * Single blog post.
 *
 * @package Thulisile
 */
get_header();
while ( have_posts() ) :
	the_post();
	?>
<section class="page-header">
	<div class="container">
		<h1><?php the_title(); ?></h1>
		<p><?php echo esc_html( get_the_date() ); ?></p>
	</div>
</section>
<section class="section-cream">
	<div class="container">
		<?php the_content(); ?>
	</div>
</section>
	<?php
endwhile;
get_footer();
