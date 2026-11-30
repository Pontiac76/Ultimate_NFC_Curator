# External Help Display Application Requirements

## Purpose

Provide a standalone help/status display for the Raspberry Pi companion screen. The display is independent of the Commodore video output and is updated when an NFC card launch begins.

Initial target:

- Raspberry Pi 3B+
- 5-inch HDMI LCD
- 800x480 pixels
- X11 display
- Touch disabled for the first implementation
- WSL windowed development mode

The application must continue to work if the Ultimate-II+/Ultimate64 launch endpoint is unavailable. The display service does not need to verify whether the game actually started during the initial implementation.

## Runtime behavior

### Persistent display process

The application runs continuously until explicitly stopped.

Required modes:

```text
python3 pi_display.py --windowed
python3 pi_display.py --fullscreen
```

The process must:

- Create an 800x480 display window.
- Maintain an internal display state.
- Render the current page without requiring a browser.
- Continue running after malformed or failed API requests.
- Leave the display usable when no content has been received.
- Support keyboard commands while running in a terminal/window.

Initial keyboard controls:

```text
q / Escape  Quit
n / Right    Next page
p / Left     Previous page
Space        Pause/resume automatic paging
r            Reload current content
c            Clear display
+ / -        Adjust page timing
?            Show local controls/help
```

Keyboard handling must not be required for normal operation. The display remains API-driven.

### Automatic paging

A display update may contain multiple pages. The renderer must:

- Show one page at a time.
- Advance automatically after a configurable timeout.
- Allow manual next/previous navigation.
- Allow paging to be paused.
- Reset to page one when new content arrives.
- Display a page indicator such as `1/3`.
- Avoid advancing while the user is actively navigating, unless resumed.

Default page timing should be configurable, with a sensible initial default of 8 seconds.

## HTTP API

The display application opens a local HTTP server.

Default bind address and port:

```text
127.0.0.1:8765
```

The bind address and port must be command-line configurable for later multi-machine use.

### Health endpoint

```http
GET /health
```

Response:

```json
{
  "ok": true,
  "service": "pi-display",
  "pages": 2,
  "page": 1,
  "paused": false
}
```

### Display update endpoint

```http
POST /display
Content-Type: application/json
```

The NFC monitor/curator is the caller. After an NFC card is read, it resolves the selected database row and sends the display request. The display service then selects and renders help content; it does not need to launch the U2 itself.

The preferred request identifies the database image row rather than relying on a title or raw user-entered path:

```json
{
  "image_id": 123,
  "source": "/A64/F/Fireworks-202151.d64"
}
```

The service may accept a fully expanded `pages` payload for testing, but normal operation should resolve the image ID/path against local curator/help content.

A help file may optionally select its initial page and pause page rotation:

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

- `startPage` is one-based and defaults to `1`.
- Invalid, missing, or out-of-range `startPage` values fall back to page `1`.
- `stopPageFlip: true` keeps the display on the selected logical page.
- `stopPageFlip` does not stop internal text pagination. Long text objects still advance through their own wrapped chunks and timers.
- `stopPageFlip` defaults to `false`.
- Saving a changed help file reloads the selected starting page and resets its timers.

Initial request format:

```json
{
  "source": "/A64/F/Fireworks-202151.d64",
  "title": "Fireworks",
  "subtitle": "C64 disk",
  "pages": [
    {
      "title": "Fireworks",
      "body": "Insert joystick and press fire to begin.",
      "image": null,
      "seconds": 8
    },
    {
      "title": "Controls",
      "body": "Joystick in port 2. Fire starts the display.",
      "image": "controls.png",
      "seconds": 10
    }
  ],
  "timeout": 8,
  "style": "help"
}
```

Required behavior:

- Accept JSON using UTF-8.
- Treat the newest NFC request as the current requested game.
- Replace the current display state atomically.
- Reset to page one when a new update arrives.
- Return an HTTP success response only after the state is accepted.
- Reject malformed JSON with a useful 4xx response.
- Never allow a bad request to terminate the renderer.
- Do not probe C64 RAM, BASIC, cartridges, or application memory to determine whether the game is running.
- Do not require U2 drive status or game-status detection before rendering help.
- Assume the most recent accepted NFC request is the content currently being played until another request or an explicit clear arrives.

### Clear endpoint

```http
POST /clear
```

Clears the current pages and returns to an idle screen.

### Optional status endpoint

```http
POST /status
```

Allows the launcher to update status without replacing help content:

```json
{
  "text": "Launching...",
  "kind": "working"
}
```

Status support may initially be implemented as a footer or title-bar update.

## Help content language

The first version should use JSON because it is easy to generate from Python and easy to validate over HTTP. The display renderer should not require help files to be Python code.

A help document consists of metadata and ordered pages:

