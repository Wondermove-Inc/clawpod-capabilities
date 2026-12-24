# Sound: a clear voice, everything else around it

People forgive a soft picture, not a voice they have to strain for. What to record or make: `directing.md`, "Sound", and `shots.md`, "Voice". Here: make it clean, even and loud enough. Measure before and after; you cannot hear it, the numbers can.

## 1. What is wrong

```bash
ffmpeg -hide_banner -nostats -i raw/cam-a.mp4 -map 0:a:0 -af "astats=measure_perchannel=RMS_level+Peak_level:measure_overall=Noise_floor,ebur128=peak=true" -f null - 2>&1 | grep -E "(RMS|Peak) level dB|Noise floor dB|^ +(I|LRA|Peak):"
ffmpeg -v error -y -t 60 -i raw/cam-a.mp4 -lavfi "showspectrumpic=s=1200x500:fscale=log" spectrum.png
```

| Seen | Means | Do |
|---|---|---|
| Peak level 0 on many places, flat tops | recorded too loud | `adeclip` before anything else; the other microphone or camera is better |
| one channel 15 dB or more below the other | a clip-on microphone on one side | `-af "pan=mono\|c0=c0"` (`c0=c1` for the other); `cut.py` does it by itself |
| bright lines straight across at 60, 120, 180 Hz in the spectrum | hum from the mains | `clean`, below |
| an even veil over the pauses | hiss, air conditioning, street | `clean` |
| pauses fade out slowly after each word | an echoing room | `clean` helps a little; the user's editor does more, below. For the next recording: closer microphone, curtains |
| voice moves 10 dB between people | different distances | column `누구` in the paper edit, or section 3 |

## 2. Clean speech

```bash
python3 <skill folder>/scripts/cut.py clean raw/cam-a.mp4        # sound/cam-a-clean.wav, an hour in about seven minutes
```

A small speech model (DPDFNet, fetched once, free) takes out hum, hiss, traffic and fans at full bandwidth, a rumble filter and light compression follow, and the file starts exactly with the picture: `맞춤` is `A +0`. It prints how far the voice stands above the pauses before and after: 25 dB and more is a clean interview. In a test with hum and hiss mixed into a clean voice, 7 dB became 17 dB; ffmpeg's own `afftdn` made no real difference there.

- Ten per cent of the original stays, so that the room does not vanish. Watery or thin voice: `--keep 0.25`. A noise that still disturbs: `--keep 0.03`.
- It is for speech. Applause, music and the sounds of a workshop are kept from the original file: use that as its own row without 말.
- A voice that stands 33 dB or more above the pauses is left alone, and so is one that would come out worse; it says so. For a little more presence and evenness in a good recording: `clean --clear` (less boom at 260 Hz, more at 3 kHz, light compression).

In the user's editor: Final Cut Pro, Audio inspector, **Audio Enhancements**: Voice Isolation (amount 40–60), Hum Removal at 60 Hz. Premiere Pro, **Essential Sound > Dialogue**: Enhance Speech, Repair. FilmCraft, on a voice clip:

```jsonl
{"id":"effects.apply","params":{"clips":[22],"effect":"dehummer"}}
{"id":"effects.setParam","params":{"clip":22,"effect":"dehummer","param":"freq","value":"60 Hz"}}
{"id":"effects.apply","params":{"clips":[22],"effect":"denoise"}}
{"id":"effects.setParam","params":{"clip":22,"effect":"denoise","param":"amount","value":40}}
```

## 3. Levels

| What | Against the voice |
|---|---|
| Voices among each other | within 2 dB |
| Music alone, at the start or between chapters | 6–9 dB below |
| Music while somebody speaks | 18–22 dB below, and nothing in it that sings |
| The place itself (street, café) under speech | 20–25 dB below, never quite gone |
| One effect that tells something | as loud as the voice, once |

`cut.py film` does this from the paper edit: every `누구` to the same level (13 dB apart became less than 1), music from the row `전체` 8 dB below and 20 dB below while somebody speaks, back up only in gaps of more than a second and a half. For a film cut elsewhere, voice and music as two files:

```bash
ffmpeg -v error -y -i voice.wav -stream_loop -1 -i music.mp3 -filter_complex "[0:a]loudnorm=I=-16:TP=-2:LRA=7,aresample=48000,asplit[v][key];[1:a]loudnorm=I=-24:TP=-3,aresample=48000[m];[m][key]sidechaincompress=threshold=0.015:ratio=6:attack=80:release=900[low];[v][low]amix=inputs=2:duration=first:normalize=0" mix.wav
```

**Room tone.** Every place has its own silence. Between two lines, under a photo or a title, digital silence sounds like a fault. `cut.py` fills cards with the quietest second of the recording. By hand: find a second without words (`silencedetect=n=-38dB:d=0.8`), then

```bash
ffmpeg -v error -y -ss 41.2 -t 0.8 -i raw/cam-a.mp4 -vn -af "asplit[a][b];[b]areverse[r];[a][r]concat=n=2:v=0:a=1,aloop=loop=30:size=76800" -ar 48000 -t 20 sound/room.wav
```

and lay it under the whole scene. **Over a cut:** let the voice run half a second into the next picture, or start the next sound before its picture. Hard cuts in sound get a fade of 10–20 ms, or they click.

## 4. How loud at the end

| Where it is shown | Loudness | Peak |
|---|---|---|
| YouTube, Shorts, Reels, TikTok, web page | −14 LUFS | −1 to −1.5 dBTP |
| Podcast, course platform, in-house training | −16 | −1.5 |
| Film played in a hall or shop | −18 to −20, tried on the spot | −2 |
| Korean television | −24 LKFS, ±2 | the station's delivery sheet |

`cut.py film … --lufs -16`. For any other finished film, picture untouched:

```bash
L=$(ffmpeg -hide_banner -nostats -i film.mp4 -vn -af ebur128 -f null - 2>&1 | awk '/^ *I:/{v=$2} END{print v}')
ffmpeg -v error -y -i film.mp4 -map 0:v -map 0:a -c:v copy -af "volume=$(awk -v l="$L" 'BEGIN{print -14-l}')dB,alimiter=limit=0.84:level=0" -c:a aac -b:a 192k film-loud.mp4
ffmpeg -hide_banner -nostats -i film-loud.mp4 -vn -af ebur128=peak=true -f null - 2>&1 | grep -E "^ +(I|LRA|Peak):"
```

One gain for the whole film keeps the breathing between loud and soft. LRA is 3–8 for speech; over 12 the quiet lines are lost on a phone: even out the voices first.

## Last check by reading

Let `cut.py words` hear the finished film. What the recogniser no longer understands under the music, a viewer on a bus will not either.
