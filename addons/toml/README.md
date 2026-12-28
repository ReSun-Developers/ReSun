# TOML reader

https://github.com/DarthPapalo/godot-toml, version 1.0.2, MIT license (see `LICENSE`).

Changes made for ReSun:

- Errors are texts with line and column that the caller gets, `TOML.parse_string(text, errors)`. They are no
  longer pushed to the log.
- `toml_format_loader.gd` is left out: `load()` does not read `.toml` files. Files are read with
  `scripts/data/TomlFile.gd`.
- Nesting is limited to 64 levels. A file with thousands of them overflowed the stack.