```json
{
  "id": "fireworks-202151",
  "source": "/A64/F/Fireworks-202151.d64",
  "title": "Fireworks",
  "machine": "c64",
  "mode": "disk",
  "pages": [
    {
      "title": "Controls",
      "body": "Use joystick in port 2.",
      "image": "controls.png",
      "seconds": 8
    }
  ]
}
```

Rendering rules:

- `title` is shown prominently.
- `body` supports plain text with line wrapping.
- Newlines are preserved.
- Pages may optionally contain an image.
- Missing images produce a text-only page, not a crash.
- Unknown fields are ignored for forward compatibility.
- A page may override the default timeout.

A future version may support a human-editable Markdown or TOML source format, but the renderer should consume a normalized internal page model.

## Content directory structure

Help content is selected using the logical launch path from the NFC/inventory row. The path is the primary identity; titles are not reliable identifiers.

Recommended root:

```text
help_content/
  _default/
    default.json
  _shared/
    joystick-port-2.png
    common-controls.json
  A64/
    F/
      Fireworks-202151.d64/
        help.json
        controls.png
      Fireworks-145717.d64/
        help.json
  C64/
    Games/
      Hot Wheels/
        Hot Wheels (Epyx)[7786].d71/
          help.json
  C128/
    Games/
      128-Robots.d71/
        help.json
```

The directory name is based on the normalized physical/logical path with the `U2+:` prefix and `/Usb0`/`/Usb1` transport prefix removed.

Example lookup:

```text
NFC payload: U2+:/A64/F/Fireworks-202151.d64

Lookup order:
1. help_content/A64/F/Fireworks-202151.d64/help.json
2. help_content/A64/F/Fireworks-202151.json
3. help_content/_default/default.json
4. generated fallback page using the title/path
```

The lookup implementation must prevent path traversal. Only normalized relative paths below the configured help root may be used.

An alternate manifest-based layout may be added later, but the first version should make it obvious where a specific game's help belongs.

## Images

Initial image support should include common formats supported by the selected renderer, preferably PNG and JPEG.

Images must:

- Be loaded relative to the help document or configured help root.
- Be scaled to fit the available page area while preserving aspect ratio.
- Never obscure the title or footer.
- Fail gracefully if missing or unreadable.

## Display layout

Target canvas:

```text
800x480
```

Initial layout regions:

```text
┌────────────────────────────────────────────┐
│ Title / game name                           │
├────────────────────────────────────────────┤
│                                            │
│ Page body and optional image               │
│                                            │
├────────────────────────────────────────────┤
│ Status | page 1/3 | next page in 7s        │
└────────────────────────────────────────────┘
```

The layout must remain readable in both windowed WSL mode and fullscreen Pi mode.

## Scene/object display language

The renderer uses a simple JSON scene model. Every drawable object has positional data in display pixels:

```json
{
  "type": "text",
  "x": 40,
  "y": 32,
  "w": 720,
  "h": 48,
  "text": "Tap an NFC card",
  "font_size": 32,
  "fg": "#ffffff",
  "bg": "#102040",
  "style": "bold",
  "align": "center"
}
```

Supported initial object types:

- `text`: wrapped text with `x`, `y`, `w`, `h`, font size, foreground/background colors, style, and alignment. Text may be a string or an array of strings; array entries become separate lines.
- `image`: PNG/JPEG image with `x`, `y`, `w`, `h`, preserving aspect ratio by default.
- `qr`: Cached QR image selected by preload `id`, with the same position and size fields.
- `rect`: rectangle outline or filled rectangle.
- `line`: line between two points with color and width.
- `circle`: circle/ellipse with outline or fill.

Objects are drawn in array order, so later objects appear on top of earlier objects. A page may contain either a high-level `body` or an explicit `objects` list. Explicit objects take precedence when present.

Common fields:

```text
x, y, w, h       pixel position and size; w/h=0 reaches the edge, negative w/h preserves a border
fg               foreground/outline color
bg               background/fill color
fill             boolean or color override
width            line width
font_size        text size in pixels
style            normal, bold, italic, or combinations supported by the backend
align            left, center, or right
```

The initial color format is CSS-style hexadecimal:

```text
#RRGGBB
#RRGGBBAA
```

Named colors may be supported for convenience, but hex colors are canonical. The renderer works internally in normal 24/32-bit RGB/ARGB; RGB565 is not a requirement.

A page refresh clears the canvas before drawing the new scene. A separate clear-screen command is therefore unnecessary inside the content language. A future command may support explicit clear/background settings, but it should not be required between API updates.

Unknown API fields and unknown object fields are ignored for rendering. The renderer remains alive and logs warnings to the console for malformed objects, invalid colors, missing required data, or unsupported object types.

