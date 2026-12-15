<?php
/**
 * Fallback template (posts, archives, search).
 *
 * @package Thulisile
 */
get_header();
?>
<section class="page-header">
	<div class="container">
		<h1><?php
		if ( is_home() ) {
			esc_html_e( 'Journal', 'thulisile' );
		} elseif ( is_search() ) {
			/* translators: %s: search term */
			printf( esc_html__( 'Search: %s', 'thulisile' ), esc_html( get_search_query() ) );
		} else {
			the_archive_title();
		}
		?></h1>
	</div>
</section>
<section class="section-cream thulisile-archive">
	<div class="container">
		<?php if ( have_posts() ) : ?>
			<?php while ( have_posts() ) : the_post(); ?>
				<article <?php post_class( 'post-item' ); ?>>
					<h2><a href="<?php the_permalink(); ?>"><?php the_title(); ?></a></h2>
					<p><small><?php echo esc_html( get_the_date() ); ?></small></p>
					<?php the_excerpt(); ?>
				</article>
			<?php endwhile; ?>
			<?php the_posts_pagination(); ?>
		<?php else : ?>
			<p><?php esc_html_e( 'Nothing here yet.', 'thulisile' ); ?></p>
		<?php endif; ?>
	</div>
</section>
<?php
get_footer();
