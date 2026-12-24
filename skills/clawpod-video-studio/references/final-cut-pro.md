# Final Cut Pro

Write the edit as an FCPXML file and open it: Final Cut Pro builds the project, and titles and captions stay editable text. Tested with Final Cut Pro 13.0.1. If an older version refuses the file, lower `version`, for example to `1.10`.

## 1. Write `launch.fcpxml`

Change names, times, and texts in this one. Paths are full `file://` paths on the Mac; a space is written `%20`.

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE fcpxml>
<fcpxml version="1.13">
  <import-options>
    <option key="library location" value="file:///Users/me/Movies/launch/launch.fcpbundle"/>
    <option key="copy assets" value="0"/>
    <option key="suppress warnings" value="1"/>
  </import-options>
  <resources>
    <format id="r1" frameDuration="1/24s" width="1080" height="1920" colorSpace="1-1-1 (Rec. 709)"/>
    <format id="r2" frameDuration="1/24s" width="720" height="1280" colorSpace="1-1-1 (Rec. 709)"/>
    <asset id="a1" name="cut1" start="0s" duration="193/24s" hasVideo="1" format="r2" hasAudio="1" audioSources="1" audioChannels="2" audioRate="48000"><media-rep kind="original-media" src="file:///Users/me/Movies/launch/cut1.mp4"/></asset>
    <asset id="a2" name="cut2" start="0s" duration="193/24s" hasVideo="1" format="r2" hasAudio="1" audioSources="1" audioChannels="2" audioRate="48000"><media-rep kind="original-media" src="file:///Users/me/Movies/launch/cut2.mp4"/></asset>
    <asset id="v1" name="line1" start="0s" duration="95/24s" hasAudio="1" audioSources="1" audioChannels="1" audioRate="24000"><media-rep kind="original-media" src="file:///Users/me/Movies/launch/line1.mp3"/></asset>
    <asset id="m1" name="music" start="0s" duration="30s" hasAudio="1" audioSources="1" audioChannels="2" audioRate="48000"><media-rep kind="original-media" src="file:///Users/me/Movies/launch/music.wav"/></asset>
    <effect id="t1" name="Custom" uid=".../Titles.localized/Build In:Out.localized/Custom.localized/Custom.moti"/>
    <effect id="d1" name="Cross Dissolve" uid="FxPlug:4731E73A-8DAC-4113-9A30-AE85B1761265"/>
  </resources>
  <library><event name="launch"><project name="Launch"><sequence format="r1" duration="132/24s" tcStart="0s" tcFormat="NDF" audioLayout="stereo" audioRate="48k"><spine>
    <asset-clip ref="a1" name="cut1" offset="0s" start="24/24s" duration="60/24s"><adjust-volume amount="-12dB"/>
      <asset-clip ref="m1" lane="-1" name="music" offset="24/24s" start="0s" duration="132/24s" audioRole="music"><adjust-volume amount="-18dB"/></asset-clip>
      <asset-clip ref="v1" lane="-2" name="voice1" offset="31/24s" start="0s" duration="84/24s" audioRole="dialogue"/>
      <title ref="t1" lane="1" name="title1" offset="29/24s" start="3600s" duration="50/24s"><text><text-style ref="ts1">오늘도 야근?</text-style></text><text-style-def id="ts1"><text-style font="Apple SD Gothic Neo" fontFace="Heavy" fontSize="70" fontColor="1 1 1 1" alignment="center" shadowColor="0 0 0 0.7" shadowOffset="4 315" shadowBlurRadius="20"/></text-style-def><adjust-transform position="0 29"/></title>
      <caption lane="2" name="caption1" offset="31/24s" start="3600s" duration="48/24s" role="SRT?captionFormat=SRT.ko-KR"><text>밤 11시, 아직도 사무실.</text></caption>
    </asset-clip>
    <transition name="Cross Dissolve" offset="55/24s" duration="10/24s"><filter-video ref="d1" name="Cross Dissolve"/></transition>
    <asset-clip ref="a2" name="cut2" offset="60/24s" start="24/24s" duration="72/24s"><adjust-volume amount="-12dB"/>
      <title ref="t1" lane="1" name="title2" offset="29/24s" start="3600s" duration="62/24s"><text><text-style ref="ts2">AI 직원은
