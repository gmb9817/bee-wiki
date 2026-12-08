(() => {
  "use strict";

  const tool = document.querySelector("[data-hive-tool]");
  if (!tool) return;

  const field = name => tool.querySelector("[data-hive-" + name + "]");
  const file = tool.querySelector("input[type=file]");
  const canvas = field("canvas"), ctx = canvas.getContext("2d");
  const preview = field("preview"), status = field("status");
  const output = field("output"), cellSelect = field("cell"), beeSelect = field("bee");
  const cropButton = field("crop"), addButton = field("add");
  const bees = new Map([...beeSelect.options].filter(option => option.value && option.value !== "-")
    .map(option => [option.value, option.textContent.split(" · ")]));
  let original, cells = [], current = -1, mode = "", start, end, ticket = 0;

  function paint() {
    ctx.putImageData(original, 0, 0);
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    for (const [i, cell] of cells.entries()) {
      if (cell.id === "-" && i !== current) continue;
      const size = Math.max(7,Math.min(12,cell.w*.15));
      const labelX = cell.x+cell.w*.24, labelY = cell.y-cell.h*.30;
      ctx.fillStyle = i === current ? "#ffcf48" : cell.id ? "#242019" : "#fff1bd";
      ctx.strokeStyle = "#fffdf7";
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.arc(labelX,labelY,size,0,Math.PI*2);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = i !== current && cell.id ? "#fff" : "#242019";
      ctx.font = "700 " + Math.max(10,size*1.10) + "px system-ui";
      ctx.fillText(String(i+1),labelX,labelY);
    }
    if (start && end && mode === "crop") {
      ctx.strokeStyle = "#fffdf7";
      ctx.lineWidth = 3;
      ctx.setLineDash([6,4]);
      ctx.strokeRect(start.x,start.y,end.x-start.x,end.y-start.y);
      ctx.setLineDash([]);
    }
  }

  function selectCell(index) {
    current = index;
    cellSelect.value = index < 0 ? "" : String(index);
    const cell = cells[index];
    field("edit").hidden = !cell;
    const hint = !cell?.id && bees.get(cell?.suggestion);
    field("hint").hidden = !hint;
    if (hint) field("hint").textContent = "자동 후보 · " + hint[0];
    if (cell) beeSelect.value = cell.id;
    if (original) paint();
  }

  function render() {
    const counts = new Map();
    let unknown = 0, total = 0;
    for (const cell of cells) {
      if (cell.id === "-") continue;
      total++;
      if (!cell.id) unknown++;
      else counts.set(cell.id, (counts.get(cell.id) || 0) + 1);
    }
    field("total").textContent = "발견한 칸 " + total + "개 · " + counts.size + "종"
      + (unknown ? " · 확인 필요 " + unknown + "개" : "");
    field("counts").replaceChildren();
    const sort = [...counts].sort((a,b) => b[1]-a[1] || bees.get(a[0])[0].localeCompare(bees.get(b[0])[0],"ko"));
    for (const [id,count] of sort) {
      const li = document.createElement("li"), link = document.createElement("a"), number = document.createElement("strong");
      link.href = "../../bees/" + id + "/index.html";
      link.textContent = bees.get(id)[0];
      number.textContent = count + "마리";
      li.append(link, number);
      field("counts").append(li);
    }
    cellSelect.replaceChildren(new Option("번호 선택", ""));
    cells.forEach((cell,i) => {
      const label = cell.id === "-" ? "제외" : (bees.get(cell.id)?.[0] || "확인 필요");
      cellSelect.add(new Option((i+1) + "번 · " + label, String(i)));
    });
    output.hidden = cells.length === 0;
    selectCell(current);
  }

  function modeTo(value) {
    mode = value;
    start = end = null;
    cropButton.setAttribute("aria-pressed", String(value === "crop"));
    addButton.setAttribute("aria-pressed", String(value === "add"));
    canvas.dataset.mode = value;
    if (original) paint();
  }

  async function scan(box) {
    const id = ++ticket;
    const pixels = original;
    modeTo("");
    cells = [];
    current = -1;
    render();
    cropButton.disabled = addButton.disabled = true;
    status.textContent = "벌집 칸과 얼굴을 찾는 중…";
    try {
      let sample = pixels, scale = 1;
      if (box && Math.max(box.w,box.h) < 520) {
        const crop = document.createElement("canvas");
        crop.width = box.w;
        crop.height = box.h;
        crop.getContext("2d").putImageData(pixels,-box.x,-box.y);
        const enlarged = document.createElement("canvas");
        scale = Math.min(3,520/Math.max(box.w,box.h));
        enlarged.width = Math.round(box.w*scale);
        enlarged.height = Math.round(box.h*scale);
        const enlargedContext = enlarged.getContext("2d");
        enlargedContext.drawImage(crop,0,0,enlarged.width,enlarged.height);
        sample = enlargedContext.getImageData(0,0,enlarged.width,enlarged.height);
      }
      const matches = await HiveScan.locate(sample, sample === pixels ? box : undefined);
      if (id !== ticket) return;
      cells = matches.map(cell => {
        const result = HiveScan.classify(sample,cell,HiveTemplates);
        return sample === pixels ? {...cell,...result}
          : {...result,x:box.x+cell.x/scale,y:box.y+cell.y/scale,w:cell.w/scale,h:cell.h/scale};
      });
      status.textContent = cells.length
        ? "사진에 번호를 표시했어. 확인이 필요한 칸부터 살펴봐."
        : "벌집을 찾지 못했어. 벌집 하나의 범위를 선택하거나 정면에서 더 크게 찍은 사진을 올려봐.";
      render();
    } catch {
      if (id === ticket) status.textContent = "사진을 분석하지 못했어. 다른 이미지로 다시 시도해 봐.";
    } finally {
      if (id === ticket) cropButton.disabled = addButton.disabled = false;
    }
  }

  file.addEventListener("change", async () => {
    const image = file.files[0];
    if (!image) return;
    const id = ++ticket;
    preview.hidden = output.hidden = true;
    status.textContent = "사진을 여는 중…";
    try {
      const source = await createImageBitmap(image);
      if (id !== ticket) { source.close(); return; }
      const scale = Math.min(1,960/Math.max(source.width,source.height));
      canvas.width = Math.round(source.width*scale);
      canvas.height = Math.round(source.height*scale);
      if (Math.min(canvas.width,canvas.height) < 65) {
        source.close();
        throw new Error("Image too small");
      }
      ctx.drawImage(source,0,0,canvas.width,canvas.height);
      source.close();
      original = ctx.getImageData(0,0,canvas.width,canvas.height);
      preview.hidden = false;
      await scan();
    } catch {
      if (id === ticket) status.textContent = "사진을 열지 못했어. 충분히 큰 PNG, JPG 또는 WebP 파일을 선택해.";
    }
  });

  function location(event) {
    const rect = canvas.getBoundingClientRect();
    return {x:Math.round(Math.max(0,Math.min(canvas.width,(event.clientX-rect.left)*canvas.width/rect.width))),
      y:Math.round(Math.max(0,Math.min(canvas.height,(event.clientY-rect.top)*canvas.height/rect.height)))};
  }

  cropButton.addEventListener("click", () => {
    modeTo(mode === "crop" ? "" : "crop");
    status.textContent = mode ? "사진에서 분석할 벌집 하나를 사각형으로 드래그해." : "";
  });
  addButton.addEventListener("click", () => {
    modeTo(mode === "add" ? "" : "add");
    status.textContent = mode ? "사진에서 빠진 벌집 칸의 가운데를 선택해." : "";
  });
  canvas.addEventListener("pointerdown", event => {
    if (mode !== "crop") return;
    start = end = location(event);
    canvas.setPointerCapture(event.pointerId);
  });
  canvas.addEventListener("pointermove", event => {
    if (!start || mode !== "crop") return;
    end = location(event);
    paint();
  });
  canvas.addEventListener("pointercancel", () => modeTo(""));
  canvas.addEventListener("pointerup", event => {
    const point = location(event);
    if (mode === "crop" && start) {
      const box = {x:Math.min(start.x,point.x),y:Math.min(start.y,point.y),
        w:Math.abs(start.x-point.x),h:Math.abs(start.y-point.y)};
      if (box.w >= 50 && box.h >= 50) scan(box);
      else {
        start = end = null;
        paint();
        status.textContent = "벌집 전체가 들어가도록 범위를 넓게 선택해.";
      }
      return;
    }
    if (mode === "add") {
      const sizes = cells.map(cell=>cell.w).sort((a,b)=>a-b);
      const w = sizes[Math.floor(sizes.length/2)] || Math.max(20, canvas.width*.085);
      cells.push({...point,w,h:w*.72,id:""});
      current = cells.length-1;
      modeTo("");
      status.textContent = "추가한 칸의 벌 종류를 선택해.";
      render();
      beeSelect.focus();
      return;
    }
    let index = -1, best = Infinity;
    cells.forEach((cell,i) => {
      const distance = Math.hypot(cell.x-point.x,cell.y-point.y);
      if (distance < cell.w*.42 && distance < best) { best = distance; index = i; }
    });
    selectCell(index);
  });
  cellSelect.addEventListener("change", () => selectCell(cellSelect.value === "" ? -1 : Number(cellSelect.value)));
  field("save").addEventListener("click", () => {
    if (!cells[current]) return;
    cells[current].id = beeSelect.value;
    render();
  });
})();
