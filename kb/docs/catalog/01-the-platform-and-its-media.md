# The platform and its media

**Summary:** The Commodore 64 shipped from 1982 to 1994 in NTSC and PAL versions; cartridges (16 KB unless bank-switched, about 300 released, mostly in the first two and a half years) gave way to disk in North America and tape in Europe; the 1541 holds 170 KB on a single-sided 5¼-inch disk and a Datasette side about 100 KB in standard format. These facts fix the `Region`, `RomFormat` and `Release.year` vocabularies.

## Commodore 64

Introduced at the January 1982 Consumer Electronics Show, in volume production in spring 1982 and shipping from August 1982 at US$595; the portable SX-64 followed in 1983, the redesigned 64C in 1986, the Games System console in 1990, and the machine was discontinued in April 1994. https://en.wikipedia.org/wiki/Commodore_64

Produced in NTSC and PAL versions (CPU 1.023 MHz and 0.985 MHz respectively), which is why the taxonomy carries both `Region` and a video standard note rather than conflating them. https://en.wikipedia.org/wiki/Commodore_64

In the United States disks became the near-universal format, with few cassette programs after 1983 and cartridges mainly in the first two years; in the UK and Europe almost all software came on cassette and a handful of PAL-region games used bank-switched cartridges; the machine failed in Japan within about six months. https://en.wikipedia.org/wiki/Commodore_64

The cartridge slot's standard capacity limit was 16 KB, later exceeded by bank-switched cartridges; around 300 cartridges were released, mostly in the first two and a half years. https://en.wikipedia.org/wiki/Commodore_64

Disk storage came through the serial bus (the 1541) and later the 800 KB 3.5-inch 1581; tape through the 300-baud Datasette interface. https://en.wikipedia.org/wiki/Commodore_64

The page is not a game catalog but names Radar Rat Race and International Soccer (cartridges), Ultima VI (1991, the last major North American release) and The Simpsons (the last arcade conversion). https://en.wikipedia.org/wiki/Commodore_64

## Commodore 64 Games System

Released December 1990 at £99, Europe only, cartridge only, with games also compatible with the original C64; the bundled cartridge held Fiendish Freddy's Big Top O'Fun, International Soccer, Flimbo's Quest and Klax. About 20,000 units shipped and about 2,000 sold. https://en.wikipedia.org/wiki/Commodore_64_Games_System

## Commodore 1541

Released 1982 (first labelled VIC-1541) at US$399 and discontinued 1993; revisions 1541C (1986) and 1541-II (1988). A single-sided double-density 5¼-inch disk holds 170 KB under CBM DOS 2.6: 35 tracks of 17 to 21 sectors of 256 bytes, track 18 reserved for the header, BAM and directory; the mechanism can reach tracks 36 to 40, used by copy protection. The page names no C64 games, only fast loaders and cartridges such as Epyx Fast Load, Final Cartridge and Action Replay. https://en.wikipedia.org/wiki/Commodore_1541

## Commodore Datasette

Compact cassettes at about 50 bytes per second effective, roughly 100 kByte per 30-minute side in standard format and about 1,000 kByte with turbo-tape loaders; the medium of choice in most of Europe for years, while 90% of new US C64 owners had a disk drive by 1983. Pulse timings differ slightly between NTSC and PAL machines. The page's only game mention is Gunship (MicroProse reported 80% of its 100,000 UK sales on cassette in 1987). https://en.wikipedia.org/wiki/Commodore_Datasette

## What this means for the tool

`RomFormat` covers the three physical media (cartridge `crt`, disk `d64`/`g64`/`d71`/`d81`, tape `t64`/`tap`) plus file-level forms (`prg`, `p00`) and the `zip` container; a region of `europe` with a tape image and `usa` with a disk image are the expected pairings, not rules. [derived]

`Release.year` is only accepted from 1982 onward because nothing shipped for the machine before it did. [derived]
