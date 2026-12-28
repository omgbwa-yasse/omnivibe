"""Design layer of the public sites: typography with character, rhythm of sections, depth (Hallmark floor).

Loaded after the base and form styles, before the site's own CSS. No web font is downloaded (strict CSP):
each theme font maps to a stack of fonts installed on most systems, used for the headings only; the body
text stays in a readable sans-serif.
"""

SANS = '"Segoe UI Variable Text","Segoe UI",Inter,Roboto,"Helvetica Neue",Arial,sans-serif'
STACKS = {
    "system-ui": '"Segoe UI Variable Display","Segoe UI",Inter,Roboto,"Helvetica Neue",Arial,sans-serif',
    "serif": '"Iowan Old Style","Palatino Linotype",Palatino,"Book Antiqua",Georgia,serif',
    "Georgia": 'Georgia,"Times New Roman",Cambria,serif',
    "Verdana": 'Verdana,"Trebuchet MS",Tahoma,sans-serif',
    "monospace": '"Cascadia Code",Consolas,"SFMono-Regular",Menlo,monospace',
}


def font_vars(font: str) -> str:
    display = STACKS.get(font, STACKS["system-ui"])
    body = STACKS["monospace"] if font == "monospace" else SANS
    return f"--display:{display};--font:{body};"


