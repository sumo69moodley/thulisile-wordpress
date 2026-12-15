#!/usr/bin/env python3
"""Build the Thulisile WordPress theme from the live static site.

Crawls SOURCE_URL (default https://thulisile.africa/), copies its stylesheet,
script and images, and turns every page into a WordPress page so the site
looks exactly the same but is managed in WordPress.

Output (relative to the repository root):
  thulisile/            the WordPress theme (upload as a zip, or copy to wp-content/themes)
  dist/thulisile.zip    ready-to-upload theme zip
  blueprint.json        WordPress Playground blueprint for the live preview
  README.md

Run again at any time to re-sync from the live site (GitHub Actions does it on demand).
"""
import hashlib
import json
import os
import re
import shutil
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

SOURCE = os.environ.get("SOURCE_URL", "https://thulisile.africa/").rstrip("/") + "/"
ROOT = Path(os.environ.get("OUT_DIR", Path(__file__).resolve().parent.parent))
REPO = os.environ.get("GITHUB_REPOSITORY", "sumo69moodley/thulisile-wordpress")
BRANCH = os.environ.get("BRANCH", "main")
THEME_SLUG = "thulisile"
THEME = ROOT / THEME_SLUG
CONTENT = THEME / "content"
ASSETS = THEME / "assets"

SOURCE_HOST = urllib.parse.urlparse(SOURCE).netloc
SKIP_SCHEMES = ("http:", "https:", "mailto:", "tel:", "data:", "javascript:", "sms:", "whatsapp:")

warnings = []


def warn(msg):
    warnings.append(msg)
    print("WARNING:", msg, file=sys.stderr)


def fetch(path, binary=False):
    url = urllib.parse.urljoin(SOURCE, path)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (thulisile-wp-builder)"})
    last = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
                return data if binary else data.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            last = e
        except Exception as e:  # network hiccup
            last = e
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Could not fetch {url}: {last}")


def slug_for(page_path):
    p = page_path
    if p.endswith(".html"):
        p = p[:-5]
    elif p.endswith(".htm"):
        p = p[:-4]
    if p == "index" or p == "":
        return "home"
    if p.endswith("/index"):
        p = p[:-6]
    return re.sub(r"[^a-z0-9-]+", "-", p.lower().replace("/", "-")).strip("-") or "home"


def page_token(slug, rest=""):
    return "{{home}}" + ("" if slug == "home" else slug + "/") + rest


def classify(url, base_dir):
    """Return ('page', path, suffix) | ('asset', path, suffix) | None for a URL found in the site."""
    u = url.strip()
    if not u or u.startswith("#") or u.startswith("{{"):
        return None
    parsed = urllib.parse.urlparse(u)
    if parsed.scheme in ("http", "https") or u.startswith("//"):
        if parsed.netloc.lower().removeprefix("www.") != SOURCE_HOST.lower().removeprefix("www."):
            return None
        u = parsed.path.lstrip("/") + (("?" + parsed.query) if parsed.query else "") + (("#" + parsed.fragment) if parsed.fragment else "")
        base_dir = ""
    elif u.lower().startswith(SKIP_SCHEMES) or ":" in u.split("/")[0]:
        return None
    m = re.match(r"([^?#]*)(.*)", u)
    path, suffix = m.group(1), m.group(2)
    if path.startswith("/"):
        full = path.lstrip("/")
    else:
        full = os.path.normpath(os.path.join(base_dir, path)).replace("\\", "/")
        if full == ".":
            full = ""
    if full.startswith(".."):
        return None
    if full == "" or full.endswith("/"):
        full = full + "index.html"
    if re.search(r"\.html?$", full):
        return ("page", full, suffix)
    if "." not in full.split("/")[-1]:
        # extension-less link, treat as a page (e.g. /about)
        return ("page", full + ".html", suffix)
    return ("asset", full, suffix)


ATTR_RE = re.compile(r"""(\s(?:href|src|poster|data-src|data-bg|data-background|data-image|action)\s*=\s*)(["'])(.*?)\2""", re.I | re.S)
SRCSET_RE = re.compile(r"""(\s(?:srcset|data-srcset)\s*=\s*)(["'])(.*?)\2""", re.I | re.S)
CSSURL_RE = re.compile(r"""url\(\s*(["']?)([^)"']+)\1\s*\)""", re.I)


