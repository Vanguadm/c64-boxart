# LaunchBox and Big Box

**Summary:** LaunchBox keeps downloaded images under `Images\<Platform>\<Image Type>\` and finds them through expected folders, media types, game titles and stored paths; the help pages do not state a filename template, a platform folder name for the Commodore 64, or any licence terms, so those parts of the exporter are derived and configurable.

## Where images live

> Downloaded media normally goes into folders beneath your LaunchBox installation, including Images , Videos , Music , and Manuals . These are generally organized by platform and, for images, by image type. — https://feedback.launchbox-app.com/help/articles/7279041-metadata-and-media-basics

> Downloaded images are stored inside your LaunchBox folder, usually under the Images folder and organized by platform and image type. — https://feedback.launchbox-app.com/help/articles/7997304-using-games-database-media-in-launchbox

The help page's own examples are the folders `LaunchBox\Images\Nintendo Entertainment System\Box - Front`, `...\Clear Logo` and `...\Screenshot - Gameplay`, so the box-front image type folder is `Box - Front`. https://feedback.launchbox-app.com/help/articles/7997304-using-games-database-media-in-launchbox

The media types LaunchBox names include box fronts, box backs, spines, 3D boxes, clear logos, gameplay and title-screen images. https://feedback.launchbox-app.com/help/articles/7279041-metadata-and-media-basics

> Box fronts, box backs, spines, and 3D boxes — https://feedback.launchbox-app.com/help/articles/7279041-metadata-and-media-basics

## How files are found

> LaunchBox discovers many files through its expected folders, media types, game titles, and stored paths. Renaming or moving files directly in File Explorer can therefore make media disappear until its name, location, or assigned path is corrected. — https://feedback.launchbox-app.com/help/articles/7279041-metadata-and-media-basics

> If you intentionally change image files outside LaunchBox, return to LaunchBox and use View > Media > Refresh Selected Images or Refresh All Images as appropriate. — https://feedback.launchbox-app.com/help/articles/7279041-metadata-and-media-basics

Title matching tolerates common filename noise but not everything. https://feedback.launchbox-app.com/help/articles/7279041-metadata-and-media-basics

> LaunchBox removes many common filename details when comparing titles, but abbreviations, release-group text, hacks, prototypes, multi-disc labels, and unusual names may still require manual review. — https://feedback.launchbox-app.com/help/articles/7279041-metadata-and-media-basics

## What the sources do not say, and what the exporter does about it

The platform folder name for the Commodore 64 is not stated; the exporter defaults to `Commodore 64` and takes `--platform-folder` to override it. [derived]

No filename template, character rules or extension are stated; the exporter names each file after the game title made filesystem-safe, with a numeric suffix (`-01` by default, `--suffix` to change) so a second image of the same kind can sit beside it, and writes PNG or JPEG as stored. [derived]

The help page says media is found through game titles, so the exporter keys on the title LaunchBox knows: when a platform XML is given (`--platform-xml`) the title for each ROM path is read from it, otherwise the canonical title from the catalog is used. [derived]

No licence terms are stated for Games Database media; the Games Database is described only as community-maintained, which is why it is not a v1 image source. https://feedback.launchbox-app.com/help/articles/7279041-metadata-and-media-basics

After an export the user refreshes images in LaunchBox (View > Media) and, in Big Box, the image cache. https://feedback.launchbox-app.com/help/articles/7279041-metadata-and-media-basics
