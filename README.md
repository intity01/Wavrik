<img src="Downloader/assets/icon/wavrik.svg" width="72" alt="">

# Wavi

English · [ไทย](README.th.md)

Wavi is a free Windows app that saves videos and music from YouTube, Facebook, Instagram and more than 1,600 other sites. It can also work on the sound: find the key and tempo, change the pitch, or split out the vocals.

**[Download for Windows](https://github.com/intity01/Wavrik/releases/latest)** (64-bit, free and open source)

![The Wavi window with a YouTube link that works, a preview of the Big Buck Bunny clip and the Download button](docs/images/wavi-en.png)

## What it does

- **Checks before it downloads.** Paste a link to see the title, the length and the best quality on offer.
- **Saves the format you need.** MP3, WAV or FLAC for sound; MP4 up to 2160p, MKV, WEBM or AVI for video. Playlists work too.
- **Works on the sound.** Find the key and BPM, change pitch or speed, make a karaoke version, edit tags and covers.
- **Keeps your sign-ins on your computer.** They are encrypted by Windows, sent only to the site they belong to, and can be deleted at any time.
- **Stays working.** When a site changes, you can update the download engine (yt-dlp) from inside the app, without waiting for a new version of Wavi.

The app is in Thai and English, with a light and a dark theme. It cannot download from services that lock their files with DRM, such as Spotify.

## Install

1. Open the [latest release](https://github.com/intity01/Wavrik/releases/latest) and download the file that ends in `-Setup.exe`.
2. Run it. It does not need administrator rights, and FFmpeg is included.

To use it without installing, download the `-Windows-x64.zip` file, unpack it and open `Wavi.exe` (older versions call it `MediaDownloaderPRO.exe`).

> Windows SmartScreen may warn you, because the installer is not digitally signed yet. Run `Get-FileHash .\*-Setup.exe` in PowerShell and compare the result with the `.sha256` file on the release page. If they match, choose **More info → Run anyway**.

Splitting vocals needs [`audio-separator`](https://github.com/nomadkaraoke/python-audio-separator), which you install yourself.

## Help and development

- Something broken, or an idea? [Open an issue](https://github.com/intity01/Wavrik/issues/new/choose), in Thai or English.
- A security problem? Report it [privately](SECURITY.md).
- Want to build or change the app? Start with [CONTRIBUTING.md](CONTRIBUTING.md).
- What changed in each version: [CHANGELOG.md](CHANGELOG.md). How sign-in and updates work: [SIGN_IN_AND_UPDATES.md](docs/SIGN_IN_AND_UPDATES.md). Both are in Thai.

## License

[GPL-3.0-or-later](LICENSE), with [notices for the bundled libraries](THIRD_PARTY_NOTICES.md). Only download what you have the right to use. Wavi does not bypass DRM and is not connected to the sites it supports.

The cover in the screenshot is from *Big Buck Bunny* © Blender Foundation ([CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)).
