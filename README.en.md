# Panneau PC

[Version française](README.md)

An old phone becomes a control panel for your PC: sound, music, apps, games, temperatures and connection. Free, no account.

![A phone next to a computer screen, showing the temperature, connection, sound, a timer and apps](docs/bureau.jpg)

The app follows your phone's language. The pictures on this page show the French version.

## Download

| Your computer | File |
|---|---|
| Windows 10 or 11 | [PanneauPC-Installation.exe](../../releases/latest/download/PanneauPC-Installation.exe) |
| Mac or Linux | [PanneauPC-Mac-Linux.zip](../../releases/latest/download/PanneauPC-Mac-Linux.zip) |

There's nothing to download on the phone: the panel opens in the browser. An experimental [Android app](../../releases/latest/download/PanneauPC.apk) is also available.

## New in 1.9.0

![Four screens: timer and brightness, connection, free games and the ambient screen](docs/nouveautes.jpg)

- **Timer**: your phone alerts you, and the PC makes a sound so you hear it with a headset on.
- **Connection**: your live ping, and whether lag comes from your home or from the Internet.
- **Free games**: PC games being given away right now. One tap opens the page on the PC.
- **Brightness**: adjust your monitors without hunting for their buttons.
- Also since 1.7.0: the ambient screen, the heat alert, volumes kept for each game and your weekly summary.

To add them: **Settings**, then **Add widgets**.

## Install on Windows

1. Open `PanneauPC-Installation.exe`. If Windows says "Windows protected your PC", it's because the program is new and has no paid signature. The code is public here, and `empreintes.txt` lets you check the file.
2. Click **Install**, then accept the Windows prompt. It lets your phone reach the PC on your network.
3. Point your phone's camera at the square, then type the code shown on the PC.
4. Add the panel to your home screen. On iPhone, open it in Safari, tap **Share**, then **Add to Home Screen**. On Android, open it in Chrome, tap **⋮**, then **Add to Home screen**.

## What it does

- **Sound**: volume, mute, mute a single app, and choose the audio output.
- **Microphone**: one button mutes every microphone on the PC.
- **Music and videos**: pause, skip, seek. Made for Spotify, Apple Music, Deezer, YouTube and Twitch.
- **Apps**: start your apps and games from the phone.
- **Temperatures**: graphics card, and motherboard with an extra program (LibreHardwareMonitor).
- **PC health**: a test of the graphics card, processor, memory and drives in under a minute, with tips.
- **My game sessions**: length, temperatures and graphics card usage while you play (Windows).
- **Send to PC**: photos, videos, files, links and text.
- **Mouse and keyboard**: your phone becomes a touchpad (Windows, must be turned on from the PC).
- **Wallpaper**: your own photo or a ready-made one behind your widgets. The photo stays on the phone.
- **Volume per app**: turn down the game without turning down Discord or your music (Windows and Linux). On Windows, volumes can be kept for each game.
- **Ambient screen**: a big clock, your music and your wallpaper when you leave the panel alone.
- **Heat alert**: the screen turns red if the graphics card or processor gets too hot.
- **My week**: your play time, games and temperatures over the last 7 days (Windows).
- **From PC to phone**: get the text, picture or files you copied on the PC.
- **Timer**: a reminder on your phone, plus a sound on the PC so you hear it with a headset on.
- **Connection**: your live ping, and whether lag comes from your home or from the Internet. The PC measures to 1.1.1.1 only while this widget is shown.
- **Free games**: PC games being given away right now, from [GamerPower.com](https://www.gamerpower.com). The list is requested only while this widget is shown.
- **Brightness**: adjust your monitors from your phone (Windows, DDC/CI monitors).
- **OBS**: change scenes, start a recording or a stream (must be turned on from the PC).
- **Turn off the PC**: lock, sleep, restart or shut down, now or later.
- **A panel that adapts**: during a game, or when an app you chose is in front, the right widgets move to the top (Windows).
- **Voice command**: run a button with "Hey Siri" through the iPhone's Shortcuts app.
- **Library**: ready-made widgets to add, and other people's on Discord.
- **Your own widgets**: buttons that chain several actions.
- **Designs**: four styles, or your own, to share with a code.
- **One-tap update** (Windows, from version 1.5.0).

![PC health in three styles](docs/sante.jpg)

![Five designs](docs/designs.jpg)

## What's been tested

| Device | Status |
|---|---|
| Windows 11, NVIDIA card, iPhone | Tested for real |
| Switching audio output, microphone, game sessions | New, lightly tested |
| Timer, connection, free games, brightness | Brand new, lightly tested |
| Linux | Tested on a virtual machine |
| Mac | Never tested on a real Mac |
| Windows with an AMD or Intel card | Never tested on a real card |
| Android app | Never tested on a real phone |

## Report a bug

Join the [Panneau PC Discord](https://discord.gg/ZUhQXygQrT) (in French, but English is fine) and tap **Signaler un bug**. You can also open an [issue](../../issues). Never show your 6-digit code.

## Privacy and security

- The phone talks directly to the PC on your network. Nothing goes through a server.
- A 6-digit code protects access. You can change it at any time.
- Once a day, the program reads `annonce.json` on this GitHub page to know if a new version exists. It sends nothing about you.
- The panel reads what's copied on the PC only when you ask. Text protected by a password manager isn't sent, and a file's link expires after ten minutes.
- Each voice command has a secret address that runs a single button. You can delete it in the widget, and changing the panel's code deletes them all.
- The OBS password is read from OBS's own settings when connecting. The panel doesn't keep it.
- Mouse and keyboard control is off by default. Turn it on only if you trust the connected phones: they'll be able to do anything on the PC. Don't type passwords with it, since text travels over your Wi-Fi unencrypted.
- The Connection widget contacts 1.1.1.1 (Cloudflare) and the Free games widget contacts GamerPower.com. They're off by default and request nothing until you show them. Those sites see your Internet address, as when you visit them.
- Only use the panel on a network you trust, like your home network.

## License

[MIT](LICENSE). Panneau PC isn't affiliated with Microsoft, Apple or the apps mentioned.
