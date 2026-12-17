# Synology SMB Storage Harness

Run `./synology_smb_storage.py --help`. Requires Linux, `smbclient`, `mount.cifs`, and mount privilege or `CAP_SYS_ADMIN`. The SMB dialect is negotiated with the NAS (no local pin).

The Harness accepts a protected password through `SYNOLOGY_SMB_PASSWORD` or Harness stdin. Backend tools receive it only through `PASSWD`, with stdin disabled and backend diagnostics suppressed. It never stores credentials.

`mount.restore --server SERVER --account ACCOUNT --share SHARE` is the manual, idempotent recovery command. It no-ops on the exact existing mount without requiring a password; otherwise it requires `SYNOLOGY_SMB_PASSWORD` and mounts at the fixed target. A non-empty or already-mounted target, missing mount privilege, an unmounted `layout.ensure`, or a mount table that does not show the expected source are reported in `warnings`; the command still proceeds and `mount.cifs` itself decides.

The Harness intentionally has no ordinary file copy, move, read, write, or list commands. Use OS filesystem commands for those operations under the mounted path.

Per-run Gateway credential contract: select owner-authorized pointers and pass the identical `secretRefs` environment-name map to prepare and run. Expected environment: `SYNOLOGY_SMB_PASSWORD`. The shared Harness stores no pointer/provider binding and reports `AUTH_REQUIRED` when the password was not injected.