def rewrite_html(html, base_dir, pages_found, assets_found):
    def sub_url(url):
        c = classify(url, base_dir)
        if not c:
            return url
        kind, path, suffix = c
        if kind == "page":
            pages_found.add(path)
            frag = suffix[suffix.index("#"):] if "#" in suffix else ""
            return page_token(slug_for(path), frag)
        assets_found.add(path)
        return "{{theme}}/assets/" + path + suffix

    def attr(m):
        return m.group(1) + m.group(2) + sub_url(m.group(3)) + m.group(2)

    def srcset(m):
        parts = []
        for item in m.group(3).split(","):
            bits = item.strip().split()
            if bits:
                bits[0] = sub_url(bits[0])
            parts.append(" ".join(bits))
        return m.group(1) + m.group(2) + ", ".join(parts) + m.group(2)

    def cssurl(m):
        return "url(" + m.group(1) + sub_url(m.group(2)) + m.group(1) + ")"

    html = ATTR_RE.sub(attr, html)
    html = SRCSET_RE.sub(srcset, html)
    html = re.sub(r"""(style\s*=\s*)(["'])(.*?)\2""", lambda m: m.group(1) + m.group(2) + CSSURL_RE.sub(cssurl, m.group(3)) + m.group(2), html, flags=re.I | re.S)
    html = re.sub(r"(<style[^>]*>)(.*?)(</style>)", lambda m: m.group(1) + CSSURL_RE.sub(cssurl, m.group(2)) + m.group(3), html, flags=re.I | re.S)
    return html


def tokens_to_php(html):
    """Swap {{home}}/{{theme}} tokens for PHP so header.php/footer.php work on any domain."""
    html = re.sub(r"\{\{home\}\}([^\"'\s<>]*)", lambda m: "<?php echo esc_url( home_url( '/" + m.group(1) + "' ) ); ?>", html)
    html = re.sub(r"\{\{theme\}\}([^\"'\s<>,]*)", lambda m: "<?php echo esc_url( get_template_directory_uri() . '" + m.group(1) + "' ); ?>", html)
    return html


def strip_active(html):
    def fix(m):
        classes = [c for c in m.group(2).split() if c not in ("active", "current")]
        return (' class=' + m.group(1) + " ".join(classes) + m.group(1)) if classes else ""
    return re.sub(r"""\sclass=(["'])(.*?)\1""", fix, html)


def between(text, start_re, end_re):
    s = re.search(start_re, text, re.I | re.S)
    if not s:
        return None, None, None
    e = re.search(end_re, text[s.end():], re.I | re.S)
    if not e:
        return None, None, None
    return s.start(), s.end() + e.end(), text[s.start(): s.end() + e.end()]


def title_parts(doc_title, slug):
    if slug == "home":
        return "Home"
    parts = [p.strip() for p in re.split(r"\s[|–—-]\s", doc_title) if p.strip()]
    others = [p for p in parts if p.lower() != "thulisile"]
    return others[0] if others else slug.replace("-", " ").title()


