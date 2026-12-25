# RetroArch thumbnails and the libretro-thumbnails set

**Summary:** RetroArch finds a thumbnail at `thumbnails/<Playlist Name>/Named_Boxarts/<Game Name>.png`, where the Game Name is the playlist label (not the ROM filename), nine characters are replaced by `_`, and the repository set is PNG only and fair-use community art with no licence file.

## Folder layout

The root is RetroArch's thumbnails directory, and under it one folder per playlist, named after the playlist without `.lpl`, holding the three type folders. https://docs.libretro.com/guides/roms-playlists-thumbnails/

> Playlist Name folder with the exact same name as the playlist, except without .lpl at the end. — https://docs.libretro.com/guides/roms-playlists-thumbnails/

> Named_Boxarts subfolder for boxart/cover art — https://docs.libretro.com/guides/roms-playlists-thumbnails/

> Named_Snaps subfolder for in-game snapshots — https://docs.libretro.com/guides/roms-playlists-thumbnails/

> Named_Titles subfolder for in-game introductory title screens — https://docs.libretro.com/guides/roms-playlists-thumbnails/

The canonical template written in the repository README is `thumbnails/Playlist Name/Named_Type/Game Name.png`. https://github.com/libretro-thumbnails/libretro-thumbnails

The Commodore 64 database system is named `Commodore - 64`, sourced from No-Intro cartridges, tapes and Preservation Project disk images, so the default playlist folder for this platform is `Commodore - 64`. https://github.com/libretro/libretro-database


The dedicated thumbnail repository for the platform is `Commodore_-_64` and holds Named_Boxarts, Named_Logos, Named_Snaps and Named_Titles. https://github.com/libretro-thumbnails/Commodore_-_64

## What the filename must match

The filename is the game name shown in the playlist, which the docs define as the playlist item label, not the file on disk. https://docs.libretro.com/guides/roms-playlists-thumbnails/

The docs define the term Game Name as the name displayed within a playlist, not the filename of the underlying file, and treat it as synonymous with the playlist item label. https://docs.libretro.com/guides/roms-playlists-thumbnails/

> Name a PNG image file with a base filename that matches a game title displayed in a playlist. — https://docs.libretro.com/guides/roms-playlists-thumbnails/

In a playlist the label is the field used to find thumbnails, and `db_name` picks the thumbnail set. https://docs.libretro.com/guides/roms-playlists-thumbnails/

> The name shown in the menu, which is also used to find thumbnails. — https://docs.libretro.com/guides/roms-playlists-thumbnails/

> The database playlist the entry belongs to, such as Nintendo - Game Boy.lpl . It picks the thumbnails and the icon. — https://docs.libretro.com/guides/roms-playlists-thumbnails/

Since RetroArch 1.17.0 three match techniques are tried in order: the ROM file name, the game name, then the game name cut at the first round bracket. A thumbnail named after the ROM file stem therefore works even when the label differs. https://docs.libretro.com/guides/roms-playlists-thumbnails/

> For RetroArch version 1.17.0 or later, you may hit download up to 3 times to try the flexible matches. — https://docs.libretro.com/guides/roms-playlists-thumbnails/

## Characters replaced by `_`

The characters `&*/:<>?|"` appearing in a playlisted game title must be replaced with `_` in the thumbnail filename. https://github.com/libretro-thumbnails/libretro-thumbnails

> in playlisted game titles must be replaced with — https://docs.libretro.com/guides/roms-playlists-thumbnails/

> is an invalid character and must be replaced with — https://docs.libretro.com/guides/roms-playlists-thumbnails/

The repository's own check command lists the set as `&`, `*`, `:`, backtick, `<`, `>`, `?`, `\`, `|`, `"`; the exporter replaces all of those plus `/`. https://github.com/libretro-thumbnails/libretro-thumbnails

## Image format and size

Repository images must be PNG; RetroArch builds later than 1.19.1 can read jpg, bmp and tga locally, but the repository and the thumbnail server do not carry them, so the exporter writes PNG only. https://github.com/libretro-thumbnails/libretro-thumbnails

> Images with native width larger than 512px should be scaled down to 512px wide — https://github.com/libretro-thumbnails/libretro-thumbnails

The 512 px rule is a repository contribution guideline; local thumbnails are resized by the menu driver, so the exporter offers it as an option rather than forcing it. [derived]

## Licence

The repository names its sources as contributors, scanners and collectors and attributes the art itself to the games' developers and publishers; no licence file or Creative Commons grant is stated. The tool therefore records every libretro-thumbnails asset as `fair-use-grey`. https://github.com/libretro-thumbnails/libretro-thumbnails

> The game art itself and promotional art originates from the work of each respective game's developers and publishers. — https://github.com/libretro-thumbnails/libretro-thumbnails

The database that names the games is CC-BY-SA-4.0. https://github.com/libretro/libretro-database

## Playlist file facts the exporter reads

> Each playlist is a plain text file with an extension of .lpl . RetroArch 1.7.5 and later uses a JSON playlist format, although the backwards compatibility remains for the deprecated "6-Line" playlist format. — https://docs.libretro.com/guides/roms-playlists-thumbnails/

> Full path to the content. A file inside an archive is written as archive.zip#file.ext . — https://docs.libretro.com/guides/roms-playlists-thumbnails/

The exporter reads `items[].path` and `items[].label` from a JSON playlist when one is given; without a playlist it names files after the ROM stem, which the first match technique accepts. [derived]

## Limits worth knowing

The Playlist Thumbnails Updater overwrites custom thumbnails for any game that has a server thumbnail, so an exported set can be replaced by RetroArch itself. https://docs.libretro.com/guides/roms-playlists-thumbnails/

> Make sure filenames are Windows file system compatible, and are not too long — https://github.com/libretro/libretro-database

## Measured on 2026-12-24

The `Named_Boxarts` subtree of the Commodore_-_64 repository held 2,886 PNG entries when recorded with the git-trees API (root tree, then the folder's tree); the GitHub contents API returned only the first 1,000 and the recursive whole-repository tree came back truncated at 58,758 entries, which is why the adapter reads the folder's own tree. [derived]
