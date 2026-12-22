---
name: "clawpod-video-studio"
description: "Use when the user wants a video produced or edited on their connected computer in Final Cut Pro, Premiere Pro, or FilmCraft: promos, ads, shorts, explainers, titles, captions, narration, music. Needs a ClawPod Node. For images use clawpod-image-studio."
---

# ClawPod Video Studio

Make the shots with `video_generate`, edit them in a real video editor on the user's connected computer, and deliver the finished film together with a project the user can open and change.

## What you need

A connected computer: `nodes` (`action: "status"`) lists it. Use its name or id as `node` in `exec` (`host: "node"`) for commands and in `remote_computer` for the screen.

No computer connected: tell the user this capability edits on their own computer, and offer to connect one with `clawpod-node-host`. A single short clip needs no editor, so make that with `video_generate` right away.

## Which editor

Look at what is installed (`ls /Applications` on a Mac; `dir "C:\Program Files\Adobe" "C:\Program Files\ArtCraft" "%LOCALAPPDATA%\Programs\ArtCraft"` on Windows) and use the first line that fits.

| Situation | Editor | Guide |
|---|---|---|
| The user names an editor | that one | below |
| Final Cut Pro is installed | Final Cut Pro | `references/final-cut-pro.md` |
| Premiere Pro is installed | Premiere Pro, with FilmCraft on the same computer to build the edit | `references/premiere-pro.md` |
| Neither, or the film has to be made without touching the screen | FilmCraft, free and driven by a script | `references/filmcraft.md` |

FilmCraft missing: give the user the download link, https://github.com/storytold/filmcraft/releases/latest (`.dmg` for a Mac, `.msi` for Windows, `.deb` for Linux), or install it for them when they ask.

## Steps

1. **Settle the brief.** Purpose, where it will be shown, length, shape (9:16, 16:9, 1:1), language, footage or logos the user has, voice-over or not. Choose sensible values for what is missing and say what you chose.
2. **Write the shot list.** One line per shot: time in the film, what is seen, camera move, on-screen text, spoken line. Take shot lengths from `references/pacing-and-motion.md`.
3. **Make the shots** with `references/shots.md`. Look at every clip before using it, and make the weak ones again.
4. **Make the sound.** One voice file per spoken line, so each line can be placed under its shot, and captions timed to the speech. Music from `music_generate` when you have it, or a track the user supplies; without either, voice and the sound of the scenes carry the film. See `references/shots.md`.
5. **Move the files to the computer.** Collect everything in one folder in your workspace and share it, see below.
6. **Edit** with the editor's guide. Put the project and its files in one folder on the computer, `~/Movies/<project>` or `C:\Users\<name>\Videos\<project>`, and keep them there: the project points at those files.
7. **Watch the result.** Bring the finished film back, run `bash <skill folder>/scripts/motion_qa.sh final.mp4 qa` and open `qa/frames.png`: text spelled as given and inside the frame, no black or frozen parts, cuts where you planned them. Fix what you see and export again.
8. **Deliver** the film; in a room, show it in a chat card with the `a2ui-chat-cards` skill. Say where the project is on the computer, which editor opens it, and what you chose for the user.

Editing the user's own footage works the same way: start at step 2, use the files where they are on the computer, and copy only stills or short pieces back to look at them.

Another language is the same edit with new voice files, captions, and titles, saved under its own name.

## Move files between you and the computer

Start the share from your workspace. It keeps running in the background, writes one address, and closes after 60 minutes; start it again for a new address.

```bash
cd /workspace/launch
nohup python3 <skill folder>/scripts/share_folder.py . > /tmp/share.txt 2>&1 &
sleep 1; cat /tmp/share.txt
```

Then on the computer, with that address (on Windows make the folder with `mkdir`, and write the address into each `curl` line; on Linux without curl, `wget` fetches and `wget --method=PUT --body-file=final.mp4 -O - "$A/final.mp4"` sends):

```bash
mkdir -p ~/Movies/launch && cd ~/Movies/launch
A=http://100.x.y.z:PORT/KEY
for f in cut1.mp4 cut2.mp4 voice.mp3 music.mp3 captions.srt; do curl -fsSO "$A/$f"; done
curl -fsST final.mp4 "$A/final.mp4"
```

The last line sends the finished film back into your folder. Use plain file names: letters, digits, `-`, `_`. No connection: both sides have to be signed in to the same Tailscale network, see `clawpod-node-host`.

## References

- `references/shots.md`: shot list, prompts, the same person or product in every shot, voice, captions.
- `references/pacing-and-motion.md`: shot lengths, formats, moves on still pictures, checking the render.
- `references/filmcraft.md`, `references/final-cut-pro.md`, `references/premiere-pro.md`: tested edits for each editor.

## When something is missing

- `video_generate` is not among your tools: no video model is set for this agent. Tell the user it is chosen in the portal, in the agent's video generation setting. The user's own footage and still pictures with camera moves can still be edited.
- No `ffmpeg` in your workspace (the lite agent image): work on the computer instead. Lengths: `filmcraft-cli probe <file>` on Windows and Linux (`duration` ÷ 254016000000 = seconds), `avmediainfo <file>` on a Mac. Frames: "Look at one frame" in `references/filmcraft.md`.
