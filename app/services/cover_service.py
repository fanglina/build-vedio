from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from app.config import get_config


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    config = get_config()
    if config.font_file:
        font_path = Path(config.font_file)
        if font_path.exists():
            return ImageFont.truetype(str(font_path), size=size)
    return ImageFont.load_default()


def _paper_texture(image: Image.Image) -> Image.Image:
    # Subtle texture using blur + noise-like dots
    overlay = Image.new("RGB", image.size, color=(255, 255, 255))
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=8))
    return Image.blend(image, overlay, alpha=0.06)


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_width: int) -> str:
    chars = list(text.strip())
    lines: list[str] = []
    current: list[str] = []
    for ch in chars:
        tentative = "".join(current + [ch])
        if draw.textlength(tentative, font=font) <= max_width:
            current.append(ch)
        else:
            if current:
                lines.append("".join(current))
            current = [ch]
    if current:
        lines.append("".join(current))

    # keep it compact
    return "\n".join(lines[:6])


def create_cover(book_name: str, cover_text: str, output_path: str | Path, template: str) -> None:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    if template == "healing":
        bg_color = "#F3E9DA"
        text_color = "#3A2E2A"
        accent = "#D86B3A"
    elif template == "bookish":
        bg_color = "#EFE3CC"  # warm paper
        text_color = "#3A2B22"  # ink
        accent = "#9B6A3C"  # coffee
    else:
        bg_color = "#111111"
        text_color = "#F5F5F5"
        accent = "#F4D06F"

    image = Image.new("RGB", (1080, 1920), color=bg_color)
    image = _paper_texture(image) if template == "bookish" else image
    draw = ImageDraw.Draw(image)

    title_font = _load_font(86 if template == "bookish" else 72)
    book_font = _load_font(34)
    small_font = _load_font(28)

    # accent line
    if template == "bookish":
        draw.rounded_rectangle((96, 260, 984, 268), radius=6, fill=accent)

    # main text
    wrapped = _wrap_text(draw, cover_text, title_font, max_width=820)
    draw.multiline_text(
        (120, 520 if template == "bookish" else 700),
        wrapped,
        fill=text_color,
        font=title_font,
        spacing=18,
        align="left",
    )

    # book tag
    tag_text = f"《{book_name}》"
    if template == "bookish":
        # small label like a bookmark
        draw.rounded_rectangle((120, 1550, 520, 1610), radius=18, outline=accent, width=3)
        draw.text((140, 1566), tag_text, fill=text_color, font=small_font)
    else:
        draw.text((120, 1520), f"推荐书籍：{book_name}", fill=text_color, font=book_font)

    image.save(path)
