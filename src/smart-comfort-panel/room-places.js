// ── Where each room is drawn in the house of the Climate tab ──
/** Where a room can be put, and what the settings keep of it; nothing is kept of one that goes by itself. */
export const CL_PLACES = { inside: false, basement: true, outside: "outside" };
// Drawn as one of these, a room is outside by itself
const CL_OPEN_AIR = ["facade", "garden", "pool", "terrace"];
// Where a room can really be, by what it is drawn as: these are never inside, those can be under the ground, or out of the house
const CL_NEVER_IN = ["facade", "garden", "terrace"];
const CL_UNDER = ["bedroom", "kids", "teen", "guest", "games", "cinema", "gym", "office", "bathroom", "toilet", "laundry", "corridor", "garage", "workshop", "cellar", "pool"];
const CL_OUT = ["facade", "garden", "terrace", "pool", "kitchen", "office", "guest", "gym", "toilet", "garage", "workshop"];
/** The places of a room that can be chosen, all of them when nothing tells what it is (no `kind`); `now`: where it goes by itself, always one of them. */
export const clChoices = (kind, now) => Object.keys(CL_PLACES).filter((to) => !kind || to === now || (to === "inside" ? !CL_NEVER_IN.includes(kind) : (to === "basement" ? CL_UNDER : CL_OUT).includes(kind)));
/** What the settings say of the place of a room (`said`), unless it can't be there: it then goes by itself. */
export const clSaid = (kind, said) => (clChoices(kind).some((to) => CL_PLACES[to] === said) ? said : undefined);
/**
 * Where the rooms are drawn: `levels`, from top to bottom ({ name, under, rooms }), and those `outside`, with what the
 * settings say. `of(room)` gives its { id, kind, loose (on no floor), basement (one of CL_PLACES) }; `order`: the ids, the
 * first on the left; `out`: the rooms that are outside by themselves. A garden is
 * outside and a cellar on no floor in the basement by themselves, an attic is over every floor.
 */
export const clPlace = (levels, order, of, out = []) => {
  const outside = [...out];
  const moved = [[], []];
  const placed = levels
    .map((l) => ({
      ...l,
      rooms: l.rooms.filter((r) => {
        const { kind, loose, basement } = of(r);
        if (basement === "outside" || (basement === undefined && CL_OPEN_AIR.includes(kind))) {
          outside.push(r);
          return false;
        }
        const under = basement ?? (l.under || (kind === "cellar" && !!loose));
        if (under !== l.under) moved[under ? 1 : 0].push(r);
        return under === l.under;
      }),
    }))
    .filter((l) => l.rooms.length);
  for (const [n, rooms] of moved.entries()) {
    if (!rooms.length) continue;
    const under = n === 1;
    const near = under ? placed.find((l) => l.under) : placed.findLast((l) => !l.under);
    if (near) near.rooms.push(...rooms);
    else placed[under ? "push" : "unshift"]({ name: "", under, rooms });
  }
  const rank = new Map(order.map((id, n) => [id, n]));
  const at = (r) => rank.get(of(r).id) ?? order.length;
  for (const own of [outside, ...placed.map((l) => l.rooms)]) own.sort((a, b) => at(a) - at(b));
  const high = placed.filter((l) => !l.under).flatMap((l) => l.rooms);
  const attic = placed.flatMap((l) => l.rooms).length > 1 && high.find((r) => of(r).kind === "attic");
  if (!attic) return { levels: placed, outside };
  const rest = placed.map((l) => ({ ...l, rooms: l.rooms.filter((r) => r !== attic) })).filter((l) => l.rooms.length);
  return { levels: [{ name: "", attic: true, under: false, rooms: [attic] }, ...rest], outside };
};
