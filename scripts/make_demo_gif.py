"""
make_demo_gif.py: regenerate assets/demo.gif
============================================

Renders a scripted Trip Buddy chat session to an animated GIF.

What is real and what is scripted
    REAL      every database lookup and every cost calculation shown in the GIF is
              produced by calling the actual functions in src/trip_mcp_server.py.
    SCRIPTED  the assistant's reply wording (that part normally comes from the LLM)
              and the retrieved travel tip text (copied from the knowledge base in
              src/trip_08_full_agent.py).

    The GIF footer says so. To show the live app instead, run lesson 08/10/13 and
    record your screen; this script exists so the README demo can be rebuilt offline.

Usage
    pip install playwright pillow && playwright install chromium
    python scripts/make_demo_gif.py
"""

import html
import io
import sys
import types
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "demo.gif"

# --- Import the REAL server module without needing `mcp` / `pydantic` installed ----------
# FastMCP's decorators just register functions, so a no-op stub leaves them callable.
def _stub_deps() -> None:
    try:
        import mcp.server.fastmcp  # noqa: F401
        import pydantic  # noqa: F401
        return
    except ImportError:
        pass

    class FastMCP:
        def __init__(self, *a, **k): ...
        def tool(self, *a, **k): return lambda f: f
        def resource(self, *a, **k): return lambda f: f
        def prompt(self, *a, **k): return lambda f: f

    mods = {name: types.ModuleType(name) for name in ("mcp", "mcp.server", "mcp.server.fastmcp", "pydantic")}
    mods["mcp.server.fastmcp"].FastMCP = FastMCP
    mods["pydantic"].Field = lambda *a, **k: None
    sys.modules.update(mods)


_stub_deps()
sys.path.insert(0, str(ROOT / "src"))
import trip_mcp_server as server  # noqa: E402  (the real database + tools)

# --- Real tool results ----------------------------------------------------------------
def plan(place: str, people: int, nights: int, budget: float):
    rec = server.db_lookup(place)
    cost = server.compute_trip_cost(
        rec["travel_cost_per_person"], rec["room_price_per_night"], rec["daily_spend_per_person"],
        people, nights, budget,
    )
    return rec, cost


def inr(x: float) -> str:
    return f"₹{x:,.2f}".replace(".00", "")


goa, goa_cost = plan("Goa", 4, 3, 12000)
man, man_cost = plan("Manali", 3, 4, 20000)

HILLS_TIP = ("Hill trips (Coorg, Ooty, Manali): best March-June and October. "
             "Avoid July-August: heavy rain and landslides block hill roads. Carry a jacket even in summer.")

# --- Script ---------------------------------------------------------------------------
Q1 = "We are 4 friends with ₹12,000 each. Can we do Goa for 3 nights?"
A1 = (
    f"Yes, Goa works! 🎉 Each of you pays <b>{inr(goa_cost['total_per_person'])}</b>, "
    f"leaving <b>{inr(goa_cost['money_left_per_person'])}</b> spare.<br>"
    f"• Stay: {goa_cost['rooms_needed']} rooms at {goa['stay_name']} → {inr(goa_cost['stay_share_per_person'])} each<br>"
    f"• Food and fun: {inr(goa_cost['food_and_fun_per_person'])} each<br>"
    "Tip: that is a thin margin, so keep a 10% buffer and book the train early."
)
Q2 = "Manali in July for 3 friends, 4 nights, ₹20,000 each?"
A2 = (
    f"Not yet. Manali comes to <b>{inr(man_cost['total_per_person'])}</b> per person, "
    f"<b>{inr(abs(man_cost['money_left_per_person']))}</b> over budget (3 friends still need 2 rooms).<br>"
    "Bigger issue: <b>July is monsoon season</b>, with landslides that block hill roads. "
    "Try Manali in March-June, or Coorg for a cheaper hills trip."
)

CHIP_COLORS = {"rag": "#7c3aed", "tool": "#0f766e"}


def chip(kind: str, label: str, detail: str) -> str:
    color = CHIP_COLORS[kind]
    return (f'<div class="chip" style="border-left-color:{color}"><span class="k" style="color:{color}">{label}</span>'
            f'<span class="d">{html.escape(detail)}</span></div>')


def short(d: dict, keys) -> str:
    return "{" + ", ".join(f"{k}: {d[k]}" for k in keys) + "}"


def scene(question, rag_tip, rec, cost, args, answer):
    """Return the ordered list of (kind, payload) steps for one question."""
    steps = [("typing", question), ("user", question)]
    steps.append(("chip", chip("rag", "RAG", f"ChromaDB → {rag_tip}")))
    steps.append(("chip", chip("tool", "db_lookup", f"{rec['name']} → {rec['stay_name']}, {rec['travel_mode']}, "
                                                  f"room ₹{int(rec['room_price_per_night'])}/night")))
    steps.append(("chip", chip("tool", "compute_trip_cost", f"{args} → " +
                               short(cost, ("rooms_needed", "total_per_person", "within_budget")))))
    steps.append(("bot", answer))
    return steps


