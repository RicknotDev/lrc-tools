#!/usr/bin/env python3
"""Post-install verification for lrc-tools."""

import shutil
import sys


def main():
    errors = 0

    print("lrc-tools verification")
    print("=" * 40)

    # 1. Check package import
    try:
        from lrc_tools import __version__
        print(f"  Package: lrc-tools v{__version__}")
    except ImportError:
        print("  Package: FAILED (cannot import lrc_tools)")
        errors += 1

    # 2. Check CLI entry points
    for cmd in ["lrc-tools", "lrc-fetch", "lrc-processor", "lrc-vis"]:
        path = shutil.which(cmd)
        if path:
            print(f"  {cmd}: {path}")
        else:
            print(f"  {cmd}: NOT FOUND")
            errors += 1

    # 3. Check critical deps
    try:
        from lrc_tools import core
        deps = core.scan_dependencies()
        missing = [d for d in deps if d.critical and not d.present]
        if missing:
            print(f"  Missing critical: {[d.label for d in missing]}")
            errors += 1
        else:
            print("  Critical deps: OK")
    except Exception as e:
        print(f"  Dep check FAILED: {e}")
        errors += 1

    print("=" * 40)
    if errors:
        print(f"FAILED: {errors} issue(s) found")
        return 1
    print("PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
