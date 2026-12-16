"""Add v251 card identity at existing visual actor handoffs. No file I/O."""

_INIT = "SC.tempRunners.forEach((r,i)=>{ r._slot='t'+i; });"
_JS = """
// Bind at label assignment. Actor slots are reused and runner wrappers hold _card.
const c9RosterIds = new Set(ALL_CARDS.map(c=>c.id));
const c9RosterByActor = new WeakMap();
function c9BindRoster(a,source){
  const card=source?._card || source;
  const id=typeof card==='string' ? card : card?.id;
  if(c9RosterIds.has(id)) c9RosterByActor.set(a,id);
  else c9RosterByActor.delete(a);
}
function c9RosterId(a,role){
  return a && a.vis!==false ? (c9RosterByActor.get(a)||null) : null;
}
"""


def _replace(text, old, new, count=1):
    actual = text.count(old)
    if actual != count:
        raise ValueError(f"v251 roster patch expected {count}, found {actual}: {old!r}")
    return text.replace(old, new)


def patch(html: str) -> str:
    """Return a patched copy. Call once on v251. Leaves drawSprite entirely to the adapter."""
    # Only process the two small source sections, never the large embedded graphics.
    start = html.index("function doSubstitute(deck, np){")
    stop = html.index("const SC = {", start)
    scene_end = html.index("function initCanvas(){", stop)
    engine_end = html.index("setRunnersToBases(bases);", html.index("async function playHalfLive(", start))
    if not start < engine_end < stop:
        raise ValueError("v251 engine segment out of order")
    engine, scene = html[start:engine_end], html[stop:scene_end]
    if "function c9RosterId(" in scene:
        raise ValueError("v251 roster hook already installed")

    sub = "if(SC.fielders && SC.fielders.pitcher) "
    name = "SC.fielders.pitcher.name = np.name;"
    engine = _replace(engine, sub+name, sub+"{ "+name+" c9BindRoster(SC.fielders.pitcher,np); }")
    live = "SC.batter.name=batter.name;"
    engine = _replace(engine, live, live+" c9BindRoster(SC.batter,batter);", 3)
    scene = _replace(scene, _INIT, _INIT+_JS)

    # The defense designates four batting cards. Four other fielders have position
    # labels only, even though the game borrows a real teammate's throwing stat.
    deck = "const B=def.batters;"
    scene = _replace(scene, deck, deck+" const c9Defense={pitcher:def.pitcher,catcher:B[0],ss:B[1],cf:B[2],'1b':B[3]};")
    for label, target, source, count in [
        ("a.name=nm[id];", "a", "c9Defense[id]", 1),
        ("SC.batter.name=currentBatter.name;", "SC.batter", "currentBatter", 1),
        ("SC.batter.name=event.batter.name;", "SC.batter", "event.batter", 2),
        ('r.name = bases[i] ? (bases[i].name||"") : "";', "r", "bases[i]", 1),
        ('actor.name=nm||"";', "actor", "before[i]", 1),
        ("actor.name = nm;", "actor", "before[i]", 1),
        ("actor.name=nm;", "actor", "fromBases[i]", 1),
        ('actor.name=before[i].name||"";', "actor", "before[i]", 1),
        ("t.name = name;", "t", "c9Runner", 1),
    ]:
        scene = _replace(scene, label, label+f" c9BindRoster({target},{source});", count)

    # The steal helper normally receives only a name and speed. Pass the original
    # runner explicitly, including for a strikeout followed by a caught stealing.
    scene = _replace(scene, "function getTempRunner(name, baseIdx, spd){",
                     "function getTempRunner(name, baseIdx, spd, c9Runner){")
    scene = _replace(scene, "? event.steal.runner.spd : null);",
                     "? event.steal.runner.spd : null, event?.steal?.runner);", 2)
    scene = _replace(scene, "getTempRunner(runner.name||'', 1, runner.spd);",
                     "getTempRunner(runner.name||'', 1, runner.spd, runner);")
    return "".join((html[:start], engine, html[engine_end:stop], scene, html[scene_end:]))
