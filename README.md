# Minecraft Crash Log Analyzer

Paste in a Minecraft crash report or `latest.log` and get a **plain-English diagnosis** of what went wrong and how to fix it — no Discord searching, no digging through Stack Overflow threads with no answers.

Works across **Forge, Fabric, Quilt, NeoForge, and vanilla** — the tool auto-detects your loader instead of assuming one.

## Why

Every modded Minecraft player has been here: the game crashes, you get a wall of Java stack trace, and you have no idea if it's a missing mod, a version mismatch, low RAM, or a corrupted world. This tool reads the log the way an experienced modder would — checking known patterns first — and tells you in plain language what's likely wrong and what to actually do about it.

## Install

No dependencies beyond Python 3.8+ — everything uses the standard library.

```bash
git clone https://github.com/yourusername/mc-crash-analyzer.git
cd mc-crash-analyzer
```

## Usage

```bash
# Analyze a crash report file
python cli.py path/to/crash-2026-01-15.txt

# Analyze your latest.log
python cli.py path/to/latest.log

# Pipe it in
cat crash-report.txt | python cli.py -

# Get raw JSON (useful for scripting / building a UI on top)
python cli.py crash-report.txt --json
```

### Example output

```
============================================================
MINECRAFT CRASH LOG ANALYSIS
============================================================
Loader:            fabric 0.15.6
Minecraft version: 1.20.1
Java version:      17.0.9
Mods detected:     3
Exception:         net.fabricmc.loader.impl.FormattedException: Mod resolution failed

Found 1 likely cause(s), most confident first:

1. [HIGH] Missing required mod dependency
   Why: One of your installed mods depends on another mod (or a specific
   version of one) that isn't installed, or is the wrong version.
   Fix:
     - Read the crash log's dependency section — it usually names the
       missing mod and required version range directly.
     - Download the exact required mod/version from the same loader's mod
       site (CurseForge/Modrinth) and matching Minecraft version.
     - Common culprits: Fabric API, Cloth Config, Architectury API, or
       Forge's own core libraries.
============================================================
```

## What it detects

| Category | Examples |
|---|---|
| Dependency issues | Missing required mods, duplicate mod jars |
| Loader mismatches | Forge mod in a Fabric folder, wrong loader entirely |
| Version conflicts | `NoSuchMethodError`/`NoSuchFieldError` from mismatched mod/API builds |
| Resource issues | `OutOfMemoryError`, low allocated RAM |
| Mixin failures | Mixin injection failing against the wrong MC version |
| Client/server parity | Mismatched mod sets between client and server |
| World corruption | Bad chunk/NBT data |
| Environment issues | Outdated GPU drivers, wrong Java version for your MC version |

Full rule list lives in [`mc_crash_analyzer/rules.py`](mc_crash_analyzer/rules.py) — it's a plain list of dicts, so adding a new pattern is just adding a new entry.

## How it works

1. **`parser.py`** — reads the raw log and pulls out structured facts: loader, loader version, Minecraft version, Java version, installed mods, the top exception, and stack trace.
2. **`rules.py`** — a database of known crash signatures, each with a match condition, plain-English explanation, and concrete fix steps.
3. **`analyzer.py`** — runs the parsed log against every rule, collects matches, and ranks them by confidence.

No AI, no external API calls, no network needed — it's pure pattern matching, which means it's fast, free, and works offline.

## Contributing a new crash pattern

Found a crash this tool doesn't catch? Add a rule to `RULES` in `mc_crash_analyzer/rules.py`:

```python
{
    "id": "your_unique_id",
    "title": "Short human-readable title",
    "match": lambda log: _text_has(log, r"YourRegexPattern"),
    "explanation": "Plain-English explanation of the root cause.",
    "fix": ["Step one.", "Step two."],
    "confidence": "high",  # or "medium" / "low"
},
```

Then add a sample log under `tests/sample_logs/` and a test case in `tests/test_analyzer.py` so regressions get caught automatically. PRs welcome.

## Running tests

```bash
python -m unittest tests/test_analyzer.py -v
```

## License

MIT — see [LICENSE](LICENSE).
