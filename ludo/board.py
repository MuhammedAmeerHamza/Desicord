"""Pillow-based board snapshot renderer for Desicord Ludo."""
from __future__ import annotations
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
from .game import LudoGame, START_OFFSETS, FINISH

PALETTE = {
    "Red": (220, 65, 65), "Green": (48, 166, 99),
    "Yellow": (232, 190, 54), "Blue": (65, 125, 220),
}
def render_board(game: LudoGame) -> BytesIO:
    size = 900
    image = Image.new("RGB", (size, size), (247, 248, 250))
    draw = ImageDraw.Draw(image)
    try:
        title_font = ImageFont.truetype("DejaVuSans-Bold.ttf", 34)
        font = ImageFont.truetype("DejaVuSans.ttf", 20)
        small = ImageFont.truetype("DejaVuSans.ttf", 15)
    except OSError:
        title_font = font = small = ImageFont.load_default()
    draw.text((size//2, 28), "DESICORD LUDO", fill=(28, 36, 48), font=title_font, anchor="mt")
    # Four home yards and a clear central track illustration.
    boxes = [(55,105,385,385),(515,105,845,385),(55,515,385,795),(515,515,845,795)]
    player_boxes = [boxes[0], boxes[1], boxes[3], boxes[2]]
    for i, player in enumerate(game.players):
        x1,y1,x2,y2 = player_boxes[i]
        color = PALETTE[player.color]
        draw.rounded_rectangle((x1,y1,x2,y2), radius=28, fill=tuple(int(c*.22+255*.78) for c in color), outline=color, width=7)
        draw.text((x1+18,y1+15), f"{player.color} • {player.name[:18]}", fill=(35,40,48), font=font)
        for t, progress in enumerate(player.tokens):
            cx=x1+85+(t%2)*145; cy=y1+105+(t//2)*105
            draw.ellipse((cx-30,cy-30,cx+30,cy+30), fill=color, outline=(255,255,255), width=5)
            label = "HOME" if progress == FINISH else ("YARD" if progress == -1 else str(progress))
            draw.text((cx,cy+42), f"{t+1}: {label}", fill=(35,40,48), font=small, anchor="mt")
    # Centre panel reports the active turn, roll and match status.
    draw.rounded_rectangle((330,360,570,540), radius=24, fill=(255,255,255), outline=(65,75,90), width=4)
    if game.winner is not None:
        status = f"WINNER: {game.players[game.winner].name}"
    else:
        status = f"TURN: {game.players[game.current].name}"
    draw.text((450,405), status, fill=(28,36,48), font=font, anchor="mm")
    draw.text((450,455), f"DICE: {game.last_roll if game.last_roll is not None else '—'}", fill=(28,36,48), font=title_font, anchor="mm")
    draw.text((450,505), f"{len(game.players)} PLAYERS", fill=(90,98,110), font=small, anchor="mm")
    output = BytesIO()
    image.save(output, format="PNG")
    output.seek(0)
    return output