def main():
    if THEME.exists():
        shutil.rmtree(THEME)
    CONTENT.mkdir(parents=True)
    ASSETS.mkdir(parents=True)

    queue = ["index.html"]
    seen = set()
    pages = []
    assets = set()
    header_php = footer_php = head_extra = None
    footer_scripts = ""
    local_scripts = []
    local_styles = []

    while queue:
        path = queue.pop(0)
        if path in seen:
            continue
        seen.add(path)
        html = fetch(path)
        if html is None:
            warn(f"Linked page not found on the live site: {path}")
            continue
        base_dir = os.path.dirname(path)
        found = set()
        raw = html

        title_m = re.search(r"<title[^>]*>(.*?)</title>", raw, re.I | re.S)
        doc_title = re.sub(r"\s+", " ", title_m.group(1)).strip() if title_m else ""
        desc_m = re.search(r"""<meta\s+[^>]*name=["']description["'][^>]*>""", raw, re.I)
        desc = ""
        if desc_m:
            c = re.search(r"""content=(["'])(.*?)\1""", desc_m.group(0), re.I | re.S)
            desc = c.group(2) if c else ""
        body_m = re.search(r"<body([^>]*)>", raw, re.I)
        body_class = ""
        if body_m:
            bc = re.search(r"""class=(["'])(.*?)\1""", body_m.group(1), re.I)
            body_class = bc.group(2) if bc else ""

        hs, he, header = between(raw, r"<header\b", r"</header>")
        fs, fe, footer = between(raw, r"<footer\b", r"</footer>")
        if header is None or footer is None or not body_m:
            warn(f"{path}: could not find header/footer, skipped")
            continue
        body_content = raw[he:fs]
        after_footer = raw[fe:]
        after_footer = re.split(r"</body>", after_footer, flags=re.I)[0]

        slug = slug_for(path)
        content = rewrite_html(body_content.strip("\n"), base_dir, found, assets)
        # Make contact/enquiry forms without a backend post to WordPress.
        def wire_form(m):
            tag = m.group(0)
            if re.search(r"\saction\s*=", tag, re.I):
                return tag
            tag = re.sub(r"\smethod\s*=\s*([\"']).*?\1", "", tag, flags=re.I)
            return tag[:-1] + ' method="post" action="{{admin_post}}">{{form_fields}}'
        content = re.sub(r"<form\b[^>]*>", wire_form, content, flags=re.I)
        (CONTENT / f"{slug}.html").write_text(content + "\n", encoding="utf-8")
        pages.append({
            "slug": slug,
            "source": path,
            "title": title_parts(doc_title, slug),
            "doc_title": doc_title,
            "description": desc,
            "body_class": body_class,
        })

        if path == "index.html":
            head_m = re.search(r"<head[^>]*>(.*?)</head>", raw, re.I | re.S)
            head = head_m.group(1) if head_m else ""
            # remove things WordPress prints itself or that are per-page
            head = re.sub(r"<meta[^>]+charset[^>]*>", "", head, flags=re.I)
            head = re.sub(r"<meta[^>]+name=[\"'](viewport|description)[\"'][^>]*>", "", head, flags=re.I)
            head = re.sub(r"<title[^>]*>.*?</title>", "", head, flags=re.I | re.S)

            def drop_local_css(m):
                href = re.search(r"""href=(["'])(.*?)\1""", m.group(0), re.I)
                if href and re.search(r"stylesheet", m.group(0), re.I):
                    c = classify(href.group(2), "")
                    if c and c[0] == "asset":
                        local_styles.append(c[1])
                        assets.add(c[1])
                        return ""
                return m.group(0)
            head = re.sub(r"<link\b[^>]*>", drop_local_css, head, flags=re.I)

            def drop_local_js(m):
                src = re.search(r"""src=(["'])(.*?)\1""", m.group(0), re.I)
                if src:
                    c = classify(src.group(2), "")
                    if c and c[0] == "asset":
                        local_scripts.append(("head", c[1]))
                        assets.add(c[1])
                        return ""
                return m.group(0)
            head = re.sub(r"<script\b[^>]*>\s*</script>", drop_local_js, head, flags=re.I)
            head = rewrite_html(head, "", set(), assets)
            head_extra = "\n".join(line for line in (l.rstrip() for l in head.splitlines()) if line.strip())

            header_php = tokens_to_php(strip_active(rewrite_html(header, "", found, assets)))
            footer_php = tokens_to_php(rewrite_html(footer, "", found, assets))

            def take_script(m):
                src = re.search(r"""src=(["'])(.*?)\1""", m.group(0), re.I)
                if src:
                    c = classify(src.group(2), "")
                    if c and c[0] == "asset":
                        local_scripts.append(("footer", c[1]))
                        assets.add(c[1])
                        return ""
                return m.group(0)
            footer_scripts = re.sub(r"<script\b[^>]*>.*?</script>", take_script, after_footer, flags=re.I | re.S)
            footer_scripts = tokens_to_php(rewrite_html(footer_scripts.strip(), "", found, assets))

        for p in sorted(found):
            if p not in seen and p not in queue:
                queue.append(p)

    if not pages or header_php is None:
        sys.exit("No pages could be converted; is the source site reachable?")

    # ---- assets: stylesheets, scripts, images (and anything they reference) ----
    pending = sorted(assets)
    done = set()
    while pending:
        a = pending.pop(0)
        if a in done:
            continue
        done.add(a)
        data = fetch(a, binary=True)
        if data is None:
            warn(f"Asset not found on the live site: {a}")
            continue
        dest = ASSETS / a
        dest.parent.mkdir(parents=True, exist_ok=True)
        if a.endswith(".css"):
            css = data.decode("utf-8", "replace")
            for m in CSSURL_RE.finditer(css):
                c = classify(m.group(2), os.path.dirname(a))
                if c and c[0] == "asset" and c[1] not in done:
                    pending.append(c[1])
            for m in re.finditer(r"""@import\s+(?:url\()?["']([^"')]+)""", css):
                c = classify(m.group(1), os.path.dirname(a))
                if c and c[0] == "asset":
                    pending.append(c[1])
            dest.write_text(css, encoding="utf-8")
        elif a.endswith(".js"):
            js = data.decode("utf-8", "replace")
            # relative image paths inside scripts must point at the theme folder
            def js_asset(m):
                c = classify(m.group(2), os.path.dirname(a))
                if c and c[0] == "asset":
                    pending.append(c[1])
                    return "(window.THULISILE ? THULISILE.assets : '') + " + m.group(1) + c[1] + m.group(1)
                return m.group(0)
            js = re.sub(r"""(["'])((?:\./)?(?:images|img|assets|media|video|videos)/[^"']+)\1""", js_asset, js)
            for line in js.splitlines():
                if re.search(r"\.html", line):
                    warn(f"{a} mentions .html links (check on WordPress): {line.strip()[:120]}")
            dest.write_text(js, encoding="utf-8")
        else:
            dest.write_bytes(data)
        print("asset:", a, len(data), "bytes")

    # ---- version hash so WordPress knows when content changed ----
    h = hashlib.sha256()
    for p in pages:
        h.update((CONTENT / f"{p['slug']}.html").read_bytes())
        h.update(json.dumps(p, sort_keys=True).encode())
    version = h.hexdigest()[:12]

    (CONTENT / "pages.json").write_text(json.dumps({"version": version, "source": SOURCE, "pages": pages}, indent=2) + "\n", encoding="utf-8")

    write_theme_files(header_php, footer_php, head_extra, footer_scripts, local_styles, local_scripts)
    make_screenshot()
    make_zip()
    write_blueprint()
    write_readme(pages)

    print(f"\nBuilt theme with {len(pages)} pages and {len(done)} assets. Content version {version}.")
    if warnings:
        print("\nWarnings:\n - " + "\n - ".join(warnings))


