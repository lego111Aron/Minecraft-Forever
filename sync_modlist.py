import re
from pathlib import Path

MODS_DIR = Path("mods")
MODLIST_FILE = Path("MODLIST.md")

# Table layout used in MODLIST.md
HEADER_ROW = "| Status | Mod (toml) | Filename | Description |"
SEPARATOR_ROW = "| --- | --- | --- | --- |"
HEADER_TOKENS = {"status", "mod (toml)", "filename"}

ACTIVE_STATUS = "Active"
REMOVED_STATUS = "Removed"

if not MODLIST_FILE.exists():
    raise FileNotFoundError("MODLIST.md not found")


def split_cells(line):
    """Split a markdown table row into its cells, or return None if it isn't a row."""
    line = line.strip()
    if not line.startswith("|") or not line.endswith("|") or line.count("|") < 4:
        return None
    return [cell.strip() for cell in line[1:-1].split("|")]


def is_separator(cell):
    """True for empty or alignment-only cells like '---' / ':---:'."""
    return cell.strip("-: ") == ""


def status_state(status):
    """Normalize any status text to 'active' / 'removed' / 'other' (case-insensitive)."""
    lowered = status.lower()
    if "removed" in lowered:
        return "removed"
    if "active" in lowered:
        return "active"
    return "other"

# 1. Read the current .pw.toml files -> mod id -> jar filename
mod_files = {}
if MODS_DIR.exists():
    for f in MODS_DIR.glob("*.pw.toml"):
        mod_id = f.stem[:-3]  # strips the '.pw' suffix -> e.g. 'create'
        toml_text = f.read_text(encoding="utf-8")
        jar_match = re.search(r'^\s*filename\s*=\s*"([^"]+)"', toml_text, re.MULTILINE)
        mod_files[mod_id] = jar_match.group(1) if jar_match else ""
current_mods = set(mod_files)

# 2. Read MODLIST.md
lines = MODLIST_FILE.read_text(encoding="utf-8").splitlines()
known_mods = set()
updated_lines = []
removed_count = 0
restored_count = 0
has_header = False

for line in lines:
    cells = split_cells(line)
    # Skip header, separator and non-table lines
    if cells is None or is_separator(cells[1]) or cells[1].strip("`").lower() in HEADER_TOKENS:
        if cells is not None and cells[1].strip("`").lower() in HEADER_TOKENS and not has_header:
            has_header = True
        updated_lines.append(line)
        continue

    status = cells[0]
    mod_name = cells[1].strip("`")
    # Accept the new 4-column layout as well as the legacy 3-column one
    desc = cells[3] if len(cells) == 4 else cells[2]
    jar_name = cells[2] if len(cells) == 4 else mod_files.get(mod_name, "")

    known_mods.add(mod_name)

    state = status_state(status)
    if mod_name in current_mods:
        # Mod is present -> always Active, restore it if it was marked removed before
        new_status = ACTIVE_STATUS
        if state == "removed":
            restored_count += 1
        # Filename always comes straight from the .pw.toml, so version bumps are picked up
        jar_name = mod_files[mod_name]
    else:
        # Mod is gone -> mark as removed, but DON'T delete the row
        new_status = REMOVED_STATUS if state != "removed" else status
        if state != "removed":
            removed_count += 1
            jar_name = jar_name or "<!-- removed from mods/ -->"

    updated_lines.append(f"| {new_status} | `{mod_name}` | {jar_name} | {desc} |")

# 2b. Add the header if the table doesn't have one yet
if not has_header:
    updated_lines = [HEADER_ROW, SEPARATOR_ROW] + updated_lines

# 3. Append new mods at the end of the file
new_mods = sorted(current_mods - known_mods)
for mod_name in new_mods:
    updated_lines.append(f"| {ACTIVE_STATUS} | `{mod_name}` | {mod_files[mod_name]} | <!-- TODO: description --> |")

# 4. Write back
MODLIST_FILE.write_text("\n".join(updated_lines) + "\n", encoding="utf-8")

print(
    f"New mods added: {len(new_mods)}, marked as removed: {removed_count}, "
    f"restored to active: {restored_count}."
)

