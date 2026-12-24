# The user's own footage

What people say decides the cut: read it first, choose on paper, then let `scripts/cut.py` cut on the words. A finished one to look at: `examples/koch-interview/`.

## 1. Get to know an hour in five minutes

Large files stay on the user's computer; here you need the sound and a small copy.

| On the user's computer | Command |
|---|---|
| Mac | `afconvert -f m4af -d aac -b 64000 talk.mp4 talk.m4a` · `avconvert --preset Preset960x540 --source talk.mov --output small/talk.mp4` |
| with ffmpeg | `ffmpeg -i talk.mp4 -vf scale=-2:540 -c:v libx264 -preset veryfast -crf 28 -c:a aac -b:a 96k small/talk.mp4` |
| not connected | the user uploads the file or a small copy; the sound alone is enough for a paper edit and `edit.jsonl` |

Bring them over as in `SKILL.md`, "Move files". Then in the film's folder:

```bash
python3 <skill folder>/scripts/cut.py words raw/talk.mp4 --names "모락, 김하늘, 아르테미스"      # another language: --lang en
ffmpeg -v error -skip_frame nokey -i raw/talk.mp4 -an -vf "scale=320:-2,select=gt(scene\,0.06)+isnan(prev_selected_t)+gte(t-prev_selected_t\,120),drawtext=text=%{pts\\\:hms}:x=6:y=6:fontsize=18:fontcolor=white:box=1:boxcolor=black@0.6,tile=6x8" -fps_mode vfr look-%d.jpg
```

- `words/talk.md` is everything said, a row per sentence with its times: read all of it. `(쉼 1.2)` is silence. `(소리 2.4)` is a sound without words: "음", a laugh, applause, or somebody far from the microphone; try `openclaw infer audio transcribe` on longer ones. `(?)` is a badly heard word. An hour takes 15 to 30 minutes, in the background; stopped, it goes on where it was.
- `--names` takes people, companies, terms and helps. Check them all the same, against the user's list or what the picture shows.
- `look-1.jpg` … show every different scene with its time. Look for captions and name bars already in the picture (section 3).
- No speech, as at an event: something happened where it is loud. The 20 loudest seconds:

```bash
ffmpeg -v error -i raw/party.mp4 -vn -af "aresample=48000,asetnsamples=48000,astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.RMS_level:file=-" -f null - | paste - - | sed -E 's/.*pts_time:([0-9.]+).*level=/\1 /' | sort -k2 -gr | head -20
```

## 2. The paper edit

Copy the rows you want from `words/talk.md` into `paper.md`, in the order of the film. The user can read and change it: show it together with the draft. One film needs no `project.md`.

```markdown
| 이름 | 파일 | 맞춤 | 얼굴 | 색 | 자르기 |
|---|---|---|---|---|---|
| A | raw/cam-a.mp4 | | 48 26 | grade/cam-a.cube | |
| B | raw/cam-b.mp4 | A +12.480 | 60 30 | grade/cam-b.cube | |
| 마이크 | sound/cam-a-clean.wav | A +0 | | | |
| 매장 | raw/shop.mp4 | | | | 0 0 100 80 |
| 음악 | sound/music.mp3 | 전체 | | | |

## 왜 바꿨나

| 순서 | 파일 | 처음 | 끝 | 말 | 화면 |
|---|---|---|---|---|---|
| 1 | A | 3:12.4 | 3:19.0 | ~~음, 그러니까~~ 반품이 절반으로 줄었어요. | 이름: 김하늘 / 모락 대표 |
| 2 | A | 0:41.2 | 0:52.7 | 처음엔 사진이 문제인 줄 몰랐거든요. | 매장 3.0-6.5 |
| 3 | A | 1:20.0 | 1:28.3 | 색이 다르다는 말이 제일 많았어요. | B |
| 4 | #14213d | 0 | 2.5 | | 제목: 여섯 주 뒤 |
```

- **말** is what will be heard. `~~struck~~` words, and words you leave out, are cut from picture and sound. A wrongly spelled word is written right in the same place, not struck.
- **Strike where the speaker pauses:** an "음," with a comma, a false start, half a sentence. One word out of running speech often leaves a bit behind; `film` lists such cuts. Keep the word, or strike as far as the next pause.
- **화면**, several with commas: `B` another camera · `매장 3.0-6.5` that file covers the row from its second 3 to 6.5, `매장 3.0` the whole row; a photo works too · `S+A` slide and speaker together · `115%` closer · `얼굴 60 30` where the face is, in % from left and top · `이름: … / …` · `제목: … / …`.
- **자르기** keeps a part of the picture: from left, from top, width, height in %.
- Extra columns: **자막**, other words for the captions such as a translation, parts divided by ` / `; **누구**, the speaker, so that each one gets the same level.
- A row without 말 plays 처음 to 끝 with its own sound. A colour as 파일 is a card. `##` starts a chapter.

