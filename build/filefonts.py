"""Fonts for a page that the build opens as a file (30 Dec 2026).
Since 29 Dec 2026 the two typefaces are served from our own site, at /fonts/... . The build's own Chrome (og_make.py for the share
pictures and the Facebook cards, page_test.py for the page test) opens the finished page as a file, and to a file /fonts/ means the
top of the disk. So from 29 Dec 16:22 no font loaded there: every Thai letter in those pictures was an empty box, the English was
in the machine's own letters, and the page fit check measured the wrong letters.
here(text, folder, site) gives back the page with those addresses pointed at the fonts folder as seen from the folder the copy is
opened in. Only for copies the build itself looks at: a page that is published is never changed by this."""
import os, re


def here(s, folder, site):
    fonts = os.path.join(site, 'fonts')
    rel = os.path.relpath(fonts, folder).replace(os.sep, '/')
    s = s.replace('url(/fonts/', f'url({rel}/')

    def sheet(m):      # a page that links the font sheet (the guides, the year page): the sheet goes into the copy, with the same change
        try: return '<style>' + open(os.path.join(fonts, 'fonts.css'), encoding='utf-8').read().replace('url(/fonts/', f'url({rel}/') + '</style>'
        except OSError: return m.group(0)
    return re.sub(r'<link[^>]*href="/fonts/fonts\.css"[^>]*>', sheet, s)


def found(site): return os.path.isfile(os.path.join(site, 'fonts', 'fonts.css'))
