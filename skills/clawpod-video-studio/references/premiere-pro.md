# Premiere Pro

Premiere Pro imports a Final Cut Pro 7 XML file as a sequence with cuts, dissolves, scaling, and sound levels. FilmCraft, installed on the same computer, writes that file from the script in `references/filmcraft.md`. The files below were built and checked; the import into Premiere Pro itself has not been tried yet, so look carefully at the first one. If the XML does not open, import the shots, `titles.mov`, the sound files, and `captions.srt`, and lay them out by the shot list.

## 1. Build the edit and the hand-over files

Make the film with `edit.jsonl` as in `references/filmcraft.md` (one row of the edit order in `project.md` is one line), up to and including `file.saveAs`. Then add these lines. Titles are handed over as one transparent clip, because the XML format has no titles; captions go as an `.srt` file.

```jsonl
{"id":"timeline.setTrack","params":{"track":"V1","enabled":false}}
{"id":"file.exportMedia","params":{"path":"/Users/me/Movies/launch/titles.mov","preset":"Apple ProRes 4444 with Alpha","audio":false}}
{"id":"timeline.setTrack","params":{"track":"V1","enabled":true}}
{"id":"sequence.deleteTracks","params":{"video":"V2"}}
{"id":"file.import","params":{"paths":["/Users/me/Movies/launch/titles.mov"]}}
{"id":"timeline.place","params":{"item":33,"track":"V2","seconds":0}}
{"id":"captions.export","params":{"path":"/Users/me/Movies/launch/captions.srt"}}
{"id":"file.exportFcp7Xml","params":{"path":"/Users/me/Movies/launch/launch.xml"}}
```

`item` is the number the import line prints. The `report` in the last result names anything the XML could not carry, such as a color look; set that again in Premiere.

## 2. Import

With `remote_computer`: open Premiere Pro, make a new project in the project folder, **File > Import**, and choose `launch.xml`. Open the sequence it brings in, import `captions.srt` the same way, and drag it to the top of the timeline. Move through the film and check picture size, titles, and sound.

For titles the user can retype, place text with the Type tool where `titles.mov` shows it and switch that track off.

## 3. Export

**File > Export > Media** (Ctrl+M, ⌘M): H.264, preset "Match Source - Adaptive High Bitrate", captions "Burn Captions Into Video" when they should be in the picture, file `final.mp4` in the project folder. Then send it back with `curl -T`, and level the sound as at the end of `references/final-cut-pro.md`.
