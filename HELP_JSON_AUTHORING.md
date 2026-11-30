# Writing `help.json` Files

Help files provide content for the external LCD display used by the NFC curator.

The curator looks for a help file at:

```text
help_content/<normalized image path>/help.json
```

For example, this NFC/image path:

```text
/A64/F/Fireworks-202151.d64
```

uses:

```text
help_content/A64/F/Fireworks-202151.d64/help.json
```

The `/Usb0` or `/Usb1` transport prefix and the `U2+:` NFC prefix are not included in the help directory path.

## Smallest useful file

```json
{
  "title": "Fireworks",
  "source": "/A64/F/Fireworks-202151.d64",
  "regions": [
    {
      "id": "instructions",
      "x": 24,
      "y": 24,
      "w": 0,
      "h": -24,
      "text": "Use joystick in port 2.\n\nPress fire to begin.",
      "font_size": 28,
      "fg": "#ffffff",
      "bg": "#102040",
      "seconds": 8
    }
  ]
}
```

The display canvas is normally:

```text
800 x 480 pixels
```

## Starting page and page rotation

A help file may select which logical page to show first:

```json
{
  "startPage": 2,
  "stopPageFlip": true,
  "pages": [
    {"regions": []},
    {"regions": []}
  ]
}
```

Rules:

- `startPage` is one-based.
- If omitted, rendering starts on page `1`.
- Invalid or out-of-range values also fall back to page `1`.
- `stopPageFlip: true` keeps the display on the selected logical page.
- `stopPageFlip` does not stop long text inside a region from being split into timed chunks.
- Saving the file during live editing reloads the selected starting page.

Use this while editing a later page so the display does not rotate away from it. Set `stopPageFlip` back to `false` for normal show-floor behavior.

Coordinates start at the upper-left corner:

```text
(0, 0) = top-left
(800, 480) = bottom-right edge
```

Leave a small margin around the edges. A common starting margin is 20–24 pixels.

## Regions

A `regions` array defines independent areas of the screen. Each region has its own text/content and paging timer.

```json
{
  "regions": [
    {
      "id": "title",
      "x": 24,
      "y": 20,
      "w": 752,
      "h": 60,
      "text": "Fireworks",
      "font_size": 34,
      "fg": "#ffffff",
      "bg": "#183b66",
      "seconds": 10
    },
    {
      "id": "controls",
      "x": 32,
      "y": 110,
      "w": 736,
      "h": 300,
      "text": "Joystick in port 2.\n\nPress fire to launch the display.",
      "font_size": 24,
      "fg": "#d9eaff",
      "seconds": 6
    }
  ]
}
```

Regions are drawn in array order. Later regions may appear over earlier regions.

## Region fields

| Field | Required | Description |
|---|---:|---|
| `id` | no | Human-readable region name. Useful for debugging. |
| `x` | no | Left position in pixels. Defaults to `0`. |
| `y` | no | Top position in pixels. Defaults to `0`. |
| `w` | no | Width in pixels. `0` reaches the right/bottom edge. A negative value means canvas/region size minus that amount, preserving a border. |
| `h` | no | Height in pixels. `0` reaches the right/bottom edge. A negative value means canvas/region size minus that amount, preserving a border. |
| `text` | no | One string or an array of strings. Array entries are rendered as separate lines. `body` is accepted as an alias. |
| `font_size` | no | Font size in pixels. Default is approximately `20`. |
| `fg` | no | Text color. Defaults to white. |
| `bg` | no | Region background color. |
| `style` | no | Basic font style such as `normal` or `bold`. |
| `seconds` | no | Time before the region advances. Default is approximately 5 seconds. |
| `objects` | no | Explicit drawable objects for this region. |

## Text wrapping and long text

Text wraps automatically to the region width. If the text is taller than the region, it is split into chunks and displayed sequentially.

For example, if a region can show 10 lines and contains 30 lines:

```text
Chunk 1: lines 1–10
Chunk 2: lines 11–20
Chunk 3: lines 21–30
```

With:

```json
"seconds": 5
```

each chunk is displayed for approximately five seconds.

Use blank lines in JSON text with `\n\n`:

```json
"text": "First instruction.\n\nSecond instruction.\n\nThird instruction."
```

For precise timing or layout, use separate regions or explicit objects instead of relying entirely on automatic wrapping.

## Colors

Use hexadecimal colors:

```text
#RRGGBB
#RRGGBBAA
```

Examples:

```json
"fg": "#ffffff",
"bg": "#000000"
```

Good starting combinations:

