# Contributing

Thanks for improving `research-platform-market`.

## Before opening a pull request

1. Keep the installable package isolated in `skills/research-platform-market/`.
2. Preserve the distinction between observed facts, owner claims, third-party estimates, and analyst inference.
3. Do not add generated caches, real research reports, secrets, personal paths, or third-party assets without redistribution rights.
4. Update the English synthetic demo when changing the JSON contract, score fields, or dashboard rendering.
5. Run the zero-dependency release check:

```bash
python3 tools/validate_repository.py
```

The runtime supports Python 3.10+ and uses only the standard library. GitHub Actions repeats the complete check across the supported Python matrix.

## Changes that need extra care

Scoring weights, confidence adjustment, schema compatibility, network behavior, and report security are public contracts. Explain the reason, migration impact, and validation evidence for changes in those areas.

Keep pull requests focused and use synthetic fixtures for tests and screenshots.
