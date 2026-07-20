# Release process

The PyPI distribution is `tooldock-ai`; the import package is `tooldock`. The
plain `tooldock` distribution is owned by an unrelated project.

1. Update `src/tooldock/_version.py`, `pyproject.toml`, and `CHANGELOG.md`.
2. Run the complete local verification documented in `CONTRIBUTING.md`.
3. Confirm the wheel contains `tooldock/py.typed` and the intended public
   modules.
4. Tag the verified commit as `vX.Y.Z` and create a GitHub release.
5. Publish the wheel and source distribution to the `tooldock-ai` PyPI project.
6. Install from PyPI in a clean environment and repeat the import smoke test.

The first PyPI publication must be performed by the project owner. Configure a
PyPI trusted publisher before automating later releases; do not store a long-
lived API token in the repository.
