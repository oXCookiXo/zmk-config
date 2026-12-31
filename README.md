# zmk-config: splitkb.com Aurora Sofle

ZMK firmware for a splitkb.com Aurora Sofle v2 with 3 controllers: a dongle as the
central, and both halves as peripherals. The keymap follows the Elora Vial layout.
The 2-half setup is commented out at the bottom of [`build.yaml`](build.yaml).

New here or making manual edits? See [GUIDE.md](GUIDE.md) for what every file
does and step-by-step recipes for common changes.

## Hardware

- **Dongle**: nice!nano v2, BLE central, 128x64 OLED, connects to the computer
- **Left half**: nice!nano v2, peripheral, 128x32 OLED
- **Right half**: nice!nano v2, peripheral, 128x32 OLED, one EC11 encoder
- RGB underglow and ZMK Studio enabled

## Build

GitHub Actions builds every target in [`build.yaml`](build.yaml) on push. Download
the artifacts from the workflow run and flash each UF2 to the matching board:

| Artifact | Flash to |
| --- | --- |
| `aurora_sofle_dongle` | dongle |
| `aurora_sofle_left_peripheral` | left half |
| `aurora_sofle_right_peripheral` | right half |
| `aurora_sofle_settings_reset` | all three controllers, to clear BLE bonds when re-pairing |

ZMK Studio connects through the dongle over USB.

## First flash of the dongle setup

1. Remove the old keyboard from the Bluetooth settings of the computer.
2. Flash `aurora_sofle_settings_reset` to all three controllers to clear old bonds.
3. Flash `aurora_sofle_dongle` to the dongle, `aurora_sofle_left_peripheral` to
   the left half, and `aurora_sofle_right_peripheral` to the right half.
4. Turn on the dongle first, then the left half, then the right half. The dongle
   display shows the batteries in the order that the halves paired.

## Layers

Seven layers, defined in [`config/splitkb_aurora_sofle.keymap`](config/splitkb_aurora_sofle.keymap):

- **BASE** (0): QWERTY. Number row taps a digit and double-taps its shifted
  symbol; Shift + Backspace sends Delete; double-tap left Shift for Caps Lock
- **L1** (1): held from the left inner thumb (tap for Enter). Right-hand letters
  mirrored to the left, Insert/Delete/Home/End/Page Down on the right hand,
  `[` and `]` on O and P, arrows on the right thumbs with Up on N
- **L2** (2): numpad on the right hand, held from the right inner thumb (tap for Enter)
- **L3** (3): F1 - F12 across the number row, mouse buttons and scroll on the
  right hand, held from the left thumb (tap for Space)
- **L4** (4): left-hand letters mirrored to the right, held from the right thumb
  (tap for Space)
- **L5** (5): macros and editor shortcuts on the left hand, held from the left thumb
- **L6** (6): RGB controls on the right hand, BT profiles on the left home row,
  held from the right thumb

The layer numbers are the same as on the Elora in Vial. They also match the
F1 - F6 keycaps on the thumb keys of the Elora.

The encoder changes with the layer: volume on BASE (Ctrl or Alt + turn switches
tabs or windows), hue on L1, saturation on L2, left/right scroll on L3, effect speed on L4,
Page Up/Page Down on L5, and brightness on L6. The encoder push is Mute.

## Modules

- [zmk](https://github.com/zmkfirmware/zmk) `v0.3.0`
- [zmk-dongle-display](https://github.com/englmaxi/zmk-dongle-display) `v0.3` (128x64 dongle status screen)
- [zmk-nice-oled](https://github.com/mctechnology17/zmk-nice-oled) (portrait status screen for the 2-half setup; the dongle setup uses `boards/shields/anime_oled`)

## Keymap drawing

![Keymap drawing](keymap-drawer/splitkb_aurora_sofle.svg)

[`.github/workflows/keymap-drawer.yaml`](.github/workflows/keymap-drawer.yaml)
renders this image on each keymap change. It amends your last commit on GitHub,
so run `git pull --rebase` before the next change.
