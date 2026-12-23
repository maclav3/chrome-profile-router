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

- Linux with a desktop that uses `xdg-settings`
- Google Chrome, installed from Google's own package
- Python 3.11 or newer
- GTK 4 and libadwaita 1.4 or newer, with their Python bindings

Ubuntu 24.04, Debian 13 and Fedora 40 are new enough. Install the packages:

| System | Command |
|---|---|
| Ubuntu, Debian | `sudo apt install pipx python3-gi gir1.2-adw-1` |
| Fedora | `sudo dnf install pipx python3-gobject libadwaita` |
| Arch | `sudo pacman -S python-pipx python-gobject libadwaita` |

The tool is tested on Ubuntu 24.04 with GNOME.

## Installation

```bash
pipx install --system-site-packages git+https://github.com/maclav3/chrome-profile-router.git
chrome-profile-router install
```

`--system-site-packages` lets the tool use the GTK bindings of your system.
The second command makes the tool your default browser. To install a fixed
version, add its tag to the address, for example `@v1.0.0`.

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
domain = ["youtube.com", "youtu.be"]
profile = "Personal"

[[rules]]
domain = "work.example.com"
match = ["localhost:8000", "intranet"]
profile = "Work"
```

A rule has a `domain`, a `match`, or both. Each can be one text or a list.

| Setting | Matches | Example |
|---|---|---|
| `domain` | That site and its subdomains | `youtube.com` matches `www.youtube.com/watch`, but not `example.com/?q=youtube.com` |
| `match` | A text anywhere in the address | `intranet` matches `https://example.com/intranet/page` |

- The first rule that matches wins.
- A rule with both settings matches when one of them matches.
- Write a `domain` without `https://`, port or path. For a port, use `match`.
- Upper and lower case are the same.
- `profile` is the profile name that Chrome shows. The directory name, such as
  `Profile 1`, works too.

To test your rules without opening anything, use `check` from the table below.

## Commands

| Command | Result |
|---|---|
| `chrome-profile-router install` | Makes the tool the default browser. Creates the configuration file and the dock icon. |
| `chrome-profile-router uninstall` | Restores the previous default browser. Keeps the configuration file. |
| `chrome-profile-router profiles` | Lists your Chrome profiles, with name and directory |
| `chrome-profile-router check URL...` | Shows where each link goes. Opens nothing. |
| `chrome-profile-router URL...` | Opens the links. The desktop uses this command. |
| `chrome-profile-router --version` | Shows the version |

## The window

| Key | Result |
|---|---|
| `1` to `9` | Picks that profile |
| Enter | Picks the first profile |
| Escape | Opens nothing |

The dock icon has one part per profile. Run `chrome-profile-router install`
again to redraw it after you change a profile.

## Known limits

- It finds only Google Chrome from Google's own package. It does not support
  Chromium, Chrome Beta, Brave, or Chrome from Flatpak or Snap.
- It works on Linux only.
- On GNOME with Wayland, a program cannot keep its window on top. The window
  opens on top, but another window can cover it.

## If something goes wrong

The tool never drops a link. If it has a problem, Chrome opens the link in
the profile that you used last.

| Problem | What to do |
|---|---|
| A link opens in the wrong profile | Run `chrome-profile-router check` with the link. It shows the profile that your rules give. |
| No window appears for a link without a rule | Run `chrome-profile-router https://example.com` in a terminal. It prints the error. |
| `install` says that the chooser window cannot load | Install the packages from "Requirements". Then install the tool again with `pipx install --force --system-site-packages`. |
| The dock icon is old or generic | Run `chrome-profile-router install` again. If it does not help, log out and in. |

## Development

Available tasks (requires [Taskfile](https://taskfile.dev/)):

- `task fmt` - Format code
- `task lint` - Lint code and check the type hints
- `task test` - Run the tests
- `task test-window` - Run the tests, and also open the real window for a moment
- `task install` - Install the package locally

To save a picture of the window, set `CHROME_PROFILE_ROUTER_SNAPSHOT` to a
file name and open a link that has no rule.

## Licence

[MIT](LICENSE)

This project is not affiliated with Google. Chrome is a trademark of Google LLC.
