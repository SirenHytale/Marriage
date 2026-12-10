"""Install the Marriage 2.4.0 Update 8 art into the mod (art paths only; the JSON that references them is the data
agent's). Run after the generators and after maExport (marriage_art_tools.js) wrote each .blockymodel, and after the
icon renders landed in <Kind>/_icons at 256 px (maWear with bg null).

  python gen order: HoneymoonBoat/gen_boat_textures.py, HoneymoonBoat/gen_valentine.py,
                    AisleRunner/gen_aisle_runner.py, Treats/gen_treats.py
  python install_update8_art.py

Icons are downsampled to 64 x 64 (LANCZOS) like every other ItemsGenerated icon in the workspace.
"""
import os, shutil
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
BB = os.path.dirname(HERE)
COMMON = os.path.normpath(os.path.join(BB, "..", "src", "main", "resources", "Common"))
COPY = [
    ("HoneymoonBoat/Textures/Marriage_HoneymoonBoat_Texture.png", "Items/Marriage/Vehicles/Marriage_HoneymoonBoat_Texture.png"),
    ("HoneymoonBoat/Textures/Marriage_HoneymoonBoat_Held_Texture.png", "Items/Marriage/Vehicles/Marriage_HoneymoonBoat_Held_Texture.png"),
    ("HoneymoonBoat/Marriage_HoneymoonBoat_Valentine.blockymodel", "Items/Marriage/Vehicles/Marriage_HoneymoonBoat_Valentine.blockymodel"),
    ("HoneymoonBoat/Textures/Marriage_HoneymoonBoat_Valentine_Texture.png", "Items/Marriage/Vehicles/Marriage_HoneymoonBoat_Valentine_Texture.png"),
    ("AisleRunner/Marriage_AisleRunner.blockymodel", "Blocks/Marriage/Marriage_AisleRunner.blockymodel"),
    ("AisleRunner/Textures/Marriage_AisleRunner_Texture.png", "Blocks/Marriage/Marriage_AisleRunner_Texture.png"),
    ("AisleRunner/Textures/Marriage_AisleRunner_Texture_2.png", "Blocks/Marriage/Marriage_AisleRunner_Texture_2.png"),
    ("AisleRunner/Textures/Marriage_AisleRunner_Texture_3.png", "Blocks/Marriage/Marriage_AisleRunner_Texture_3.png"),
    ("Treats/Marriage_HeartChocolates.blockymodel", "Items/Marriage/Treats/Marriage_HeartChocolates.blockymodel"),
    ("Treats/Textures/Marriage_HeartChocolates_Texture.png", "Items/Marriage/Treats/Marriage_HeartChocolates_Texture.png"),
    ("Treats/Marriage_RoseWine.blockymodel", "Items/Marriage/Treats/Marriage_RoseWine.blockymodel"),
    ("Treats/Textures/Marriage_RoseWine_Texture.png", "Items/Marriage/Treats/Marriage_RoseWine_Texture.png"),
]
ICONS = [
    ("HoneymoonBoat/_icons/boat_icon.png", "Marriage_HoneymoonBoat.png"),
    ("AisleRunner/_icons/runner_icon.png", "Marriage_AisleRunner.png"),
    ("Treats/_icons/Marriage_HeartChocolates_icon.png", "Marriage_HeartChocolates.png"),
    ("Treats/_icons/Marriage_RoseWine_icon.png", "Marriage_RoseWine.png"),
]
for src, dst in COPY:
    d = os.path.join(COMMON, dst)
    os.makedirs(os.path.dirname(d), exist_ok=True)
    shutil.copyfile(os.path.join(BB, src), d)
    if d.endswith(".png"):
        print("copied", dst, Image.open(d).size)
    else:
        print("copied", dst)
for src, name in ICONS:
    im = Image.open(os.path.join(BB, src)).convert("RGBA").resize((64, 64), Image.LANCZOS)
    out = os.path.join(COMMON, "Icons", "ItemsGenerated", name)
    im.save(out)
    print("icon", name, im.size, "bbox", im.getbbox())
