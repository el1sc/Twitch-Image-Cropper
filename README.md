# Twitch Image Tool

A small Windows GUI app that resizes a single image into all official Twitch
sizes for **emotes** and **sub/bit badges** — in one click.

![Twitch Image Tool icon](app.ico)

## Sizes

| Type   | Sizes (px)       |
|--------|------------------|
| Emotes | 28 · 56 · 112    |
| Badges | 18 · 36 · 72     |

All output is saved as **PNG with transparency**, downscaled with the
high-quality **LANCZOS** filter — exactly what Twitch expects on upload.

## Usage (no install needed)

1. Download **`dist/TwitchImageTool.exe`** and double-click it.
2. Click **Select image…** (PNG, JPG, GIF, WEBP, …).
3. Tick the sizes you want (**Emotes** and/or **Badges**).
4. For non-square images, pick how to handle them:
   - **Fit (pad transparent)** – keep aspect ratio, fill the rest transparently *(default)*
   - **Crop center** – crop to a square
   - **Stretch (distort)** – stretch to a square
5. Choose an output folder (pre-filled next to the source image).
6. Click **Create sizes**.

> On first launch Windows SmartScreen may warn about an "unknown publisher"
> (the exe isn't code-signed). Click **More info → Run anyway**.

### Output

```
twitch_export/
├─ emotes/   image_28x28.png · image_56x56.png · image_112x112.png
└─ badges/   image_18x18.png · image_36x36.png · image_72x72.png
```

## Run from source

Requires Python 3 and Pillow:

```powershell
pip install Pillow
python twitch_image_tool.py
```

## Build the exe yourself

```powershell
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --icon app.ico --add-data "app.ico;." --name "TwitchImageTool" twitch_image_tool.py
```

The finished exe lands in `dist/TwitchImageTool.exe`.

## Files

| File                       | Purpose                                  |
|----------------------------|------------------------------------------|
| `twitch_image_tool.py`     | Source code                              |
| `app.ico`                  | App icon (used at runtime and on build)  |
| `Twitch-Symbol.png`        | Original artwork the icon was made from  |
| `dist/TwitchImageTool.exe` | Prebuilt Windows app                     |

## Notes

The Twitch logo is a trademark of Twitch Interactive, Inc. It is used here only
as the application icon.
