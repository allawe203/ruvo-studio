import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
src, dst = sys.argv[1], sys.argv[2]
im = Image.open(src).convert("RGBA")
F = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
d = ImageDraw.Draw(im)
# soft dark plate behind the text for contrast
plate = Image.new("RGBA", im.size, (0, 0, 0, 0)); pd = ImageDraw.Draw(plate)
pd.rounded_rectangle((1330, 560, 2030, 880), 60, fill=(27, 31, 51, 150))
im.alpha_composite(plate.filter(ImageFilter.GaussianBlur(18)))
d = ImageDraw.Draw(im)
big = ImageFont.truetype(F, 230); sm = ImageFont.truetype(F, 64)
def outlined(xy, txt, font, fill, stroke):
    d.text(xy, txt, font=font, fill=fill, stroke_width=stroke, stroke_fill=(27, 31, 51))
outlined((1385, 560), "RUVO", big, (255, 255, 255), 14)
outlined((1395, 800), "WHAT IF STORIES", sm, (255, 201, 60), 8)
im.convert("RGB").save(dst)
print("ok", dst)
