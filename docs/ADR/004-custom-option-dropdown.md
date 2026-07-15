# ADR-004: Custom option dropdown (not tk.Menu)

## Status

Accepted

## Context

CustomTkinter’s `CTkOptionMenu` opens a `DropdownMenu` subclass of `tkinter.Menu`. On Windows, that popup is the OS native menu: theme colors and fonts can be partially overridden, but item height, corner radius, and overall chrome stay system-native. After the Discord-inspired GUI refresh, colors matched the app but size/format did not.

## Decision

Replace Record-tab selects with `StyledOptionMenu` (`src/sumarizer/ui/widgets/option_menu.py`): a CTk trigger plus `CTkToplevel` (overrideredirect) listing themed `CTkButton` rows. API mirrors OptionMenu enough for `variable` / `values` / `configure(values=...)`.

Do not patch CustomTkinter in the venv.

## Consequences

- Dropdowns visually match slate surfaces, radii, and item heights of the app.
- Slightly more custom UI code to maintain (focus / click-outside / Escape).
- Long device lists scroll inside a capped-height popup (`_MAX_VISIBLE_ITEMS`).
