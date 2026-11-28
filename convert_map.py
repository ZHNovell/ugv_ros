from PIL import Image
im = Image.open("/ws/install/ugv_nav/share/ugv_nav/maps/map.pgm")
im.save("/ws/install/ugv_nav/share/ugv_nav/maps/map.png")
print("converted", im.size, im.mode)
