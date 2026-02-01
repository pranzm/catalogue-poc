
from PIL import Image
try:
    Image.init()
    print("Extensions:", Image.EXTENSION)
    print("WMF support:", ".wmf" in Image.EXTENSION or "WMF" in Image.ID)
except Exception as e:
    print(e)
