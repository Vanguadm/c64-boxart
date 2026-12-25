# Naming conventions: TOSEC and No-Intro

**Summary:** TOSEC names are `Title version (demo) (date)(publisher)(system)(video)(country)(language)(copyright status)(development status)(media type)(media label)[dump info flags][more info]` with `Title (date)(publisher)` the minimum; No-Intro names are `[BIOS flag] Title (Region) (Languages) (Version) (Devstatus) (Additional) (Special) (License) [Status]` with only Title and Region mandatory. Both move a leading article to the end after a comma. core/naming.py parses both.

## TOSEC

> "Title (date)(publisher)" is the bare minimum required for a renamed image. — https://www.tosecdev.org/tosec-naming-convention

The full single-image order is `Title version (demo) (date)(publisher)(system)(video)(country)(language)(copyright status)(development status)(media type)(media label)[dump info flags][more info]`. https://www.tosecdev.org/tosec-naming-convention

Leading "The" or "A" (and their non-English equivalents) move to the end of the title after a comma. https://www.tosecdev.org/tosec-naming-convention

Dates take the shapes `(1985)`, `(199x)`, `(19xx)`, `(YYYY-MM-DD)`, `(19xx-MM)`; an unknown publisher is a hyphen; several publishers are joined with " - " in alphabetical order without Ltd/Inc suffixes. https://www.tosecdev.org/tosec-naming-convention

Country codes are ISO 3166-1 alpha-2 in upper case, several joined with a hyphen `(DE-FR)`; languages are ISO 639-1 in lower case, several joined with a hyphen `(de-fr)` or `(M3)` for three or more; English is the default and a country flag implies its language. https://www.tosecdev.org/tosec-naming-convention

Media types are Disc, Disk, File, Part, Side, Tape, as in `(Disk 1 of 2)` or `(Tape 2 of 2 Side B)`, with two-digit padding from ten disks; the media label is always the last round-bracket flag before any square-bracket flags. https://www.tosecdev.org/tosec-naming-convention

Dump info flags are `[cr]`, `[f]`, `[h]`, `[m]`, `[p]`, `[t]`, `[tr]`, `[o]`, `[u]`, `[v]`, `[b]`, `[a]`, `[!]`, and `[...]` carries more info such as `[aka House of TOSEC]`. https://www.tosecdev.org/tosec-naming-convention

Versions are written `v x.yy`, `Rev x` or `vYYYYMMDD` without parentheses, between the title and the date; `(demo)` is the only group followed by a space before the next opening parenthesis. https://www.tosecdev.org/tosec-naming-convention

> This is the only case where there should be a space between a closing and the following opening parenthesis. — https://www.tosecdev.org/tosec-naming-convention

Characters disallowed in mainstream filesystems cannot be used, and long compilations can hit the 255-character filename limit. https://www.tosecdev.org/tosec-naming-convention

## No-Intro

> The only mandatory elements are Title and Region. All other elements are optional. — https://wiki.no-intro.org/index.php?title=Naming_Convention

The order is `[BIOS flag] Title (Region) (Languages) (Version) (Devstatus) (Additional) (Special) (License) [Status]`. https://wiki.no-intro.org/index.php?title=Naming_Convention

Titles are 7-bit ASCII, named after the box title first, one title across regions in the priority US English, Europe English, Japanese; a leading common article moves to the end after a comma; subtitles are separated by " - ". https://wiki.no-intro.org/index.php?title=Naming_Convention

> If the first word is a common article then it will be moved to the end of the main title and separated with a comma. This includes non English common articles too. — https://wiki.no-intro.org/index.php?title=Naming_Convention

Allowed characters are `a-z A-Z 0-9 SPACE $ ! # % ' ( ) + , - . ; = @ [ ] ^ _ { } ~`; `\ / : * ? " < > |` and the backtick are not allowed, and a name may not start or end with a space or a dot. https://wiki.no-intro.org/index.php?title=Naming_Convention

Region is the primary region only; a game in all three major territories is `(World)`, in two of them both are listed separated by a comma and a space, and in two or more European countries `(Europe)`. https://datomatic.no-intro.org/stuff/The%20Official%20No-Intro%20Convention%20(20071030).pdf

Languages are ISO 639-1 codes and the flag appears only when more than one language is present; `(Unl)` marks unlicensed software, `[b]` a bad or hacked dump, `[BIOS]` a BIOS (never a cartridge). https://wiki.no-intro.org/index.php?title=Naming_Convention

## What this means for the tool

Neither convention defines directories or image files; they govern ROM names, which is why core/naming.py feeds core/match.py with a title and region and nothing else. [derived]

The libretro C64 set is keyed to No-Intro names (cartridges, tapes and Preservation Project disks) while most C64 disk collections are TOSEC-named, so matching goes through normalised titles rather than exact names. [derived]