DESIGN_CSS = """
body{font-size:1.0625rem;-webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility}
h1,h2,h3,.brand{font-family:var(--display);letter-spacing:-.015em;line-height:1.15;color:var(--secondary)}
h2{font-size:clamp(1.6rem,3.2vw,2.4rem);margin:0 0 .6em}
h3{font-size:1.2rem}
section.block>.wrap>h2:first-child::after{content:"";display:block;width:56px;height:4px;margin-top:14px;
border-radius:2px;background:var(--primary)}
.align-center>.wrap>h2:first-child::after{margin-left:auto;margin-right:auto}
p{max-width:70ch}.align-center p,.cta p,.hero p{margin-left:auto;margin-right:auto}

header.site{background:color-mix(in srgb,var(--bg) 86%,transparent);backdrop-filter:saturate(1.4) blur(10px)}
.brand{font-size:1.3rem;font-weight:800}
nav.menu a{position:relative;padding:6px 0}
nav.menu a::after{content:"";position:absolute;left:0;right:0;bottom:0;height:2px;background:var(--primary);
transform:scaleX(0);transform-origin:left;transition:transform .2s ease}
nav.menu a:hover::after,nav.menu a.active::after{transform:scaleX(1)}

main>section.block:nth-of-type(even):not(:has(.hero-img,.cta)){background:var(--tint)}

.hero-img{position:relative;min-height:min(78vh,640px);display:flex;flex-direction:column;justify-content:flex-end;
text-align:left;padding:clamp(32px,6vw,88px);box-shadow:0 30px 60px -30px rgba(0,0,0,.55)}
.hero-img h1{font-size:clamp(2.4rem,6.4vw,4.8rem);max-width:16ch;margin:0 0 16px;
text-shadow:0 2px 24px rgba(0,0,0,.35)}
.hero-img .lead{max-width:52ch;margin:0;opacity:.95}
.hero-img .actions{justify-content:flex-start;margin-top:28px}
.hero:not(.hero-img) h1{font-size:clamp(2.4rem,6vw,4.4rem)}

.btn{padding:14px 26px;font-weight:700;letter-spacing:.01em;box-shadow:0 10px 24px -12px var(--primary);
transition:transform .15s ease,box-shadow .15s ease,filter .15s ease}
.btn:hover{transform:translateY(-2px);filter:brightness(1.08);box-shadow:0 16px 30px -14px var(--primary)}
.btn-ghost{box-shadow:none;backdrop-filter:blur(4px)}

.card{box-shadow:0 1px 2px rgba(15,23,42,.06),0 12px 32px -20px rgba(15,23,42,.35);
transition:transform .2s ease,box-shadow .2s ease,border-color .2s ease}
a.card:hover,.card:hover{transform:translateY(-3px);border-color:color-mix(in srgb,var(--primary) 45%,var(--line));
box-shadow:0 2px 4px rgba(15,23,42,.06),0 22px 40px -22px rgba(15,23,42,.45)}
.card>.icon{display:inline-flex;box-sizing:content-box;padding:12px;border-radius:14px;
color:var(--primary);background:color-mix(in srgb,var(--primary) 14%,transparent)}
.card>.icon{line-height:0}.card h3{margin-top:16px}

.cta{position:relative;overflow:hidden;padding:clamp(40px,6vw,72px);
background:linear-gradient(135deg,var(--primary),color-mix(in srgb,var(--primary) 60%,#000))}
.cta h2{color:#fff;font-size:clamp(1.8rem,4vw,2.8rem)}.cta h2::after{display:none!important}
.cta::after{content:"";position:absolute;width:420px;height:420px;right:-140px;top:-160px;border-radius:50%;
background:rgba(255,255,255,.08)}

img{box-shadow:0 24px 48px -28px rgba(15,23,42,.5)}
.brand img,.avatar,.logos img{box-shadow:none}
table.omni tr:hover td{background:var(--tint)}
footer.site{padding:56px 0 40px;margin-top:0}footer.site strong{font-family:var(--display);font-size:1.2rem}
.announce{background:var(--primary);color:#fff;font-size:.9rem;text-align:center}
.announce .wrap{padding-top:8px;padding-bottom:8px}.announce p{margin:0 auto}.announce a{color:#fff;font-weight:700}
.announce h2,.announce h3{display:none}
nav.menu li.has-sub{position:relative}
nav.menu li.has-sub>a::before{content:"";float:right;width:6px;height:6px;margin:9px 0 0 7px;border:solid currentColor;
border-width:0 1.5px 1.5px 0;transform:rotate(45deg)}
nav.menu .sub{position:absolute;left:-16px;top:100%;z-index:20;min-width:230px;display:none;flex-direction:column;
gap:2px;padding:10px;margin:0;list-style:none;background:var(--surface);border:1px solid var(--line);
border-radius:var(--radius);box-shadow:0 22px 44px -18px rgba(15,23,42,.35)}
nav.menu li.has-sub:hover>.sub,nav.menu li.has-sub:focus-within>.sub{display:flex}
nav.menu .sub a{display:block;padding:8px 10px;border-radius:calc(var(--radius) / 2);font-weight:500}
nav.menu .sub a::after{display:none}nav.menu .sub a:hover{background:var(--tint)}
.foot-cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:28px;flex:1;max-width:760px}
.foot-col strong{display:block;margin-bottom:10px;font-size:1rem}
footer.site .foot-col ul{display:flex;flex-direction:column;gap:6px}
footer.site .foot-col a{opacity:.85;text-decoration:none}
footer.site .foot-col a:hover{opacity:1;text-decoration:underline}
.product .shot{display:block;aspect-ratio:1;object-fit:contain;width:100%;padding:18px;box-shadow:none;
background:var(--tint)}
.product{position:relative;display:flex;flex-direction:column;gap:6px}.product h3{margin:10px 0 0;font-size:1.02rem}
.product .amount{font-size:1.15rem;margin:0}.product form{margin-top:auto}.product .omni-form{gap:0}
.badge{position:absolute;top:14px;left:14px;z-index:1;padding:3px 10px;border-radius:999px;font-size:.75rem;
font-weight:700;letter-spacing:.03em;background:var(--primary);color:#fff}
.rail-head{display:flex;align-items:baseline;justify-content:space-between;gap:16px;flex-wrap:wrap}
.rail-head h2{margin-bottom:.4em}
@media (max-width:640px){.hero-img{min-height:72vh;padding:28px 22px}.btn{padding:13px 22px}
nav.menu .sub{display:none!important}}
@media (prefers-reduced-motion:reduce){.btn:hover,.card:hover{transform:none}}
"""

