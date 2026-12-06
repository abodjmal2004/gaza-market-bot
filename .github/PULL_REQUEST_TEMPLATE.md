## Summary

<!-- What does this PR change and why? -->

## Related issues

<!-- e.g. Closes #12 -->

## Type of change

- [ ] Bug fix
- [ ] New feature
- [ ] Refactor / internal change
- [ ] Documentation
- [ ] Packaging / CI

## How was it tested?

<!-- Commands you ran, flows you clicked through in Telegram, screenshots -->

```bash
ruff check .
pytest -q
```

## Checklist

- [ ] `ruff check .` passes
- [ ] `pytest -q` passes (tests added/updated for new behaviour)
- [ ] No secrets, `.env` files or `barter_hub.db` committed
- [ ] New SQL lives in `gaza_market_bot/db.py`
- [ ] Dynamic text is escaped with `esc()` before HTML rendering
- [ ] README / README_BOT.md updated if behaviour or configuration changed