```text
White on dark blue:  #ffffff / #183b66
Black on yellow:     #000000 / #ffd84d
White on dark red:   #ffffff / #702020
Light blue on black: #d9eaff / #000000
```

Use strong contrast. Do not rely on color alone to communicate an important warning.

## QR codes

Declare QR assets once near the top of the help file:

```json
{
  "qr": [
    {
      "id": "bjorn",
      "data": "https://example.com/bjorn"
    }
  ]
}
```

Then place the QR on a page with a `qr` object:

```json
{
  "type": "qr",
  "id": "bjorn",
  "x": 560,
  "y": 280,
  "w": 200,
  "h": 160
}
```

The display service caches the downloaded image as:

```text
help_content/_qr/bjorn.png
```

If that file already exists, normal display operation uses it without contacting the QR service. If it is missing, the display may attempt to fetch it using the global `qr_service` value from `pi_display.conf`.

The preload ID becomes the cache filename, so use simple filesystem-safe IDs such as `bjorn`, `manual`, or `website-home`.

## Explicit objects

A region may contain an `objects` array instead of plain `text`.

Objects are drawn from first to last.

### Text object

```json
{
  "type": "text",
  "x": 40,
  "y": 40,
  "w": 700,
  "h": 80,
  "text": "Fire button starts the game",
  "font_size": 28,
  "fg": "#ffffff",
  "style": "bold"
}
```

### Rectangle

```json
{
  "type": "rect",
  "x": 20,
  "y": 20,
  "w": 760,
  "h": 440,
  "fg": "#ffffff",
  "bg": "#102040",
  "width": 2
}
```

Use an empty or omitted `bg` for an outline-only rectangle.

### Line

```json
{
  "type": "line",
  "x": 40,
  "y": 100,
  "x2": 760,
  "y2": 100,
  "fg": "#80a0c0",
  "width": 2
}
```

### Circle or ellipse

```json
{
  "type": "circle",
  "x": 650,
  "y": 300,
  "w": 90,
  "h": 90,
  "fg": "#ffd84d",
  "bg": "#402000",
  "width": 3
}
```

### Image

Image sizing modes:

```text
native   1:1 pixel size; default
fit      preserve aspect ratio and fit inside w/h
hstretch force the requested width, preserve source height
vstretch force the requested height, preserve source width
```

Use `fit` for QR codes and other assets whose source dimensions may change.

`hpos` may be `left`, `center`, or `right`. `vpos` may be `top`, `center`, or `bottom`. For regions, these align the content inside the region's x/y/w/h box; they do not move the box. Defaults are `left` and `top`.

```json
{
  "type": "image",
  "x": 40,
  "y": 120,
  "w": 320,
  "h": 240,
  "hpos": "center",
  "vpos": "center",
  "scale": "fit",
  "path": "help_content/shared/joystick.png"
}
```

Use PNG files initially. Images should be kept small enough for the Pi to load quickly.

## Example complete file

```json
{
  "title": "Beach Head",
  "source": "/A64/B/Beach_Head-259317.d64",
  "machine": "c64",
  "mode": "disk",
  "regions": [
    {
      "id": "header",
      "x": 24,
      "y": 20,
      "w": 752,
      "h": 58,
      "text": "Beach Head",
      "font_size": 34,
      "style": "bold",
      "fg": "#ffffff",
      "bg": "#183b66",
      "seconds": 10
    },
    {
      "id": "instructions",
      "x": 32,
      "y": 105,
      "w": 736,
      "h": 300,
      "text": "Use joystick in port 2.\n\nMove the joystick to aim.\nPress fire to launch.\n\nThe game may take a few seconds to load.",
      "font_size": 25,
      "fg": "#d9eaff",
      "bg": "#000000",
      "seconds": 6
    },
    {
      "id": "notice",
      "x": 40,
      "y": 425,
      "w": 720,
      "h": 35,
      "text": "Watch the Commodore screen for the loading sequence.",
      "font_size": 16,
      "fg": "#ffd84d",
      "seconds": 8
    }
  ]
}
```

## Editing and testing

From the curator, select an image and press lowercase `h`:

```text
h → Help actions → Edit help file in VS Code
```

After saving the file, use:

```text
h → Help actions → Show help on LCD
```

For direct API testing:

```bash
curl -X POST http://127.0.0.1:8765/display \
  -H 'Content-Type: application/json' \
  --data-binary @help_content/A64/B/Beach_Head-259317.d64/help.json
```

Check the display service:

```bash
curl http://127.0.0.1:8765/health
```

Clear it:

```bash
curl -X POST http://127.0.0.1:8765/clear
```

Unknown fields are ignored. Invalid fields or unsupported object types produce console warnings but should not terminate the display application.
