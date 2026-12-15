<?php
/**
 * 404 page.
 *
 * @package Thulisile
 */
get_header();
?>
<section class="page-header">
	<div class="container">
		<h1><?php esc_html_e( 'Page not found', 'thulisile' ); ?></h1>
		<p><?php esc_html_e( 'The page you are looking for has moved or no longer exists.', 'thulisile' ); ?></p>
		<p><a class="btn btn-light" href="<?php echo esc_url( home_url( '/' ) ); ?>"><?php esc_html_e( 'Back to home', 'thulisile' ); ?></a></p>
	</div>
</section>
<?php
get_footer();
