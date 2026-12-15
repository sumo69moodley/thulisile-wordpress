<?php
/**
 * Site footer, converted from thulisile.africa.
 *
 * @package Thulisile
 */
?>
<footer class="footer">
  <div class="container">
    <a href="<?php echo esc_url( home_url( '/' ) ); ?>" class="footer-logo" aria-label="Thulisile"><img src="<?php echo esc_url( get_template_directory_uri() . '/assets/images/logo.png' ); ?>" alt="Thulisile" /></a>
    <ul class="footer-nav">
      <li><a href="<?php echo esc_url( home_url( '/' ) ); ?>">Home</a></li>
      <li><a href="<?php echo esc_url( home_url( '/about/' ) ); ?>">About</a></li>
      <li><a href="<?php echo esc_url( home_url( '/partners/' ) ); ?>">Partnerships</a></li>
      <li><a href="<?php echo esc_url( home_url( '/offerings/' ) ); ?>">Offerings</a></li>
      <li><a href="<?php echo esc_url( home_url( '/media/' ) ); ?>">Media</a></li>
      <li><a href="<?php echo esc_url( home_url( '/contact/' ) ); ?>">Contact</a></li>
    </ul>
    <p class="footer-cta">When you book with Thulisile, you invest in clarity, not motivation. Every message is met with care, usually within two working days.</p>
    <div class="footer-actions">
      <a href="<?php echo esc_url( home_url( '/contact/' ) ); ?>" class="btn btn-light">Book a session</a>
      <a href="<?php echo esc_url( home_url( '/contact/' ) ); ?>" class="btn btn-outline">Submit</a>
    </div>
    <div class="footer-socials">
      <a href="https://www.facebook.com/Thulisile.africa" target="_blank" rel="noopener" aria-label="Facebook">
        <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path d="M13.5 21v-7.5h2.5l.5-3h-3V8.5c0-.9.3-1.5 1.6-1.5H17V4.3c-.3 0-1.3-.1-2.4-.1-2.4 0-4.1 1.5-4.1 4.1v2.2H8v3h2.5V21h3z"/></svg>
      </a>
      <a href="https://www.youtube.com/@ThulisileG" target="_blank" rel="noopener" aria-label="YouTube">
        <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path d="M21.6 7.2c-.2-.9-.9-1.6-1.8-1.8C18.2 5 12 5 12 5s-6.2 0-7.8.4c-.9.2-1.6.9-1.8 1.8C2 8.8 2 12 2 12s0 3.2.4 4.8c.2.9.9 1.6 1.8 1.8C5.8 19 12 19 12 19s6.2 0 7.8-.4c.9-.2 1.6-.9 1.8-1.8.4-1.6.4-4.8.4-4.8s0-3.2-.4-4.8zM10 15V9l5.2 3-5.2 3z"/></svg>
      </a>
      <a href="https://substack.com/@thulisilegalelekile" target="_blank" rel="noopener" aria-label="Substack">
        <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path d="M22.54 8.24H1.46V5.4h21.08v2.84zM1.46 10.81V24L12 18.11 22.54 24V10.81H1.46zM22.54 0H1.46v2.84h21.08V0z"/></svg>
      </a>
    </div>

    <div class="footer-bottom">&copy; <span id="year"></span> Thulisile. All rights reserved.</div>
  </div>
</footer>

<script>document.getElementById('year').textContent = new Date().getFullYear();</script>
<?php wp_footer(); ?>
</body>
</html>
