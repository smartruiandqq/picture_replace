import os
import random
from PIL import Image, ImageEnhance, ImageDraw, ImageFont, ImageFilter

INPUT_IMAGE = "/Users/smartrui/Downloads/WechatIMG1279.jpg"
OUTPUT_DIR = "outputoutput"
NUM_IMAGES = 5

STICKER_PATHS = [
    "/Users/smartrui/Downloads/333.png",
    "/Users/smartrui/Downloads/222.png",
    "/Users/smartrui/Downloads/111.png",
]
STICKER_POSITIONS = [
    (30, 40),   # heart.png 左上角偏内
    (500, 120), # star.png 偏右上
    (80, 820),  # logo.png 靠下
]

STICKER_MAX_RATIO = 0.12
STICKER_TREAT_WHITE_AS_TRANSPARENT = True
STICKER_BG_COLOR = (255, 255, 255)
STICKER_BG_TOLERANCE = 30

os.makedirs(OUTPUT_DIR, exist_ok=True)



def add_filter(img):
    """随机滤镜效果"""
    enhancers = [
        (ImageEnhance.Color, 0.8, 1.2),
        (ImageEnhance.Brightness, 0.9, 1.1),
        (ImageEnhance.Contrast, 0.85, 1.15),
    ]
    for enhancer, low, high in enhancers:
        factor = random.uniform(low, high)
        img = enhancer(img).enhance(factor)
    return img


def add_light_flare(img):
    """添加半透明光斑"""
    w, h = img.size
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    for _ in range(random.randint(1, 3)):
        radius = random.randint(int(w * 0.1), int(w * 0.3))
        x = random.randint(0, w)
        y = random.randint(0, h)
        color = (255, 255, 255, random.randint(20, 60))
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=color)

    return Image.alpha_composite(img.convert("RGBA"), overlay)


def make_white_transparent(img, bg=(255, 255, 255), tol=10):
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    r0, g0, b0 = bg
    data = img.getdata()
    new_data = []
    for r, g, b, a in data:
        if abs(r - r0) <= tol and abs(g - g0) <= tol and abs(b - b0) <= tol:
            new_data.append((r, g, b, 0))
        else:
            new_data.append((r, g, b, a))
    img.putdata(new_data)
    return img


def add_sticker(img, sticker_path, position=None, max_ratio=1.0):
    w, h = img.size
    try:
        sticker = Image.open(sticker_path).convert("RGBA")
    except:
        return img
    sw, sh = sticker.size

    # 缩放贴纸:基于max_ratio计算目标尺寸
    target_w = int(w * max_ratio)
    target_h = int(h * max_ratio)

    # 总是缩放到合适的贴纸大小(而不是只在过大时缩放)
    scale = min(target_w / sw, target_h / sh)
    new_size = (max(1, int(sw * scale)), max(1, int(sh * scale)))
    sticker = sticker.resize(new_size, Image.LANCZOS)
    sw, sh = sticker.size

    if position is None:
        x = random.randint(0, max(0, w - sw))
        y = random.randint(0, max(0, h - sh))
    else:
        x, y = position
        x = max(0, min(x, w - sw))
        y = max(0, min(y, h - sh))

    # 如果需要将白色背景转为透明
    if STICKER_TREAT_WHITE_AS_TRANSPARENT:
        sticker = make_white_transparent(sticker, STICKER_BG_COLOR, STICKER_BG_TOLERANCE)

    # 直接使用alpha通道作为mask来保持PNG透明度
    img_rgba = img.convert("RGBA")
    img_rgba.paste(sticker, (x, y), sticker)
    return img_rgba


def add_text(img):
    """添加低透明文字"""
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    text = random.choice(["NEW", "推荐", "HOT", "精选"])
    font_size = random.randint(30, 60)

    try:
        font = ImageFont.truetype("arial.ttf", font_size)
    except:
        font = ImageFont.load_default()

    w, h = img.size
    x = random.randint(0, w - 100)
    y = random.randint(0, h - 50)

    draw.text((x, y), text, font=font, fill=(255, 255, 255, random.randint(30, 80)))

    return Image.alpha_composite(img.convert("RGBA"), overlay)


def add_border(img):
    """添加边框"""
    border_size = random.randint(5, 20)
    color = tuple(random.randint(200, 255) for _ in range(3))
    new_img = Image.new("RGB", (img.width + 2 * border_size, img.height + 2 * border_size), color)
    if img.mode == "RGBA":
        new_img.paste(img, (border_size, border_size), img)
    else:
        new_img.paste(img, (border_size, border_size))
    return new_img


# 主流程
base_img = Image.open(INPUT_IMAGE).convert("RGB")

for i in range(NUM_IMAGES):
    img = base_img.copy()

    img = add_filter(img)
    img = add_light_flare(img)
    sticker_path = STICKER_PATHS[i % len(STICKER_PATHS)] if STICKER_PATHS else None
    position = STICKER_POSITIONS[i] if isinstance(STICKER_POSITIONS, list) and i < len(STICKER_POSITIONS) else None
    if sticker_path:
        img = add_sticker(img, sticker_path, position, STICKER_MAX_RATIO)
    img = add_text(img)
    # 保持RGBA模式以保留透明度
    img = add_border(img)
    # 最后转换为RGB用于JPEG保存
    img = img.convert("RGB")

    img.save(os.path.join(OUTPUT_DIR, f"variant_{i+1}.jpg"), quality=random.randint(85, 95))

print("完成，已生成 20 张图片。")
