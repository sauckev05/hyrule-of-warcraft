"""The horse in the prize box of the Championship page: prize_picture.py <picture of render_steed_model.py stand, 60%> <card_steed.tga>.
Made with the game's own model, so the picture stays on the PC and never goes into the repo."""
import sys
from PIL import Image
i = Image.open(sys.argv[1]).convert('RGB').crop((60, 110, 516, 408)).resize((256, 167), Image.LANCZOS)
o = Image.new('RGBA', (256, 256), (0, 0, 0, 255)); o.paste(i, (0, 0)); o.save(sys.argv[2])
