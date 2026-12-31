"""Run this file in PyCharm on Windows. No command line arguments needed."""
from pathlib import Path
import os

# 1 full archive, 2 September 2016, 3 Yagi, 4 November 2024
SCENE = 1
SHOW_LABELS = False                 # H toggles storm names and grades
ADD_MAP_IMPACTS = False             # True adds the visual shoreline as a data source

if __name__ == '__main__':
    os.chdir(Path(__file__).resolve().parent)
    from music_player import play
    from land_v2 import Scene
    play(Scene(str(SCENE)), ADD_MAP_IMPACTS, SHOW_LABELS)