24시간 출근 중</text-style></text><text-style-def id="ts2"><text-style font="Apple SD Gothic Neo" fontFace="Heavy" fontSize="70" fontColor="1 1 1 1" alignment="center" shadowColor="0 0 0 0.7" shadowOffset="4 315" shadowBlurRadius="20"/></text-style-def><adjust-transform position="0 29"/></title>
    </asset-clip>
  </spine></sequence></project></event></library>
</fcpxml>
```

- **From the edit order in `project.md`**, one row is one `asset-clip`: `시작` → `offset`, `클립 안 시작` plus the chosen second → `start`, `길이` → `duration`, all times 24 over 24 (`2.5` → `60/24s`). `화면 글자` is a `title`, a voice file a clip on lane -2, both attached to that shot.
- **Times** are fractions of a second on the film's frame grid: `60/24s` is frame 60 at 24 frames per second. For 30 fps write `n/30s`.
- **On the spine**, `offset` is where the shot starts in the film, `start` is where it starts inside the file, and each shot begins where the one before ends.
- **Attached to a shot** (titles, captions, music, voice), `offset` counts in the time of that shot's file: the shot's `start` plus the delay. A title 5 frames into a shot that starts at `24/24s` has offset `29/24s`.
- **Lanes**: titles and pictures above are 1, 2, …; sound below is -1, -2, ….
- **Voice and music** play as long as their `duration`: give a voice clip the length of its speech, and music the length of the whole film.
- **Assets**: take the real length, size, and channels of every file from `ffprobe`, or `avmediainfo` on the Mac. Clips smaller than the frame are fitted to it. A file without sound leaves out the `hasAudio` and `audio…` parts. A still picture is `<asset id="p1" name="photo" start="0s" duration="0s" hasVideo="1" format="r3">` with a `<format id="r3" name="FFVideoFormatRateUndefined" width="…" height="…"/>`, placed with `<video ref="p1" …>` in place of `asset-clip`.
- **Transitions** start half their length before the cut, and both files need that much picture beyond the cut.
- **Push-in** inside a shot: `<adjust-transform><param name="scale"><keyframeAnimation><keyframe time="24/24s" value="1 1"/><keyframe time="84/24s" value="1.15 1.15"/></keyframeAnimation></param></adjust-transform>`, with times in the file's time, before titles and other attached clips.
- **Title size**: 70 fits seven to eight Korean letters on a 1080-wide frame. `position` is a percentage of the height from the middle; up is positive. On a bright picture, add an outline to the `text-style`: `strokeColor="0 0 0 1" strokeWidth="-4"`.
- **Captions** sit small at the very bottom and are listed as "English (SRT)" (영어(SRT)) in the app. In shorts, where buttons cover that area, write the spoken lines as titles instead: `fontSize="42"`, `<adjust-transform position="0 -24"/>`, on lane 2.
- **Order inside a shot**: `adjust-transform`, `adjust-volume`, then attached clips.

## 2. Open it

```bash
open -a "Final Cut Pro" ~/Movies/launch/launch.fcpxml
```

After about 20 seconds the project is in its own new library, `launch.fcpbundle`; the edit touches only that one. Look at the screen with `remote_computer`: open the project, move through it, and check titles and captions.

## 3. Change it

Small changes: make them in the app. Larger ones: change the file, give the project a new name such as `Launch v2`, and open it again; it goes into the same library next to the first one.

## 4. Export

With `remote_computer`, open the project and use the menu (Korean names in brackets):

1. **File > Share > Export File (default)…** (파일 > 공유 > 파일 내보내기(기본)…).
2. **Settings > Format > Computer** (설정 > 포맷 > 컴퓨터). The bottom of the window then shows `.mp4`; "Video and Audio" makes a `.mov`.
3. Captions in the picture: **Roles** (역할), click **Closed Captions** (청각 장애인용 캡션) in the video track row, set **Burn in captions** (번인 캡션) to the caption language, **OK** (확인). It returns to **None** (없음) for the next export, so set it each time.
4. **Next…** (다음…), type `final` without an extension, go to the project folder (⌘⇧G takes its path), and save.

The file is complete when it stops growing (`ls -l`). Send it back with `curl -T`, and in your workspace bring the sound to the loudness social media uses, with the picture untouched:

```bash
ffmpeg -v error -y -i final.mp4 -map 0:v:0 -map 0:a? -c:v copy -af loudnorm=I=-14:TP=-1.5 -ar 48000 -c:a aac -b:a 192k launch.mp4
```
