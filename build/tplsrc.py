"""The page template in one piece (29 Dec 2026). tpl.html holds the cards and their words; the front screen lives beside it in
front.css and front.js so that file can be worked on without scrolling past everything else. A line  /*#include front.js*/  in
tpl.html stands for that file. Every script that needs the template reads it through read(), so all of them see the same text
the build publishes. A named file that is missing stops the build: the last good page stays up."""
import os, re
HERE = os.path.dirname(os.path.abspath(__file__))


def read():
    t = open(os.path.join(HERE, 'tpl.html'), encoding='utf-8').read()
    def part(m):
        s = open(os.path.join(HERE, m.group(1)), encoding='utf-8').read()
        return s[:-1] if s.endswith('\n') else s
    return re.sub(r'/\*#include ([a-z]+\.(?:css|js))\*/', part, t)


if __name__ == '__main__':
    import sys
    sys.stdout.write(read())
