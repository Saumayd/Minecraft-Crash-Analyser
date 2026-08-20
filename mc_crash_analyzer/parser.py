"""
Parses raw Minecraft crash logs / latest.log files into structured data,
regardless of mod loader (Vanilla, Forge, Fabric, Quilt, NeoForge).
"""

import re
from dataclasses import dataclass, field


@dataclass
class ParsedLog:
    raw_text: str
    loader: str = "unknown"
    loader_version: str = "unknown"
    minecraft_version: str = "unknown"
    java_version: str = "unknown"
    mods: list = field(default_factory=list)
    exception_type: str = "unknown"
    exception_message: str = ""
    stacktrace: list = field(default_factory=list)
    crashing_mod_guess: str = "unknown"


LOADER_PATTERNS = {
    "fabric": [r"fabricloader", r"fabric-loader", r"net\.fabricmc"],
    "quilt": [r"quiltloader", r"org\.quiltmc"],
    "forge": [r"net\.minecraftforge", r"--fml\.forgeVersion", r"cpw\.mods\.modlauncher"],
    "neoforge": [r"net\.neoforged"],
}

MC_VERSION_RE = re.compile(r"Minecraft Version:\s*([\w.\-]+)")
JAVA_VERSION_RE = re.compile(r"Java Version:\s*([\w.\-_]+)")

# Loader version lines only ever appear as "<Loader>: <version>" or
# "<Loader> Loader: <version>" at the start of a line in the System Details
# block -- matching on word boundaries avoids false hits inside package
# names like "net.minecraftforge" elsewhere in the log.
LOADER_VERSION_RE = re.compile(
    r"^\s*(?:Fabric Loader|Quilt Loader|Forge|NeoForge)\s*:\s*(?:[\w.\-]+:)?([\d]+(?:\.[\d]+)*)\s*$",
    re.IGNORECASE | re.MULTILINE,
)

# Matches typical mod-list table rows across loaders, e.g.
#   "Fabric Mods: \n\tsodium: Sodium 0.5.8"
#   "| LCE | createmod | Create | 0.5.1"   (Forge pipe-table format)
MOD_LINE_RE = re.compile(r"^\s*([a-z][a-z0-9_\-]{2,40}):\s*(.+)$", re.IGNORECASE)
FORGE_TABLE_LINE_RE = re.compile(r"^\s*\|\s*[\w]*\s*\|\s*([a-z][a-z0-9_\-]{1,40})\s*\|\s*(.+?)\s*\|\s*([\w.\-+]+)\s*$", re.IGNORECASE)

EXCEPTION_RE = re.compile(r"^(?:Caused by:\s*)?((?:[\w.]+\.)?[A-Z][A-Za-z0-9_]*(?:Exception|Error))(?::\s*(.*))?$")

STACKTRACE_LINE_RE = re.compile(r"^\s*at\s+([\w.$]+)\(([^)]*)\)")


def parse_crash_log(text: str) -> ParsedLog:
    log = ParsedLog(raw_text=text)

    # Loader detection
    lower = text.lower()
    for loader_name, patterns in LOADER_PATTERNS.items():
        if any(re.search(p, lower) for p in patterns):
            log.loader = loader_name
            break
    else:
        if "forge" in lower:
            log.loader = "forge"

    mc_match = MC_VERSION_RE.search(text)
    if mc_match:
        log.minecraft_version = mc_match.group(1)

    java_match = JAVA_VERSION_RE.search(text)
    if java_match:
        log.java_version = java_match.group(1)

    loader_version_match = LOADER_VERSION_RE.search(text)
    if loader_version_match:
        log.loader_version = loader_version_match.group(1)

    # Mod list block detection (best-effort, works across formats)
    mods_section = _extract_section(text, ["Fabric Mods:", "Quilt Mods:", "-- Mod List --", "Mod List:"])
    if mods_section:
        for line in mods_section.splitlines():
            stripped = line.strip()
            # Forge/NeoForge pipe-table row, e.g. "| LCE | createmod | Create | 0.5.1"
            table_match = FORGE_TABLE_LINE_RE.match(stripped)
            if table_match:
                mod_id = table_match.group(1).strip()
                if mod_id.lower() not in ("id", "minecraft", "java", "loader"):
                    log.mods.append(mod_id)
                continue
            # Fabric/Quilt "modid: Mod Name version" row
            m = MOD_LINE_RE.match(stripped)
            if m:
                mod_id = m.group(1).strip()
                if mod_id.lower() not in ("minecraft", "java", "loader"):
                    log.mods.append(mod_id)

    # Exception detection — find the first real exception/error line
    lines = text.splitlines()
    for line in lines:
        m = EXCEPTION_RE.match(line.strip())
        if m:
            log.exception_type = m.group(1)
            log.exception_message = (m.group(2) or "").strip()
            break

    # Stacktrace lines
    for line in lines:
        m = STACKTRACE_LINE_RE.match(line)
        if m:
            log.stacktrace.append(m.group(0).strip())

    # Guess which mod's package is throwing the error, from the stacktrace
    for frame in log.stacktrace:
        pkg_match = re.search(r"at\s+([\w]+)\.", frame)
        if pkg_match:
            candidate = pkg_match.group(1)
            if candidate not in ("net", "com", "org", "java", "jdk", "sun", "cpw", "javax"):
                log.crashing_mod_guess = candidate
                break

    return log


def _extract_section(text: str, headers: list) -> str:
    lines = text.splitlines()
    for i, line in enumerate(lines):
        for header in headers:
            if header.lower() in line.lower():
                # grab the next ~150 lines or until a blank double-newline / new section header
                return "\n".join(lines[i + 1: i + 150])
    return ""
