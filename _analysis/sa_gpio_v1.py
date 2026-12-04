
import json
objs = json.load(open("_analysis/sa_gpio_objs.json"))
gpio = [o for o in objs if o["vt"] == 0x02A58B3C]
print("gpio-class objects:", len(gpio))
sems = sorted({o["banks"][0] and 0 or 0 for o in gpio})
sems = sorted({o.get("sem") for o in gpio}) if all("sem" in o for o in gpio) else None
print("sem key present:", sems is not None)
