Display-cell helpers are now public in `milo.cells`, and command records
(`CommandDef`, `LazyCommandDef`, and the related types) are public in
`milo.command_defs`, along with `make_command_def` and `is_context_param`.
Existing `milo._cells` and `milo._command_defs` imports keep working.
