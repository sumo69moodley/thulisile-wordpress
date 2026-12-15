<?php
/**
 * Thulisile theme functions.
 *
 * Pages are stored as normal WordPress pages (Pages > All Pages), each holding the
 * original page layout in a Custom HTML block, so text and images can be edited in
 * the WordPress editor.
 *
 * @package Thulisile
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

define( 'THULISILE_VERSION', '1.0.0' );

add_action( 'after_setup_theme', function () {
	add_theme_support( 'title-tag' );
	add_theme_support( 'post-thumbnails' );
	add_theme_support( 'html5', array( 'search-form', 'comment-form', 'comment-list', 'gallery', 'caption', 'style', 'script' ) );
	register_nav_menus( array( 'primary' => __( 'Primary menu', 'thulisile' ) ) );
} );

/* ---------------------------------------------------------------------------
 * Styles and scripts
 * ------------------------------------------------------------------------- */
add_action( 'wp_enqueue_scripts', function () {
	$uri = get_template_directory_uri();
	$dir = get_template_directory();
	foreach ( array( 'styles.css' ) as $i => $file ) {
		wp_enqueue_style( 'thulisile-' . $i, $uri . '/assets/' . $file, array(), filemtime( $dir . '/assets/' . $file ) );
	}
	wp_add_inline_style( 'thulisile-0', thulisile_wp_css() );
	foreach ( array( array( 'footer', 'script.js' ) ) as $i => $item ) {
		wp_enqueue_script( 'thulisile-js-' . $i, $uri . '/assets/' . $item[1], array(), filemtime( $dir . '/assets/' . $item[1] ), 'footer' === $item[0] );
	}
	wp_register_script( 'thulisile-config', false, array(), THULISILE_VERSION, false );
	wp_enqueue_script( 'thulisile-config' );
	wp_add_inline_script( 'thulisile-config', 'window.THULISILE = ' . wp_json_encode( array(
		'assets' => $uri . '/assets/',
		'home'   => home_url( '/' ),
	) ) . ';' );

	// Keep the page exactly as designed: no block-editor front-end styles.
	wp_dequeue_style( 'wp-block-library' );
	wp_dequeue_style( 'wp-block-library-theme' );
	wp_dequeue_style( 'classic-theme-styles' );
	wp_dequeue_style( 'global-styles' );
}, 20 );

function thulisile_wp_css() {
	return '
body.admin-bar .nav{top:32px}
@media (max-width:782px){body.admin-bar .nav{top:46px}}
.nav-links a.active,.nav-links a[aria-current="page"]{}
.thulisile-form-notice{padding:14px 18px;margin:0 0 18px;border-radius:6px;background:rgba(217,122,57,.15);border:1px solid rgba(217,122,57,.6);color:inherit;font-size:.95rem}
.thulisile-form-notice.is-error{background:rgba(180,40,40,.12);border-color:rgba(180,40,40,.5)}
.thulisile-hp{position:absolute!important;left:-9999px!important;height:1px;width:1px;overflow:hidden}
.thulisile-archive .post-item{margin:0 0 2.5rem}
';
}

/* Mark the current page in the menus (the static site hard-coded this per page). */
add_action( 'wp_footer', function () {
	?>
<script>
(function(){
	var here = location.href.split('#')[0].split('?')[0].replace(/\/$/, '');
	document.querySelectorAll('.nav a[href], .nav-links a[href]').forEach(function(a){
		var href = a.href.split('#')[0].split('?')[0].replace(/\/$/, '');
		if (href === here) { a.classList.add('active'); a.setAttribute('aria-current', 'page'); }
	});
})();
</script>
	<?php
}, 100 );

/* Remove WordPress extras the static site never had. */
remove_action( 'wp_head', 'print_emoji_detection_script', 7 );
remove_action( 'wp_print_styles', 'print_emoji_styles' );
remove_action( 'wp_head', 'wp_generator' );
remove_filter( 'the_content', 'wptexturize' );
remove_filter( 'the_content', 'convert_smilies', 20 );

