"""Writes phone/www/compat.css: margins in place of flex `gap` for engines without it (before Chrome 84).
Run again after changing a flex gap in buddy.css. icons.js puts "nogap" on <html> when it is needed."""
import os, re
WWW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "phone", "www")
css = re.sub(r"/\*.*?\*/", "", open(os.path.join(WWW, "buddy.css")).read(), flags=re.S)
rules, media = [], ""
for m in re.finditer(r"(@media[^{]+)\{|([^{}]+)\{([^{}]*)\}|\}", css):
    if m[1]: media = m[1].strip()
    elif m[2]: rules.append((media, m[2].strip(), m[3]))
    else: media = ""
grids = {s.strip() for _, sel, b in rules if "display: grid" in b for s in sel.split(",")}
column = {s.strip() for _, sel, b in rules if "flex-direction: column" in b for s in sel.split(",")}
column.add(".cp.air")
out = ["/* made by design/make_compat.py */", "html.nogap #strip > * { margin-bottom: 1.8vmin; }"]
for media, sel, body in rules:
    g = re.search(r"(?<![-\w])gap:\s*([^;]+)", body)
    if not g: continue
    for s in (x.strip() for x in sel.split(",")):
        if s in grids: continue
        if "flex-wrap: wrap" in body: rule = f"html.nogap {s} > * {{ margin: calc({g[1]} / 2); }}"
        else: rule = f"html.nogap {s} > * + * {{ margin-{'top' if s in column else 'left'}: {g[1]}; }}"
        out.append(f"{media} {{ {rule} }}" if media else rule)
open(os.path.join(WWW, "compat.css"), "w").write("\n".join(out) + "\n")
