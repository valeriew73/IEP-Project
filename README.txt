JADE BREATH   /   THE LAND REMEMBERS
Python sonification for the 2015-2025 CMA animation

START ON WINDOWS
Extract the ZIP first. The score uses the same Python packages as Jade Breath.
Do not double-click cma_typhoons.py or land_v2.py for the sound version.
Double-click one of the following files.

Play.cmd     Live preview with sound using the Windows audio device.
Music.cmd    Stereo master WAV, four aligned stems and a CSV cue sheet.
Export.cmd   Render the full chosen animation with audio, WAV and cue sheet.

First choose a scene. Then select 1 for CMA measurements only (recommended),
or 2 for the same score plus map-derived impacts. The console stays open as
it builds the audio. The full timeline may take a few minutes to synthesize.
New renders can take longer. Outputs go to a fresh subfolder in this directory.
Existing renders are not overwritten.

1    2015-2025 full history                  232 s
2    Meranti, Malakas, Megi and Chaba         26 s
3    September 2024, including Yagi            20 s
4    Four simultaneous storms in November     22 s

The live player uses the sound device as its clock. Space pauses or resumes,
R restarts, Left/Right seek one second, H toggles labels, F toggles fullscreen,
Esc exits. Relaunch to change scenes. If the computer skips visual frames,
use Export.cmd and open the resulting MP4 as a Media Source in OBS.
The embedded audio is already synchronized. Do not add the WAV a second time.

PROJECT FILES
typhoon_music.py    All composition, sonification, cue and export logic
music_player.py     Live Windows WAV clock and Tk preview
land_v2.py          Original Jade Breath visual code and clock. Silent on its own.
cma_typhoons.py     Original included CMA data and references
cues/               Reference cue sheets for scenes 1 and 2, data-only setting

SETUP AND MANUAL COMMANDS
Use Python 3.10+ with Tk. Windows launchers prefer Anaconda in the user folder.
If needed, open PowerShell inside the extracted project folder and run
& "$env:USERPROFILE\anaconda3\python.exe" -m pip install -r requirements.txt

In a terminal with your Python environment active, try
python typhoon_music.py --scene 2 --play
python typhoon_music.py --scene 1 --stems
python typhoon_music.py --scene 2 --video
python typhoon_music.py --scene 4 --coast --video --labels
python typhoon_music.py --scene 1 --mux "my_silent_film.mp4"
python typhoon_music.py --scene 3 --out "my_new_directory"

Use --mux to add music to an existing silent Jade Breath export without
re-encoding the images. It requires the matching 48 fps sequence with the
same start, length and timeline. It cannot detect cuts or speed changes.
Without --play or --video or --mux the script just writes WAV and CSV files.
--stems adds four aligned stereo WAV files to an export. The cloud stem
contains bass, sustained tones and wind. Pulse, grains and impact are separate.
These are pre-master tracks. The master applies DRIVE and a soft limiter.
Use either the master or the stems in your project. WAV is 48 kHz stereo PCM.
Audio rendering and MP4 export are cross-platform. --play is Windows only.

HOW TO LISTEN AND EDIT
Audio begins at the first frame. Quiet passages at the start of scene 1 are
intentional. Use elapsed seconds in the CSV to align events in a DAW. Each
video frame spans exactly 1,000 audio samples. Entry/exit cues are boundaries
of visible segments, including clips that start or stop mid-storm.
The 158 distinct storms in the supplied data reached at least CMA grade 4.
The visuals and sound include their tropical stages from grade 1 to 6.
There are 159 continuous segments in the full sequence. A storm can cross the
grade 4 threshold more than once. Peak wind uses the first tropical observation
at the maximum recorded wind, with no extra peak invented at a clip boundary.

A single set of rules is used across the archive. The timeline compresses
inactive gaps exactly as in the film. Track speed is measured using historical
time. Multiple storms have independent pulses and voices. No external audio,
year-based crescendo, prewritten tune or fixed background loop is used.
The synthesis settings and pitch scale are artistic choices.

- Wind, grade and changes in wind drive brightness, dynamics and grain density.
- Falling central pressure lowers the bass. Latitude selects pitches in a
  D-based scale. Longitude pans voices and sets part of their timbre.
- Great-circle translation speed and intensity shape the pulse rate.
- Grade 4 crossings and peak winds trigger percussive accents.
- Residual tones fade with historical time and a listening-time cap.
- --coast adds the visual map's approximate contact events, not official
  landfall reports. It is off by default.

To change the mix, adjust AIR, CLOUD, LOW, PULSE and IMPACT at the top of
typhoon_music.py, then render again. Reduce one value to 0.6 to soften that
layer. To change motion, adjust PAN_WIDTH. Keep SR at 48000. The .cmd files
generate fresh music on each run, so edits will be audible.

The soundtrack expresses the selected observations. A dense passage represents
overlapping storms in this archive. It does not establish a climate trend.
Data credits are in cma_typhoons.py. The original map uses Natural Earth
1:110m land from world-atlas v2. Size, glow and scars are artistic effects.
