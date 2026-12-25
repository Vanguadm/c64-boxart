"""Pure helpers over GitHub git-tree JSON documents ({"tree": [{"path", "type", "sha", "size"}], "truncated"}).
Used by the libretro-thumbnails source adapter and the libretro names catalog, so both read one implementation.

A *root* tree lists folders (type "tree") and a *subtree* lists one folder's files with bare names. Both the
contents API (1000-entry cap) and the recursive whole-repo tree (truncated at 58,758 entries for the C64 repo)
are unusable for this set, so callers walk root -> subtree."""

from __future__ import annotations


class ListingIncomplete(RuntimeError):
    pass


def _check(tree: dict) -> None:
    if tree.get("truncated"):
        raise ListingIncomplete("the tree listing is truncated; refusing to treat a partial listing as the set")


def subtree_sha(root_tree: dict, folder: str) -> str:
    """The sha of `folder` in a root tree, or ListingIncomplete when the folder is not there."""
    _check(root_tree)
    for e in root_tree.get("tree", []):
        if e.get("type") == "tree" and e.get("path") == folder:
            return e["sha"]
    raise ListingIncomplete(f"folder {folder!r} not found in the root tree")


def png_blobs(tree: dict, folder: str = "") -> list[dict]:
    """PNG blobs directly under `folder` (recursive-style paths) or at the top level of a subtree (folder="").
    A truncated tree is refused, never used as a partial set."""
    _check(tree)
    prefix = folder.rstrip("/") + "/" if folder else ""
    return [e for e in tree.get("tree", [])
            if e.get("type") == "blob" and e.get("path", "").startswith(prefix)
            and e["path"].lower().endswith(".png") and "/" not in e["path"][len(prefix):]]
