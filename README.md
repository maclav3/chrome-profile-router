# Chrome Profile Router

Chrome opens a clicked link in the profile that you used last. This tool opens
each link in the profile that its address calls for. When no rule matches, a
small window asks you, with the picture of each profile.

It finds your Chrome profiles each time it starts. You write the rules in a
local file. If it cannot read the profiles, for example after a Chrome update,
it opens the link in the profile that you used last.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/chooser-dark.png">
  <img alt="The window asks which profile should open the link" src="docs/chooser.png">
</picture>

## Requirements

- Linux with a desktop that uses `xdg-settings`. It is tested on GNOME.
- Google Chrome
- Python 3.11 or newer
- GTK 4 and libadwaita 1.4 or newer, with their Python bindings. On Ubuntu and
  Debian: `sudo apt install pipx python3-gi gir1.2-adw-1`

## Installation

```bash
pipx install --system-site-packages git+https://github.com/maclav3/chrome-profile-router.git
chrome-profile-router install
```

`--system-site-packages` lets the tool use the GTK bindings of your system.
The second command makes the tool your default browser.

To remove it:

```bash
chrome-profile-router uninstall
pipx uninstall chrome-profile-router
```

The first command restores your previous default browser.

## Configuration

`chrome-profile-router install` creates `~/.config/chrome-profile-router/config.toml`.
Changes work from the next link.

```toml
# The order in the chooser window. Leave it out to use Chrome's order.
order = ["Work", "Personal"]

# Where a link goes when no rule matches. Leave it out to be asked.
# default = "Personal"

[[rules]]
match = ["work.example.com", "localhost:8000"]
profile = "Work"

[[rules]]
match = "youtube.com"
profile = "Personal"
```

- The first rule that matches wins.
- A rule matches when one of its texts is anywhere in the address. Upper and
  lower case are the same.
- `profile` is the profile name that Chrome shows. The directory name, such as
  `Profile 1`, works too.

Test your rules without opening anything:

```bash
chrome-profile-router check https://work.example.com/page
```

## The window

| Key | Result |
|---|---|
| `1` to `9` | Picks that profile |
| Enter | Picks the first profile |
| Escape | Opens nothing |

The dock icon has one part per profile. Run `chrome-profile-router install`
again to redraw it after you change a profile.

## Development

Available tasks (requires [Taskfile](https://taskfile.dev/)):

- `task fmt` - Format code
- `task lint` - Lint code and check the type hints
- `task test` - Run the tests
- `task test-window` - Run the tests, and also open the real window for a moment
- `task install` - Install the package locally

## Licence

[MIT](LICENSE)
