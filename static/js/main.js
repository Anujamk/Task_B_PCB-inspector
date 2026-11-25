// Step 0.2 smoke test: proves the local Konva copy loads and can draw.
(function () {
  const status = document.getElementById("status");
  if (typeof Konva === "undefined") {
    status.textContent = "Konva failed to load from /static/vendor/.";
    return;
  }

  const stage = new Konva.Stage({ container: "stage", width: 320, height: 160 });
  const layer = new Konva.Layer();
  layer.add(new Konva.Rect({
    x: 40, y: 30, width: 120, height: 80,
    stroke: "#2e7d32", strokeWidth: 3, draggable: true,
  }));
  stage.add(layer);

  status.textContent = `Konva v${Konva.version} loaded locally. Drag the box.`;
})();