/* Only keep the body classes the design needs. */
add_filter( 'body_class', function ( $classes ) {
	$keep = array_values( array_intersect( $classes, array( 'admin-bar', 'logged-in' ) ) );
	if ( is_singular() ) {
		$extra = get_post_meta( get_queried_object_id(), '_thulisile_body_class', true );
		if ( $extra ) {
			$keep = array_merge( $keep, preg_split( '/\s+/', $extra ) );
		}
		$keep[] = 'thulisile-' . get_post_field( 'post_name', get_queried_object_id() );
	}
	return $keep;
}, 99 );

/* Original page titles and descriptions. */
add_filter( 'pre_get_document_title', function ( $title ) {
	if ( is_singular() ) {
		$t = get_post_meta( get_queried_object_id(), '_thulisile_doc_title', true );
		if ( $t ) {
			return $t;
		}
	}
	return $title;
} );

add_action( 'wp_head', function () {
	if ( is_singular() ) {
		$d = get_post_meta( get_queried_object_id(), '_thulisile_description', true );
		if ( $d ) {
			echo '<meta name="description" content="' . esc_attr( $d ) . '">' . "\n";
		}
	}
}, 1 );

/* ---------------------------------------------------------------------------
 * Content tokens: links and images keep working on any domain.
 * ------------------------------------------------------------------------- */
function thulisile_tokens( $html ) {
	if ( false === strpos( $html, '{{' ) ) {
		return $html;
	}
	$notice = '';
	if ( isset( $_GET['sent'] ) ) { // phpcs:ignore WordPress.Security.NonceVerification
		$notice = '1' === $_GET['sent'] // phpcs:ignore WordPress.Security.NonceVerification
			? '<p class="thulisile-form-notice">' . esc_html__( 'Thank you, your message has been sent. We usually reply within two working days.', 'thulisile' ) . '</p>'
			: '<p class="thulisile-form-notice is-error">' . esc_html__( 'Sorry, your message could not be sent. Please check the form and try again.', 'thulisile' ) . '</p>';
	}
	$fields  = $notice;
	$fields .= '<input type="hidden" name="action" value="thulisile_form">';
	$fields .= wp_nonce_field( 'thulisile_form', '_thulisile_nonce', true, false );
	$fields .= '<span class="thulisile-hp" aria-hidden="true"><label>Leave empty<input type="text" name="thulisile_website" tabindex="-1" autocomplete="off"></label></span>';

	return strtr( $html, array(
		'{{home}}'        => trailingslashit( home_url() ),
		'{{theme}}'       => get_template_directory_uri(),
		'{{admin_post}}'  => esc_url( admin_url( 'admin-post.php' ) ),
		'{{form_fields}}' => $fields,
	) );
}
add_filter( 'the_content', 'thulisile_tokens', 99 );

/* ---------------------------------------------------------------------------
 * Forms (contact / booking): emailed to the site admin address.
 * Change the recipient under Settings > General > Administration Email Address,
 * or with the "thulisile_form_recipient" filter.
 * ------------------------------------------------------------------------- */
function thulisile_handle_form() {
	$back = wp_get_referer() ? wp_get_referer() : home_url( '/contact/' );
	$back = remove_query_arg( 'sent', $back );
	if ( ! isset( $_POST['_thulisile_nonce'] ) || ! wp_verify_nonce( sanitize_text_field( wp_unslash( $_POST['_thulisile_nonce'] ) ), 'thulisile_form' ) || ! empty( $_POST['thulisile_website'] ) ) {
		wp_safe_redirect( add_query_arg( 'sent', '0', $back ) );
		exit;
	}
	$skip  = array( 'action', '_thulisile_nonce', '_wp_http_referer', 'thulisile_website' );
	$lines = array();
	$reply = '';
	foreach ( $_POST as $key => $value ) {
		if ( in_array( $key, $skip, true ) ) {
			continue;
		}
		$value = is_array( $value ) ? implode( ', ', array_map( 'sanitize_text_field', wp_unslash( $value ) ) ) : sanitize_textarea_field( wp_unslash( $value ) );
		if ( 'email' === $key && is_email( $value ) ) {
			$reply = $value;
		}
		$lines[] = ucfirst( str_replace( array( '_', '-' ), ' ', sanitize_key( $key ) ) ) . ': ' . $value;
	}
	$to      = apply_filters( 'thulisile_form_recipient', get_option( 'admin_email' ) );
	$headers = $reply ? array( 'Reply-To: ' . $reply ) : array();
	$sent    = wp_mail( $to, sprintf( 'New website enquiry - %s', wp_specialchars_decode( get_bloginfo( 'name' ), ENT_QUOTES ) ), implode( "\n\n", $lines ), $headers );
	wp_safe_redirect( add_query_arg( 'sent', $sent ? '1' : '0', $back ) );
	exit;
}
add_action( 'admin_post_thulisile_form', 'thulisile_handle_form' );
add_action( 'admin_post_nopriv_thulisile_form', 'thulisile_handle_form' );

