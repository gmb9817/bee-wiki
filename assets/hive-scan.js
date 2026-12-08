(() => {
  "use strict";

  const rim = [[-.48,0],[.48,0],[-.36,-.25],[.36,-.25],[-.36,.25],[.36,.25],
    [-.2,-.46],[0,-.46],[.2,-.46],[-.2,.46],[0,.46],[.2,.46]];
  const interior = [[-.15,0],[.04,0],[.17,0],[-.1,-.21],[.08,-.18],[-.1,.18],[.1,.18]];
  const transitions = [[-.18,-.42],[.12,-.42],[-.18,.42],[.12,.42],[-.4,0],[.4,0]];
  const nextFrame = () => new Promise(resolve => setTimeout(resolve, 0));

  function pointOffset(width, w, h, x, y) {
    return Math.round(x*w)+Math.round(y*h)*width;
  }

  function scanScale(image, gold, w, h, box, hits) {
    const {width, data} = image;
    const at = (x,y) => pointOffset(width,w,h,x,y);
    const edges = rim.map(([x,y]) => [at(x,y),at(x*.94,y*.94)]);
    const inside = interior.map(([x,y]) => at(x,y));
    const breaks = transitions.map(([x,y]) => [at(x,y)*4,at(x*.76,y*.76)*4]);
    const stride = Math.max(2, Math.round(w/30));
    const x0 = Math.max(Math.ceil(w/2), box.x);
    const x1 = Math.min(image.width-Math.ceil(w/2), box.x+box.w);
    const y0 = Math.max(Math.ceil(h/2), box.y);
    const y1 = Math.min(image.height-Math.ceil(h/2), box.y+box.h);
    for (let y = y0; y < y1; y += stride) {
      for (let x = x0; x < x1; x += stride) {
        const center = y*width+x;
        let score = 0;
        for (const [a,b] of edges) score += gold[center+a] | gold[center+b];
        if (score < 8) continue;
        for (const p of inside) score -= gold[center+p]*.95;
        if (score < 7) continue;
        for (const [p,q] of breaks) {
          const a = center*4+p, b = center*4+q;
          score += Math.min(145,Math.abs(data[a]-data[b])+Math.abs(data[a+1]-data[b+1])+Math.abs(data[a+2]-data[b+2]))*.007;
        }
        if (score >= 11.65) hits.push({x,y,w,h,score});
      }
    }
  }

  async function locate(image, box = {x:0,y:0,w:image.width,h:image.height}) {
    const gold = new Uint8Array(image.width*image.height);
    for (let p = 0; p < gold.length; p++) {
      const r = image.data[p*4], g = image.data[p*4+1], b = image.data[p*4+2];
      gold[p] = r-b > 83 && g-b > 40 && r-g > 14 && r > 110 && g > 60;
    }
    const hits = [];
    for (let w = 20; w <= Math.min(185,box.w*.46,box.h*.44); w = Math.ceil(w*1.085)) {
      for (const aspect of [.63,.71,.79]) scanScale(image,gold,w,w*aspect,box,hits);
      await nextFrame();
    }
    if (hits.length < 4) return [];
    hits.sort((a,b) => b.score-a.score);
    // Select the prevalent slot width using independent peaks, not pixel count.
    const widths = new Map();
    for (const hit of hits.slice(0,2200)) {
      const key = Math.round(Math.log(hit.w)/.12);
      const bins = widths.get(key) || new Map();
      const position = Math.floor(hit.x/(hit.w*.54))+":"+Math.floor(hit.y/(hit.w*.54));
      bins.set(position,Math.max(bins.get(position)||0,hit.score-10));
      widths.set(key,bins);
    }
    const mode = [...widths].sort((a,b) =>
      [...b[1].values()].reduce((m,n)=>m+n,0)-[...a[1].values()].reduce((m,n)=>m+n,0))[0][0];
    const typical = Math.exp(mode*.12);
    const cells = [];
    for (const hit of hits) {
      if (hit.w < typical*.64 || hit.w > typical*1.43) continue;
      if (cells.some(cell => Math.hypot(cell.x-hit.x,(cell.y-hit.y)*1.14) < Math.min(cell.w,hit.w)*.66)) continue;
      cells.push(hit);
      if (cells.length >= 260) break;
    }
    const adjacent = (a,b) => {
      const w = (a.w+b.w)/2, dx = Math.abs(a.x-b.x)/w, dy = Math.abs(a.y-b.y)/w;
      return (dx < .25 && dy > .47 && dy < .87) || (dx > .51 && dx < 1.02 && dy > .11 && dy < .58);
    };
    const remaining = new Set(cells);
    let largest = [];
    while (remaining.size) {
      const first = remaining.values().next().value;
      remaining.delete(first);
      const group = [first];
      for (const cell of group) {
        for (const other of remaining) {
          if (adjacent(cell,other)) {
            remaining.delete(other);
            group.push(other);
          }
        }
      }
      if (group.length > largest.length) largest = group;
    }
    if (largest.length < 4) return [];
    const widthsSorted = largest.map(cell=>cell.w).sort((a,b)=>a-b);
    const standard = widthsSorted[Math.floor(widthsSorted.length/2)];
    return largest.filter(cell=>cell.w>=standard*.78 && cell.w<=standard*1.32)
      .sort((a,b)=>a.y-b.y || a.x-b.x).slice(0,50);
  }

  function describe(image, {x,y,w,h}, zoom = 1, shift = 0) {
    const columns = 13, rows = 11, channel = [], gradient = [];
    const {width,height,data} = image;
    for (let j=0;j<rows;j++) {
      for (let i=0;i<columns;i++) {
        const xx = Math.max(0,Math.min(width-1,Math.round(x+w*((i/(columns-1)-.5)*.67*zoom+shift))));
        const yy = Math.max(0,Math.min(height-1,Math.round(y+h*(j/(rows-1)-.5)*.80*zoom)));
        const p = (yy*width+xx)*4;
        channel.push([data[p],data[p+1],data[p+2]]);
      }
    }
    let total = 0;
    for (let j=1;j<rows-1;j++) {
      for (let i=1;i<columns-1;i++) {
        const p=j*columns+i;
        for (const span of [1,columns]) {
          const a=channel[p-span], b=channel[p+span];
          const v=(Math.abs(a[0]-b[0])+Math.abs(a[1]-b[1])+Math.abs(a[2]-b[2]))/3;
          gradient.push(Math.min(v,115));
          total += Math.min(v,115)**2;
        }
      }
    }
    const norm = Math.sqrt(total) || 1;
    const sorted = [0,1,2].map(k=>channel.map(rgb=>rgb[k]).sort((a,b)=>a-b)[Math.floor(channel.length*.60)]);
    const chromatic = [];
    let chromaticNorm = 0;
    for (let y=2;y<rows-2;y++) {
      for (let x=2;x<columns-2;x++) {
        for (let k=0;k<3;k++) {
          const value = Math.max(-110,Math.min(110,channel[y*columns+x][k]-sorted[k]));
          chromatic.push(value);
          chromaticNorm += value*value;
        }
      }
    }
    chromaticNorm = Math.sqrt(chromaticNorm) || 1;
    const light = Math.max(...sorted,1);
    return {g:gradient.map(value=>Math.round(value/norm*255)),
      s:chromatic.map(value=>Math.round(value/chromaticNorm*255)),
      c:sorted.map(value=>Math.round(value/light*100)), strength:norm};
  }

  function classify(image, cell, templates) {
    const variants = [];
    for (const zoom of [.85,1,1.16]) {
      for (const shift of [-.075,0,.075]) variants.push(describe(image,cell,zoom,shift));
    }
    if (Math.max(...variants.map(a=>a.strength)) < 85) return {id:"", score:0};
    const ranks = [];
    for (const [id, references] of Object.entries(templates)) {
      let best = 0;
      for (const input of variants) {
        for (const ref of references) {
          let shape = 0, pigment = 0;
          for (let i=0;i<input.g.length;i++) shape += input.g[i]*ref.g[i];
          for (let i=0;i<input.s.length;i++) pigment += input.s[i]*ref.s[i];
          const color = input.c.reduce((sum,value,i)=>sum+Math.abs(value-ref.c[i]),0)/300;
          const score = ref.real ? (shape*.59+pigment*.41)/(255*255)-color*.55 : shape/(255*255)*.82-.045;
          best = Math.max(best,score);
        }
      }
      ranks.push({id,score:best});
    }
    ranks.sort((a,b)=>b.score-a.score);
    const [best,second] = ranks;
    return {...best, id: best.score >= .61 && best.score-second.score >= .043 ? best.id : "", suggestion:best.id};
  }

  globalThis.HiveScan = {locate,describe,classify};
})();
