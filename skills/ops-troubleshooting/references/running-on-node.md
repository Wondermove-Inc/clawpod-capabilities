# Running on the user's node

The symptom lives on the user's machine, not in the agent pod. The agent pod is a container without systemd or a journal: a `triage.host` run there describes the container (its hostname is a container id) and now reports `summary.status: "degraded"`, `healthy: null`, `unchecked: ["services", "journalErrors"]`. That is never evidence about the user's host.

## 1. Confirm the target

1. `nodes` (`action: "status"`) → pick the connected node the user means. No node connected → set one up with `clawpod-node-host`.
2. Check identity before any diagnosis, with `exec`, `host: "node"`, `node: <id>`:

   ```sh
   hostname; uname -sr; id -un; date -u +%FT%TZ; command -v python3 systemctl journalctl ss
   ```

   The hostname must match the machine the user named (or the alert's host). If it does not, check the other connected nodes for the matching hostname; if none matches, report that the named machine is not connected. Note `id -un`: a non-root user sees only part of the journal.

## 2. Run the checks there

Run each read-only check through the same `exec host:"node"`. On Linux these map one-to-one to the `triage.host` sections:

| Section | Command on the node | Unknown, not healthy, when |
|---|---|---|
| overview | `uptime; free -b; nproc; ps -eo pid,user,stat,pcpu,pmem,etimes,comm --sort=-pcpu \| head -15` | — |
| disk | `df -P -k -l; df -P -i -l` | — |
| services | `systemctl list-units --type=service --state=failed --no-pager --plain --no-legend` | stderr says "not been booted with systemd" or "Failed to connect to bus" |
| journalErrors | `journalctl --no-pager -o short-iso --since -1h -n 100 -p err` | stderr says "No journal files were found", or "No journal files were opened due to insufficient permissions" (rc 1; rerun with `sudo` or as a member of adm/systemd-journal). Do not add `-q`: it hides both. Any line returned is a `JOURNAL_ERRORS` warning finding, not a healthy result |
| ports | `ss -H -tulpn` | `ss` missing |
| one unit | `systemctl status <unit> --no-pager; journalctl -u <unit> --since -1h -n 200 --no-pager` | as above |

If the harness file is available on the node (Python 3, standard library only), `python3 ops_troubleshooting.py triage.host` gives the same sections with findings and evidence records; otherwise the table above is the procedure. macOS and Windows nodes have no systemd: use `log show --last 1h --predicate 'messageType == error'` / `Get-WinEvent` and mark the Linux-only sections unchecked.

## 3. Report the gaps

Any section that could not run is listed as unchecked, and the overall state is **degraded** (`healthy: null`) unless a finding already makes it unhealthy. Never write "정상" or "healthy" when services or the journal were not read.
