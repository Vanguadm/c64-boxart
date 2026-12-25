# Wikidata and Wikimedia Commons: data, API etiquette and licence

**Summary:** Wikidata's structured data is CC0 and is read with SPARQL at query.wikidata.org; Commons files each carry their own licence, read from `imageinfo` `extmetadata`; Commons hosts no fair-use covers, so free C64 box art there is rare; every request needs a descriptive User-Agent with contact details, made in series, as GET, in JSON, with `maxlag` when nobody is waiting.

## Licence of the data and of the files

> All structured data (i.e. the main, Property, Lexeme, and EntitySchema namespaces) is released into the public domain under Creative Commons Zero. — https://www.wikidata.org/wiki/Wikidata:Licensing

> Files are available under licenses specified on their description page. — https://commons.wikimedia.org/wiki/Commons:Licensing

Commons accepts only media that are explicitly freely licensed or in the public domain in the United States and the source country. https://commons.wikimedia.org/wiki/Commons:Licensing

Commons does not accept fair-use files such as non-free covers, and scans of copyrighted artwork such as covers are generally not allowed, which is why the Commons adapter finds few C64 box fronts and why the tool never treats a Commons file as free without reading its licence. https://commons.wikimedia.org/wiki/Commons:Fair_use

> Scans or reproductive photographs of copyrighted artwork, especially book covers, album/CD covers, etc. — https://commons.wikimedia.org/wiki/Commons:Licensing

Reusers must verify the copyright status of each image themselves, must not hotlink, and must credit the content creator rather than the uploader; the tool copies the bytes, records the licence short name and the Artist field, and writes them to NOTICE.md. https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia

> If the uploader is not the content creator, it is the content creator who must be credited, not the uploader. — https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia

CC BY and CC BY-SA require a credit line naming the author, the title and the URI; CC0 and public domain do not require one but attribution is encouraged, which is why `attribution_required` is true for `cc-by` and `cc-by-sa` and false for `cc0` and `public-domain` in core/taxonomy.py. https://commons.wikimedia.org/wiki/Commons:Credit_line

## User-Agent and request etiquette (adapters/sources/fetcher.py)

> As of February 15, 2010, Wikimedia sites require a HTTP User-Agent header for all requests. — https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_User-Agent_Policy

> Set an informative User-Agent string with contact information, or you may be IP-blocked without notice. — https://www.mediawiki.org/wiki/API:Etiquette

The policy's generic format is `<client name>/<version> (<contact information>) <library/framework name>/<version>`, generic agents such as curl or Python-urllib must not be used alone, and automated agents should include the string "bot"; the tool's default User-Agent follows that shape. https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_User-Agent_Policy

> Make your requests in series rather than in parallel, by waiting for one request to finish before sending a new request. — https://www.mediawiki.org/wiki/API:Etiquette

> All new API users should use JSON. — https://www.mediawiki.org/wiki/API:Etiquette

Non-interactive tasks pass the `maxlag` parameter, reads use GET so they are cacheable, and a `ratelimited` error means retrying with exponential backoff. https://www.mediawiki.org/wiki/API:Etiquette

> There is no hard speed limit on read requests, but be considerate and try not to take a site down. — https://www.mediawiki.org/wiki/API:Etiquette

## Query service rules

Text or fuzzy search with FILTER(REGEX) is an antipattern on the query service, and very large result sets belong to dumps; the catalog query asks for every C64 video game, which is a few thousand rows, and matching is done locally. https://www.wikidata.org/wiki/Wikidata:Data_access

OPTIONAL clauses are kept separate because one clause with several triples only matches when all of them do; the catalog query has one OPTIONAL each for publisher and date. https://www.wikidata.org/wiki/Wikidata:SPARQL_tutorial

## Items and properties the adapter uses

Commodore 64 is `Q99775`, video game is `Q7889`, platform is `P400`, image is `P18`, publisher is `P123`, publication date is `P577`. https://www.wikidata.org/wiki/Q99775

P577 is the date a work was first published or released, so for a multi-platform game it is not the C64 release year; the adapter records it only when it is 1982 or later. https://www.wikidata.org/wiki/Property:P577

> date or point in time when a work or product was first published or released — https://www.wikidata.org/wiki/Property:P577

P18 values are Commons filenames with an image extension, and placeholder names such as "no image" are disallowed by the property's format constraint. https://www.wikidata.org/wiki/Property:P18

## imageinfo

`prop=imageinfo` with `iiprop=url|extmetadata|size|mime|sha1` returns the file URL, dimensions, mime and sha1; licence and credit live in `extmetadata` (LicenseShortName, Artist, Credit, AttributionRequired). Underscores in File: titles are normalised to spaces in the response. Files on Commons must be asked of commons.wikimedia.org's API, not another wiki's. https://www.mediawiki.org/wiki/API:Imageinfo

Files that live on Commons appear missing when asked of another wiki's API. https://www.mediawiki.org/wiki/API:Imageinfo
