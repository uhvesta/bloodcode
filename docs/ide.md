# Generic IDE Selection Integration

Any editor or IDE (`ycode`, VS Code, Neovim, Zed, Emacs, JetBrains, etc.) can show a live thin selection pointer in `bloodcode` (and automatically include the highlighted text with the user's next message) by writing a single JSON file whenever the editor selection changes.

## File Location

1. **Integrated terminal (exact match):** Set the `IDE_SELECTION_FILE` environment variable in spawned terminals to the path of this window's JSON file.
2. **External terminal (automatic discovery):** Write to `${XDG_STATE_HOME:-~/.local/state}/ide-selection/<ide>-<pid>.json`. `bloodcode` scans this directory, skips dead PIDs, matches by `(host, root/cwd)`, and picks the most recently updated file.

Write atomically (temp file + rename) and remove the file on exit.

## JSON Schema

```json
{
  "ide": "ycode",
  "pid": 12345,
  "host": "",
  "root": "/path/to/workspace",
  "file": "/path/to/workspace/src/main.blood",
  "line": 42,
  "col": 5,
  "end_line": 58,
  "end_col": 12,
  "text": "selected code...",
  "updated": 1735584000000
}
```

- `line`, `col`, `end_line`, `end_col` are **1-based**.
- `host` is `""` for local workspaces, or the SSH host name when editing a remote project (matching `bloodcode --host`).
- When nothing is highlighted, write `"file": ""` and `"text": ""` (or remove the file) so the pointer clears immediately.
- `updated` is epoch milliseconds.
