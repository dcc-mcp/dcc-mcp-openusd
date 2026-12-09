"""Mark ``tests`` as a regular package so in-repo modules resolve first.

Without this marker ``tests`` is an implicit namespace package and an external
``tests`` package elsewhere on sys.path can shadow it, breaking the
``tests.conftest`` / ``tests.validate_fix_loop`` imports during pytest collection.
"""
