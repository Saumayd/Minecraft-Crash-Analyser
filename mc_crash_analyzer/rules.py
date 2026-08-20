"""
Database of known Minecraft crash patterns.
Each rule is a dict with:
  id            - unique short id
  match         - function(parsed_log) -> bool
  title         - short human title
  explanation   - plain-English cause
  fix           - list of concrete steps
  confidence    - "high" | "medium" | "low"
"""

import re


def _text_has(log, *patterns):
    return any(re.search(p, log.raw_text, re.IGNORECASE) for p in patterns)


RULES = [
    {
        "id": "missing_dependency",
        "title": "Missing required mod dependency",
        "match": lambda log: _text_has(
            log,
            r"requires\s+\{?['\"]?[\w\-]+['\"]?\}?.*but it('| i)?s missing",
            r"Mod .* requires .* to be present",
            r"is missing dependencies",
        ),
        "explanation": (
            "One of your installed mods depends on another mod (or a specific version of one) "
            "that isn't installed, or is the wrong version."
        ),
        "fix": [
            "Read the crash log's dependency section — it usually names the missing mod and required version range directly.",
            "Download the exact required mod/version from the same loader's mod site (CurseForge/Modrinth) and matching Minecraft version.",
            "Common culprits: Fabric API (for Fabric mods), Cloth Config, Architectury API, or Forge's own core libraries.",
        ],
        "confidence": "high",
    },
    {
        "id": "loader_mod_mismatch",
        "title": "Mod built for a different loader",
        "match": lambda log: _text_has(
            log,
            r"NoClassDefFoundError.*net/minecraftforge",
            r"NoClassDefFoundError.*net/fabricmc",
            r"is not a valid mod file",
        ) or (
            log.loader == "fabric" and _text_has(log, r"forge")
        ) or (
            log.loader == "forge" and _text_has(log, r"fabricmc")
        ),
        "explanation": (
            "A mod jar built for one loader (e.g. Forge) was placed in a mods folder for a "
            "different loader (e.g. Fabric/Quilt), or vice versa. Mods are not cross-compatible "
            "between loaders unless explicitly labeled 'Forgix' or a compatibility layer."
        ),
        "fix": [
            "Double check every jar in your mods folder is built for your loader (Forge/Fabric/Quilt/NeoForge) — check the top of this report for the detected loader.",
            "On CurseForge/Modrinth, filter mods by the exact loader before downloading.",
            "Remove any mod that doesn't explicitly list your loader as supported.",
        ],
        "confidence": "high",
    },
    {
        "id": "version_mismatch_api",
        "title": "Mod/API version mismatch (NoSuchMethodError / NoSuchFieldError)",
        "match": lambda log: log.exception_type in ("NoSuchMethodError", "NoSuchFieldError") or _text_has(
            log, r"NoSuchMethodError", r"NoSuchFieldError"
        ),
        "explanation": (
            "A mod is calling a method or field that doesn't exist in the version of another mod/API "
            "that's actually installed. This is almost always a version mismatch — two mods compiled "
            "against different versions of a shared library (like Fabric API, Forge, or Minecraft itself)."
        ),
        "fix": [
            "Update all mods to versions built for your exact Minecraft version — mismatched MC versions across mods is the #1 cause.",
            "Update the shared API mod mentioned in the error (often Fabric API / Architectury API / Forge) to the latest compatible build.",
            "If one mod hasn't been updated to your Minecraft version yet, downgrade Minecraft to match it, or wait for an update.",
        ],
        "confidence": "high",
    },
    {
        "id": "duplicate_mod",
        "title": "Duplicate mod jars installed",
        "match": lambda log: _text_has(
            log, r"Duplicate mod", r"multiple.*candidates.*same.*modid", r"found duplicate"
        ),
        "explanation": (
            "You have two versions (or two copies) of the same mod in your mods folder. "
            "The loader refuses to pick one automatically."
        ),
        "fix": [
            "Open your mods folder and search for the mod name mentioned in the log.",
            "Delete the older/duplicate .jar file, keeping only one version.",
            "Check for leftover .jar.disabled or old backup files that got re-enabled by accident.",
        ],
        "confidence": "high",
    },
    {
        "id": "out_of_memory",
        "title": "Out of memory (OutOfMemoryError)",
        "match": lambda log: log.exception_type == "OutOfMemoryError" or _text_has(log, r"OutOfMemoryError", r"java heap space"),
        "explanation": (
            "Minecraft ran out of allocated RAM. This is common with large modpacks, high render "
            "distance, or resource-heavy shader/texture packs on a low memory allocation."
        ),
        "fix": [
            "Increase allocated RAM in your launcher's Java settings (e.g. -Xmx4G or -Xmx6G for modded).",
            "Lower render distance and simulation distance in video settings.",
            "Close other memory-heavy applications while playing.",
            "If on 32-bit Java, switch to 64-bit Java — 32-bit caps usable RAM regardless of settings.",
        ],
        "confidence": "high",
    },
    {
        "id": "mixin_apply_failed",
        "title": "Mixin application failure",
        "match": lambda log: _text_has(log, r"MixinApplyError", r"mixin.*failed to apply", r"MixinTransformerError"),
        "explanation": (
            "A mod uses 'mixins' to inject code into the game, and that injection failed — almost "
            "always because the target Minecraft version or another mod changed the code the mixin "
            "expected to find."
        ),
        "fix": [
            "Check that the mod throwing the mixin error explicitly supports your exact Minecraft version.",
            "Update the mod to its latest release.",
            "If two mods edit the same game class, try removing one to isolate which is conflicting.",
        ],
        "confidence": "medium",
    },
    {
        "id": "client_server_parity",
        "title": "Client/server mod mismatch",
        "match": lambda log: _text_has(
            log,
            r"mismatched mod set",
            r"connection\.transferFailed",
            r"incompatible.*server",
            r"You are missing the mod",
        ),
        "explanation": (
            "The mods installed on your client don't match what the server expects (or vice versa). "
            "Some mods are client-only and shouldn't be on servers; others (gameplay-affecting) must "
            "match exactly on both sides."
        ),
        "fix": [
            "Compare your client's mod list against the server's required mod list exactly, including versions.",
            "Move purely visual/client-side mods (minimap, shaders, etc.) — these often shouldn't be required server-side, check the mod's page for a 'client-only' tag.",
            "Ask the server admin for the exact modpack version/manifest and sync to it precisely.",
        ],
        "confidence": "medium",
    },
    {
        "id": "corrupted_world_chunk",
        "title": "Corrupted world save / chunk data",
        "match": lambda log: _text_has(
            log, r"ChunkLoadingError", r"Exception generating new chunk", r"Corrupt NBT", r"failed to load chunk"
        ),
        "explanation": (
            "A chunk or save file in your world has become corrupted, often from an earlier crash "
            "during a world save, a bad shutdown, or a mod that modified world data incorrectly."
        ),
        "fix": [
            "Back up your world folder immediately before doing anything else.",
            "Try a world-repair/backup restore tool, or restore from your most recent automatic backup.",
            "If only one region is affected, tools like Amulet or MCA Selector can delete/regenerate just that region.",
        ],
        "confidence": "medium",
    },
    {
        "id": "graphics_driver",
        "title": "Graphics driver / OpenGL issue",
        "match": lambda log: _text_has(
            log, r"opengl", r"GLFW error", r"video card", r"LWJGL.*exception", r"pixel format not accelerated"
        ),
        "explanation": (
            "The crash points to your graphics driver or OpenGL context rather than Minecraft's code "
            "itself — often outdated GPU drivers or an incompatible OpenGL version."
        ),
        "fix": [
            "Update your GPU drivers from NVIDIA/AMD/Intel's official site.",
            "If on a laptop with two GPUs, force Minecraft to run on the dedicated GPU, not the integrated one.",
            "Try disabling shaders/resource packs temporarily to confirm it's driver-related, not mod-related.",
        ],
        "confidence": "medium",
    },
    {
        "id": "java_version_mismatch",
        "title": "Wrong Java version for this Minecraft version",
        "match": lambda log: _text_has(
            log, r"UnsupportedClassVersionError", r"has been compiled by a more recent version of the Java Runtime"
        ),
        "explanation": (
            "The installed Java version is too old for this Minecraft version (or a mod's compiled "
            "classes). Modern Minecraft (1.18+) needs Java 17+, and 1.20.5+ needs Java 21+."
        ),
        "fix": [
            "Install the correct Java version for your Minecraft version (Java 17 for 1.18-1.20.4, Java 21 for 1.20.5+).",
            "In your launcher, explicitly point to the correct Java executable rather than relying on system default.",
        ],
        "confidence": "high",
    },
]


def get_rules():
    return RULES
