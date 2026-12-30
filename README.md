# MEC Interact: External Device Module (Demo)

Control a presentation on a laptop from a phone over a local network.

MEC Interact's External Device module aims to let presenters use their own laptops and presentation software with nothing installed. This repository is an early proof of concept: a Python program **simulates** the planned USB hardware interface (the "dongle").

## How it works

| | Flow |
|---|---|
| This demo | Phone → Wi-Fi → Python program on the laptop → simulated key press → presentation app |
| Planned design | MEC Interact → network → USB dongle → key press → presentation app |

In the demo, the phone web page stands in for MEC Interact. The Python program must be installed and run on the laptop; the planned dongle removes that need.

## Features

- Pairing with a 4-digit code shown on the laptop
- Fixed command list: Start, Next, Previous, Blank, End
- Unknown commands are blocked
- App selection: PowerPoint, Google Slides, Adobe Reader and Keynote (macOS)
- Estimated slide number, with reset
- Connection status, disconnect and a command log
- Rate limit on commands

## Setup

Requires Python 3.

    pip install pyautogui
    python dongle_demo.py

On macOS, use `pip3` and `python3`, and allow Terminal under System Settings → Privacy & Security → Accessibility.

## Usage

1. Connect the laptop to the phone's hotspot.
2. Allow Python through the firewall if asked.
3. On the phone, open the address shown in the terminal.
4. Enter the pairing code and choose the presentation app.
5. Click the presentation window on the laptop so it is in focus.
6. Control it from the phone. Press Ctrl+C on the laptop to stop.

## Limitations

- The slide number is an estimate based on commands sent. Animations or use of the laptop keyboard can make it wrong.
- A "Key sent" message does not confirm that the slide changed.
- Traffic is not encrypted. Use only on a trusted network, such as your own hotspot.
- App support varies and should be tested before use. Adobe Reader has no Blank command.
- Gesture and voice control are not included.

## Future work

- **Hardware dongle:** a board acting as a USB keyboard, developed with the EC team.
- **Secure connection:** encrypted communication (TLS), server verification, expiring pairing codes and presenter approval.
- **Gesture and voice:** accept the same commands from those modules.
- **Slide-change confirmation (stretch goal):** route the laptop's HDMI output through MEC Interact, which checks whether the picture changed after a command. This needs capture hardware on the MEC Interact side, but no software on the presenter's laptop.
