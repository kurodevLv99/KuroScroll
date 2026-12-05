import os
from PIL import Image, ImageDraw

size = 512
img = Image.new("RGBA", (size, size), (9, 9, 13, 255))
draw = ImageDraw.Draw(img)

# رسم إطار متوهج بألوان الـ RGB
draw.rounded_rectangle([20, 20, size-20, size-20], radius=100, outline=(255, 0, 85, 255), width=16)
draw.rounded_rectangle([38, 38, size-38, size-38], radius=85, outline=(0, 255, 204, 255), width=8)

# رسم حرف K هندسي نيوني في المنتصف
# العمود الأيسر
draw.polygon([(165, 130), (215, 130), (215, 382), (165, 382)], fill=(0, 255, 204, 255))
# الذراع العلوي
draw.polygon([(215, 255), (320, 130), (375, 130), (255, 265)], fill=(255, 0, 85, 255))
# الذراع السفلي
draw.polygon([(225, 245), (375, 382), (315, 382), (215, 280)], fill=(112, 0, 255, 255))

os.makedirs("assets", exist_ok=True)
img.save("icon.png")
img.save("assets/icon.png")
print("🎨 تم تصميم أيقونة KuroScroll RGB بنجاح!")
