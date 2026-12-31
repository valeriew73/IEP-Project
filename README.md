# The Land Remembers

**Jade Breath** visualizes typhoons over the western North Pacific and South China Sea. **Undertow** turns those same storm tracks into a synchronized electronic score. What happens when another storm arrives before the coast has recovered?

Watch the sea and land after a storm passes. Its light trail fades over the water while the brown marks on land persist. Listen for the independent pulses of approaching storms. When their lifetimes overlap, the sound grows rougher and the space between beats narrows.

[Run sound and visuals together](#run-sound-and-visuals-together) · [Scenes and controls](#scenes-and-controls) · [Export for OBS](#export-for-obs) · [File guide](#file-guide) · [Sonification](#sonification) · [Troubleshooting](#troubleshooting)

## Run sound and visuals together

**On Windows, run [play.py](play.py) once.** It builds the score, opens the animation window and starts both together. Starting a separate WAV player or a second animation window creates two independent clocks.

For a quick start from the project folder with Python and Tk installed, run these two commands.

```bash
python -m pip install -r requirements.txt
python play.py
```

The default run builds all 3 minutes 52 seconds of audio before the window appears. For a faster first test, use `python typhoon_music.py --scene 2 --play --labels` in place of the second command.

For a presentation on any platform, [render one MP4 with embedded sound](#export-for-obs). This is also the playback route for macOS and Linux, since the live audio player uses Windows `waveOut`.

### 1. Set up the project

Extract the entire archive or clone the repository. Open the folder containing `play.py` and `requirements.txt`. Use Python 3.10 or newer with Tk for the live window. Python 3.11 or 3.12 is a good starting point.

Run these commands **in a terminal** from that folder. Use your project's Python interpreter throughout.

```bash
python -m pip install -r requirements.txt
python -m tkinter
```

The second command opens a small test window. Close it before continuing. The dependencies are NumPy for numerical processing and synthesis, Pillow for image generation, and imageio-ffmpeg for video and audio encoding. Both storm datasets are embedded locally.

If PowerShell cannot find `python` and you installed Anaconda under your Windows user folder, use these commands for setup and playback.

```powershell
$python = "$env:USERPROFILE\anaconda3\python.exe"
& $python -m pip install -r requirements.txt
& $python play.py
```

### 2. Start a synchronized session

Choose **one** of the following methods.

**PyCharm on Windows**

1. Open the extracted project folder with **File → Open**. Choose the Python interpreter where you installed the dependencies.
2. Open `play.py`. For a short first run, set the three options at the top as shown below.
3. Right-click `play.py` and choose **Run 'play'**. Wait for the console to finish scoring. The window titled **Undertow | Jade Breath** starts the sound and visualization together.
4. Set `SCENE = 1` and run again for the full work.

```python
SCENE = 2
SHOW_LABELS = True
ADD_MAP_IMPACTS = False
```

The shipped defaults are scene 1, labels off and map impacts off. The default score draws its events from the CMA observations. Set `ADD_MAP_IMPACTS = True` to add a separate accent when the storm centre crosses onto the animation's land mask.

**Terminal on Windows**

Use the first command for the settings saved in `play.py`. The second command starts a 26-second labeled study without editing any files. Run them separately.

```bash
python play.py
```

```bash
python typhoon_music.py --scene 2 --play --labels
```

This repository contains source code and data. It does not ship a `ready/` audio cache or `.cmd` launchers. **“Building the score” is expected before the window appears.** The full sequence can take several minutes to synthesize. Each live run builds a temporary WAV unless a compatible cache is supplied separately.

### 3. Check synchronization

For an audible and visible timing check, try the following on Windows.

```bash
python typhoon_music.py --scene 2 --play --labels --coast
```

Scene 2 advances one historical day per playback second. Follow the **MERANTI** label and listen for these cues. Times start when playback begins, after synthesis.

| Playback time | What to watch and listen for |
|---|---|
| 1.25 s | Meranti reaches CMA grade 4. A brief dip in the surrounding sound makes room for a strike. |
| 1.75 s | Malakas enters the scene. Its developing voice overlaps Meranti's. |
| 3.50 s | Meranti reaches its recorded maximum of 75 m/s at 890 hPa on 13 September 2016 at 12:00 UTC. A heavy impact sounds while it is still offshore. |
| About 4.78 s | The centre reaches the simplified coastline. The visual flash has an additional audio accent when `--coast` is enabled. |

Press **Space** to pause, then **→** to move forward one second. The image updates while sound stays paused. Press **Space** again to hear the score resume from that position. A wind peak and a coastline crossing are separate events.

## Scenes and controls

Dates below are inclusive calendar dates in UTC. The code stores the following midnight as the exclusive end.

| Scene | Dates | Runtime | What to look for |
|---|---|---:|---|
| 1 | 1 Jan 2015 – 31 Dec 2025 | 3 min 52 s | The full archive, with compressed inactive gaps |
| 2 | 10 Sep – 5 Oct 2016 | 26 s | Meranti and Megi affect the same coast, with Malakas and Chaba also in view |
| 3 | 1–12 Sep 2024 | 20 s | Yagi travels across the Philippines, South China Sea and mainland coast |
| 4 | 3–21 Nov 2024 | 22 s | Yinxing, Toraji, Man-yi and Usagi overlap on 12 November |

| Key in the synchronized window | Action |
|---|---|
| Space | Pause or resume. At the end, replay from the beginning. |
| Left / Right | Seek by one playback second, including while paused |
| R | Restart the current scene with sound |
| H | Toggle storm names, observed grades, title and legend. The date stays visible. |
| F | Toggle fullscreen |
| Esc | Close the player |

To change scenes, close the synchronized window and relaunch with a new `SCENE` or `--scene` value. The number-key shortcuts belong to the silent players.

## Export for OBS

To test the entire export process, render the labeled 2016 study with map accents. Use a new directory name each time you specify `--out`.

```bash
python typhoon_music.py --scene 2 --video --labels --coast --out screening
```

Open `screening/Undertow_2_coast.mp4`. The folder also contains the master WAV and a CSV cue sheet. For the full work with the default data-only score and a clean view, run the following.

```bash
python typhoon_music.py --scene 1 --video
```

The first default export goes to `Undertow_1/Undertow_1.mp4`. If the directory already exists, the program chooses a numbered folder. Leave the terminal open until it prints `Video saved to`.

In **OBS Studio**, add the finished MP4 as one **Media Source**. Its audio is already embedded. Adding the WAV again will double the soundtrack. For a live demonstration, use **Window Capture** on **Undertow | Jade Breath** and capture the Python application's audio once. Check the OBS audio meter before recording.

### Other outputs

| Goal | Command |
|---|---|
| Master WAV and event CSV | `python typhoon_music.py --scene 2` |
| Master, event CSV and four stereo stems | `python typhoon_music.py --scene 2 --stems` |
| Reuse an existing matching silent film | `python typhoon_music.py --scene 1 --mux "silent_full.mp4"` |
| Render the current visuals alone | `python land_v2.py --scene 2 --clean --export silent_2.mp4` |
| Check track coverage and sample frames | `python land_v2.py --scene 1 --check` |
| Inspect the available options | `python typhoon_music.py --help` |

`--play`, `--video` and `--mux` are mutually exclusive. `--stems` adds files to an offline export. For `--mux`, use the same unedited Jade Breath scene, start time, frame rate and timeline. The program checks duration and frame count, but cannot detect every edit. It copies the video stream and replaces its audio with the new score.

## File guide

The repository preserves two implementations. The **synchronized** work uses the first group. The earlier **silent** study has its own data, clock, maps and settings.

### Synchronized artwork

| File | Responsibility |
|---|---|
| [play.py](play.py) | PyCharm entry point. Selects a scene, label visibility and optional map accents, then calls the joint player. |
| [land_v2.py](land_v2.py) | Builds the scene clock, interpolates tracks, generates terrain from embedded coastline geometry, draws particles and coast effects, and renders silent frames for export. |
| [cma_typhoons.py](cma_typhoons.py) | Embeds 6,469 records for 158 storms. Parses UTC observations into `TRACKS` and exposes helpers including `at()`, `starts_between()`, `frame()` and `trail()`. |
| [typhoon_music.py](typhoon_music.py) | Converts measurements into sound controls, synthesizes and mixes voices, writes WAVs and cue sheets, and combines audio with video. |
| [music_player.py](music_player.py) | Plays 16-bit stereo PCM on Windows, reads the device position, draws the corresponding frame and handles playback controls. |
| [score_cache.py](score_cache.py) | Optionally checks source and FLAC fingerprints, decodes a matching cached score and validates the WAV format and length. A cache miss falls back to synthesis. |
| [requirements.txt](requirements.txt) | Minimum package versions shared by the renderers and the score. |

### Earlier silent study

Run `python main.py 2` to explore the earlier coastal view. This version uses only storms that reached grade 6. Scene 1 advances at 12 historical days per second, including calm periods, and lasts about 5 minutes 35 seconds. Its timeline is incompatible with the Undertow audio.

| File | Responsibility |
|---|---|
| [main.py](main.py) | Opens the original Tk player, advances its clock and handles scene switching with keys 1–4. |
| [settings.py](settings.py) | Defines the earlier scene dates, days per second, geographic bounds, particle count and recovery settings. |
| [art.py](art.py) | Composites the background, impact field, storm trails, rotating cloud textures and time display. Its `Scene.frame()` takes historical days, whereas `land_v2.Scene.frame()` takes playback seconds. |
| [impact.py](impact.py) | Samples contacts on the land mask at winds of at least 15 m/s. A wave spreads over four historical days, and marks have a 240-day half-life. |
| [cma_super_typhoons_2015_2025.py](cma_super_typhoons_2015_2025.py) | Embeds 3,409 records for 75 storms that reached CMA grade 6, including their weaker stages. |
| [terrain.py](terrain.py) | Projects coastline polygons and generates the two textured maps and their masks. Running it rewrites all four PNGs. |
| [coasts.json](coasts.json) | Eighteen geographic polygon rings used by the earlier terrain generator. |
| [coast.png](coast.png) and [coast_mask.png](coast_mask.png) | Regional background and grayscale land mask for scenes 2 and 3. |
| [pacific.png](pacific.png) and [pacific_mask.png](pacific_mask.png) | Wide Pacific background and grayscale land mask for scenes 1 and 4. |

All four PNGs are 1280 × 720. The synchronized renderer builds its own terrain. Changes to these images or `settings.py` affect the earlier study only.

## How the picture and score stay together

1. **Read and split the tracks.** `land_v2.split_tracks()` keeps tropical stages 1–6. A grade 0 or 9 breaks a segment so the program does not draw a connecting path through an excluded stage. The 158 storm IDs produce 159 continuous segments because Dora (2023) has a break.
2. **Build a shared timeline.** `Clock` merges overlapping active intervals. In scene 1 every active interval advances at the same rate. The program shortens empty gaps, usually to at most 0.18 seconds, with longer allowances at the beginning and end. A `>>` beside the date flags a long skip. Scenes 2–4 each use a constant rate throughout.
3. **Calculate the storm state.** `Clock.at(seconds)` maps film time to historical days. `Clock.when(day)` maps a historical date back to film time. `Track` preserves observation times and uses shape-preserving cubic interpolation for the visual position, wind and continuous strength. The integer grade label holds the last observation. The sound code samples position and pressure linearly at the same historical times.
4. **Build the synchronized score.** `compose()` gives each segment its own voice. Each starts at the audio sample corresponding to its scene start. The same film time can contain several voices. Closely spaced storms also leave overlapping tails.
5. **Play or export.** The live window targets about 30 redraws per second. `WaveClock` reads the Windows audio device position on every draw, with a small rendering-delay estimate. A slow frame can be skipped without shifting all later frames. Offline export uses 48 fps and 48,000 stereo audio frames per second, exactly **1,000 audio frames per video frame**.

### How to read the image

The camera stays fixed. The map compresses horizontal distances east of 135° E to keep the Asian coastline prominent. Each storm starts as dispersed particles that gather into rotating bands. Stronger storms have larger, warmer spirals and a more distinct eye. Seeded particle motion makes revisiting the same instant repeatable.

The sea and land keep different kinds of memory. A track leaves a luminous wake for up to **17 historical days**. A storm centre crossing the land mask starts an expanding ripple. The earliest impact from a given storm counts once per land pixel. Different storms can darken that pixel again. The brown field loses half its intensity every **210 historical days**. Each study rebuilds its own history from its start date.

## Sonification

Sonification means mapping measurements to audible properties. In Undertow, the listener can distinguish the strength of an individual system from the number of systems active at once. A deepening bass follows falling pressure. Several storms create separate pulses, extra rattles and beating between nearby tones.

### From each CMA field to the score

| Field | How the program uses it | What you hear or see |
|---|---|---|
| `storm_id` | Groups observations and links each visible track to its data. Also seeds the visual particles. | The same storm keeps a consistent visual identity and can be traced through the cue sheet. |
| `name` | Supplies the on-screen label and CSV name. | Identifies the storm. It has no direct musical parameter. |
| `time_utc` | Sets event order, overlap, duration and historical intervals. The first timestamp contributes to the synthesis seed. | Entries, changes and exits align with the animated date. |
| `lat` | Controls north–south position and contributes 0.184 semitones per degree to a pitch calculation. | The sustained voice tends to rise as the storm moves north. |
| `lon` | Controls east–west position and stereo pan around 129° E. Initial longitude also sets a pitch offset and timbre. | A westward-moving storm shifts toward the left speaker. Bass stays nearer the centre. |
| `wind_ms` | Scales wind speed from 13 to 75 m/s. Drives bass level, distortion, pulse rate, grain activity and impact strength. | Stronger wind makes a voice fuller and more abrasive. Its first tropical maximum triggers a heavy accent. |
| `pressure_hpa` | Converts central pressure from 1,008 down to 890 hPa into increasing depth. | The bass fundamental falls from roughly 65 to 35 Hz. Impact pitch also falls. |
| `grade` | Uses the observed integer for threshold events and a smoothed value for continuous changes. | Strength changes the cloud colour, radius, rotation, saturation and percussion. Crossing upward into grade 4 triggers a strike. |
| `stage` | Text equivalent of the numeric grade. | Describes a stage without adding a second musical trigger. |
| `peak_grade` | Describes the highest grade the storm reached over its lifetime. | Determines the archive's selection criterion. The sounding intensity still follows the current observations. |
| `international_id`, `china_id`, `end_code`, `source_line` | Preserve identification, termination and source metadata. | No direct sound mapping. |

The CMA stage codes used here are 1 tropical depression, 2 tropical storm, 3 severe tropical storm, 4 typhoon, 5 severe typhoon and 6 super typhoon. The renderer excludes 0 (weak or unknown) and 9 (extratropical). These are CMA codes, separate from the Saffir–Simpson categories.

### Derived controls and musical events

- **Travel speed** comes from the great-circle distance between consecutive observations divided by elapsed historical hours. This is the speed of the centre in km/h. Wind speed describes the circulation in m/s. Either can change independently.
- **Intensification** uses the positive change in wind over the preceding 24 historical hours. A rapid increase brings the second heartbeat closer to the first and raises the strained upper tone.
- **Overlap** uses a smoothed count of other active segments. More voices produce faster pulses, denser grains and stronger interference between oscillators. The score adds no year-by-year increase in volume or tempo.
- **Peak and contact cues** briefly lower the surrounding mix before an impact. The peak is the first occurrence of the highest tropical wind in the complete track. A clip does not invent a new peak at its boundary. Optional coast cues use the same map contacts that generate the visual effects.
- **Dissipation** stops new pulses and lets existing sound decay. The continuous cloud tail follows historical time with a 17-day limit and a 2.65-second playback envelope. Short reflections can remain after the centre disappears.

For a reproducible example, `controls()` and `voice()` calculate the following values. `clip` limits a number to the range 0–1. `overlap` counts other active segments with softened edges.

```text
wind  = clip((wind_ms - 13) / 62)
depth = clip((1008 - pressure_hpa) / 118)
pace  = clip(speed_kmh / 52)
rise  = clip((wind_ms - wind_24_hours_earlier) / 29)

bass_hz = 65.4064 × (1 - 0.47 × depth)
pulse_hz = 0.86 + 1.24 × pace + 0.84 × wind + 0.63 × rise + 0.36 × min(overlap, 2)
```

At Meranti's 890 hPa observation in scene 2, `depth` reaches 1 and the bass fundamental is about 34.7 Hz. The upper harmonics help that pressure change remain audible on small speakers.

### Mixing and cue sheets

| Stem | Sound | Main settings in `typhoon_music.py` |
|---|---|---|
| `cloud` | Pressure bass and sustained, detuned tones | `LOW`, `CLOUD` |
| `pulse` | Independent double beats | `PULSE` |
| `grains` | Wind, strained wire tones and short metallic bursts | `AIR` |
| `impact` | Grade crossings, peak winds and optional map contacts | `IMPACT` |

The four stereo stems share a start time. Use them together in an audio editor, or use the finished master alone. The master applies `DRIVE` and a soft limiter after summing the stems. `PAN_WIDTH` adjusts stereo separation and `MEMORY_DAYS` adjusts the historical decay limit.

The CSV pairs `seconds` in the film with `utc` in the archive. Each row also contains the storm ID, name, event, grade, wind, pressure, location and travel speed. An `entry` or `exit` can be a scene boundary. A storm can cross grade 4 several times. The event list is a production guide rather than a count of distinct storms.

## Troubleshooting

| Symptom | What to check |
|---|---|
| Animation without music | Run `play.py` or use `--play` on Windows. Both `main.py` and `land_v2.py` open silent visualizations on their own. |
| Files appeared but no player opened | `python typhoon_music.py --scene 2` exports audio. Add `--play` for the joint player or `--video` for a finished movie. |
| No window yet | Watch the scoring messages in the terminal. Try scene 2 first. Without the optional cache, playback synthesizes the score each time. |
| Missing `numpy`, `PIL` or `imageio_ffmpeg` | Reinstall `requirements.txt` with the interpreter selected in PyCharm. Pillow supplies `PIL`. |
| Tk or audio device error | Run `python -m tkinter` to check Tk. Select a working Windows audio output. For systems without a compatible live device, use `--video`. |
| Video appears uneven on a busy computer | Use the offline MP4 for presentation. Live playback prioritizes synchronization over drawing every frame. |
| FFmpeg or output error | Confirm that `imageio-ffmpeg` can find its executable and choose an unused `--out` directory. |
| Packaging fails with `--zip` | The older packaging function expects Windows launchers and `README.txt` absent from this repository. Archive the project folder directly. |

## Data credits and interpretation

The two data modules credit the [China Meteorological Administration tropical cyclone best-track archive](https://tcdata.typhoon.org.cn/) and cite Ying et al. (2014) and Lu et al. (2021). The land geometry derives from Natural Earth's public-domain 1:110m land data via [world-atlas v2](https://cdn.jsdelivr.net/npm/world-atlas@2/land-110m.json).

The main archive covers **11 calendar years** and selects storms that reached at least CMA grade 4, including storms that never made landfall in China. It retains weaker stages of those systems. The artwork explores the pressure of successive storms and the time available for recovery. The selected records and compressed gaps cannot establish a long-term trend in typhoon frequency.

Cloud size, flame-like ripples, sound intensity and recovery times are artistic choices. The land mask approximates coastal contact. Brown areas represent accumulated visual memory and should not be read as measured ecological damage, fires, economic losses or official landfall reports.