# --------------------------------------------------------------------------
# Theme files
# --------------------------------------------------------------------------

STYLE_CSS = """/*
Theme Name: Thulisile
Theme URI: https://thulisile.africa/
Author: MASK Media / iNCO Creative
Description: WordPress build of thulisile.africa, Silence the Noise. Rise in Authenticity. Activating the theme creates every page of the site (Home, About, Partners, Offerings, the four pillars, Media, Blog, Podcast and Contact) with the original design. The site's own stylesheet lives in assets/.
Version: 1.0.0
Requires at least: 6.0
Requires PHP: 7.4
License: Proprietary
Text Domain: thulisile
*/
"""

FUNCTIONS_PHP = r"""<?php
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
	foreach ( __THULISILE_STYLES__ as $i => $file ) {
		wp_enqueue_style( 'thulisile-' . $i, $uri . '/assets/' . $file, array(), filemtime( $dir . '/assets/' . $file ) );
	}
	wp_add_inline_style( 'thulisile-0', thulisile_wp_css() );
	foreach ( __THULISILE_SCRIPTS__ as $i => $item ) {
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
"""

HEADER_PHP = """<?php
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
__HEAD__
<?php wp_head(); ?>
</head>
<body <?php body_class(); ?>>
<?php wp_body_open(); ?>

__HEADER__
"""

FOOTER_PHP = """<?php
/**
 * Site footer, converted from thulisile.africa.
 *
 * @package Thulisile
 */
?>
__FOOTER__

__SCRIPTS__
<?php wp_footer(); ?>
</body>
</html>
"""

PAGE_PHP = """<?php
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
"""

INDEX_PHP = """<?php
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
"""

SINGLE_PHP = """<?php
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
"""

NOTFOUND_PHP = """<?php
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
"""


def php_array(items):
    def lit(v):
        if isinstance(v, (list, tuple)):
            return "array( " + ", ".join(lit(x) for x in v) + " )"
        return "'" + str(v).replace("\\", "\\\\").replace("'", "\\'") + "'"
    return "array( " + ", ".join(lit(i) for i in items) + " )"


def write_theme_files(header_html, footer_html, head_extra, footer_scripts, styles, scripts):
    (THEME / "style.css").write_text(STYLE_CSS, encoding="utf-8")
    funcs = FUNCTIONS_PHP.replace("__THULISILE_STYLES__", php_array(styles)).replace("__THULISILE_SCRIPTS__", php_array(scripts))
    (THEME / "functions.php").write_text(funcs, encoding="utf-8")
    (THEME / "header.php").write_text(HEADER_PHP.replace("__HEAD__", tokens_to_php(head_extra or "")).replace("__HEADER__", header_html), encoding="utf-8")
    (THEME / "footer.php").write_text(FOOTER_PHP.replace("__FOOTER__", footer_html).replace("__SCRIPTS__", footer_scripts), encoding="utf-8")
    (THEME / "page.php").write_text(PAGE_PHP, encoding="utf-8")
    (THEME / "front-page.php").write_text(PAGE_PHP, encoding="utf-8")
    (THEME / "index.php").write_text(INDEX_PHP, encoding="utf-8")
    (THEME / "single.php").write_text(SINGLE_PHP, encoding="utf-8")
    (THEME / "404.php").write_text(NOTFOUND_PHP, encoding="utf-8")


