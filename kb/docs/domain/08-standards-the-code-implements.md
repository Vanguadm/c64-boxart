# Standards the code implements

**Summary:** The fetcher follows RFC 9309 for robots.txt (parse what is parseable; a 4xx robots.txt frees the site; a 5xx or network failure means complete disallow; follow up to five redirects; read at most 500 KiB), using the standard library parser; the store hashes with hashlib and keeps rows in sqlite3; the optional Pillow port writes optimised PNG.

## Robots Exclusion Protocol (RFC 9309) in adapters/sources/fetcher.py

> If the crawler successfully downloads the robots.txt file, the crawler MUST follow the parseable rules. — https://www.rfc-editor.org/rfc/rfc9309.html

> If a server status code indicates that the robots.txt file is unavailable to the crawler, then the crawler MAY access any resources on the server. — https://www.rfc-editor.org/rfc/rfc9309.html

> If the robots.txt file is unreachable due to server or network errors, this means the robots.txt file is undefined and the crawler MUST assume complete disallow. — https://www.rfc-editor.org/rfc/rfc9309.html

Crawlers must try to parse each line and use the parseable rules, follow a robots.txt reached within five consecutive redirects in the context of the initial authority, and need not read more than 500 kibibytes of it. https://www.rfc-editor.org/rfc/rfc9309.html

The standard library's `urllib.robotparser.RobotFileParser.can_fetch(useragent, url)` answers whether a user agent may fetch a URL under the parsed rules; the fetcher feeds it the robots.txt body it downloaded itself so the status-code rules above are applied first. https://docs.python.org/3/library/urllib.robotparser.html

API endpoints whose use is governed by published terms (GitHub's REST API, the Wikidata query service, the Commons Action API) are listed per source in `Source.robots_exempt_hosts`; every other host goes through robots.txt. [derived]

## Hashing and the store

`hashlib` provides SHA-256 for content addressing (`objects/<sha256>`) and SHA-1 for ROM identification, matching the hashes TOSEC and ScreenScraper speak. https://docs.python.org/3/library/hashlib.html

`sqlite3` holds the graph (games, releases, roms, sources, assets, pending) in one file next to the objects, with foreign keys on. https://docs.python.org/3/library/sqlite3.html

## Images

Pillow's PNG writer takes `optimize` and `compress_level` (0 to 9); with `optimize` true the level is 9 regardless, and PNG text chunks are size-limited. The Pillow image port saves with `optimize=True`; the stdlib port passes PNG through unchanged and refuses to convert. https://pillow.readthedocs.io/en/stable/handbook/image-file-formats.html

> When optimize option is True compress_level has no effect (it is set to 9 regardless of a value passed). — https://pillow.readthedocs.io/en/stable/handbook/image-file-formats.html