/* ---------------------------------------------------------------------------
 * Page import: creates (or refreshes) every page of the site from /content.
 * Pages you have edited in WordPress are never overwritten.
 * ------------------------------------------------------------------------- */
function thulisile_import_content( $force = false ) {
	$dir  = get_template_directory() . '/content/';
	$file = $dir . 'pages.json';
	if ( ! file_exists( $file ) ) {
		return;
	}
	$data = json_decode( file_get_contents( $file ), true ); // phpcs:ignore WordPress.WP.AlternativeFunctions
	if ( empty( $data['pages'] ) ) {
		return;
	}
	if ( ! $force && get_option( 'thulisile_content_version' ) === $data['version'] ) {
		return;
	}

	kses_remove_filters();
	$ids = array();
	foreach ( $data['pages'] as $order => $p ) {
		$html = file_get_contents( $dir . $p['slug'] . '.html' ); // phpcs:ignore WordPress.WP.AlternativeFunctions
		if ( false === $html ) {
			continue;
		}
		$content  = "<!-- wp:html -->\n" . rtrim( $html ) . "\n<!-- /wp:html -->";
		$hash     = md5( $content );
		$existing = get_page_by_path( $p['slug'], OBJECT, 'page' );
		$args     = array(
			'post_type'    => 'page',
			'post_status'  => 'publish',
			'post_title'   => $p['title'],
			'post_name'    => $p['slug'],
			'post_content' => $content,
			'menu_order'   => $order,
		);
		if ( $existing ) {
			$untouched = md5( $existing->post_content ) === get_post_meta( $existing->ID, '_thulisile_hash', true );
			if ( $force || $untouched ) {
				$args['ID'] = $existing->ID;
				$id         = wp_update_post( wp_slash( $args ) );
			} else {
				$id = $existing->ID; // edited in WordPress: leave it alone
			}
		} else {
			$id = wp_insert_post( wp_slash( $args ) );
		}
		if ( ! $id || is_wp_error( $id ) ) {
			continue;
		}
		if ( ! $existing || $force || ! empty( $args['ID'] ) ) {
			update_post_meta( $id, '_thulisile_hash', md5( get_post_field( 'post_content', $id, 'raw' ) ) );
		}
		update_post_meta( $id, '_thulisile_doc_title', $p['doc_title'] );
		update_post_meta( $id, '_thulisile_description', $p['description'] );
		update_post_meta( $id, '_thulisile_body_class', $p['body_class'] );
		$ids[ $p['slug'] ] = $id;
	}
	kses_init();

	if ( isset( $ids['home'] ) ) {
		update_option( 'show_on_front', 'page' );
		update_option( 'page_on_front', $ids['home'] );
	}
	if ( ! get_option( 'permalink_structure' ) ) {
		update_option( 'permalink_structure', '/%postname%/' );
	}
	flush_rewrite_rules( false );
	update_option( 'thulisile_content_version', $data['version'] );
}
add_action( 'after_switch_theme', 'thulisile_import_content' );
add_action( 'admin_init', 'thulisile_import_content' );

/* Admin note so editors know how the pages work. */
add_action( 'admin_notices', function () {
	$screen = function_exists( 'get_current_screen' ) ? get_current_screen() : null;
	if ( $screen && 'edit-page' === $screen->id ) {
		echo '<div class="notice notice-info"><p>' . esc_html__( 'Thulisile theme: each page keeps its original layout in a Custom HTML block. Edit the text and image links inside that block; links written as {{home}} and images as {{theme}} are filled in automatically.', 'thulisile' ) . '</p></div>';
	}
} );
