"""무대·발표 배경 (8초 반복): 천천히 흐르는 비단. Seamless loop background."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import Studio
import broadcast as bc
s = Studio('무대 배경', '16:9', seconds=8)
bc.silk(s, ('#0B1B4D', '#2F6BFF', '#9BE7FF'))
s.render()
