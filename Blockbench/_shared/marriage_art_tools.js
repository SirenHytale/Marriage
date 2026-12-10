/* Marriage Update 8 art - Blockbench helpers (run through the Blockbench MCP's risky_eval). Loads AFTER
   Cultivation/Blockbench/Items/cultivation_items_tools.js and update8_tools.js and reuses their ciRender / ciFit /
   u8OpenBlocky / u8Close (ONE cached WebGL renderer). Race-safe: unique project names, closes only what it opened,
   reselects the project that was active.

     maExport(bbmodel)                         <bbmodel>.blockymodel next to it, via Blockbench's own Hytale codec
     maWear(base, basePng, atts, views, outDir, tag, o)
                                               a vanilla model (absolute .blockymodel + png) with attachments
                                               [{model, texture}] bound the way the Hytale plugin's attachment import
                                               binds them (isPiece nodes onto the base's same-named nodes), rendered
                                               from each view into outDir/<tag>_<view>.png
     maReview(bbmodel, pngs, views, outDir, o) u8Review (every texture x every view of one .bbmodel)
*/
window.maExport = function (bbmodel) {
  const fs = require('fs');
  const prev = Project;
  const proj = u8OpenBB(bbmodel, 'ma-export-' + Date.now());
  let n;
  try {
    const out = bbmodel.replace(/\.bbmodel$/, '.blockymodel');
    fs.writeFileSync(out, Codecs.blockymodel.compile());
    n = { cubes: Cube.all.length, groups: Group.all.length, out };
  } finally { u8Close(proj, prev); }
  return n;
};

window.maWear = async function (base, basePng, atts, views, outDir, tag, o) {
  o = o || {};
  const fs = require('fs');
  if (!fs.existsSync(outDir)) fs.mkdirSync(outDir, { recursive: true });
  const prev = Project;
  const proj = await u8OpenBlocky(base, basePng, 'ma-wear-' + Date.now());
  const out = [];
  try {
    let bound = [];
    atts.forEach((a, ai) => {
      const name = 'att' + ai + '_' + a.model.replace(/^.*\//, '').replace(/\.\w+$/, '');
      const content = Codecs.blockymodel.parse(JSON.parse(fs.readFileSync(a.model, 'utf-8')), a.model, { attachment: name });
      (content.new_textures || []).forEach(t => t.remove(true));
      const png = fs.readFileSync(a.texture);
      const tex = new Texture({ name: name + '.png' }).fromDataURL('data:image/png;base64,' + png.toString('base64')).add(false);
      tex.uv_width = png.readUInt32BE(16); tex.uv_height = png.readUInt32BE(20);
      const ng = content.new_groups || [];
      const col = new Collection({ name, children: ng.filter(g => !ng.includes(g.parent)).map(g => g.uuid),
        export_codec: 'blockymodel', visibility: true }).add();
      col.texture = tex.uuid;                                   // the Hytale plugin draws an attachment with its collection's texture
      ng.forEach(g => g.children.forEach(c => {
        if (c instanceof Cube) { for (const f in c.faces) if (c.faces[f].texture !== null && c.faces[f].texture !== false) c.faces[f].texture = tex.uuid; }
      }));
      bound.push({ name, groups: ng.length, roots: ng.filter(g => !ng.includes(g.parent)).map(g => g.name + '<' + (g.parent && g.parent.name)) });
    });
    await new Promise(r => setTimeout(r, 700));
    proj.select();
    Canvas.updateAll();
    for (const k in views) {
      const v = views[k];
      const f = v.size ? { target: v.target, size: v.size } : ciFit(v.dir, o.margin === undefined ? 0.06 : o.margin, v.roll);
      out.push(ciRender(outDir + '/' + tag + '_' + k + '.png',
        { dir: v.dir, roll: v.roll, target: f.target, size: f.size, w: o.w || 512, h: o.h || 512, bg: o.bg, cull: o.cull }));
    }
    return { renders: out.length, bound };
  } finally { u8Close(proj, prev); }
};

window.maReview = function (bbmodel, pngs, views, outDir, o) { return u8Review(bbmodel, pngs, views, outDir, o); };
'ma tools loaded';