# extra themes with a clear personality (installed by defaults.install, idempotent)
THEMES = [
    {
        "code": "braise",
        "name": "Braise (restaurant, nuit)",
        "primary_color": "#e8772e",
        "secondary_color": "#fbf3e6",
        "background_color": "#16110d",
        "text_color": "#eadfce",
        "font": "serif",
        "radius": 6,
    },
    {
        "code": "civique",
        "name": "Civique (institution)",
        "primary_color": "#1e40af",
        "secondary_color": "#0b1b3f",
        "background_color": "#fbfaf7",
        "text_color": "#1f2937",
        "font": "Georgia",
        "radius": 4,
    },
    {
        "code": "marche",
        "name": "Marché (boutique)",
        "primary_color": "#c2410c",
        "secondary_color": "#1c1917",
        "background_color": "#fffaf3",
        "text_color": "#292524",
        "font": "serif",
        "radius": 14,
    },
]


# ── Design tokens of a theme (Theme.design) ────────────────────────────────────────────────────────────
# Each key has a closed list of values: the AI (and people) compose a theme with character from them, the
# render turns them into CSS. Unknown keys or values are refused by services.check_theme.
DISPLAY = {
    **STACKS,
    "didone": 'Didot,"Bodoni MT","Bodoni 72","Playfair Display",Georgia,serif',
    "slab": 'Rockwell,"Roboto Slab","Courier New",Georgia,serif',
    "condensed": 'Bahnschrift,"Arial Narrow","Roboto Condensed","Helvetica Neue",sans-serif',
    "rounded": '"Arial Rounded MT Bold","Varela Round",Nunito,"Segoe UI",sans-serif',
    "grotesk": '"Helvetica Neue",Helvetica,Arial,"Segoe UI",sans-serif',
    "humanist": '"Gill Sans","Gill Sans MT",Optima,Candara,"Segoe UI",sans-serif',
}
TOKENS: dict[str, tuple[str, ...]] = {
    "display": tuple(DISPLAY),                                  # font of the headings
    "hero": ("bottom-left", "center", "split", "band"),         # layout of a hero with a picture
    "cards": ("shadow", "outline", "flat", "tinted"),
    "bands": ("alternate", "none", "contrast"),                 # background rhythm of the sections
    "buttons": ("rounded", "pill", "square"),
    "headings": ("normal", "upper", "light", "medium", "heavy"),
    "width": ("normal", "wide"),                                # width of the page (1120 or 1360 px)
    "scale": ("calm", "bold", "huge"),                          # size of h1 / h2
    "density": ("airy", "normal", "compact"),                   # space between sections
    "accent": ("bar", "none", "dot", "rule"),                   # mark under the section titles
    "texture": ("none", "dots", "lines", "glow"),               # pattern of the tinted bands
}


def check_tokens(tokens) -> str:
    """'' when valid, else the message."""
    if not isinstance(tokens, dict):
        return "tokens: an object {key: value} is expected."
    for k, v in tokens.items():
        if k not in TOKENS:
            return f"Unknown design token « {k} » (allowed: {', '.join(TOKENS)})."
        if v not in TOKENS[k]:
            return f"Token « {k} »: « {v} » is not allowed ({', '.join(TOKENS[k])})."
    return ""