Animation is out of scope for the initial show-floor implementation. GIFs may be rendered as a single first frame; animated GIF playback is optional and should not affect the page model.

## External resource preload and caching

Help files may declare external photo resources in an `extern` array:

```json
{
  "extern": [
    {
      "id": "youtube-logo",
      "href": "https://example.com/youtube-logo.zip",
      "in_zip": "YouTube_Logo/Digital/01 Full Color/yt_logo_fullcolor_white_digital.png",
      "save": "youtube_logo.png"
    }
  ]
}
```

`href` may point to a ZIP archive or directly to an image. If `in_zip` is present, the downloaded resource is treated as a ZIP and that member is extracted. If `in_zip` is absent, the downloaded bytes are saved directly as the named photo. Cached files are stored under `help_content/_assets/` and are not downloaded again when already present.

Use a `photo` object to render the saved resource:

```json
{
  "type": "photo",
  "id": "youtube-logo",
  "x": 20,
  "y": 20,
  "w": 300,
  "h": 100,
  "scale": "fit"
}
```

The renderer accepts PNG, JPEG, and other formats supported by the image backend. `image` remains the object type for local repository files.


Help files may declare QR assets in a preload section. The QR service template is global display configuration, not repeated in every help file:

```json
{
  "qr": [
    {"id": "bjorn", "data": "https://example.com/bjorn"}
  ]
}
```

The display configuration contains the QR service template:

```json
{
  "qr_service": "https://stephenc.ca/qr/?data={data}"
}
```

For each preload:

1. Check whether the cached image already exists.
2. If present, use it without network access.
3. Otherwise request the QR service with URL-encoded data.
4. Parse the returned HTML for the image source.
5. Download the image and save it using the preload ID, for example:
   ```text
   help_content/_qr/bjorn.png
   ```
6. Resolve page objects with `type: "qr"` and `id: "bjorn"` to that cached image.

The runtime display service must be able to operate offline when cached QR images exist. Missing QR files may be fetched on demand, but failures must produce a warning and a visible placeholder rather than terminating the renderer.

The QR service integration should remain adaptable. The initial implementation may use a GET template, but the configuration should leave room for a future POST method or request format if the service changes.

A later validation tool will refresh QR assets deliberately, verify help files for approved images, and report missing or invalid content. Runtime display loading should not refresh an existing cached image automatically.

## Configuration

Initial command-line options:

```text
--host 127.0.0.1
--port 8765
--width 800
--height 480
--fullscreen
--windowed
--content-dir help_content
--page-seconds 8
```

Configuration should be kept separate from launch/U2 configuration. The display service must not need to know how the Ultimate endpoint works.

## Launch/status boundary

The initial display service does not inspect the running game. In particular, it must not:

- Write to C64/C128 RAM.
- Assume BASIC is available.
- Read or interpret application memory signatures.
- Depend on a disk being mounted.
- Depend on a PRG, CRT, DMA, or self-boot launch producing a predictable screen.
- Use a timer to return to the idle screen while a game may still be running.

The NFC monitor/curator sends the display request at launch time. The display assumes that request represents the active game until a later NFC request or explicit clear. U2 status inspection may be added as a future diagnostic feature, but is deliberately out of scope for the first implementation.

## Buffered presentation

Rendering must happen off-screen:

1. Resolve the requested content.
2. Expand long text objects into timed display chunks.
3. Render the next complete frame into an in-memory buffer.
4. Present the completed buffer as one screen update.
5. While the current frame is being displayed, prepare the next frame when practical.
6. Do not clear and redraw the visible screen between frames.

The renderer may optionally save a completed frame as a PNG for debugging, but normal operation should use memory rather than repeatedly writing frame files.

## Failure handling

The display process must remain alive when:

- An API request is malformed.
- A page is missing a field.
- An image cannot be loaded.
- The help directory is missing.
- The screen server receives an unknown endpoint.
- A client disconnects during a request.
- The launcher or U2 endpoint is offline.

The launcher should treat display updates as best-effort. Display failure must never prevent an NFC launch.

If no matching help content exists, render a fallback page based on the accepted NFC/database request, for example:

```text
[Game title]

No help content is available.
Watch the Commodore display for instructions.
```

Do not automatically replace this fallback with an idle screen after a timeout.

## Initial implementation phases

1. Windowed 800x480 renderer with hard-coded sample pages.
2. Positional JSON scene objects for text, images, and simple shapes.
3. Keyboard navigation and automatic paging.
4. HTTP `/health`, `/display`, and `/clear` endpoints.
5. JSON help-file loading and path-based lookup.
6. Image rendering.
7. Console warnings for malformed/unknown content without terminating the app.
6. Launcher/NFC monitor integration.
7. Fullscreen X11/Pi startup integration.
8. Optional status updates and richer content language.
