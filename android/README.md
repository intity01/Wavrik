# Wavi for Android

A stand-alone app. It does not need the Windows program. Android 10 or newer, 64-bit ARM.

| Folder | What is in it |
|---|---|
| `core/` | Plain Kotlin: links, names, causes, progress, the saved list. No Android in it |
| `data/` | Settings, the list on disk, the phone's Music and Movies folders, pictures |
| `engine/` | yt-dlp and FFmpeg, the queue, the progress notification, sign-ins |
| `ui/` | Screens, words (English and Thai), colours from `docs/DESIGN.md` |

Build and test (JDK 17, Android SDK 37.2, Gradle 9.9.4):

    gradle testDebugUnitTest lintDebug assembleRelease

The screen tests save a picture of every screen in `app/build/screens`.

GitHub runs the same command on every change to this folder (`.github/workflows/android.yml`). When it fails, the reports
and the screen pictures are attached to the run for seven days.

Before a public release: sign with a key of its own (the trial build uses the computer's test key), and check phones
that use 16 KB memory pages, because five WebP libraries inside the FFmpeg package are built for 4 KB only.

Not in this version: finding a song's key and tempo, removing vocals, and YouTube sign-in (Google refuses it inside apps).
