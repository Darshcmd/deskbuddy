<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="laptop/logo/deskbuddy-dark.png">
    <img src="laptop/logo/deskbuddy-light.png" width="260" alt="deskbuddy logo: two glowing blue pixel eyes and a small smile on a black screen, above the name">
  </picture>
</p>

<h3 align="center">Your old phone or tablet has been sitting in a drawer, thinking about what it did.<br>Give it eight jobs.</h3>

<p align="center"><a href="https://cdn.jsdelivr.net/gh/Darshcmd/deskbuddy@bd460f96d082e905bad815f0427558bdb804c709/trailer.mp4"><img src="docs/img/trailer.jpg" width="860" alt="Watch the 90-second trailer: deskbuddy turns a spare Android phone or tablet into company for your computer"></a></p>

<p align="center"><img src="docs/img/doodles/01-eight-jobs.png" width="860" alt="An octopus sits on a tablet and holds a clock, the weather, a focus timer, music, a lamp, a second screen, a game controller and a padlock for the Mac"></p>

<p align="center">
  <a href="#what-it-does">What it does</a> ·
  <a href="#meet-the-staff">Meet the staff</a> ·
  <a href="#one-sip-of-internet">No internet needed</a> ·
  <a href="#install">Download for Windows and Mac</a> ·
  <a href="#on-windows">Windows notes</a>
</p>

## A pet that watches Claude

<p align="center"><img src="docs/img/screens/pet.png" width="720" alt="Ten pixel pets: a kitten, a black cat, a Shiba, a bunny, a panda, a fox, a penguin, a chick, a frog and an axolotl, each sitting, typing and cheering"></p>

It types while Claude Code works on the Mac, waves when Claude needs you and cheers when it is done. Turn that on in the Mac's dashboard, under **AI agents**. The rest of the time it naps, strolls, chases butterflies and dances to your music. Tap it for a trick. Pick one of ten under **Play > Pets**. It never needs feeding, and between its little acts nothing moves, so it costs next to nothing.

## What it does

### Controls your Mac

<p align="center"><img src="docs/img/doodles/04-big-button.png" width="720" alt="A frog belly-flops onto a giant mute button and the Mac goes silent"></p>
<p align="center"><img src="docs/img/screens/deck.png" width="720" alt="The Deck: buttons for media keys, mute, apps, second screen and Mission Control beside Chip's face"></p>

A wall of buttons: open apps, mute, skip songs, take a screenshot, lock the screen, change volume and brightness. Add, remove and reorder them with a few taps.

### Becomes a second screen

<p align="center"><img src="docs/img/doodles/02-second-screen.png" width="720" alt="A cat pushes an email window off the edge of the Mac and the tablet catches it"></p>

