#!/usr/bin/env python3
"""Minimal 800x480 companion display for the NFC curator.

Run windowed under WSL with:
    python3 pi_display.py --demo

The HTTP server accepts display updates while Tkinter owns all rendering on
its main thread. Unknown fields/objects are ignored and warned to stderr.
"""
from __future__ import annotations

import argparse
import copy
import json
import io
import queue
import sqlite3
import subprocess
import re
import sys
import urllib.parse
import urllib.request
import zipfile
import xml.etree.ElementTree as ET
import threading
import time
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
import tkinter as tk
import tkinter.font as tkfont
try:
    from PIL import Image, ImageTk
except Exception:
    Image = ImageTk = None


WIDTH = 800
HEIGHT = 480


def stamp() -> str:
    return time.strftime("%d%H%M%S")


def log(message: str) -> None:
    print(f"[pi-display] {stamp()} {message}", flush=True)


def warn(message: str) -> None:
    print(f"[pi-display] {stamp()} warning: {message}", file=sys.stderr, flush=True)


def color(value: Any, default: str = "#000000", palette: dict[str, str] | None = None) -> str:
    if not isinstance(value, str) or not value:
        return default
    if palette and value.upper() in palette:
        return palette[value.upper()]
    if value.startswith("#") and len(value) in (4, 7, 9):
        return value
    return value


