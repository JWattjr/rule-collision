"""Windows compatibility for genlayer-test's direct VM message injection."""
import os

import pytest
from gltest.direct import loader

_original_unlink = os.unlink
_original_inject = loader._inject_message_to_fd0
_deferred_paths = []


def _inject_with_deferred_unlink(vm):
    def unlink(path, *args, **kwargs):
        try:
            return _original_unlink(path, *args, **kwargs)
        except PermissionError as exc:
            if getattr(exc, "winerror", None) == 32:
                _deferred_paths.append(path)
                return None
            raise

    os.unlink = unlink
    try:
        return _original_inject(vm)
    finally:
        os.unlink = _original_unlink


loader._inject_message_to_fd0 = _inject_with_deferred_unlink


@pytest.fixture(autouse=True)
def cleanup_deferred_vm_files():
    yield
    while _deferred_paths:
        path = _deferred_paths.pop()
        try:
            _original_unlink(path)
        except FileNotFoundError:
            pass
        except PermissionError as exc:
            if getattr(exc, "winerror", None) != 32:
                raise

