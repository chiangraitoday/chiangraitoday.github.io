"""The story page "A year of air in Chiang Rai": /year/ (English, US AQI) and /th/year/ (Thai, PM2.5). 26 Dec 2026.
The two pages are finished files in ../assets/year/ (made in the lab repo, chiang-rai-today/drafts/year/); nothing in them changes from hour to hour.
This copies them and their pictures into ../_site, adds the visit counter the other pages use, and lists both in the sitemap. Runs at the end of site.py;
a problem here never stops the build."""
import json, os, re, shutil
SRC, SITE = '../assets/year', '../_site'


def main():
    cfg = json.load(open('../site.json'))
    m = re.search(r'<script data-goatcounter=[^>]*></script>', open(os.path.join(SITE, 'index.html'), encoding='utf-8').read())
    for L, d in (('en', 'year'), ('th', 'th/year')):
        s = open(os.path.join(SRC, L + '.html'), encoding='utf-8').read()
        os.makedirs(os.path.join(SITE, d), exist_ok=True)
        open(os.path.join(SITE, d, 'index.html'), 'w', encoding='utf-8').write(s.replace('<!--counter-->', m.group(0) if m else '', 1))
    for f in os.listdir(SRC):
        if f.endswith('.jpg'): shutil.copy(os.path.join(SRC, f), os.path.join(SITE, 'year', f))
    p = os.path.join(SITE, 'sitemap.xml')
    if cfg.get('index') and os.path.exists(p):
        x, b = open(p).read(), cfg['url']
        if b + 'year/' not in x and 'xmlns:xhtml' in x:
            pair = f'<xhtml:link rel="alternate" hreflang="en" href="{b}year/"/><xhtml:link rel="alternate" hreflang="th" href="{b}th/year/"/>'
            open(p, 'w').write(x.replace('</urlset>', ''.join(f'<url><loc>{b}{d}/</loc>{pair}<changefreq>yearly</changefreq></url>' for d in ('year', 'th/year')) + '</urlset>'))
    print('year story: 2 pages')
