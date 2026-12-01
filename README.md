# DeskBuddy

### A tiny coworker with questionable work ethic.

You type. They tap. You take a break. They take it personally.

DeskBuddy brings nine little animal coworkers to your Windows desktop. They follow your keyboard and mouse, sneak in a few side quests when you are away, and scramble back to work when you return.

![Meet your new coworkers](media/meet-the-crew.png)

## Your desk just got a little less lonely

- **One paw per job.** Keyboard and mouse work together, including mirrored mouse motion from your buddy's point of view.
- **Nine distinct personalities.** A night-shift cat, a bamboo boss, a professional nap enthusiast, and six more coworkers.
- **Breaks with character.** After one idle minute, each buddy cycles through three personal rituals. After five minutes, it is officially off duty.
- **Caught napping? Back to tapping.** Each animal has its own wake-up. Your first input still gets a response during the animation.
- **A polite desktop guest.** Lock its position, let clicks pass through, hide it for full-screen apps, or send it away with Ctrl+Alt+H.
- **Offline by design.** No account, no typed-text logging, no telemetry, and no network connection needed to use the app.

## Meet the crew

- **Black Cat — Night Shift:** yawns through deadlines, then curls up on the job.
- **Panda — Bamboo Boss:** very committed to snack-based management.
- **Red Panda — Break Specialist:** believes every tail is a travel pillow.
- **Bunny — Strawberry Cloud:** tiny nose wiggles, surprisingly serious typing.
- **Corgi — Loaf Manager:** short legs, enthusiastic work ethic.
- **Capybara — Chief Chill Officer:** the deadline is temporary. Inner peace is forever.
- **Otter — Pebble Collector:** would like to show you one extremely important rock.
- **Fox — Idea Scout:** listening for inspiration. Or snacks.
- **Frog — Lily Pad Developer:** stretching legs between extremely important frog tasks.

## Take one home

1. Open this repository's **Releases** page.
2. Download **DeskBuddy-v0.2.1-Windows-x64.zip**.
3. Extract the entire folder, then open **DeskBuddy.exe**.

No Python installation is needed for the Windows download. Keep the `_internal` folder beside the executable.

**Right-click your buddy** to switch animals, change size, open settings, or preview the complete idle-and-wake sequence in 32 seconds.

**Ctrl+Alt+H** hides or brings it back. The system tray offers settings, recovery, and quit. If click-through is enabled, choose **Bring back buddy and restore mouse interaction** from the tray.

The app remembers your animal, size, position, and preferences in `settings.json` next to the executable. Launching at Windows sign-in is optional and off by default. To remove the app, turn that option off, quit, and delete its folder.

## See what happens when the boss leaves

![Two very curious coworkers](media/head-turn-preview.gif)

[Explore the full idle playbook](media/idle-playbook.png). Short vertical demo videos, covers, and ready-to-use captions are included in the separate **DeskBuddy-v0.2.1-Press-Kit.zip** download.

Demo footage uses the actual renderer with simulated input. Waiting time is sped up and marked in the videos.

## Build your own tiny office

For Windows with Python 3.12:

```powershell
python -m pip install --target vendor -r requirements-build.txt
python pet.pyw
```

Run `build.ps1` from the project folder to build the portable Windows app and release archive. It prepares Tcl/Tk automatically. Dependencies and generated runtime files stay out of Git.

To regenerate the promo videos:

```powershell
python -m pip install --target media-tools imageio-ffmpeg
python render_promos.py
```

The focused checks are `check_pet.py`, `check_animals.py`, `check_idle.py`, `check_neck.py`, and `check_desktop.py`. They exercise input mapping, all nine characters, idle timing, neck continuity, and desktop settings without injecting system keystrokes.

## Help this little office grow

Try a buddy for a week. Tell us which animal you kept, which motion made you smile, and what made you hide or close it. Use the included [feedback form](release-materials/FEEDBACK.txt), or open a GitHub issue with reproducible problems. Please leave out private typed text and personal desktop details.

This is an **unsigned Windows x64 preview**, tested locally on Windows 11. Different computers, DPI settings, and multi-monitor layouts still need real-world feedback. Basic keyboard and arrow keys are mapped; numpad-specific animations and wheel animations are not yet included. Full-screen hiding uses Windows window-bound detection and may not recognize every game's window mode.

Original app artwork is drawn in code. Third-party runtime licenses and the unmodified pystray source are included with the Windows distribution.
