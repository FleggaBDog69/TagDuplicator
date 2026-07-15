"""Tag duplication logic, kept free of Qt so it can be tested headlessly."""

from __future__ import annotations

from typing import NamedTuple

from anki.collection import Collection, OpChanges, SearchNode


class TagDuplicateError(Exception):
    pass


def leaf_of(tag: str) -> str:
    return tag.split("::")[-1]


def is_src_or_descendant(tag: str, src: str, include_children: bool) -> bool:
    tag_l, src_l = tag.lower(), src.lower()
    if tag_l == src_l:
        return True
    return include_children and tag_l.startswith(src_l + "::")


def map_tag(tag: str, src: str, dst: str) -> str:
    """Rewrite a source tag onto the destination branch, keeping its suffix."""
    return dst + tag[len(src) :]


def validate(src: str, dst: str, include_children: bool) -> str:
    dst = dst.strip()
    if not dst:
        raise TagDuplicateError("The new tag name can't be empty.")
    # Anki splits tags on whitespace, so a name containing spaces would silently
    # become several unrelated tags.
    if any(ch.isspace() for ch in dst):
        raise TagDuplicateError(
            "Tag names can't contain spaces — Anki would split it into separate "
            "tags. Use :: for hierarchy, or - / _ instead of a space."
        )
    if dst.lower() == src.lower():
        raise TagDuplicateError("The new tag is the same as the original.")
    if include_children and dst.lower().startswith(src.lower() + "::"):
        raise TagDuplicateError(
            f"Can't duplicate '{src}' into its own subtree ('{dst}')."
        )
    return dst


class DuplicateResult(NamedTuple):
    changes: OpChanges
    notes: int
    tags: int


def duplicate_tag(
    col: Collection, src: str, dst: str, include_children: bool
) -> DuplicateResult:
    """Copy `src` (and optionally its subtags) onto `dst`, keeping the original.

    `dst` is expected to have been through validate() already.
    """
    # `tag:x` matches x and all of its descendants, and does not match siblings
    # sharing a prefix (tag:Parent will not match ParentOther). Wildcards are not
    # used here because SearchNode escapes `*`.
    nids = col.find_notes(col.build_search_string(SearchNode(tag=src)))

    notes = []
    created: set[str] = set()
    for nid in nids:
        note = col.get_note(nid)
        existing = {t.lower() for t in note.tags}
        additions: list[str] = []
        for tag in note.tags:
            if not is_src_or_descendant(tag, src, include_children):
                continue
            new = map_tag(tag, src, dst)
            if new.lower() in existing:
                continue
            existing.add(new.lower())
            additions.append(new)
        if additions:
            note.tags.extend(additions)
            created.update(additions)
            notes.append(note)

    # A single update_notes() call is one undoable entry.
    changes = col.update_notes(notes)
    return DuplicateResult(changes, len(notes), len(created))
