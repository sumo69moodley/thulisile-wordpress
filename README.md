# Thulisile, WordPress build

WordPress version of [thulisile.africa](https://thulisile.africa/), with the same design, pages and images.

**Live preview:** [https://playground.wordpress.net/?blueprint-url=https://raw.githubusercontent.com/sumo69moodley/thulisile-wordpress/main/blueprint.json](https://playground.wordpress.net/?blueprint-url=https://raw.githubusercontent.com/sumo69moodley/thulisile-wordpress/main/blueprint.json)
(runs WordPress in your browser through WordPress Playground; the first load takes about 20 seconds. Admin login: admin / password.)

## Install on a real WordPress site

1. Download [dist/thulisile.zip](dist/thulisile.zip).
2. In WordPress go to **Appearance > Themes > Add New > Upload Theme**, upload the zip and click **Activate**.
3. Activating creates every page below and sets Home as the front page. Permalinks are set to *Post name* if they were not set already.

## Pages

| Page | WordPress URL | Original |
|---|---|---|
| Home | / | index.html |
| About Thulisile | /about/ | about.html |
| Blog | /blog/ | blog.html |
| Bookings &amp; Contact | /contact/ | contact.html |
| Organisational Authenticity | /corporate-strategy/ | corporate-strategy.html |
| Fun to Fit | /fun-to-fit/ | fun-to-fit.html |
| Life Journeys | /life-journeys/ | life-journeys.html |
| Media | /media/ | media.html |
| Offerings | /offerings/ | offerings.html |
| Partners &amp; Clients | /partners/ | partners.html |
| Podcast | /podcast/ | podcast.html |
| Reflections | /reflections/ | reflections.html |
| Crossing the Threshold | /crossing-the-threshold/ | crossing-the-threshold.html |
| Eternal Echo | /eternal-echo/ | eternal-echo.html |
| Harvest Horizons | /harvest-horizons/ | harvest-horizons.html |
| Lantern Light, Deep Waters | /lantern-light-deep-waters/ | lantern-light-deep-waters.html |
| The Lantern Legacy | /the-lantern-legacy/ | the-lantern-legacy.html |
| Twilight Trails | /twilight-trails/ | twilight-trails.html |

## How it works

* thulisile/ is a classic WordPress theme. header.php and footer.php hold the site's navigation and footer; assets/ holds the original stylesheet, script and images.
* Each page is a normal WordPress page (**Pages > All Pages**) with the original layout in a Custom HTML block, so text can be edited in WordPress. Links written as {{home}}about/ and images as {{theme}}/assets/... are filled in automatically on any domain.
* The contact form posts to WordPress and emails the site's admin address (**Settings > General**).
* Pages edited in WordPress are never overwritten when the theme is updated.

## Re-sync from the live site

scripts/build_theme.py rebuilds everything from thulisile.africa. On GitHub: **Actions > Build WordPress theme > Run workflow**. Locally: python3 scripts/build_theme.py.
