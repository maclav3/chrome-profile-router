"""The window that asks which profile opens a link."""

import math
from collections.abc import Sequence
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango  # noqa: E402

from . import APP_ID, icons  # noqa: E402
from .profiles import Profile  # noqa: E402

if not hasattr(Adw, "ToolbarView"):
    raise ImportError("libadwaita 1.4 or newer is needed")

AVATAR_PIXELS = 96
MAX_PER_ROW = 5
NAME_CHARACTERS = 14


class Chooser:
    def __init__(
        self,
        urls: Sequence[str],
        profiles: Sequence[Profile],
        cache: Path,
        problems: Sequence[str] = (),
    ) -> None:
        self.urls = urls
        self.profiles = profiles
        self.cache = cache
        self.problems = problems
        self.picked: Profile | None = None
        self.failure: Exception | None = None

    def ask(self, snapshot: Path | None = None) -> Profile | None:
        """Show the window and return the choice, or None when cancelled.

        With snapshot, save a picture of the window there and close it.
        """
        # The ID equals the launcher's file name, so the dock shows its icon.
        app = Adw.Application(application_id=APP_ID, flags=Gio.ApplicationFlags.NON_UNIQUE)
        app.connect("activate", self._on_activate, snapshot)
        app.run([])  # no arguments, so GTK does not read the links as options
        if self.failure:
            raise self.failure
        return self.picked

    def _on_activate(self, app: Adw.Application, snapshot: Path | None) -> None:
        # GTK ignores an error in a callback and then waits forever. Stop, and let ask raise it.
        try:
            self._show(app, snapshot)
        except Exception as error:
            self.failure = error
            app.quit()

    def _show(self, app: Adw.Application, snapshot: Path | None) -> None:
        self.window = Adw.ApplicationWindow(
            application=app, title="Open link in Chrome", resizable=False
        )
        buttons = [self._button(n, p) for n, p in enumerate(self.profiles, start=1)]
        toolbar = Adw.ToolbarView(content=self._body(buttons))
        toolbar.add_top_bar(Adw.HeaderBar())
        self.window.set_content(toolbar)

        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", self._on_key)
        self.window.add_controller(keys)

        self.window.present()
        buttons[0].grab_focus()  # Enter picks the first profile
        if snapshot:
            GLib.timeout_add(700, self._save_picture, snapshot)

    def _body(self, buttons: Sequence[Gtk.Button]) -> Gtk.Widget:
        body = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=12,
            margin_top=24,
            margin_bottom=24,
            margin_start=24,
            margin_end=24,
        )
        many = len(self.urls) > 1
        question = f"Which profile should open {'these links' if many else 'this link'}?"
        body.append(Gtk.Label(label=question, css_classes=["title-3"]))
        for url in self.urls:
            body.append(_text(url, "dim-label", ellipsize=Pango.EllipsizeMode.END))
        for problem in self.problems:
            body.append(_text(problem, "warning", wrap=True))
        grid = Gtk.Grid(
            column_spacing=12,
            row_spacing=12,
            column_homogeneous=True,
            halign=Gtk.Align.CENTER,
            margin_top=12,
        )
        per_row = columns(len(buttons))
        for index, button in enumerate(buttons):
            grid.attach(button, index % per_row, index // per_row, 1, 1)
        body.append(grid)
        return body

    def _button(self, number: int, profile: Profile) -> Gtk.Button:
        content = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=8,
            margin_top=8,
            margin_bottom=8,
            margin_start=12,
            margin_end=12,
        )
        file = icons.cached_avatar(profile, self.cache)
        image = Gtk.Image.new_from_paintable(Gdk.Texture.new_from_filename(str(file)))
        image.set_pixel_size(AVATAR_PIXELS)
        content.append(image)
        name = Gtk.Label(
            label=profile.name,
            css_classes=["heading"],
            ellipsize=Pango.EllipsizeMode.END,
            max_width_chars=NAME_CHARACTERS,
        )
        content.append(name)
        if number <= 9:
            content.append(Gtk.Label(label=str(number), css_classes=["dim-label", "caption"]))
        button = Gtk.Button(child=content, css_classes=["flat"], tooltip_text=profile.name)
        button.connect("clicked", lambda _button: self._pick(profile))
        return button

    def _pick(self, profile: Profile) -> None:
        self.picked = profile
        self.window.close()

    def _on_key(self, _keys: Gtk.EventControllerKey, key: int, _code: int, _state: object) -> bool:
        if key == Gdk.KEY_Escape:
            self.window.close()
            return True
        number = Gdk.keyval_to_unicode(key) - ord("0")
        if 1 <= number <= min(9, len(self.profiles)):
            self._pick(self.profiles[number - 1])
            return True
        return False

    def _save_picture(self, target: Path) -> bool:
        width, height = self.window.get_width(), self.window.get_height()
        drawing = Gtk.Snapshot()
        Gtk.WidgetPaintable.new(self.window).snapshot(drawing, width, height)
        renderer = self.window.get_renderer()
        renderer.render_texture(drawing.to_node(), None).save_to_png(str(target))
        self.window.close()
        return False  # GLib must not call this again


def columns(count: int) -> int:
    """Return how many avatars go in a row, so that the rows are about equal."""
    rows = math.ceil(count / MAX_PER_ROW)
    return math.ceil(count / rows)


def _text(text: str, style: str, **options: object) -> Gtk.Label:
    return Gtk.Label(label=text, css_classes=[style], max_width_chars=60, **options)