def as_number(value: Any, default: float = 0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def dimension(value: Any, total: float, origin: float = 0) -> float:
    """Resolve display dimensions: 0 reaches the edge; negative keeps a border."""
    number = as_number(value, 0)
    if number == 0:
        return max(0, total - origin)
    if number < 0:
        return max(0, total + number - origin)
    return number


def text_value(value: Any) -> str:
    if isinstance(value, list):
        return "\n".join(str(item) for item in value)
    return str(value or "")


def monitors() -> list[dict[str, Any]]:
    try:
        text = subprocess.check_output(["xrandr", "--listmonitors"], text=True, stderr=subprocess.DEVNULL)
    except Exception:
        return []
    result = []
    for line in text.splitlines():
        match = re.search(r"^\s*\d+:\s*\+\S+\s+(\d+)/\d+x(\d+)/\d+\+(-?\d+)\+(-?\d+)\s+(\S+)", line)
        if match:
            width, height, x, y, name = match.groups()
            result.append({"name": name, "width": int(width), "height": int(height), "x": int(x), "y": int(y)})
    return result


def window_position(root: tk.Tk) -> tuple[int, int] | None:
    try:
        raw = subprocess.check_output(["xwininfo", "-id", hex(root.winfo_id())], text=True, stderr=subprocess.DEVNULL)
        match_x = re.search(r"Absolute upper-left X:\s+(-?\d+)", raw)
        match_y = re.search(r"Absolute upper-left Y:\s+(-?\d+)", raw)
        if match_x and match_y:
            return int(match_x.group(1)), int(match_y.group(1))
    except Exception:
        pass
    return None


def monitor_for(x: int, y: int) -> dict[str, Any] | None:
    for monitor in monitors():
        if monitor["x"] <= x < monitor["x"] + monitor["width"] and monitor["y"] <= y < monitor["y"] + monitor["height"]:
            return monitor
    return None


@dataclass
class Region:
    data: dict[str, Any]
    index: int = 0
    chunk: int = 0
    next_update: float = 0.0
    chunks: list[str] = field(default_factory=list)

    @property
    def region_id(self) -> str:
        return str(self.data.get("id", "region"))

    def interval(self) -> float:
        return max(1.0, as_number(self.data.get("seconds"), 5.0))


class DisplayState:
    def __init__(self, content_dir: Path, width: int, height: int, db_path: Path | None = None, qr_service: str | None = None) -> None:
        self.content_dir = content_dir
        self.db_path = db_path
        self.qr_service = qr_service
        self.asset_paths: dict[str, Path] = {}
        self.palette: dict[str, str] = {}
        self.width = width
        self.height = height
        self.lock = threading.Lock()
        self.request: dict[str, Any] = {}
        self.regions: list[Region] = []
        self.pages: list[dict[str, Any]] = []
        self.page_index = 0
        self.stop_page_flip = False
        self.next_page = 0.0
        self.page_duration = 8.0
        self.paused = False
        self.status = "Waiting for NFC card"
        self.dirty = True
        self.generation = 0

    def prepare_resources(self, payload: dict[str, Any]) -> None:
        resources = payload.get("extern", []) if isinstance(payload.get("extern"), list) else []
        for item in resources:
            if not isinstance(item, dict) or not item.get("id") or not item.get("save"):
                # warn("resource requires id and save")
                continue
            resource_id = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(item["id"]))
            save = Path(str(item["save"])).name
            target = self.content_dir / "_assets" / save
            self.asset_paths[resource_id] = target
            if target.is_file():
                continue
            if not item.get("href"):
                # warn(f"local resource not found: {target}")
                continue
            try:
                data = urllib.request.urlopen(str(item["href"]), timeout=20).read()
                if item.get("in_zip"):
                    with zipfile.ZipFile(io.BytesIO(data)) as archive:
                        requested = str(item["in_zip"]).replace("\\", "/")
                        member = next((name for name in archive.namelist() if name.replace("\\", "/") == requested), None)
                        if member is None:
                            raise RuntimeError(f"archive member not found: {requested}")
                        data = archive.read(member)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                # print(f"[pi-display] cached resource {resource_id} -> {target}", flush=True)
            except Exception as exc:
                # warn(f"ZIP preload failed for {resource_id}: {exc}")
                pass

    def prepare_qr(self, payload: dict[str, Any]) -> None:
        for item in payload.get("qr", []) if isinstance(payload.get("qr"), list) else []:
            if not isinstance(item, dict) or not item.get("id"):
                # warn("QR preload requires an id")
                continue
            qr_id = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(item["id"]))
            target = self.content_dir / "_qr" / f"{qr_id}.png"
            if target.is_file():
                continue
            if not self.qr_service or "data" not in item:
                # warn(f"QR cache missing and no usable service/data for {qr_id}")
                continue
            try:
                url = self.qr_service.format(data=urllib.parse.quote(str(item["data"]), safe=""))
                html = urllib.request.urlopen(url, timeout=10).read().decode("utf-8", "replace")
                match = re.search(r"<img[^>]+src=[\\\"']([^\\\"']+)", html, re.IGNORECASE)
                if not match:
                    raise RuntimeError("QR service response contained no IMG source")
                image_url = urllib.parse.urljoin(url, match.group(1))
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(urllib.request.urlopen(image_url, timeout=10).read())
                # print(f"[pi-display] cached QR {qr_id} -> {target}", flush=True)
            except Exception as exc:
                # warn(f"QR preload failed for {qr_id}: {exc}")
                pass

    def replace(self, payload: dict[str, Any]) -> None:
        self.prepare_resources(payload)
        self.prepare_qr(payload)
        with self.lock:
            self.request = payload
            self.palette = dict(payload.get("palette", {}))
            self.generation += 1
            pages = payload.get("pages")
            self.pages = [p for p in pages if isinstance(p, dict)] if isinstance(pages, list) else []
            requested = payload.get("startPage", 1)
            try:
                requested = int(requested)
            except (TypeError, ValueError):
                requested = 1
            self.page_index = max(0, min(len(self.pages) - 1, requested - 1)) if self.pages else 0
            self.stop_page_flip = bool(payload.get("stopPageFlip", False))
            self._load_page_locked(payload)
            self.paused = False
            self.status = str(payload.get("status", "Displaying help"))
            self.dirty = True

    def _load_page_locked(self, root: dict[str, Any]) -> None:
        page = self.pages[self.page_index] if self.pages else root
        raw_regions = page.get("regions")
        if not isinstance(raw_regions, list):
            raw_regions = [page]
        self.regions = [Region(r) for r in raw_regions if isinstance(r, dict)]
        seconds = page.get("seconds", root.get("pageSeconds", root.get("seconds", 8)))
        self.page_duration = max(1.0, as_number(seconds, 8.0))
        self.next_page = 0.0

    def maybe_start_page_hold(self, now: float) -> None:
        with self.lock:
            if self.next_page or not self.pages:
                return
            if not self.regions:
                return
            if any((region.data.get("text", region.data.get("body")) is not None) and not region.chunks for region in self.regions):
                return
            if any(region.chunks and region.chunk < len(region.chunks) - 1 for region in self.regions):
                return
            self.next_page = now + self.page_duration

    def advance_page(self, now: float) -> None:
        with self.lock:
            if self.paused or self.stop_page_flip or len(self.pages) <= 1 or not self.next_page or now < self.next_page:
                return
            self.page_index = (self.page_index + 1) % len(self.pages)
            self._load_page_locked(self.request)
            self.dirty = True

    def help_payload(self, image_id: int) -> dict[str, Any]:
        if not self.db_path:
            raise RuntimeError("display database is not configured")
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute("SELECT path FROM image_rows WHERE id = ?", (image_id,)).fetchone()
        if not row:
            raise RuntimeError(f"image id not found: {image_id}")
        relative = str(row[0] or "").replace("\\", "/").lstrip("/")
        if relative.startswith(("Usb0/", "Usb1/")):
            relative = relative[5:]
        help_path = self.content_dir / relative / "help.xml"
        if not help_path.is_file():
            raise RuntimeError(f"help file not found: {help_path}")
        return xml_help_payload(help_path)

    def clear(self) -> None:
        with self.lock:
            self.request = {}
            self.regions = []
            self.pages = []
            self.page_index = 0
            self.next_page = 0.0
            self.stop_page_flip = False
            self.paused = False
            self.status = "Waiting for NFC card"
            self.dirty = True

    def snapshot(self) -> tuple[list[Region], str, bool]:
        with self.lock:
            return list(self.regions), self.status, self.paused

    def health(self) -> dict[str, Any]:
        with self.lock:
            return {"ok": True, "service": "pi-display", "regions": len(self.regions), "page": self.page_index + 1, "pages": max(1, len(self.pages)), "paused": self.paused}