GOA_TIP = "Long weekends and New Year push Goa prices up sharply; book early or pick Gokarna instead."
timeline = (
    scene(Q1, GOA_TIP, goa, goa_cost, "people=4, nights=3, budget=12000", A1)
    + [("clear", "")]
    + scene(Q2, HILLS_TIP[:92] + "…", man, man_cost, "people=3, nights=4, budget=20000", A2)
)

CSS = """
*{box-sizing:border-box} body{margin:0;background:#eef2f6;font-family:Inter,'DejaVu Sans',sans-serif;color:#0f172a}
.app{width:960px;height:600px;display:flex;flex-direction:column;background:#fff}
.hd{padding:14px 22px;background:#0f766e;color:#fff;display:flex;align-items:center;gap:12px}
.hd h1{font-size:18px;margin:0;font-weight:700}.hd small{opacity:.8;font-size:12px}
.pill{margin-left:auto;font-size:11px;background:rgba(255,255,255,.18);padding:4px 10px;border-radius:99px}
.chat{flex:1;padding:18px 22px;overflow:hidden;display:flex;flex-direction:column;gap:10px;background:#f8fafc}
.u,.b{max-width:78%;padding:11px 15px;border-radius:14px;font-size:14.5px;line-height:1.5}
.u{align-self:flex-end;background:#0f766e;color:#fff;border-bottom-right-radius:4px}
.b{align-self:flex-start;background:#fff;border:1px solid #e2e8f0;border-bottom-left-radius:4px}
.chip{align-self:flex-start;max-width:92%;font:12px 'DejaVu Sans Mono',monospace;background:#fff;border:1px solid #e2e8f0;
 border-left:4px solid;border-radius:6px;padding:6px 10px;display:flex;gap:10px}
.k{font-weight:700;white-space:nowrap}.d{color:#475569}
.in{padding:12px 22px;border-top:1px solid #e2e8f0;background:#fff}
.box{border:1px solid #cbd5e1;border-radius:10px;padding:10px 14px;font-size:14.5px;min-height:42px;color:#0f172a}
.box.ph{color:#94a3b8}.cur{display:inline-block;width:1px;height:16px;background:#0f172a;vertical-align:middle;margin-left:1px}
.ft{padding:7px 22px;font-size:11px;color:#64748b;background:#f1f5f9;border-top:1px solid #e2e8f0}
"""


def page(messages: list[str], typed: str | None) -> str:
    box = (f'<div class="box">{html.escape(typed)}<span class="cur"></span></div>' if typed is not None
           else '<div class="box ph">Ask about a trip…</div>')
    return (f"<style>{CSS}</style><div class='app'><div class='hd'><div><h1>Trip Buddy</h1>"
            "<small>SQLite + RAG + MCP tools · exact maths, grounded tips</small></div>"
            "<span class='pill'>demo</span></div>"
            f"<div class='chat'>{''.join(messages)}</div><div class='in'>{box}</div>"
            "<div class='ft'>Scripted demo: DB lookups and cost maths run the repo's real code; "
            "reply wording is illustrative.</div></div>")


def build_frames():
    """Yield (html, duration_ms) for each animation frame."""
    msgs: list[str] = []
    for kind, payload in timeline:
        if kind == "typing":
            n = len(payload)
            for frac in (0.35, 0.7, 1.0):
                yield page(msgs, payload[: int(n * frac)]), 260
        elif kind == "user":
            msgs.append(f'<div class="u">{html.escape(payload)}</div>')
            yield page(msgs, None), 450
        elif kind == "chip":
            msgs.append(payload)
            yield page(msgs, None), 900
        elif kind == "bot":
            msgs.append(f'<div class="b">{payload}</div>')
            yield page(msgs, None), 4200
        elif kind == "clear":
            msgs = []
            yield page(msgs, None), 300


def main() -> None:
    frames, durations = [], []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        pg = browser.new_page(viewport={"width": 960, "height": 600})
        for markup, ms in build_frames():
            pg.set_content(markup)
            img = Image.open(io.BytesIO(pg.screenshot())).convert("RGB")
            frames.append(img.quantize(colors=96, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE))
            durations.append(ms)
        browser.close()
    OUT.parent.mkdir(exist_ok=True)
    frames[0].save(OUT, save_all=True, append_images=frames[1:], duration=durations, loop=0, optimize=True)
    print(f"Wrote {OUT} ({OUT.stat().st_size / 1024:.0f} KB, {len(frames)} frames)")


if __name__ == "__main__":
    main()
