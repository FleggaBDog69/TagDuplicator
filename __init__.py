"""Tag Duplicator — duplicate an Anki tag, or a whole tag subtree, from the
browser sidebar's right-click menu.

Standalone: no dependencies on other add-ons.
"""

from __future__ import annotations

from anki.collection import Collection, OpChanges
from aqt import gui_hooks
from aqt.browser.sidebar.item import SidebarItem, SidebarItemType
from aqt.browser.sidebar.tree import SidebarTreeView
from aqt.operations import CollectionOp
from aqt.qt import QMenu, QModelIndex
from aqt.utils import getText, showWarning, tooltip

from .core import (
    DuplicateResult,
    TagDuplicateError,
    duplicate_tag,
    leaf_of,
    validate,
)

# Tag path picked up by "Copy Tag", pasted by "Paste Tag Here".
_clipboard: str | None = None


def _run(
    sidebar: SidebarTreeView, src: str, dst: str, include_children: bool
) -> None:
    # Validate before the op starts: exceptions raised inside a background op
    # surface as a traceback rather than a message the user can act on.
    try:
        dst = validate(src, dst, include_children)
    except TagDuplicateError as exc:
        showWarning(str(exc), parent=sidebar, title="Tag Duplicator")
        return

    result: dict[str, DuplicateResult] = {}

    def op(col: Collection) -> OpChanges:
        res = duplicate_tag(col, src, dst, include_children)
        result["res"] = res
        return res.changes

    def success(_out: OpChanges) -> None:
        sidebar.refresh()
        res = result["res"]
        if not res.notes:
            tooltip(f"No notes are tagged '{src}' — nothing to duplicate.", parent=sidebar)
        else:
            tooltip(
                f"Duplicated to '{dst}' — {res.tags} tag(s) across {res.notes} note(s).",
                parent=sidebar,
            )

    CollectionOp(sidebar.browser, op).success(success).run_in_background()


def _prompt_and_run(
    sidebar: SidebarTreeView, item: SidebarItem, include_children: bool
) -> None:
    src = item.full_name
    what = "tag and its subtags" if include_children else "tag"
    dst, ok = getText(
        f"Duplicate the {what} '{src}' to:",
        parent=sidebar,
        title="Tag Duplicator",
        default=f"{src}-copy",
    )
    if not ok:
        return
    _run(sidebar, src, dst, include_children)


def _paste(sidebar: SidebarTreeView, item: SidebarItem) -> None:
    assert _clipboard is not None
    src = _clipboard
    if item.item_type == SidebarItemType.TAG_ROOT:
        dst = leaf_of(src)
    else:
        dst = f"{item.full_name}::{leaf_of(src)}"
    _run(sidebar, src, dst, include_children=True)


def on_sidebar_context_menu(
    sidebar: SidebarTreeView, menu: QMenu, item: SidebarItem, index: QModelIndex
) -> None:
    is_tag = item.item_type == SidebarItemType.TAG
    is_tag_root = item.item_type == SidebarItemType.TAG_ROOT
    if not (is_tag or is_tag_root):
        return

    menu.addSeparator()

    if is_tag:
        menu.addAction(
            "Duplicate Tag...",
            lambda: _prompt_and_run(sidebar, item, include_children=False),
        )
        if item.children:
            menu.addAction(
                "Duplicate Tag + Subtags...",
                lambda: _prompt_and_run(sidebar, item, include_children=True),
            )

        def do_copy() -> None:
            global _clipboard
            _clipboard = item.full_name
            tooltip(f"Copied tag '{item.full_name}'.", parent=sidebar)

        menu.addAction("Copy Tag", do_copy)

    if _clipboard:
        # Pasting a branch onto itself or into its own subtree can't produce a
        # sensible result, so offer paste only where it would work.
        target = "" if is_tag_root else item.full_name
        conflict = not is_tag_root and (
            target.lower() == _clipboard.lower()
            or target.lower().startswith(_clipboard.lower() + "::")
        )
        if not conflict:
            where = "Tags" if is_tag_root else item.full_name
            action = menu.addAction(f"Paste '{leaf_of(_clipboard)}' into {where}")
            action.triggered.connect(lambda: _paste(sidebar, item))


gui_hooks.browser_sidebar_will_show_context_menu.append(on_sidebar_context_menu)