Choose like this:

| Film | Opening | Order | Leave out | Length |
|---|---|---|---|---|
| Customer story | the result in the customer's own words, under 8 s | before → what was in the way → the moment it changed → what is different now | praise without a fact, the company's history | 60–90 s |
| Interview, portrait | the sentence you would quote | one thread, two or three thoughts | the questions, when the answers stand alone | 1–3 min |
| Lecture, webinar | the question it answers, in 10 s | as spoken; whole parts out rather than many small cuts | set-up, "잘 들리시나요", admin, questions nobody hears | 60–80 % of it, chapters every 3–8 min |
| Meeting | decisions | one chapter per topic, ending with who does what | everything else | 3–8 min |
| Event | the strongest second | arrival → best moments → a sentence from two or three guests → close | speeches in full, backs of heads | 45–90 s, `pacing-and-motion.md` "dynamic" |
| Short clip | the claim or the surprise, in 2 s | one thought that needs nothing before it | greeting, "아까 말씀드린" | 20–45 s |

**Same meaning.** "안", "만", "약", "올해", conditions and who said it stay in, an answer stays with its question. A cut that gives a promise, number or name another weight: say so in a line. The user wants it changed: change it.

Shorts from an hour: mark 8–10 places, keep the 3–5 that work without the hour around them, one `paper.md` each, and say why.

## 3. The frame: reel, slides, captions already in the picture

A small table above the others in `paper.md`; every line is optional.

```markdown
| 판짜기 | |
|---|---|
| 모양 | 9:16 |
| 머리글 | 너무 붙고 싶었던 / **성우 공채 시험날** |
| 강조색 | #FFD23F |
| 바탕 | #14161C |
| 띠 | #17090C 28% #B08D4F |
| 이름 자리 | 왼쪽 위 |
| 자막 크기 | 110% |
```

- **Reel:** 9:16 with a 머리글, two short lines that make somebody stop. They stay on top, the `**bold**` one in the second colour; picture in the middle, large captions right below, all clear of the buttons of Reels and Shorts. Without 머리글 the picture fills the frame, cut around 얼굴.
- **Slides, upright:** `S+A` puts the slide above and the speaker below. One recording with the speaker in a corner is two rows of the file table: `S | raw/talk.mp4 | A +0 | 자르기 0 0 78 100` and `A | raw/talk.mp4 | | 자르기 78 62 22 38`.
- **Captions or name bars burnt in:** cut them off with 자르기 when chin and shoulders stay, else cover them with 띠: colour, height in % of the picture, colour of a thin line. The new captions stand in it. Ask for the clean file and go on meanwhile.

## 4. Cut, look, listen

```bash
python3 <skill folder>/scripts/cut.py film paper.md out --draft         # small and quick
python3 <skill folder>/scripts/cut.py film paper.md out                 # film.mp4, captions.srt, chapters.txt, edit.jsonl
```

`--shape 9:16` (also 1:1, 4:5) replaces 모양, `--pause 9` leaves the long pauses in. Speakers are evened out, music steps back, and the picture goes to 114 % and back where it would jump. A minute of film takes about a minute.

1. **Read what it prints:** rows whose text was not heard at that time, words nobody heard, cuts inside running speech, jumps in the picture. Correct the row, strike differently, or cover it.
2. **Look:** `grade.py sheet out/film.mp4@2 out/film.mp4@8 …` with a second from every row, then one frame of every kind (name, title, caption on the brightest picture) at full size. The numbers of `motion_qa.sh` are not for people talking.
3. **Listen by reading:** in an empty folder, `cut.py words …/out/film.mp4`, and compare with the paper. A missing syllable, a stray "그": strike one word more or less.
4. `captions.srt` and `chapters.txt` go with the film to YouTube (three chapters or more, ten seconds or longer each).

**Good covers** show what is being said, start on a movement, last 2–5 s; the face comes back for the feeling. None there: ask for three phone clips (place, hands at work, product), or use a slide, a photo or a made picture, and say which are made.

## 5. Two cameras, a separate recorder

```bash
python3 <skill folder>/scripts/cut.py sync raw/cam-a.mp4 raw/cam-b.mp4 raw/recorder.wav
```

It finds each start by the sound, to a few thousandths of a second, prints the `맞춤` for the table and, for a recorder, `sound/recorder-on-cam-a.wav` with its drift taken out. `NOT SURE`: find a clap or a "ㅂ" in both. Change the camera when a new thought starts or somebody else answers, every 5–15 s.

Clean the sound before cutting, `sound.md`; match the cameras, `light-and-color.md`.

## 6. The full-size film on the user's computer

`cut.py film paper.md out --no-film --media "C:/Users/me/Videos/talk"` writes `out/edit.jsonl` for the originals there: `filmcraft.md`, "From a paper edit"; also for Final Cut Pro and Premiere.
