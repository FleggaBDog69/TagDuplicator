# Tag Duplicator

Duplicate an Anki tag — or a whole tag subtree — from the browser sidebar's right-click menu. **The original is always kept.**

Every other tag tool for Anki renames, moves, or replaces. If you want `Path::Cardio` to *also* exist as `Path::Copy` without losing `Path::Cardio`, there was nothing that did it. This does.

## What it adds

Right-click any tag in the browser sidebar:

| Menu item | What it does |
|---|---|
| **Duplicate Tag…** | Copies that tag only. Subtags are left alone. |
| **Duplicate Tag + Subtags…** | Copies the tag and everything below it, preserving the structure. Only appears when the tag actually has subtags. |
| **Copy Tag** | Picks the tag up. |
| **Paste '\<tag\>' into \<target\>** | Drops the copied branch under the tag you right-clicked, or at the top level if you right-click the **Tags** root. |

Duplicating `Path::Cardio` + subtags to `Path::Copy` remaps the whole branch:

```
Path::Cardio                 →  Path::Copy
Path::Cardio::MI             →  Path::Copy::MI
Path::Cardio::MI::Stemi      →  Path::Copy::MI::Stemi
```

`Path::CardioOther` is *not* touched — prefix siblings are safe.

## Notes on behaviour

- **Undo works.** The whole duplication is a single undo entry (Ctrl/⌘+Z).
- **Re-running is safe.** Duplicating onto the same destination twice won't create doubled tags.
- **Merging is allowed.** Pasting or duplicating onto an *existing* tag merges into it rather than failing — usually what you want for a tag tree.
- **Spaces are rejected.** Anki splits tags on whitespace, so `New Tag` would silently become two unrelated tags. Use `::` for hierarchy, or `-`/`_` instead of a space.
- **Case-insensitive**, matching Anki's own tag handling.

## Install

Not on AnkiWeb. Clone into your add-ons folder:

```bash
git clone https://github.com/FleggaBDog69/TagDuplicator.git \
  ~/Library/Application\ Support/Anki2/addons21/TagDuplicator
```

On Windows the folder is `%APPDATA%\Anki2\addons21`, on Linux `~/.local/share/Anki2/addons21`. Restart Anki.

## Development

`core.py` holds the duplication logic and imports nothing from Qt, so it can be exercised against a real collection headlessly. `__init__.py` is the only file that touches `aqt`.

Built and tested against Anki 25.09.

## License

AGPLv3 — see [LICENSE](LICENSE).
