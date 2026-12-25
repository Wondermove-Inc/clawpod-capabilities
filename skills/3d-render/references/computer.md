# Blender and files on the user's computer

## Install (no administrator password, about 400 MB)

In your workspace, find the newest files:

```bash
U=https://download.blender.org/release; D=$(curl -s $U/ | grep -o 'Blender[0-9.]*/' | sort -Vu | tail -1)
for f in macos-arm64.dmg windows-x64.zip linux-x64.tar.xz; do echo "$U/$D$(curl -s $U/$D | grep -o "blender-[0-9.]*-$f" | sort -Vu | tail -1)"; done
```

On the computer, with the matching address, in the background:

```bash
# Mac
curl -fL -o /tmp/blender.dmg "ADDRESS" && mkdir -p ~/Applications && hdiutil attach -nobrowse -mountpoint /tmp/blender-dmg /tmp/blender.dmg && cp -R /tmp/blender-dmg/Blender.app ~/Applications/ && hdiutil detach /tmp/blender-dmg && rm /tmp/blender.dmg
# Linux
mkdir -p ~/.local/share/blender-app && curl -fL "ADDRESS" | tar -xJ --strip-components 1 -C ~/.local/share/blender-app
```

```bat
rem Windows
mkdir "%LOCALAPPDATA%\Programs\Blender" & curl -fL -o "%TEMP%\blender.zip" "ADDRESS" && tar -xf "%TEMP%\blender.zip" -C "%LOCALAPPDATA%\Programs\Blender" --strip-components 1 && del "%TEMP%\blender.zip"
```

Mac with an Intel processor (`uname -m` = `x86_64`): the newest `blender-4.5.…-macos-x64.dmg` from `https://download.blender.org/release/Blender4.5/`.

## Files both ways

```bash
mkdir -p /tmp/share && tar czf /tmp/share/kit.tgz -C <this skill> kit samples
nohup python3 <this skill>/scripts/share_folder.py /tmp/share > /tmp/share.txt 2>&1 & sleep 1; cat /tmp/share.txt     # one address, 60 minutes
```

On the computer:

```bash
mkdir -p ~/3d/launch/3d-kit && cd ~/3d/launch && A=http://100.x.y.z:PORT/KEY
curl -fsS "$A/kit.tgz" | tar xz -C 3d-kit                                  # and logo files: curl -fsSO "$A/logo.svg"
curl -fsST out/tumbler.mp4 "$A/tumbler.mp4"                       # back to /tmp/share: plain names with letters, digits, - and _
```

```bat
cmd /c "mkdir %USERPROFILE%\3d\launch\3d-kit & cd /d %USERPROFILE%\3d\launch\3d-kit && curl -fsSO http://100.x.y.z:PORT/KEY/kit.tgz && tar xzf kit.tgz && del kit.tgz"
```

## The live session on Windows

```powershell
cd $HOME\3d\launch; Start-Process -WindowStyle Hidden $B '-b --factory-startup -P 3d-kit/kit/live.py' -RedirectStandardOutput 3d-kit\live.log
powershell -ExecutionPolicy Bypass -File 3d-kit\kit\step.ps1 form step.py        # step.py: the code, written before
```

Mac and Linux: SKILL.md. Every encoding Windows writes is read (UTF-8, UTF-16, CP949). Without the helper: write `3d-kit/live/in/NAME.py`; when it has disappeared, the answer is in `3d-kit/live/out/NAME.txt`. Steps are kept in `3d-kit/live/steps.json`; a second session on the same folder takes over from the first.

Pictures are where the answer says; fetch them with `curl -T` as above and look at them. The first picture on a graphics card takes up to a minute more, once per Blender version. `WAIT=300 sh 3d-kit/kit/step.sh …` waits longer for an answer.

## If the user already runs a Blender MCP server

Not needed, but the kit works through its execute-code tool, in the Blender the user has open; each `Studio(...)` makes its own scene there and leaves the user's scenes and settings alone. Put the server into `config/mcporter.json` in your workspace, call it with `mcporter` and `--timeout` above 60 s for pictures. Some servers stop waiting after 180 s and some block `import sys` until started with full rights: render finals with `blender -b --factory-startup -P scene.py -- final` through `exec`.

## Speed

The kit takes the fastest device it finds (Apple, NVIDIA, AMD, Intel, else the processor) and prints it. Measured, Full HD, finished quality:

| | a still | one film frame |
|---|---|---|
| Mac Studio M4 Max | 10-30 s | 2-6 s for one product; 15-20 s for a room or a site with many parts |
| two processor cores, no graphics card | 4-15 min | 2-6 min: too slow for a film |

What makes a frame slow: glass, drinks, wax and frosted things (2-3 ×), many lamps in a room, thousands of parts, a large bright room in units of metres. The draft and the running film print an estimate and, when it gets long, the ways to shorten it: `size=67` (half the time, delivered in full size), `engine=eevee` (a third, for opaque things), 24 frames a second.

A computer without a graphics card: make stills there, films short and at half size (`size=50`), and say how long it takes before you start.

## Disk space and staying awake

A Full HD film takes about 0.5 MB a frame while it renders (transparent: 2.7 MB) and a few MB when finished. The log says the sum and what is free before it starts, and a film stops cleanly when the rest would not leave 1 GB free. Everything is in the project folder, except Blender's own compiled kernels (about 170 MB on a Mac, `~/.cache/cycles`), which every Blender makes once.

`final()` runs on without your connection, and the kit keeps the computer awake while it draws (closing the lid of a laptop still stops it: the film goes on when it is started again).
