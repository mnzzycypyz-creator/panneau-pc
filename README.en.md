# Panneau PC

[Version française](README.md)

An old phone becomes a control panel for your PC: sound, music, apps, temperatures and running tasks. Free, no account.

![A phone next to a computer screen, showing temperatures, sound, apps and music](docs/bureau.jpg)

The app follows your phone's language. The pictures on this page show the French version.

## Download

| Your computer | File |
|---|---|
| Windows 10 or 11 | [PanneauPC-Installation.exe](../../releases/latest/download/PanneauPC-Installation.exe) |
| Mac or Linux | [PanneauPC-Mac-Linux.zip](../../releases/latest/download/PanneauPC-Mac-Linux.zip) |

There's nothing to download on the phone: the panel opens in the browser. An experimental [Android app](../../releases/latest/download/PanneauPC.apk) is also available.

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
- Mouse and keyboard control is off by default. Turn it on only if you trust the connected phones: they'll be able to do anything on the PC. Don't type passwords with it, since text travels over your Wi-Fi unencrypted.
- Only use the panel on a network you trust, like your home network.

## License

[MIT](LICENSE). Panneau PC isn't affiliated with Microsoft, Apple or the apps mentioned.
