## What and why

## Checks

- [ ] `uv run pytest -q`
- [ ] `uv run ruff check .` and `uv run ruff format --check .`
- [ ] Pictures regenerated (`scripts/make_images.py`, `scripts/screenshots.py`) if the drawing changed
- [ ] `CHANGELOG.md` updated for user-visible changes
- [ ] No new commands, values or frame shapes pass the write gate (`src/realforce_keyboard/domain/gate.py`), or the change is a constitution amendment with its source in `docs/protocol.md`, simulator support and tests
- [ ] Nothing was sent to a real keyboard without the user's consent, and no write without the user present
