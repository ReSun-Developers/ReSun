# TOML reader

https://github.com/DarthPapalo/godot-toml, version 1.0.2, MIT license (see `LICENSE`).

Changes made for ReSun:

- Errors are texts with line and column that the caller gets, `TOML.parse_string(text, errors)`. They are no
  longer pushed to the log.
- `toml_format_loader.gd` is left out: `load()` does not read `.toml` files. Files are read with
  `scripts/data/TomlFile.gd`.
- Nesting is limited to 64 levels, dotted keys included. A file with thousands of them overflowed the stack.
- A text, key or number has at most 20,000 characters. The time to read one grows with the square of its length.
  A file has at most 500,000 keys, values and signs, because each takes 1 kB of memory.
- Reading stops at the first mistake.
- A comma outside of a list or inline table, and an integer of more than 18 digits, are errors with a line. They
  gave an error of the engine.
