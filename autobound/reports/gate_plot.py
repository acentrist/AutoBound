"""Static, data-only chart of the selected Stage 1 gatekeepers."""
from html import escape
from math import ceil

from autobound.core.records import require

INK, FAINT, LINE = "#142f40", "#516575", "#d8dfdf"
TEAL, BLUE, RUST = "#00756d", "#4b58a4", "#b34b2d"


def share(v):
    """Avoid rounding partial credit into a claim of complete attribution."""
    if 0.99995 <= v < 1:
        return f"{v:.3%}" if v<0.999995 else ">99.999%"
    return f"{v:.2%}"


def svg(gates):
    require(len(gates)>1 and all(b["wave"]>a["wave"] for a,b in zip(gates,gates[1:])),
            "Gate waves must increase")
    first,last = gates[0]["wave"], gates[-1]["wave"]
    complete = [g for g in gates if g.get("fraction") is not None]
    require(complete and complete[-1] == gates[-1], "Final damage observation is missing")
    cross = next((g["wave"] for g in complete if min(g["fraction"],g["followers_to_hp"])>.5),None)
    h = gates[-1]
    left,right = 98,892
    doc = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 808" width="1120" height="808" '
           'role="img" aria-labelledby="title desc">',
           '<title id="title">Stage 1 gatekeepers and follower damage</title>',
           f'<desc id="desc">W{first} to W{last}. At W{last}, recorded follower damage reached '
           f'{escape(share(h["followers_to_hp"]))} of maximum boss HP. The encounter took {h["duration"]:.1f} '
           f'battle seconds and {h["wall"]:.1f} wall seconds.</desc>',
           '<rect width="1120" height="808" fill="#fbfcfa"/>',
           '<g font-family="Segoe UI,Arial,sans-serif">']
    def text(x,y,value,sz=15,color=INK,bold=False,anchor="start"):
        doc.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{sz}" fill="{color}" '
                   f'font-weight="{700 if bold else 400}" text-anchor="{anchor}">{escape(str(value))}</text>')
    def line(x,y,x2,y2,color=LINE,w=1,dash=""):
        doc.append(f'<path d="M{x:.2f} {y:.2f}L{x2:.2f} {y2:.2f}" stroke="{color}" stroke-width="{w}" '
                   + (f'stroke-dasharray="{dash}" ' if dash else '') + '/>')
    def x(w):
        return left+(right-left)*(w-first)/(last-first)
    def panel(top, high, step, unit):
        def y(v):
            return top+175*(1-v/high)
        for v in range(0,high+1,step):
            text(left-16,y(v)+5,f"{v}{unit}",14,FAINT,anchor="end")
            line(left,y(v),right,y(v),FAINT if v==0 else LINE)
        spacing = 100
        while spacing * (right-left) / (last-first) < 68:
            spacing *= 2
        for g in gates:
            w = g["wave"]
            if w in (first,last) or (w % spacing == 0 and min(x(w) - left, right - x(w)) >= 60):
                text(x(w),top+200,f"W{w}",14,FAINT,anchor="middle")
        return y
    def series(rows,field,y,color,scale=1.0,dashed=False):
        coords = [(x(g["wave"]),y(g[field]*scale)) for g in rows]
        points = " ".join(f"{xx:.2f},{yy:.2f}" for xx,yy in coords)
        doc.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="3.1" '
                   + ('stroke-dasharray="7 6" ' if dashed else '') + '/>')
        for a,b in coords:
            doc.append(f'<circle cx="{a:.2f}" cy="{b:.2f}" r="{5 if dashed else 3.6}" '
                       f'fill="{"#fbfcfa" if dashed else color}" stroke="{color}" stroke-width="2"/>')
    def key(start,base,label,color,dash=False):
        line(start,base-5,start+29,base-5,color,3,"6 4" if dash else "")
        text(start+39,base,label,15,FAINT)
    text(52,41,"AUTOBOUND   /   STAGE 1 ENDLESS",14,TEAL,True)
    text(1068,41,f"{len(gates)} SINGLE-BOSS FIGHTS   /   W{first}–W{last}",14,FAINT,True,"end")
    text(52,87,"Follower damage and gatekeeper fight length",32,INK,True)
    text(52,118,("Both measures first pass 50% at W"+str(cross)+".") if cross else
         "No gate has crossed 50% on both measures.",18,FAINT)
    text(52,167,"Follower contribution",20,INK,True)
    key(352,167,"Share of logged damage",BLUE,True)
    key(633,167,"Relative to boss maximum HP",TEAL)
    ceiling = max(100,25*ceil(max(g["followers_to_hp"] for g in gates)*4))
    y1 = panel(193,ceiling,25,"%")
    series(complete,"fraction",y1,BLUE,100,True)
    series(gates,"followers_to_hp",y1,TEAL,100)
    text(932,203,f"W{last}",15,FAINT,True)
    text(932,242,share(h['followers_to_hp']),23,TEAL,True)
    text(932,263,"of boss HP",15,FAINT)
    text(932,311,share(h['fraction']),23,BLUE,True)
    text(932,332,"of logged damage",15,FAINT)
    line(52,423,1068,423)
    text(52,463,"Time per gatekeeper",20,INK,True)
    key(352,463,"Battle clock",INK)
    key(633,463,"Elapsed combat time",RUST)
    maximum = max(max(g["duration"],g["wall"]) for g in gates)
    step = 100 if maximum>300 else 50 if maximum>150 else 25
    while maximum > 5 * step:
        step *= 2
    y2 = panel(490,max(step,step*ceil(maximum/step)),step,"s")
    series(gates,"duration",y2,INK)
    series(gates,"wall",y2,RUST)
    text(932,504,f"W{last}",15,FAINT,True)
    text(932,542,f"{h['duration']:.1f} s",23,INK,True)
    text(932,563,"battle clock",15,FAINT)
    text(932,610,f"{h['wall']:.1f} s",23,RUST,True)
    text(932,631,"elapsed",15,FAINT)
    line(52,727,1068,727)
    text(52,757,"Damage is capped at remaining HP for each logged hit. Unrecorded HP changes are left unattributed.",15,FAINT)
    text(52,782,"The private simulation uses 1/60-second battle steps. Elapsed combat time excludes preparation and settlement.",15,FAINT)
    doc.extend(["</g>","</svg>",""])
    return "\n".join(doc)
