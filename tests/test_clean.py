import os
import subprocess

import pytest

from xania_builder import disk
from xania_builder.disk import Workspace


def _ws(*names):
    """Workspaces newest first, as the listings return them."""
    return [Workspace(n, 4.0, 1000 - i) for i, n in enumerate(names)]


def test_pick_keeps_the_newest_n():
    assert disk.pick(_ws("c", "b", "a"), 1) == ["b", "a"]
    assert disk.pick(_ws("c", "b", "a"), 0) == ["c", "b", "a"]
    assert disk.pick(_ws("c", "b", "a"), 5) == []


def test_pick_never_removes_a_protected_build_and_it_doesnt_use_up_the_keep():
    # upstream main's build is old but kept; the keep of 1 still goes to the newest other build
    assert disk.pick(_ws("new", "mid", "main", "old"), 1, {"main"}) == ["mid", "old"]


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, text=True).stdout


@pytest.fixture
def checkout_with_cache(tmp_path):
    src = tmp_path / "xania"
    src.mkdir()
    git(src, "init", "-q")
    git(src, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "a")
    cache = tmp_path / ".cache"
    for i, name in enumerate(["xania-aaaaaaaaaaaa", "xania-bbbbbbbbbbbb", "xania-cccccccccccc"]):
        git(src, "worktree", "add", "-q", "--detach", str(cache / name))
        os.utime(cache / name, (1000 + i, 1000 + i))  # c is the most recently used
    return src, cache


def test_cache_checkouts_are_listed_newest_first_and_removed_as_worktrees(checkout_with_cache):
    src, cache = checkout_with_cache
    ws = disk.cache_dirs(cache)
    assert [w.slug for w in ws] == ["xania-cccccccccccc", "xania-bbbbbbbbbbbb", "xania-aaaaaaaaaaaa"]
    targets = disk.pick(ws, 1, {"xania-aaaaaaaaaaaa"})
    assert targets == ["xania-bbbbbbbbbbbb"]
    disk.remove_cache(src, cache, targets)
    assert sorted(p.name for p in cache.iterdir()) == ["xania-aaaaaaaaaaaa", "xania-cccccccccccc"]
    registered = git(src, "worktree", "list")
    assert "xania-bbbbbbbbbbbb" not in registered  # unregistered, not just deleted
    assert "xania-cccccccccccc" in registered


def test_remove_cache_refuses_anything_that_isnt_a_cache_checkout(checkout_with_cache):
    src, cache = checkout_with_cache
    with pytest.raises(ValueError):
        disk.remove_cache(src, cache, ["../xania"])
    assert (src / ".git").exists()