def token_css(tokens: dict) -> str:
    t = tokens or {}
    css: list[str] = []
    if t.get("display") in DISPLAY:
        css.append(f":root{{--display:{DISPLAY[t['display']]}}}")
    hero = t.get("hero")
    if hero == "center":
        css.append(".hero-img{text-align:center;align-items:center;justify-content:center}"
                   ".hero-img h1,.hero-img .lead{margin-left:auto;margin-right:auto}"
                   ".hero-img .actions{justify-content:center}")
    elif hero == "split":
        css.append(".hero-img{background-color:var(--foot);background-size:52% 100%;background-position:right center;"
                   "background-repeat:no-repeat;padding-right:56%}"
                   "@media (max-width:760px){.hero-img{background-size:cover;padding-right:22px}}")
    elif hero == "band":
        css.append(".hero-img{border-radius:0;margin-inline:calc(50% - 50vw);"
                   "padding-inline:max(22px,calc(50vw - 540px));"
                   "box-shadow:none;min-height:min(86vh,760px)}")
    cards = t.get("cards")
    if cards == "outline":
        css.append(".card{box-shadow:none;border:1.5px solid color-mix(in srgb,var(--secondary) 30%,transparent)}")
    elif cards == "flat":
        css.append(".card{box-shadow:none;border-color:transparent;background:transparent;padding-left:0;padding-right:0}"
                   ".card:hover{transform:none;box-shadow:none}")
    elif cards == "tinted":
        css.append(".card{box-shadow:none;border-color:transparent;"
                   "background:color-mix(in srgb,var(--primary) 9%,var(--surface))}")
    bands = t.get("bands")
    if bands == "none":
        css.append("main>section.block:nth-of-type(even):not(:has(.hero-img,.cta)){background:transparent}")
    elif bands == "contrast":
        css.append("main>section.block:nth-of-type(3n):not(:has(.hero-img,.cta)){background:var(--foot);color:#eef2f7}"
                   "main>section.block:nth-of-type(3n) h2,main>section.block:nth-of-type(3n) h3{color:#fff}"
                   "main>section.block:nth-of-type(3n) .card{background:rgba(255,255,255,.06);color:inherit}")
    buttons = t.get("buttons")
    if buttons == "pill":
        css.append(".btn{border-radius:999px}")
    elif buttons == "square":
        css.append(".btn{border-radius:0;text-transform:uppercase;letter-spacing:.08em;font-size:.86rem}")
    head = t.get("headings")
    if head == "upper":
        css.append("h1,h2{text-transform:uppercase;letter-spacing:.02em}")
    elif head == "light":
        css.append("h1,h2{font-weight:300;letter-spacing:-.025em}")
    elif head == "medium":
        css.append("h1,h2,h3{font-weight:500;letter-spacing:-.01em}")
    elif head == "heavy":
        css.append("h1,h2{font-weight:900;letter-spacing:-.035em}")
    if t.get("width") == "wide":
        css.append(".wrap{max-width:1360px}")
    scale = t.get("scale")
    if scale == "bold":
        css.append("h2{font-size:clamp(2rem,4.4vw,3.2rem)}.hero-img h1{font-size:clamp(2.8rem,8vw,6rem)}")
    elif scale == "huge":
        css.append("h2{font-size:clamp(2.3rem,6vw,4.4rem)}.hero-img h1,.hero:not(.hero-img) h1{"
                   "font-size:clamp(3.2rem,11vw,8.4rem);line-height:.95}")
    elif scale == "calm":
        css.append("h2{font-size:clamp(1.4rem,2.4vw,1.9rem)}.hero-img h1{font-size:clamp(2rem,4.6vw,3.4rem)}")
    dens = t.get("density")
    if dens == "airy":
        css.append("section.block{padding-top:calc(var(--pad,48px)*1.6);padding-bottom:calc(var(--pad,48px)*1.6)}")
    elif dens == "compact":
        css.append("section.block{padding-top:calc(var(--pad,48px)*.6);padding-bottom:calc(var(--pad,48px)*.6)}")
    acc = t.get("accent")
    if acc == "none":
        css.append("section.block>.wrap>h2:first-child::after{display:none}")
    elif acc == "dot":
        css.append("section.block>.wrap>h2:first-child::after{width:10px;height:10px;border-radius:50%}")
    elif acc == "rule":
        css.append("section.block>.wrap>h2:first-child::after{width:100%;height:1px;opacity:.5}")
    tex = t.get("texture")
    band = "main>section.block:nth-of-type(even):not(:has(.hero-img,.cta))"
    if tex == "dots":
        css.append(f"{band}{{background-image:radial-gradient(color-mix(in srgb,var(--primary) 18%,transparent) 1px,"
                   "transparent 1.5px);background-size:22px 22px}")
    elif tex == "lines":
        css.append(f"{band}{{background-image:repeating-linear-gradient(135deg,color-mix(in srgb,var(--primary) 8%,"
                   "transparent) 0 1px,transparent 1px 14px)}")
    elif tex == "glow":
        css.append(f"{band}{{background-image:radial-gradient(60% 80% at 85% 0%,color-mix(in srgb,var(--primary) 22%,"
                   "transparent),transparent 70%)}")
    return "".join(css)
