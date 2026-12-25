# ScreenScraper and TheGamesDB (bring-your-own credentials)

**Summary:** ScreenScraper's data and media are CC BY-NC-SA 4.0, its API may be integrated only into entirely free software (or with the team's prior authorisation), every call carries developer and user credentials plus a `softname`, and clients must honour the per-user quotas the API returns. TheGamesDB is a REST API over https with an API key and a `/v1/API/Limit` endpoint; its Swagger page states the code licence (GPL-3.0) but no licence for the images.

## ScreenScraper terms

The API page states that the API can only be integrated into entirely free, distributed applications, or otherwise with the ScreenScraper team's prior authorisation and conditions, on pain of account closure. c64-boxart is free software, and the adapter identifies itself with `softname=c64-boxart`. https://www.screenscraper.fr/webapi2.php

Developers register through the forum to obtain the `devid` and `devpassword` that validate the right to use the API; each user adds their own `ssid` and `sspassword`. https://www.screenscraper.fr/webapi2.php

Data and media are licensed CC BY-NC-SA 4.0, so every ScreenScraper asset is recorded as `cc-by-nc-sa`: local use only under the owner's rule, never in a pack. https://www.screenscraper.fr/webapi2.php

## Requests

Requests are GET URLs returning XML or JSON (`output=json`); version 2 is in beta and can change without notice. https://www.screenscraper.fr/webapi2.php

Quota information is returned in the user data and client-side quota management is mandatory; the fields are `maxthreads`, `maxdownloadspeed`, `maxrequestspermin`, `maxrequestsperday`, `maxrequestskoperday`, `requeststoday`, `requestskotoday`. https://www.screenscraper.fr/webapi2.php

`jeuInfos.php` (game information and media list) wants at least one of `crc`, `md5`, `sha1` plus `romtaille`, `systemeid`, `romtype` and `romnom`; `romnom` is the file name with extension and must not contain a path (HTTP 400 otherwise). https://www.screenscraper.fr/webapi2.php

`jeuRecherche.php` searches by name and returns at most 30 games ordered by probability. https://www.screenscraper.fr/webapi2.php

`mediaJeu.php` downloads a game's media by `jeuid`, `media` (type and region, e.g. `box-2D(eu)`), optional `maxwidth`, `maxheight` and `outputformat` (`png` or `jpg`); passing the local file's `crc`/`md5`/`sha1` makes it answer `CRCOK`/`MD5OK`/`SHA1OK` when unchanged, or `NOMEDIA` when absent. https://www.screenscraper.fr/webapi2.php

Box media types are `box-2D` (front), `box-2D-back`, `box-2D-side`, `box-texture` and `box-scan`, all PNG with region and support number mandatory; multi-support games append the support number (`media_support_2d_eu2`). https://www.screenscraper.fr/webapi2.php

`systemesListe.php` lists the systems and their numeric ids; the C64's id is read from it at runtime rather than hard-coded. https://www.screenscraper.fr/webapi2.php

Error codes: 401 API closed to non-members when the server is saturated, 423 API closed, 426 scraper blacklisted, 429 thread limit reached, 430 daily quota exceeded, 431 "sort your ROM files and come back tomorrow". https://www.screenscraper.fr/webapi2.php

## TheGamesDB

The REST API is served over https from `api.thegamesdb.net` with endpoints such as `/v1/Games/ByGameName`, `/v1/Games/ByGameHash`, `/v1/Games/Images`, `/v1/Platforms` and `/v1/API/Limit` (check API key allowance). https://api.thegamesdb.net/

The API project is licensed GPL-3.0; the Swagger page states no licence for the images, so TheGamesDB images would be recorded `unknown` and refused by every export until their terms are read, which is why the adapter stays a credential-checked stub in v1. https://github.com/TheGamesDB/TheGamesDBv2
