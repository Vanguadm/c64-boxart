# VICE and Commodore 64 media

**Summary:** The VICE manual and the libretro VICE core pages define the C64 file formats and how the core names and groups them (M3U playlists, `zip#disk` syntax, the `Commodore - 64` database); they say nothing about box art. They fix which extensions the scanner should treat as ROM files and the native screen size screenshots come in.

## Formats the VICE core loads

The libretro VICE core lists its content extensions as floppies `.d64 .d6z .d71 .d7z .d80 .d81 .d82 .d8z .g64 .g6z .g41 .g4z .x64 .x6z .nib .nbz .d2m .d4m`, tapes `.t64 .tap .tcrt`, read-only memory `.prg .p00 .crt .bin`, and other `.cmd .m3u .vfl .vsf .zip .7z .gz`. https://docs.libretro.com/library/vice/

The core associates C64 content with the `Commodore - 64` database, which is the playlist name the RetroArch exporter defaults to. https://docs.libretro.com/library/vice/

> A M3U file is a simple text file with one disk per line — https://docs.libretro.com/library/vice/

> Path can be absolute or relative to the location of the M3U file. — https://docs.libretro.com/library/vice/

A disk inside a ZIP holding several disks is written `<disks>.zip#<disk>.d64`, the same `archive#file` shape RetroArch playlists use, which is why the RetroArch exporter keys playlist entries on the archive's basename. https://docs.libretro.com/library/vice/

ZIPs are extracted to a temporary directory under saves and not repacked. https://docs.libretro.com/library/vice/

## Screen geometry

> The VICE C64 core's base width is 384 — https://docs.libretro.com/library/vice/

The base height is 272 for PAL and 247 for NTSC, so native screenshots and title screens arrive at 384 x 272 or 384 x 247. https://docs.libretro.com/library/vice/

## Format notes from the VICE manual

T64 is a C64S tape image format with drawbacks; the manual recommends D64, TAP or P00 depending on use, supports only file type 1, and allows at most 63 files per image. https://vice-emu.sourceforge.io/vice_toc.html

> Since the format has various drawbacks (see further below), we recommend to use other formats (D64, TAP, P00 - depending on the usecase). — https://vice-emu.sourceforge.io/vice_toc.html

A standard D64 is 174848 bytes, 683 sectors of 256 bytes on 35 tracks, with at most 144 directory entries; the disk name sits at `$90-$9F` of the BAM sector, padded with `$A0`. https://vice-emu.sourceforge.io/vice_toc.html

> The standard D64 is a 174848 byte file comprised of 256 byte sectors arranged in 35 tracks with a varying number of sectors per track for a total of 683 sectors. — https://vice-emu.sourceforge.io/vice_toc.html

A CRT cartridge image starts with the 16-byte signature `C64 CARTRIDGE   `, a header length (minimum `$40`), a version, a hardware type and a 32-byte upper-case cartridge name at `$0020-$003F`. https://vice-emu.sourceforge.io/vice_toc.html

A PC64 file (`.P00` to `.P99`) starts with the ASCII string `C64File` and carries the PETASCII filename at `$08-$17`, padded with `$00`; the extension digit rises when two files would share a DOS name. https://vice-emu.sourceforge.io/vice_toc.html

A TAP file starts with `C64-TAPE-RAW`, carries the TAP version at `$0C`, the platform at `$0D` (0 = C64) and the video standard at `$0E` (0 = PAL, 1 = NTSC). https://vice-emu.sourceforge.io/vice_toc.html

## Licence

The VICE cores are GPLv2 and the VICE manual carries the GNU General Public License; neither says anything about box art. https://docs.libretro.com/library/vice/

## What this means for the tool

The scanner's `RomFormat` covers d64, g64, d71, d81, t64, tap, crt, prg, p00 and zip; `m3u`, `d80`, `d82`, `x64`, `nib`, `tcrt`, `bin`, `7z` and `gz` are documented extensions not yet scanned and are the first candidates for `RomFormat` growth. [derived]

The embedded names in D64 (disk name), CRT (cartridge name) and P00 (filename) headers are a possible third identification signal after hash and filename; not used in v1. [derived]
