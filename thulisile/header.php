<?php
/**
 * Site header, converted from thulisile.africa.
 *
 * @package Thulisile
 */
?><!DOCTYPE html>
<html <?php language_attributes(); ?>>
<head>
<meta charset="<?php bloginfo( 'charset' ); ?>">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,wght@0,300;0,400;0,500;1,400&family=Inter:wght@300;400;500;600&family=Allura&display=swap" rel="stylesheet">
<?php wp_head(); ?>
</head>
<body <?php body_class(); ?>>
<?php wp_body_open(); ?>

<header class="nav">
  <div class="nav-inner">
    <ul class="nav-links">
      <li><a href="<?php echo esc_url( home_url( '/' ) ); ?>">Home</a></li>
      <li class="has-dropdown">
        <a href="<?php echo esc_url( home_url( '/about/' ) ); ?>">About</a>
        <ul class="dropdown">
          <li><a href="<?php echo esc_url( home_url( '/about/' ) ); ?>">About Thulisile</a></li>
          <li><a href="<?php echo esc_url( home_url( '/partners/' ) ); ?>">Partners &amp; Clients</a></li>
        </ul>
      </li>
      <li class="has-dropdown">
        <a href="<?php echo esc_url( home_url( '/offerings/' ) ); ?>">Offerings</a>
        <ul class="dropdown">
          <li><a href="<?php echo esc_url( home_url( '/fun-to-fit/' ) ); ?>">Fun to Fit</a></li>
          <li><a href="<?php echo esc_url( home_url( '/reflections/' ) ); ?>">Reflections</a></li>
          <li><a href="<?php echo esc_url( home_url( '/life-journeys/' ) ); ?>">Life Journeys</a></li>
          <li><a href="<?php echo esc_url( home_url( '/corporate-strategy/' ) ); ?>">Organisational Authenticity</a></li>
        </ul>
      </li>
    </ul>
    <a href="<?php echo esc_url( home_url( '/' ) ); ?>" class="nav-logo" aria-label="Thulisile"><img src="<?php echo esc_url( get_template_directory_uri() . '/assets/images/logo.png' ); ?>" alt="Thulisile" /></a>
    <ul class="nav-side">
      <li class="has-dropdown">
        <a href="<?php echo esc_url( home_url( '/media/' ) ); ?>">Media</a>
        <ul class="dropdown">
          <li><a href="<?php echo esc_url( home_url( '/blog/' ) ); ?>">Blog</a></li>
          <li><a href="<?php echo esc_url( home_url( '/podcast/' ) ); ?>">Podcast on YouTube</a></li>
          <li><a href="https://substack.com/@thulisilegalelekile" target="_blank" rel="noopener">Substack</a></li>
        </ul>
      </li>
      <li><a href="<?php echo esc_url( home_url( '/contact/' ) ); ?>">Contact</a></li>
    </ul>
    <button class="nav-toggle" aria-label="Menu" aria-expanded="false">&#9776;</button>
  </div>
</header>
