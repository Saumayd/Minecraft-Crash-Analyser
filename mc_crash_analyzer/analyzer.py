from .parser import parse_crash_log
from .rules import get_rules


def analyze(text: str) -> dict:
    log = parse_crash_log(text)
    matches = []

    for rule in get_rules():
        try:
            if rule["match"](log):
                matches.append(rule)
        except Exception:
            # a rule failing to evaluate should never crash the whole analysis
            continue

    confidence_rank = {"high": 0, "medium": 1, "low": 2}
    matches.sort(key=lambda r: confidence_rank.get(r["confidence"], 3))

    return {
        "loader": log.loader,
        "loader_version": log.loader_version,
        "minecraft_version": log.minecraft_version,
        "java_version": log.java_version,
        "mod_count": len(log.mods),
        "mods": log.mods,
        "exception_type": log.exception_type,
        "exception_message": log.exception_message,
        "crashing_mod_guess": log.crashing_mod_guess,
        "matches": matches,
    }


def format_report(result: dict) -> str:
    lines = []
    lines.append("=" * 60)
    lines.append("MINECRAFT CRASH LOG ANALYSIS")
    lines.append("=" * 60)
    lines.append(f"Loader:            {result['loader']} {result['loader_version']}")
    lines.append(f"Minecraft version: {result['minecraft_version']}")
    lines.append(f"Java version:      {result['java_version']}")
    lines.append(f"Mods detected:     {result['mod_count']}")
    if result["exception_type"] != "unknown":
        lines.append(f"Exception:         {result['exception_type']}: {result['exception_message']}")
    if result["crashing_mod_guess"] != "unknown":
        lines.append(f"Likely source:     {result['crashing_mod_guess']}")
    lines.append("")

    if not result["matches"]:
        lines.append("No known pattern matched automatically.")
        lines.append("Try searching the exact exception message above, or open an issue")
        lines.append("with your crash log attached so a new rule can be added.")
    else:
        lines.append(f"Found {len(result['matches'])} likely cause(s), most confident first:\n")
        for i, rule in enumerate(result["matches"], 1):
            lines.append(f"{i}. [{rule['confidence'].upper()}] {rule['title']}")
            lines.append(f"   Why: {rule['explanation']}")
            lines.append("   Fix:")
            for step in rule["fix"]:
                lines.append(f"     - {step}")
            lines.append("")

    lines.append("=" * 60)
    return "\n".join(lines)