def xml_value(value: str) -> Any:
    try:
        return float(value) if "." in value else int(value)
    except ValueError:
        return value


def xml_attrs(element: ET.Element) -> dict[str, Any]:
    return {key: xml_value(value) for key, value in element.attrib.items()}


def xml_help_payload(path: Path) -> dict[str, Any]:
    root = ET.parse(path).getroot()

    def expand_includes(node: ET.Element, base: Path, stack: tuple[Path, ...] = ()) -> None:
        for child in list(node):
            if child.tag != "include":
                expand_includes(child, base, stack)
                continue
            target_name = child.get("file", child.get("href", ""))
            target = (base / target_name).resolve()
            if target in stack:
                # warn(f"recursive XML include: {target}")
                node.remove(child)
                continue
            try:
                included_root = ET.parse(target).getroot()
                expand_includes(included_root, target.parent, stack + (target,))
                index = list(node).index(child)
                node.remove(child)
                for offset, included_child in enumerate(list(included_root)):
                    node.insert(index + offset, copy.deepcopy(included_child))
            except Exception as exc:
                # warn(f"could not include XML {target}: {exc}")
                node.remove(child)

    expand_includes(root, path.parent, (path.resolve(),))
    payload: dict[str, Any] = xml_attrs(root)
    region_sets = {item.get("name"): item for item in root.findall("regionset") if item.get("name")}

    def substitute(node: ET.Element, values: dict[str, str]) -> None:
        def replace(value: str) -> str:
            for key, replacement in values.items():
                value = value.replace("{" + key + "}", replacement)
            return value
        node.attrib.update({key: replace(value) for key, value in node.attrib.items()})
        if node.text:
            node.text = replace(node.text)
        for child in node:
            substitute(child, values)

    def expand_regionset(name: str, values: dict[str, str], stack: tuple[str, ...] = ()) -> list[ET.Element]:
        if name in stack:
            # warn(f"recursive regionset reference: {' -> '.join(stack + (name,))}")
            return []
        template = region_sets.get(name)
        if template is None:
            # warn(f"unknown regionset: {name}")
            return []
        expanded: list[ET.Element] = []
        for item in template:
            if item.tag == "region":
                loaded = copy.deepcopy(item)
                substitute(loaded, values)
                expanded.append(loaded)
            elif item.tag == "loadregion":
                nested_values = dict(values)
                for key, value in item.attrib.items():
                    if key == "name":
                        continue
                    for parent_key, parent_value in values.items():
                        value = value.replace("{" + parent_key + "}", parent_value)
                    nested_values[key] = value
                expanded.extend(expand_regionset(str(item.get("name", "")), nested_values, stack + (name,)))
        return expanded

    payload["palette"] = {str(item.get("name", "")).upper(): str(item.get("value", "")) for item in root.findall("color") if item.get("name") and item.get("value")}
    payload["qr"] = [xml_attrs(item) for item in root.findall("qr")]
    extern = root.find("extern")
    payload["extern"] = [xml_attrs(item) for item in extern.findall("resource")] if extern is not None else []
    pages: list[dict[str, Any]] = []
    for page in root.findall("page"):
        page_data = xml_attrs(page)
        regions: list[dict[str, Any]] = []
        region_nodes: list[ET.Element] = []
        for child in page:
            if child.tag == "region":
                region_nodes.append(child)
            elif child.tag == "loadregion":
                values = {key: value for key, value in child.attrib.items() if key != "name"}
                loaded_regions = expand_regionset(str(child.get("name", "")), values)
                # A loadregion may provide multiline text/textarea content
                # for a single-region set.
                overrides = [item for item in child if item.tag in ("text", "textarea")]
                if overrides and len(loaded_regions) == 1:
                    loaded = loaded_regions[0]
                    for existing in list(loaded):
                        if existing.tag in ("text", "textarea"):
                            loaded.remove(existing)
                    for override in overrides:
                        replacement = copy.deepcopy(override)
                        substitute(replacement, values)
                        loaded.append(replacement)
                region_nodes.extend(loaded_regions)
        for region in region_nodes:
            region_data = xml_attrs(region)
            objects: list[dict[str, Any]] = []
            for child in region:
                if child.tag in ("image", "photo", "png", "qr"):
                    obj = xml_attrs(child)
                    obj["type"] = obj.get("type") or ("photo" if child.tag in ("photo", "png") else child.tag)
                    objects.append(obj)
                elif child.tag in ("text", "textarea"):
                    text_attrs = xml_attrs(child)
                    if text_attrs:
                        region_data.update(text_attrs)
                    lines = child.findall("line")
                    region_data["text"] = [line.text or "" for line in lines] if lines else (child.text or "")
            if objects:
                region_data["objects"] = objects
            regions.append(region_data)
        page_data["regions"] = regions
        pages.append(page_data)
    payload["pages"] = pages
    return payload


