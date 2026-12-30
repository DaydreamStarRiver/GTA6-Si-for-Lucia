"""Read VicePeds' installation-specific settings without creating or repairing them."""
import json


class ImporterSetupError(ValueError):
    """Exit code 3 lets the PowerShell wrappers forward this guidance once."""


def setup_error(reason):
    return ImporterSetupError(
        f"VicePeds: {reason}\n"
        "Expected: mods/Custom Characters/loader/importer.json in the selected VODKA folder.\n"
        "1. Install ViceHook and VicePeds-Mod-1.0.4.zip there. Extract VicePeds-Importer-1.0.4.zip.\n"
        "2. Run: python -m pip install pillow\n"
        "3. Open VicePeds Importer.exe > Settings. Game folder and VODKA folder should both show Found.\n"
        "   Select the VODKA folder you are checking, even if an older installation shows Found.\n"
        "4. Reopen Importer, wait a few seconds, then close it and retry.\n"
        "Let Importer generate importer.json. Do not copy it from another installation."
    )


def importer_settings(app, plain):
    config = plain(app / "mods/Custom Characters/loader/importer.json")
    try:
        spec = json.loads(config.read_text(encoding="utf-8-sig"))
    except FileNotFoundError as exc:
        raise setup_error("Missing importer.json.") from exc
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise setup_error("Invalid JSON in importer.json.") from exc

    if not isinstance(spec, dict) or not isinstance(spec.get("places"), str) or not spec["places"]:
        raise setup_error("Missing or invalid places path in importer.json.")
    env = spec.get("env", {})
    if not isinstance(env, dict):
        raise setup_error("Invalid env in importer.json.")
    for key in ("CHARACTERSWAP_VODKA", "CHARACTERSWAP_WORK"):
        if env.get(key) is not None and not isinstance(env[key], str):
            raise setup_error(f"Invalid {key} in importer.json.")
    vodka = env.get("CHARACTERSWAP_VODKA")
    if vodka and plain(vodka) != app:
        raise setup_error("importer.json points to another VODKA installation.")
    places = plain(spec["places"])
    if places.parts[-3:] != ("tools", "characters", "places.py") or not places.is_file():
        raise setup_error("Cannot find tools/characters/places.py at the path in importer.json.")
    return places, env