Put three fingers on the screen, or tap the corner icon, and it is a display for the Mac through [BetterCast](https://github.com/StephenLovino/BetterCast). Switch back to deskbuddy and the creature returns, slightly offended.

### Does what it is told

<p align="center"><img src="docs/img/doodles/03-voice.png" width="720" alt="A panda in bed says: hey buddy, lock the Mac. The tablet listens and the Mac locks"></p>

> *"Open calculator."* · *"Mute."* · *"Set brightness to 40."* · *"Set a timer for 5 minutes."* · *"Add buy milk to my list."* · *"Be grumpy."* · *"Tell me a joke."*

Speech is understood on the Mac, offline. The jokes are also offline, which explains them. Phrases it doesn't know (*"it's too loud"*, *"put on some Spotify"*) can go to a local AI: run [Ollama](https://ollama.com) on the laptop and switch on **Dictation > Commands Chip doesn't know** in the dashboard. Still offline. Or let Google's [Antigravity CLI](docs/CHIP.md#antigravity-cli-agy) (`agy`) pick, on your Google account's quota.

### Types what you say

Hold its face with two fingers, talk for up to a minute, let go: the words land in whatever window is in front on the Mac. Slide away to cancel.

### Dances to whatever the Mac is playing

<p align="center"><img src="docs/img/screens/visualizer.gif" width="720" alt="Draco the dragon bounces between columns of blocks that follow the music"></p>

Eight visualizer styles; tap to change. The character on duty bounces to the bass, even with the Mac muted. When music plays he puts on headphones, and when you type he types too. deskbuddy counts key presses, never which keys, and the sound is drawn, never recorded.

### Warns you before the meeting does

It reads its own calendar and speaks up ten minutes and one minute before the next event. The **Day** page also holds sticky notes: write them on the screen, say *"note, call the bank"*, or send one from the Mac's Buddy menu.

<p align="center"><img src="docs/img/screens/day.png" width="720" alt="The Day page: today's events above coloured sticky notes"></p>

### Changes the whole desk in one tap

| Mode | On the Mac | On deskbuddy |
|---|---|---|
| **Study** | pauses the music, stays awake | starts a focus timer, goes quiet |
| **Movie** | dark mode, stays awake | dims to a clock, goes quiet |
| **Meeting** | pauses the music, stays awake | shows the clock and the next event, goes quiet |
| **Music** | sound on, plays | opens the visualizer |
| **Sleep** | pauses the music, screen off | the dimmest clock, goes quiet |

Tap again and both go back to how they were.

### Becomes a clock when you leave

<p align="center"><img src="docs/img/screens/ambient.png" width="720" alt="A full-screen clock with the date, the weather, the next event, the song and a note"></p>

After 15 quiet minutes, or whenever you ask, a big clock takes over with the next event, the song and your latest note. It redraws once a minute.

### And the rest of the shift

<table>
  <tr>
    <th width="50%">Clock, weather and air quality</th>
    <th width="50%">Focus timer, countdown, stopwatch</th>
  </tr>
  <tr>
    <td><img src="docs/img/screens/clock.png" alt="A big clock over the weather for the next hours"></td>
    <td><img src="docs/img/screens/timer.png" alt="A focus timer counting down in a green ring"></td>
  </tr>
  <tr>
    <th>How the Mac is feeling</th>
    <th>Types along with you</th>
  </tr>
  <tr>
    <td><img src="docs/img/screens/mac.png" alt="Rings for processor, memory, graphics and battery above network speed, free storage and a card with the song and its cover"></td>
    <td><img src="docs/img/screens/face.png" alt="Chip typing on a tiny laptop above a bar with the time, weather and Mac stats"></td>
  </tr>
  <tr>
    <th>Lamp, to-do list, reminders, breathing</th>
    <th>Games, for the exact length of a build</th>
  </tr>
  <tr>
    <td><img src="docs/img/screens/tools.png" alt="The tools page"></td>
    <td><img src="docs/img/screens/games.png" alt="The games page: catch the star, reaction, tic-tac-toe, pairs and more"></td>
  </tr>
  <tr>
    <th>Moods, including Grumpy</th>
    <th>Hats, glasses, one eyepatch</th>
  </tr>
  <tr>
    <td><img src="docs/img/screens/moods.png" alt="The moods page"></td>
    <td><img src="docs/img/screens/wear.png" alt="The wardrobe page"></td>
  </tr>
</table>

**Works upright too:**

<p align="center"><img src="docs/img/screens/upright.png" width="860" alt="The clock, the Deck, the character picker and the Mac's stats with the tablet upright"></p>

## Meet the staff

Thirty characters, plus **Chip**, the original pair of glowing eyes, who is still the boss.

<p align="center"><img src="docs/img/cast.gif" width="900" alt="Chip and thirty shaded pixel characters, each busy with its own animation"></p>

| Name | Last performance review | Name | Last performance review |
|---|---|---|---|
| **Mochi**, cat | Moonwalks away from responsibility. | **Draco**, dragon | Small flames only. Agreed in writing. |
| **Kage**, ninja | We have no record of attendance. | **Bolt**, robot | Passed the captcha. Nobody asked how. |
| **Nox**, owl | Took the night shift. Won't give it back. | **Crabby**, crab | Moves projects sideways. |
| **Bao**, panda | Drinks the tea. Does not share it. | **Oni**, demon | Lovely on the phone. |
| **Astro**, astronaut | Remote worker. Very. | **Lotl**, axolotl | Regrows limbs and optimism. |
| **Merlin**, wizard | You shall not pass code review. | **Ember**, fox | Headbangs in meetings. |
| **Inky**, octopus | Eight jobs, one salary. | **Percy**, knight | Squeaks when nodding. |
| **Boo**, ghost | Excellent attendance, impossible to prove. | **Ruckus**, wrestler | Retired twice. Still doing push-ups. |
| **Ribbit**, frog | Sings. Was asked not to. | **Byte**, computer | Older than the office. |
| **Zorp**, alien | Here to observe. Stayed for the snacks. | **Webby**, spider | Works on the web. |
| **Pip**, penguin | Dressed for the meeting. Every meeting. | **Jack**, pumpkin | Peaks in October. |
| **Dusk**, vigilante moth | Fights crime, but only near lamps. | **Volt**, speedster | Fast. Out of battery by ten. |
| **Nova**, star | Off duty since the big bang. | **Ronin**, samurai | Between projects. Honourably. |
| **Bjorn**, viking | Raided the office fridge. | **Cog**, brass robot | Runs on tea. Clashes with Bao. |
| **Salty**, pirate | Pays for all software. | **Rex**, dinosaur | Short arms, long emails. |

Swipe up to change who is on duty:

<p align="center"><img src="docs/img/screens/cast.png" width="720" alt="The character picker"></p>

Everyone knows 96 moves, and you pick them. Movement glides at about 30 drawings a second, then drops to 12 when nothing is happening, so the old battery gets to rest. On the Mac, nothing is measured unless the tablet asks: the bridge sits still until then.

<p align="center"><img src="docs/img/moves.gif" width="560" alt="Chip hops, dances, wears sunglasses, sips tea, rides a rocket and moonwalks"></p>

## One sip of internet

<p align="center"><img src="docs/img/doodles/05-one-sip.png" width="720" alt="A penguin crosses a tightrope from the Mac to the tablet carrying a bucket of weather"></p>

deskbuddy needs no internet of its own. The Mac fetches the weather once a day, about 4 KB, and passes it on by whichever road is open:

| Road | Face, Deck, voice | Second screen |
|---|:---:|:---:|
| USB cable | yes | yes |
| Same Wi-Fi (encrypted, paired once over the cable) | yes | yes |
| Bluetooth (paired once) | yes | no, too slow |

Pull the cable out and deskbuddy moves to Bluetooth by itself: 8 seconds in our test, up to about two minutes if it has been away. A request then takes about 64 ms, and the link used under 0.3% of the Mac's processor, even with music playing.

Dictation, voice commands and the app tiles are built for all three. Dictation runs offline on the Mac, in English; for other languages pick a cloud engine in the dashboard, or install whisper with `python3 laptop/install.py --stt`.

It is a real app on both sides, opens by itself after a restart, and follows the device's own brightness slider. It clears a lock screen that is only a swipe; behind a PIN or pattern it waits, because the Deck controls your Mac.

## Install

<p align="center"><img src="docs/img/doodles/06-drawer.png" width="640" alt="A cat fishes an old tablet out of a drawer of forgotten gadgets"></p>

### 1. Download

<p align="center">
  <a href="https://github.com/Darshcmd/deskbuddy/archive/refs/heads/main.zip"><img src="https://img.shields.io/badge/Download_for-Windows-2ee6f6?style=for-the-badge&labelColor=0b1319" height="44" alt="Download for Windows"></a>
  &nbsp;
  <a href="https://github.com/Darshcmd/deskbuddy/archive/refs/heads/main.zip"><img src="https://img.shields.io/badge/Download_for-Mac-2ee6f6?style=for-the-badge&labelColor=0b1319" height="44" alt="Download for Mac"></a>
  &nbsp;
  <a href="https://github.com/Darshcmd/deskbuddy/releases/latest/download/deskbuddy-tablet.apk"><img src="https://img.shields.io/badge/Download_for-Phone_or_tablet-7ee6a8?style=for-the-badge&labelColor=0b1319" height="44" alt="Download the app for your phone or tablet"></a>
</p>

Get two files: one for your computer, one for your spare Android phone or tablet. Save both on the computer. Windows and Mac use the same ZIP.

### 2. Get your phone or tablet ready

Any spare one with Android 7 or newer will do, plus a USB cable that carries data. iPhones and iPads don't work.

1. Open **Settings > About phone** (or **About tablet**) and tap **Build number** seven times. On a Samsung it is under **Software information**.
2. Go back to **Settings > Developer options** and switch on **USB debugging**.
3. Plug it into the computer. When it asks to allow USB debugging, tap **Allow**.

### 3. Set up the computer

#### Windows 10 or 11 (64-bit)

1. Right-click the ZIP, choose **Extract All**, and move the folder somewhere it can stay: deskbuddy runs from there.
2. Open it until you see `Install Chip.cmd`, and double-click that. It gets Python and Node.js if they are missing. If Windows warns about a file from the internet, choose **More info > Run anyway** if you trust it; all the code is here to read.
3. When the dashboard opens in your browser, the computer is done. Open PowerShell and get Google's `adb`:

   ```powershell
   winget install --id Google.PlatformTools --exact
   ```

4. Open a **new** PowerShell window and install the app:

   ```powershell
   cd ~\Downloads
   adb install -r deskbuddy-tablet.apk
   ```

5. Open deskbuddy on your phone or tablet. Done.

#### Mac (macOS 14.2 or newer)

1. Install [Python 3.12+](https://www.python.org/downloads/macos/), [Node.js 18+](https://nodejs.org/en/download) and [Homebrew](https://brew.sh) (follow the "Next steps" it prints). Homebrew also brings the Apple tools deskbuddy needs.
2. Extract the ZIP, open Terminal and run these one at a time. The first moves the folder out of Downloads, because macOS keeps background programs out of there:

   ```bash
   mv ~/Downloads/deskbuddy-main ~/deskbuddy
   cd ~/deskbuddy
   python3 laptop/install.py
   sh mac/build.sh
   ```

   The dashboard opens in your browser, and the last command prints `.../Applications/deskbuddy.app`. Setup also opens the Accessibility settings: switch on Python there if you want deskbuddy to type what you say.
3. Install the app:

   ```bash
   brew install --cask android-platform-tools
   cd ~/Downloads
   adb install -r deskbuddy-tablet.apk
   ```

4. Open deskbuddy on your phone or tablet. Done.

From now on deskbuddy starts by itself when you log in.

<details>
<summary><b>Something went wrong, or you want to update</b></summary>

| What you see | What to do |
|---|---|
| Setup stops with an error, or you want the newest version | Delete the old deskbuddy folder, download the ZIP again and repeat step 3. Your settings stay |
| `adb` is not recognized, or not found | Open a new terminal window and try again |
| `no devices/emulators found` | Use another cable or USB port, and check that USB debugging is on |
| `unauthorized` | Unlock its screen and tap **Allow** |
| `INSTALL_FAILED_UPDATE_INCOMPATIBLE` | Uninstall the deskbuddy app that is already there, then install again |
| "another program uses port 8765" | Close that program or restart the computer, then run setup again |

</details>

<details>
<summary>Build the app yourself</summary>

That takes a JDK and an Android SDK folder with `build-tools/34.0.0` and `platforms/android-28`. In the deskbuddy folder, in Terminal on a Mac or Git Bash on Windows:

```bash
ANDROID_SDK=/path/to/android-sdk sh android/build.sh
adb install -r android/deskbuddy.apk
```

Your build is signed with your own key, so uninstall the downloaded app first.

</details>

### 4. Extras

- **No cable:** also pair it with the computer in Bluetooth settings, and allow Bluetooth for deskbuddy if macOS asks. It may then be listed as "not connected"; that is normal, deskbuddy opens its own connection once the cable is out.
- **Second screen on a Mac:** install [BetterCast](https://github.com/StephenLovino/BetterCast) on both.
- **Second screen on Windows:** install the [spacedesk](https://www.spacedesk.net/download/) driver on the PC and its app from the Play Store. Then, once, in the app: **Settings > Automatic Connect**, `127.0.0.1`. It is free for private use and goes over the USB cable.

The characters are skin files in [`characters/`](characters). Add one from the dashboard's **Skins** page. They are drawn by [`design/make_characters.py`](design/make_characters.py).

**Tested so far:** one Mac and one Samsung Galaxy Tab A 2018 (Android 9). Both run without a cable over Bluetooth: the face, music card, visualizer, Deck page and games were checked that way. Voice has only been checked with a recording, not yet with the tablet's own microphone or for certain over Bluetooth. On a phone, every page has been checked at phone size, upright and sideways, but not yet on a real one. On Linux, follow the [original Chip guide](docs/CHIP.md).

### On Windows

Setup is [above](#install). What works, and how we know:

| On Windows | How it was checked |
|---|---|
| Face, dashboard, dictation, media keys, Claude pet's hooks | Tests on real Windows machines (x64 and ARM64) |
| Deck: apps and icons, open windows, screenshot, dark mode, keep awake | Tests on the same machines |
| Volume, mute, visualizer | Tests with a virtual sound card (x64) |
| Building the app | Built and checked on x64 |
| Phone or tablet on the cable, Wi-Fi or Bluetooth, second screen, brightness | **Written, not tried yet:** they need the real thing next to a PC |

Not on Windows: other apps' notifications, temperatures and Apple Shortcuts.

## Credits

- Inspired by [Shriaman2005/deskbuddy](https://github.com/Shriaman2005/deskbuddy) by Aman Shrivastava, where Chip was born. This project grew out of it: Chip's art and part of the engine come from there, under the MIT license.
- The drawings follow the style of [Ian Xiaohei Illustrations](https://github.com/helloianneo/ian-xiaohei-illustrations) by Ian, with our own staff doing the work. They are drawn by [`design/doodles.py`](design/doodles.py).

MIT, see [LICENSE](LICENSE).
