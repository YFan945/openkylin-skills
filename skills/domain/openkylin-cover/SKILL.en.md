# openKylin Official Account Cover Generation Skill

## Skill Description
Generate brand-compliant cover images for openKylin WeChat official account articles, supporting themes such as security advisories, version releases, and event promotions.

## Use Cases
- Generate cover images for openKylin WeChat official account articles
- Security vulnerability advisory covers (red alert style)
- Version release covers (blue tech style)
- Event promotion covers (vibrant contrasting-color style)
- Community news covers

## Cover Design Specifications

### Basic Specifications
| Parameter | Specification |
|------|------|
| Size | 1200 × 523 pixels (21:9 ratio) |
| Format | JPG (quality ≥ 95) |
| File size | ≤ 500KB (recommended) |

### Brand Specifications
| Element | Specification |
|------|------|
| Logo | Official openKylin logo (openkylin_logo1_01.png) |
| Logo position | Top-left corner, 22px padding |
| Logo height | 36px (proportionally scaled) |
| Logo source | https://www.openkylin.top/public/images/openkylin/openkylin_logo1_01.png |

### Style Specifications
- **Overall style**: minimalist tech style, low-saturation light gray-white background, matte texture
- **Background color**: RGB(222, 226, 230) as the reference base color
- **Central visual**: tech elements in 3D isometric perspective (chosen according to the theme)
- **Color principles**: cool gray + blue as the main palette, orange-red as the alert color, restrained and professional overall

### Copy Specifications
| Element | Specification |
|------|------|
| Position | White banner at the bottom, centered |
| Font | NotoSansCJK-Bold |
| Font size | 36-38px |
| Security copy color | Red RGB(210, 40, 30) |
| Regular copy color | Blue RGB(0, 82, 155) |
| Spacing below text | ≥ 35px |
| Spacing above the banner | ≥ 14px |

### Theme Visual Element Reference
| Theme Type | Central Visual Elements | Main Palette |
|----------|-------------|--------|
| Security advisory | Cracked shield padlock + warning light | Cool gray + red alert |
| Version release | Chips/circuits/upgrade arrows | Cool gray + blue |
| Event promotion | Keycaps/pixel elements/decorations | Cool gray + vibrant contrast |
| Community news | Open-source symbols/collaboration elements | Cool gray + blue/green |

## Execution Flow

### 1. Determine the Theme and Copy
Confirm the cover theme type and the bottom banner copy with the user.

### 2. Generate the Base Image
Use an AI image generation tool to generate a base image with a 1200×523 aspect ratio:
- **Key requirement**: the base image must not contain any text or logo
- The prompt must include the visual elements matching the theme
- The style description must include "minimalist tech style, light gray-white background, matte texture"

### 3. Crop to the Exact Dimensions
AI-generated images are usually not exactly 1200×523, so crop with PIL:
```python
from PIL import Image
img = Image.open('底图.jpg')
w, h = img.size
target_ratio = 1200/523
current_ratio = w/h
if current_ratio > target_ratio:
    new_w = int(h * target_ratio)
    left = (w - new_w) // 2
    img = img.crop((left, 0, left + new_w, h))
else:
    new_h = int(w / target_ratio)
    top = (h - new_h) // 2
    img = img.crop((0, top, w, top + new_h))
img = img.resize((1200, 523), Image.LANCZOS)
```

### 4. Composite the Logo and Copy
Composite with PIL in the following order:

#### 4a. Cover Noise in the Logo Area
The AI-generated base image may produce stray marks such as dimension annotations in the top-left corner; cover them with the background color:
```python
draw = ImageDraw.Draw(img)
bg_color = (222, 226, 230)
draw.rectangle([0, 0, 370, 80], fill=bg_color)
```

#### 4b. Paste the Logo
```python
logo = Image.open('openkylin_logo.png').convert('RGBA')
logo_w, logo_h = logo.size
scale = 36 / logo_h
new_logo_w = int(logo_w * scale)
logo_resized = logo.resize((new_logo_w, 36), Image.LANCZOS)
img.paste(logo_resized, (22, 22), logo_resized)
```

#### 4c. Scan and Clean Noise Around the Logo Area
Small black dots may appear below the logo; scan and remove them:
```python
for x in range(0, 370):
    for y in range(0, 80):
        r, g, b = img.getpixel((x, y))[:3]
        if 22 <= x <= 22 + new_logo_w and 22 <= y <= 22 + 36:
            continue  # Skip the logo area
        if r < 80 and g < 80 and b < 80:
            img.putpixel((x, y), bg_color)
```

#### 4d. Add the Bottom Copy
```python
font = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 38)
text = "用户指定的文案"
bbox = draw.textbbox((0, 0), text, font=font)
text_w = bbox[2] - bbox[0]
text_h = bbox[3] - bbox[1]
text_x = (1200 - text_w) // 2
text_y = 523 - text_h - 35

# White banner
draw.rectangle([0, text_y - 14, 1200, 523], fill=(255, 255, 255, 220))
# Text shadow
draw.text((text_x + 2, text_y + 2), text, fill=(0, 0, 0, 60), font=font)
# Main text
color = (210, 40, 30)  # Red (security) or (0, 82, 155) (blue, regular)
draw.text((text_x, text_y), text, fill=color, font=font)
```

### 5. Save the Output
```python
img.save('封面.jpg', quality=95)
```

## Configuration Parameters

| Parameter | Default | Description |
|------|--------|------|
| Cover width | 1200 | Pixels |
| Cover height | 523 | Pixels |
| Logo padding | 22 | Pixels |
| Logo height | 36 | Pixels |
| Copy font size | 38 | px |
| Security copy color | (210, 40, 30) | Red |
| Regular copy color | (0, 82, 155) | Blue |
| Background reference color | (222, 226, 230) | Light gray |
| Noise detection threshold | 80 | RGB channels below this value are treated as noise |

For detailed configuration, see [config.json](config.json)

## Dependent Skills
- `image_generate`: AI image generation tool, used to generate the base image

## Outputs
1. **Cover image**: a 1200×523-pixel JPG file

## Notes
1. The prompt for the AI-generated base image must explicitly require "no text or logo of any kind"
2. The top-left area is reserved for the logo; any AI-generated annotations/stray marks must be covered
3. Small black dots may appear below the logo and must be scanned and removed
4. Leave enough room in the bottom copy area so the text displays fully without truncation
5. Do not use wording related to "国产" (domestically produced) on the cover
6. Keep the overall cover mood professional and restrained; security covers may convey a sense of urgency but must not be alarmist

## FAQ

### Q: The AI-generated image has dimension annotations in the top-left corner. What should I do?
A: Cover the entire logo area (0,0 to 370,80) with the background color, then paste the logo again. This is a common issue with AI image generation.

### Q: Small black dots appear below the logo?
A: Scan all pixels near the logo area and replace any pixel whose RGB values are all below 80 with the background color. This is an edge rendering artifact of PNG compositing.

### Q: The bottom copy is not fully displayed?
A: Make sure the text y-coordinate calculation leaves enough bottom spacing (at least 35px), and that the white banner starts 14px above the text.

### Q: How to choose the copy color?
A: Use red RGB(210,40,30) for security/alert copy, and blue RGB(0,82,155) for regular/release copy.
