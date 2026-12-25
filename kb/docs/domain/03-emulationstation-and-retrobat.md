# EmulationStation, ES-DE and RetroBat

**Summary:** Legacy EmulationStation (RetroPie and its descendants, RetroBat included) finds box art through an `<image>` path inside `gamelist.xml`, written relative to the system folder as `./...`; ES-DE ignores those tags and matches files named exactly after the ROM under `downloaded_media/c64/covers/`. The exporter writes both layouts and merges `gamelist.xml` without touching other tags.

## Legacy EmulationStation: gamelist.xml

> The gamelist.xml file for a system defines metadata for a system's games, such as a name, image (like a screenshot or box art), description, release date, and rating. — https://github.com/RetroPie/EmulationStation/blob/master/GAMELISTS.md

> Everything is enclosed in a <gameList> tag. The information for each game or folder is enclosed in a corresponding tag ( <game> or <folder> ). Each piece of metadata is encoded as a string. — https://github.com/RetroPie/EmulationStation/blob/master/GAMELISTS.md

The file is looked up in three places, the system folder first. https://github.com/RetroPie/EmulationStation/blob/master/GAMELISTS.md

> [SYSTEM_PATH]/gamelist.xml — https://github.com/RetroPie/EmulationStation/blob/master/GAMELISTS.md

Image paths are absolute, or relative to the system games folder with `./`, or relative to home with `~/`. https://github.com/RetroPie/EmulationStation/blob/master/GAMELISTS.md

> a path to an image. This path should be either the absolute to the image, a path relative to the system games folder that starts with "./" (e.g. ./mm2_image.png ), or a path relative to the home directory that starts with "~/" (e.g. ~/.emulationstation/downloaded_images/nes/mm2-image.png ). — https://github.com/RetroPie/EmulationStation/blob/master/GAMELISTS.md

> image - image_path, the path to an image to display for the game (like box art or a screenshot). — https://github.com/RetroPie/EmulationStation/blob/master/GAMELISTS.md

ES prefers relative paths for portability and keeps entries whose files are missing. https://github.com/RetroPie/EmulationStation/blob/master/GAMELISTS.md

> ES will try to write any image paths as relative to the current system games path or relative to the current home directory if it can. — https://github.com/RetroPie/EmulationStation/blob/master/GAMELISTS.md

> ES will keep entries for games and folders that it can't find the files for. — https://github.com/RetroPie/EmulationStation/blob/master/GAMELISTS.md

Text rendering is ASCII only, so names the exporter writes into `<name>` are kept ASCII. https://github.com/RetroPie/EmulationStation/blob/master/GAMELISTS.md

> One thing to be aware of: the EmulationStation text rendering code doesn't currently support Unicode. — https://github.com/RetroPie/EmulationStation/blob/master/GAMELISTS.md

The documented scraped image example is `~/.emulationstation/downloaded_images/nes/Mega Man 2-image.png`, which is the `<Name>-image.png` shape the exporter uses under `./images/` inside the system folder. https://github.com/RetroPie/EmulationStation/blob/master/GAMELISTS.md

> Images will be automatically resized by OpenGL to fit the corresponding <image> tag in the current theme. — https://github.com/RetroPie/EmulationStation/blob/master/GAMELISTS.md

The exporter merges: an existing `gamelist.xml` is parsed, the `<game>` whose `<path>` matches the ROM gets its `<image>` set, every other tag and every other game is written back unchanged, and a game not yet listed is appended with `<path>`, `<name>` and `<image>`. [derived]

## ES-DE

> ES-DE does not use tags inside the gamelist.xml files to find game media but instead matches the media to the names of the game/ROM files. — https://gitlab.com/es-de/emulationstation-de/-/blob/master/USERGUIDE.md

> The default media directory is ~/ES-DE/downloaded_media/<system name>/<media type> — https://gitlab.com/es-de/emulationstation-de/-/blob/master/USERGUIDE.md

The system name for the Commodore 64 is `c64`, and the cover folder is `covers`; the media directories per system are 3dboxes, backcovers, covers, custom, fanart, manuals, marquees, miximages, physicalmedia, screenshots, titlescreens and videos. https://gitlab.com/es-de/emulationstation-de/-/blob/master/USERGUIDE.md

> The media files must correspond exactly to the game files. — https://gitlab.com/es-de/emulationstation-de/-/blob/master/USERGUIDE.md

Subfolders under the ROM directory are mirrored under the media directory, as in `~/ES-DE/downloaded_media/c64/screenshots/Multidisk/Last Ninja 2/Last Ninja 2.jpg` for a ROM in `Multidisk/Last Ninja 2/`. https://gitlab.com/es-de/emulationstation-de/-/blob/master/USERGUIDE.md

> As is the case with the rest of ES-DE, the supported file formats are JPG and PNG. — https://gitlab.com/es-de/emulationstation-de/-/blob/master/USERGUIDE.md

The `c64` system takes a single archive or image file for tape, cartridge or single-diskette games and an `.m3u` playlist for multi-diskette games. https://gitlab.com/es-de/emulationstation-de/-/blob/master/USERGUIDE.md

## RetroBat

> RetroBat is a free, ready-to-use retro gaming software for Windows. It combines the EmulationStation interface with a large selection of emulators, and automatically configures them (controllers, display, bezels…) so you can start playing in a few minutes. — https://wiki.retrobat.org/

The ingested RetroBat page is the wiki index and states no media layout; the exporter treats RetroBat as a legacy EmulationStation and uses the gamelist layout, and its wiki's scraping page is a candidate for a later SOURCES.md revision. [derived]

## Licence

None of the three sources state licence terms for box art. [derived]
