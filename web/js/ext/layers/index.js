// Map-art extension for kuciv: Cycle Superhighways, Metro M1–M4 + S-tog, Harbour Bus & Rail Hubs,
// Historic Copenhagen Fortifications, 33 KU Buildings / NNF Centres / Parks / Harbour Baths, and Inter-Campus Corridors.
import { createModel } from "./model.js";
import { makeLayers } from "./layers.js";
import { tips } from "./tips.js";

const TOGGLES = [
  { id: "roads", label: "Cycle Superhighways", icon: "t-road", def: true, title: "Copenhagen Cycle Superhighways, Den Grønne Sti & Harbour Circle linking all 4 KU campuses", layers: ["roads"] },
  { id: "rail", label: "Metro & S-tog", icon: "t-rail", def: true, title: "24/7 Copenhagen Metro (M1, M2, M3 Cityringen, M4) & DSB S-tog rail corridors", layers: ["rail"] },
  { id: "hubs", label: "Stations & Piers", icon: "d-harbor", def: true, title: "Major Metro/S-tog campus gateways (Nørreport, København H, Frederiksberg, Islands Brygge) & Electric Harbour Bus piers", layers: ["hubs"] },
  { id: "military", label: "Forts & Academies", icon: "m-army", def: false, title: "Kastellet (1664), Holmen Naval Station, Frederiksberg Slot Military Academy & Rosenborg Life Guards", layers: ["forts", "restricted", "plates"] },
  { id: "wonders", label: "KU & NNF Wonders", icon: "w-landmark", def: true, title: "10 KU buildings (1479–Mærsk Tower), 6 NNF centres (CPR/CBMR/reNEW/NQCP), museums, gardens & Harbour Baths", layers: ["wonders", "protected", "plates"] },
  { id: "trade", label: "Campus corridors", icon: "t-trade", def: false, title: "Daily student & researcher bike/Metro corridors between KU's 4 campuses", layers: ["trade"] },
];

export function install(app) {
  const model = createModel(app.w);
  const on = Object.fromEntries(TOGGLES.map((t) => [t.id, t.def]));
  const layers = makeLayers(model, on, { tips, app });
  for (const l of layers) app.registerStaticLayer(l);

  for (const t of TOGGLES) {
    app.ui.addMapToggle({
      id: t.id, label: t.label, icon: t.icon, title: t.title, default: t.def,
      get: () => on[t.id],
      set: (v) => {
        on[t.id] = !!v;
        app.requestDraw();
      },
    });
  }

  const apply = (name, data) => {
    model.setData(name, data);
    app.requestDraw();
  };
  for (const name of ["infrastructure", "military", "wonders", "trade"]) {
    if (app.data[name] !== undefined) apply(name, app.data[name]);
    else app.loadData(name).then((d) => apply(name, d), (err) => console.warn(`map layers: ${name} failed to load`, err));
  }

  app.mapArt = { model, on, layers };
}
