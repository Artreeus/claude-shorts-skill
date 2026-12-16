# Contributing to `claude-shorts-skill`

Thank you for helping improve `claude-shorts-skill` (`minimal-shorts`)! Every change should uphold two principles: **minimalist visual restraint** and **deterministic local execution**.

## Development Setup

1. Install **Python 3.9+** and **FFmpeg 6+** (with `libass`, `libx264`, and `loudnorm`).
2. Clone the repository and install dependencies:
   ```bash
   git clone https://github.com/Artreeus/claude-shorts-skill.git
   cd claude-shorts-skill
   python -m pip install -r requirements-dev.txt
   ```
3. Verify your local toolchain and bundled assets:
   ```bash
   python minimal-shorts/scripts/doctor.py
   python minimal-shorts/scripts/validate.py --assets --strict
   ```

## Running Tests

The test suite runs with either `pytest` or Python's built-in `unittest` runner:

```bash
pytest -v
# or without extra packages:
python -m unittest discover -s tests -v
```

## Repackaging `minimal-shorts.skill`

After modifying any file inside `minimal-shorts/`, rebuild and verify the distributable `.skill` bundle:

```bash
python minimal-shorts/scripts/package_skill.py
```

## Commit Style

Use [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `test:`, `assets:`, `ci:`, `chore:`) and keep commits atomic.
