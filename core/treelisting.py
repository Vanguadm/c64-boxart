"""Pure helpers over a GitHub git-tree JSON document ({"tree": [{"path", "type", "sha", "size"}], "truncated"}).
Used by the libretro-thumbnails source adapter and the libretro names catalog, so both read one implementation."""

from __future__ import annotations


class ListingIncomplete(RuntimeError):
    pass


def png_blobs(tree: dict, folder: str) -> list[dict]:
    """The PNG blobs directly under `folder`, in tree order. A truncated tree is refused, never used as a partial set."""
    if tree.get("truncated"):
        raise ListingIncomplete("the tree listing is truncated; refusing to treat a partial listing as the set")
    prefix = folder.rstrip("/") + "/"
    return [e for e in tree.get("tree", [])
            if e.get("type") == "blob" and e.get("path", "").startswith(prefix)
            and e["path"].lower().endswith(".png") and "/" not in e["path"][len(prefix):]]