def make_screenshot():
    try:
        from PIL import Image
    except ImportError:
        warn("Pillow not installed, theme screenshot skipped")
        return
    shot = Image.new("RGB", (1200, 900), (35, 23, 16))
    logo_path = next((p for p in ASSETS.rglob("logo.png")), None)
    if logo_path:
        logo = Image.open(logo_path).convert("RGBA")
        scale = min(800 / logo.width, 400 / logo.height)
        logo = logo.resize((int(logo.width * scale), int(logo.height * scale)), Image.LANCZOS)
        shot.paste(logo, ((1200 - logo.width) // 2, (900 - logo.height) // 2), logo)
    shot.save(THEME / "screenshot.png")


def make_zip():
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    target = dist / f"{THEME_SLUG}.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(THEME.rglob("*")):
            if f.is_file():
                info = zipfile.ZipInfo(f"{THEME_SLUG}/{f.relative_to(THEME).as_posix()}", date_time=(2026, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o644 << 16
                z.writestr(info, f.read_bytes())


def write_blueprint():
    zip_url = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/dist/{THEME_SLUG}.zip"
    bp = {
        "$schema": "https://playground.wordpress.net/blueprint-schema.json",
        "meta": {"title": "Thulisile WordPress preview", "author": "MASK Media"},
        "landingPage": "/",
        "preferredVersions": {"php": "8.3", "wp": "latest"},
        "steps": [
            {"step": "login", "username": "admin", "password": "password"},
            {"step": "setSiteOptions", "options": {"blogname": "Thulisile", "blogdescription": "Silence the Noise. Rise in Authenticity.", "permalink_structure": "/%postname%/"}},
            {"step": "installTheme", "themeData": {"resource": "url", "url": zip_url}, "options": {"activate": True}},
            {"step": "runPHP", "code": "<?php require_once '/wordpress/wp-load.php'; wp_set_current_user( 1 ); if ( function_exists( 'thulisile_import_content' ) ) { thulisile_import_content( true ); } $s = get_page_by_path( 'sample-page' ); if ( $s ) { wp_delete_post( $s->ID, true ); }"},
        ],
    }
    (ROOT / "blueprint.json").write_text(json.dumps(bp, indent=2) + "\n", encoding="utf-8")


def write_readme(pages):
    preview = f"https://playground.wordpress.net/?blueprint-url=https://raw.githubusercontent.com/{REPO}/{BRANCH}/blueprint.json"
    rows = "\n".join(f"| {p['title']} | /{'' if p['slug'] == 'home' else p['slug'] + '/'} | {p['source']} |" for p in pages)
    readme = f"""# Thulisile, WordPress build

WordPress version of [thulisile.africa]({SOURCE}), with the same design, pages and images.

**Live preview:** [{preview}]({preview})
(runs WordPress in your browser through WordPress Playground; the first load takes about 20 seconds. Admin login: admin / password.)

## Install on a real WordPress site

1. Download [dist/{THEME_SLUG}.zip](dist/{THEME_SLUG}.zip).
2. In WordPress go to **Appearance > Themes > Add New > Upload Theme**, upload the zip and click **Activate**.
3. Activating creates every page below and sets Home as the front page. Permalinks are set to *Post name* if they were not set already.

## Pages

| Page | WordPress URL | Original |
|---|---|---|
{rows}

## How it works

* thulisile/ is a classic WordPress theme. header.php and footer.php hold the site's navigation and footer; assets/ holds the original stylesheet, script and images.
* Each page is a normal WordPress page (**Pages > All Pages**) with the original layout in a Custom HTML block, so text can be edited in WordPress. Links written as {{{{home}}}}about/ and images as {{{{theme}}}}/assets/... are filled in automatically on any domain.
* The contact form posts to WordPress and emails the site's admin address (**Settings > General**).
* Pages edited in WordPress are never overwritten when the theme is updated.

## Re-sync from the live site

scripts/build_theme.py rebuilds everything from thulisile.africa. On GitHub: **Actions > Build WordPress theme > Run workflow**. Locally: python3 scripts/build_theme.py.
"""
    (ROOT / "README.md").write_text(readme, encoding="utf-8")


if __name__ == "__main__":
    main()