def split_text(text: str, chars_per_line: int, lines_per_chunk: int) -> list[str]:
    import textwrap
    paragraphs = str(text).splitlines() or [""]
    lines: list[str] = []
    for paragraph in paragraphs:
        if not paragraph:
            lines.append("")
        else:
            lines.extend(textwrap.wrap(paragraph, width=max(1, chars_per_line), break_long_words=False, break_on_hyphens=False) or [""])
    size = max(1, lines_per_chunk)
    return ["\n".join(lines[i:i + size]) for i in range(0, len(lines), size)] or [""]


class Renderer:
    def __init__(self, root: tk.Tk, state: DisplayState, fullscreen: bool) -> None:
        self.root = root
        self.state = state
        self.canvas = tk.Canvas(root, width=state.width, height=state.height, bg="#000000", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.fullscreen = fullscreen
        self.images: list[Any] = []
        self.last_page_log: tuple[int, int] | None = None
        self.last_chunk_log: dict[tuple[int, str], int] = {}
        if fullscreen:
            root.attributes("-fullscreen", True)
        root.bind("<Escape>", lambda _e: self.quit())
        root.bind("<Key-q>", lambda _e: self.quit())
        root.bind("<Key-space>", lambda _e: self.toggle_pause())
        root.bind("<Key-r>", lambda _e: self.force_redraw())
        root.bind("<Key-n>", lambda _e: self.advance_all())
        root.bind("<Key-p>", lambda _e: self.previous_all())
        root.bind("<Configure>", lambda _e: self.force_redraw(), add="+")
        self.tick()

    def quit(self) -> None:
        self.root.quit()

    def toggle_pause(self) -> None:
        with self.state.lock:
            self.state.paused = not self.state.paused
            self.state.dirty = True

    def force_redraw(self) -> None:
        with self.state.lock:
            self.state.dirty = True

    def advance_all(self) -> None:
        with self.state.lock:
            for region in self.state.regions:
                region.chunk += 1
                region.next_update = time.monotonic() + region.interval()
            self.state.dirty = True

    def previous_all(self) -> None:
        with self.state.lock:
            for region in self.state.regions:
                region.chunk = max(0, region.chunk - 1)
                region.next_update = time.monotonic() + region.interval()
            self.state.dirty = True

    def tick(self) -> None:
        now = time.monotonic()
        with self.state.lock:
            paused = self.state.paused
            if not paused:
                for region in self.state.regions:
                    if region.next_update and now >= region.next_update:
                        changed = False
                        if region.chunks:
                            if region.chunk < len(region.chunks) - 1:
                                region.chunk += 1
                                changed = True
                        else:
                            region.chunk += 1
                            changed = True
                        region.next_update = now + region.interval() if changed else 0.0
                        if changed:
                            self.state.dirty = True
        if not paused:
            self.state.maybe_start_page_hold(now)
            self.state.advance_page(now)
        with self.state.lock:
            dirty = self.state.dirty
            self.state.dirty = False
        if dirty:
            self.render()
        self.root.after(250, self.tick)

    def render(self) -> None:
        regions, status, paused = self.state.snapshot()
        with self.state.lock:
            page_number = self.state.page_index + 1
            page_total = max(1, len(self.state.pages))
            generation = self.state.generation
        page_key = (generation, page_number)
        if page_key != self.last_page_log:
            first_id = "-"
            if regions:
                first_id = regions[0].region_id
                objects = regions[0].data.get("objects")
                if isinstance(objects, list) and objects and isinstance(objects[0], dict):
                    first_id = str(objects[0].get("id", first_id))
            log(f"render page {page_number}/{page_total}; first_id={first_id}")
            self.last_page_log = page_key
        self.canvas.delete("all")
        self.images = []
        if not regions:
            self.canvas.create_text(self.state.width / 2, self.state.height / 2 - 15, text="Tap an NFC card to begin", fill="#ffffff", font=("TkDefaultFont", 26, "bold"))
            self.canvas.create_text(self.state.width / 2, self.state.height / 2 + 30, text=status, fill="#80a0c0", font=("TkDefaultFont", 14))
            return
        for region in regions:
            self.render_region(region)
        if paused:
            self.canvas.create_text(self.state.width - 12, self.state.height - 12, text="PAUSED", anchor="se", fill="#ffcc00", font=("TkDefaultFont", 12, "bold"))

    def split_for_font(self, text: str, font: tkfont.Font, width: float, height: float) -> list[str]:
        import textwrap
        lines: list[str] = []
        for paragraph in str(text).splitlines() or [""]:
            if not paragraph:
                lines.append("")
                continue
            # Preserve intentional leading spaces (for indented author names,
            # URLs, commands, etc.) while wrapping by actual pixel width.
            leading = re.match(r"\s*", paragraph).group(0)
            words = re.findall(r"\S+", paragraph)
            line = leading
            for word in words:
                separator = "" if not line.strip() or line.endswith((" ", "\t")) else " "
                candidate = line + separator + word
                if font.measure(candidate) <= width:
                    line = candidate
                    continue
                if line.strip():
                    lines.append(line)
                    line = ""
                # A normal word starts the next line. Only split it when the
                # word itself cannot fit on one line (URLs, hashes, etc.).
                if font.measure(word) <= width:
                    line = word
                else:
                    while word:
                        take = 1
                        while take < len(word) and font.measure(word[:take + 1]) <= width:
                            take += 1
                        piece, word = word[:take], word[take:]
                        if word:
                            lines.append(piece)
                        else:
                            line = piece
            if line or not lines:
                lines.append(line)
        while lines and not lines[0].strip():
            lines.pop(0)
        # Formatting whitespace after a CDATA block is not useful display
        # content and must not create a blank final page/chunk.
        while lines and not lines[-1].strip():
            lines.pop()
        line_height = max(1, font.metrics("linespace"))
        lines_per_chunk = max(1, int(height // line_height))
        chunks = ["\n".join(lines[i:i + lines_per_chunk]).lstrip("\n") for i in range(0, len(lines), lines_per_chunk)]
        return chunks or [""]

    def render_region(self, region: Region) -> None:
        d = region.data
        x, y = as_number(d.get("x")), as_number(d.get("y"))
        w = dimension(d.get("w"), self.state.width, x)
        h = dimension(d.get("h"), self.state.height, y)
        # Region x/y/w/h define the content box. hpos/vpos align the text
        # inside that box; they do not move the box itself.
        bg = d.get("bg")
        if bg:
            self.canvas.create_rectangle(x, y, x + w, y + h, fill=color(bg, palette=self.state.palette), outline="")
        objects = d.get("objects")
        if isinstance(objects, list):
            for obj in objects:
                if isinstance(obj, dict):
                    self.render_object(obj, x, y, w, h)
            return
        text = text_value(d.get("text", d.get("body", "")))
        font_size = max(8, int(as_number(d.get("font_size"), 20)))
        font = tkfont.Font(self.root, family=str(d.get("font_family", "monospace")), size=font_size, weight="bold" if "bold" in str(d.get("style", "")) else "normal", slant="italic" if "italic" in str(d.get("style", "")) else "roman")
        # Use the region width directly. The region dimensions already
        # include the author's requested margins (for example x=24,w=-24).
        text_width = max(1, w)
        region.chunks = self.split_for_font(str(text), font, text_width, h)
        region.chunk = min(region.chunk, len(region.chunks) - 1)
        with self.state.lock:
            chunk_key = (self.state.generation, region.region_id)
        if self.last_chunk_log.get(chunk_key) != region.chunk:
            log(f"region {region.region_id}: chunk {region.chunk + 1}/{len(region.chunks)} text={region.chunks[region.chunk]!r}")
            self.last_chunk_log[chunk_key] = region.chunk
        if region.next_update == 0:
            region.next_update = time.monotonic() + region.interval()
        hpos, vpos = d.get("hpos", "left"), d.get("vpos", "top")
        anchor = {("left", "top"): "nw", ("center", "top"): "n", ("right", "top"): "ne", ("left", "center"): "w", ("center", "center"): "center", ("right", "center"): "e", ("left", "bottom"): "sw", ("center", "bottom"): "s", ("right", "bottom"): "se"}.get((hpos, vpos), "nw")
        text_x = x + (w / 2 if hpos == "center" else w if hpos == "right" else 0)
        text_y = y + (h / 2 if vpos == "center" else h if vpos == "bottom" else 0)
        item = self.canvas.create_text(text_x, text_y, text=region.chunks[region.chunk], anchor=anchor, width=text_width, fill=color(d.get("fg"), "#ffffff", self.state.palette), font=font, justify=d.get("justify", "left"))
        if region.region_id == "instructions":
            log(f"region instructions bbox={self.canvas.bbox(item)} anchor={anchor} origin=({text_x},{text_y}) box=({w},{h})")

    def position_x(self, x: float, width: float, total: float, pos: Any) -> float:
        if pos == "center":
            return x + max(0, total - x - width) / 2
        if pos == "right":
            return total - width - x
        return x

    def position_y(self, y: float, height: float, total: float, pos: Any) -> float:
        if pos == "center":
            return y + max(0, total - y - height) / 2
        if pos == "bottom":
            return total - height - y
        return y

    def render_object(self, obj: dict[str, Any], ox: float, oy: float, ow: float, oh: float) -> None:
        typ = obj.get("type")
        local_x, local_y = as_number(obj.get("x")), as_number(obj.get("y"))
        w = dimension(obj.get("w"), ow, local_x)
        h = dimension(obj.get("h"), oh, local_y)
        local_x = self.position_x(local_x, w, ow, obj.get("hpos"))
        local_y = self.position_y(local_y, h, oh, obj.get("vpos"))
        x, y = ox + local_x, oy + local_y
        fg, bg = color(obj.get("fg"), "#ffffff", self.state.palette), obj.get("bg")
        if typ == "text":
            size = max(8, int(as_number(obj.get("font_size"), 20)))
            self.canvas.create_text(x, y, text=text_value(obj.get("text", "")), anchor="nw", width=w, fill=fg, font=("TkDefaultFont", size, obj.get("style", "normal")))
        elif typ == "rect":
            self.canvas.create_rectangle(x, y, x + w, y + h, outline=fg, fill=color(bg, palette=self.state.palette) if bg else "", width=max(1, int(as_number(obj.get("width"), 1))))
        elif typ == "line":
            self.canvas.create_line(x, y, ox + as_number(obj.get("x2"), x - ox + w), oy + as_number(obj.get("y2"), y - oy + h), fill=fg, width=max(1, int(as_number(obj.get("width"), 1))))
        elif typ == "circle":
            self.canvas.create_oval(x, y, x + w, y + h, outline=fg, fill=color(bg, palette=self.state.palette) if bg else "", width=max(1, int(as_number(obj.get("width"), 1))))
        elif typ == "image":
            self.render_image(obj, x, y, w, h)
        elif typ == "qr":
            qr_id = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(obj.get("id", "")))
            qr_image = dict(obj)
            qr_image["path"] = str((self.state.content_dir / "_qr" / f"{qr_id}.png").resolve())
            self.render_image(qr_image, x, y, w, h)
        elif typ in ("photo", "png"):
            asset_id = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(obj.get("id", "")))
            asset = dict(obj)
            asset["path"] = str(self.state.asset_paths.get(asset_id, self.state.content_dir / "_assets" / asset_id).resolve())
            self.render_image(asset, x, y, w, h)
        else:
            # warn(f"unsupported object type: {typ!r}")
            pass

    def render_image(self, obj: dict[str, Any], x: float, y: float, w: float, h: float) -> None:
        path = Path(str(obj.get("path", "")))
        if not path.is_absolute():
            path = self.state.content_dir / path
        try:
            mode = obj.get("scale", "fit" if obj.get("type") == "qr" else "native")
            if mode != "native" and Image is None:
                # warn(f"Pillow is required for image scale mode {mode!r}; using native size")
                mode = "native"
            draw_x, draw_y = x, y
            if mode == "native":
                image = tk.PhotoImage(file=str(path))
                image_w, image_h = image.width(), image.height()
            else:
                image = Image.open(path).convert("RGBA")
                if mode == "fit":
                    scale = min(max(1, float(w)) / image.width, max(1, float(h)) / image.height)
                    image = image.resize((max(1, round(image.width * scale)), max(1, round(image.height * scale))), Image.Resampling.LANCZOS)
                elif mode == "hstretch":
                    image = image.resize((max(1, int(w)), image.height), Image.Resampling.LANCZOS)
                elif mode == "vstretch":
                    image = image.resize((image.width, max(1, int(h))), Image.Resampling.LANCZOS)
                else:
                    # warn(f"unknown image scale mode {mode!r}; using native size")
                    pass
                image_w, image_h = image.size
                # log(f"image {path.name}: mode={mode} box={int(w)}x{int(h)} rendered={image_w}x{image_h}")
                image = ImageTk.PhotoImage(image)
            if mode == "fit":
                hpos, vpos = obj.get("hpos", "left"), obj.get("vpos", "top")
                draw_x = x + ((w - image_w) / 2 if hpos == "center" else (w - image_w if hpos == "right" else 0))
                draw_y = y + ((h - image_h) / 2 if vpos == "center" else (h - image_h if vpos == "bottom" else 0))
            self.images.append(image)
            self.canvas.create_image(draw_x, draw_y, image=image, anchor="nw")
        except Exception as exc:
            # warn(f"could not load image {path}: {exc}")
            pass


class APIHandler(BaseHTTPRequestHandler):
    state: DisplayState
    queue: queue.Queue[tuple[str, Any]]

    def log_message(self, fmt: str, *args: Any) -> None:
        print(f"[pi-display] {self.address_string()} {fmt % args}", flush=True)

    def send_json(self, code: int, value: dict[str, Any]) -> None:
        raw = json.dumps(value).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        if self.path == "/health":
            self.send_json(200, self.state.health())
        else:
            self.send_json(404, {"ok": False, "error": "not found"})

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        if length > 2_000_000:
            self.send_json(413, {"ok": False, "error": "request too large"})
            return
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
        except Exception as exc:
            self.send_json(400, {"ok": False, "error": f"invalid JSON: {exc}"})
            return
        if self.path == "/showhelp":
            try:
                image_id = int(payload.get("id"))
            except (AttributeError, TypeError, ValueError):
                self.send_json(400, {"ok": False, "error": "integer id required"})
                return
            print(f"[pi-display] received POST {self.path} id={image_id}", flush=True)  # TEMP DEBUG: remove after request-path verification
            self.queue.put(("showhelp", image_id))
            self.send_json(202, {"ok": True, "accepted": True, "id": image_id})
        elif self.path == "/display":
            if not isinstance(payload, dict):
                self.send_json(400, {"ok": False, "error": "JSON object required"})
                return
            self.queue.put(("display", payload))
            self.send_json(202, {"ok": True, "accepted": True})
        elif self.path == "/clear":
            self.queue.put(("clear", None))
            self.send_json(202, {"ok": True, "accepted": True})
        elif self.path == "/status":
            self.queue.put(("status", payload))
            self.send_json(202, {"ok": True, "accepted": True})
        else:
            self.send_json(404, {"ok": False, "error": "not found"})


def demo_payload() -> dict[str, Any]:
    return {
        "regions": [
            {"id": "title", "x": 24, "y": 22, "w": 752, "h": 60, "text": "Ultimate NFC Curator", "font_size": 30, "fg": "#ffffff", "bg": "#183b66", "seconds": 8},
            {"id": "help", "x": 28, "y": 110, "w": 744, "h": 300, "text": "Tap an NFC card to launch a game.\n\nThis is a windowed WSL test of the external help display.\n\nLong text automatically wraps into timed chunks.", "font_size": 24, "fg": "#d9eaff", "seconds": 5},
        ]
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="WSL/Pi external help display")
    ap.add_argument("--cfg", default="pi_display.conf", help="JSON configuration file")
    ap.add_argument("--host")
    ap.add_argument("--port", type=int)
    ap.add_argument("--width", type=int)
    ap.add_argument("--height", type=int)
    ap.add_argument("--db")
    ap.add_argument("--content-dir")
    ap.add_argument("--fullscreen", action="store_true", default=None)
    ap.add_argument("--windowed", action="store_true", default=None)
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--window-state", default=".pi_display_window.json", help="save and restore window position/size")
    args = ap.parse_args()
    cfg_path = Path(args.cfg)
    cfg = json.loads(cfg_path.read_text()) if cfg_path.is_file() else {}
    args.host = args.host if args.host is not None else cfg.get("host", "127.0.0.1")
    args.port = args.port if args.port is not None else int(cfg.get("port", 8765))
    args.width = args.width if args.width is not None else int(cfg.get("width", WIDTH))
    args.height = args.height if args.height is not None else int(cfg.get("height", HEIGHT))
    args.db = args.db if args.db is not None else cfg.get("db", "curator.db")
    args.content_dir = args.content_dir if args.content_dir is not None else cfg.get("content_dir", "help_content")
    qr_service = cfg.get("qr_service")
    fullscreen = cfg.get("fullscreen", False) if args.fullscreen is None and args.windowed is None else bool(args.fullscreen and not args.windowed)

    state = DisplayState(Path(args.content_dir), args.width, args.height, Path(args.db) if args.db else None, qr_service)
    events: queue.Queue[tuple[str, Any]] = queue.Queue()
    APIHandler.state = state
    APIHandler.queue = events
    server = ThreadingHTTPServer((args.host, args.port), APIHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"[pi-display] listening on http://{args.host}:{args.port}", flush=True)

    root = tk.Tk()
    root.title("Ultimate NFC Curator Display")
    window_state = Path(args.window_state)
    restore_target = None
    if not fullscreen and window_state.is_file():
        try:
            saved = json.loads(window_state.read_text())
            saved_monitor = saved.get("monitor")
            if isinstance(saved_monitor, dict):
                target = next((m for m in monitors() if m["name"] == saved_monitor.get("name")), None)
                if target:
                    x = target["x"] + int(saved_monitor.get("relative_x", 20))
                    y = target["y"] + int(saved_monitor.get("relative_y", 20))
                    restore_target = (x, y)
                    root.geometry(f"{args.width}x{args.height}+{x}+{y}")
                else:
                    root.geometry(f"{args.width}x{args.height}")
            elif isinstance(saved.get("geometry"), str):
                root.geometry(saved["geometry"])
            else:
                root.geometry(f"{args.width}x{args.height}")
        except Exception as exc:
            warn(f"could not restore window position: {exc}")
            root.geometry(f"{args.width}x{args.height}")
    else:
        root.geometry(f"{args.width}x{args.height}")

    # Temporary WSL development placement: top-right of the current top-right
    # 1920x1080 monitor (whose virtual origin is 1920,0). This intentionally
    # bypasses saved-position correction while the multi-monitor behavior is
    # being debugged.
    if not fullscreen:
        root.geometry(f"{args.width}x{args.height}+1920+0")
        restore_target = None

    last_geometry = [root.geometry()]
    last_position = [{"x": root.winfo_x(), "y": root.winfo_y()}]

    def track_window(_event=None) -> None:
        try:
            last_geometry[0] = root.geometry()
            # Save the coordinates from Tk's geometry string. These are the
            # same coordinates accepted by root.geometry() on restore and do
            # not accumulate client/title-bar decoration offsets.
            actual = window_position(root)
            if actual:
                last_position[0] = {"x": actual[0], "y": actual[1]}
            else:
                match = re.search(r"[+](-?\d+)[+](-?\d+)$", last_geometry[0])
                if match:
                    last_position[0] = {"x": int(match.group(1)), "y": int(match.group(2))}
        except tk.TclError:
            pass

    root.bind("<Configure>", track_window, add="+")

    def correct_window_position() -> None:
        if fullscreen or not restore_target:
            return
        actual = window_position(root)
        if not actual:
            return
        dx = restore_target[0] - actual[0]
        dy = restore_target[1] - actual[1]
        if dx or dy:
            match = re.search(r"[+](-?\d+)[+](-?\d+)$", root.geometry())
            if match:
                root.geometry(f"{args.width}x{args.height}+{int(match.group(1)) + dx}+{int(match.group(2)) + dy}")
        # This is deliberately a one-shot correction. Repeating it would
        # fight the user while they drag the window manually.

    # Position correction is disabled while using the fixed WSL placement.

    def save_window_geometry() -> None:
        if not fullscreen:
            try:
                position = last_position[0]
                monitor = monitor_for(position["x"], position["y"])
                saved = {"geometry": last_geometry[0]}
                if monitor:
                    saved["monitor"] = {
                        "name": monitor["name"],
                        "relative_x": position["x"] - monitor["x"],
                        "relative_y": position["y"] - monitor["y"],
                    }
                window_state.write_text(json.dumps(saved, indent=2) + "\n")
            except Exception as exc:
                warn(f"could not save window position: {exc}")

    root.protocol("WM_DELETE_WINDOW", lambda: (save_window_geometry(), root.destroy()))
    renderer = Renderer(root, state, fullscreen)
    if args.demo:
        state.replace(demo_payload())

    def process_events() -> None:
        try:
            while True:
                kind, value = events.get_nowait()
                if kind == "display":
                    state.replace(value)
                elif kind == "showhelp":
                    try:
                        state.replace(state.help_payload(value))
                    except Exception as exc:
                        warn(str(exc))
                        state.replace({"title": "Help unavailable", "regions": [{"x": 30, "y": 30, "w": 740, "h": 400, "text": str(exc), "font_size": 24, "fg": "#ffcc00"}]})
                elif kind == "clear":
                    state.clear()
                elif kind == "status" and isinstance(value, dict):
                    with state.lock:
                        state.status = str(value.get("text", ""))
                        state.dirty = True
        except queue.Empty:
            pass
        root.after(100, process_events)

    root.after(100, process_events)
    try:
        root.mainloop()
    finally:
        save_window_geometry()
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
