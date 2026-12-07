# OpenActual

An open source player for Windows 11 that stands in for the discontinued InterActual Player,
built and tried with the Terminator 2 Extreme Edition DVD. Other InterActual discs are untested.

Not affiliated with InterActual, Sonic, or any film studio. No disc content is included.

## Features
* Runs the disc's original menu pages, with Flash handled by Ruffle
* DVD playback with clickable menus
* Title, chapter, audio and subtitle pick lists
* Full screen, snapshots, one bookmark
* Launches programs on the disc after asking first

It does **not** play DRM protected content, such as the WMV HD version on T2 Extreme Edition.

## Requirements
    winget install VideoLAN.VLC
    winget install Microsoft.EdgeWebView2Runtime

Use the 64 bit version of VLC.

## Use
Mount your disc image or insert the disc, then start OpenActual.exe.
To pick a drive: `OpenActual.exe V:\`

## Controls
Click DVD menu items with the mouse. Keys during video: arrows and Enter (menus), Space (pause),
Page Up and Page Down (chapter), comma and period (10 seconds), M (mute), F11 (full screen), Esc.

## Run or build from source
    winget install Python.Python.3.12

Double click `run.bat` to run, or `build.bat` to create `dist\OpenActual.exe`.

## License
MIT. Ruffle (in the `ruffle` folder) is MIT or Apache 2.0, see its license files.

## Setup
Run OpenActual-Setup-Check.exe from the same folder as the program. It shows what is missing and has a button to get each item.
