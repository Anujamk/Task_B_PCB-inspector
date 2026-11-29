// Annotation canvas (Konva): the reference photo with one box per part.
//
// World coordinates = full-res reference px: the image node is laid out at
// image_size and display.jpg is stretched onto it (see geometry.js). The whole
// stage is scaled/offset for the view, so step 6 (zoom/pan) only changes the
// stage transform and every box still reads and writes full-res px.
//
// Stroke widths, handles and labels are screen px (DESIGN.md section 6): strokes
// use strokeScaleEnabled:false, labels are counter-scaled by 1/scale.

import * as g from "./geometry.js";

const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();

const STROKE = 2;           // box stroke, screen px
const HALO = STROKE + 3;    // white outer stroke: 1.5 px each side of the box stroke
const LABEL_FONT = 14;      // UI size (DESIGN.md: 14 is the smallest)
const LABEL_PAD = 4;
const LABEL_MAX_W = 220;    // long names end in an ellipsis on the canvas
const FIT_PAD = 16;         // screen px around the photo at fit
const WHEEL_ZOOM = 0.0015;  // zoom factor per wheel delta px: one mouse notch (100) = x1.16

export class Annotator {
  /**
   * @param {HTMLElement} container  element the stage fills (its size drives the view)
   * @param {object} opts  imageUrl, imageSize [W, H], boxes [{name, box:[x,y,w,h]}],
   *   onChange(boxes) after any edit, onSelect(id|null), onAdd(id) after a new box,
   *   onReady() once the photo is shown, onError(message)
   */
  constructor(container, opts) {
    this.container = container;
    this.opts = opts;
    [this.W, this.H] = opts.imageSize;
    this.boxes = new Map(); // id -> {id, name, box:{x,y,w,h}, rect, halo, label, tag, text}
    this.nextId = 1;
    this.selected = null;
    this.drawing = null;
    this.locked = false;
    this.view = { scale: 1, offset: { x: 0, y: 0 } };
    this.colors = {
      primary: css("--primary"), blue: css("--blue"), onDark: css("--on-dark"),
      font: css("--font"),
    };

    this.stage = new Konva.Stage({ container, width: container.clientWidth, height: container.clientHeight });
    this.imageLayer = new Konva.Layer({ listening: true });
    this.boxLayer = new Konva.Layer();
    this.stage.add(this.imageLayer, this.boxLayer);

    this.image = new Konva.Image({ x: 0, y: 0, width: this.W, height: this.H, name: "photo" });
    this.imageLayer.add(this.image);

    this.transformer = new Konva.Transformer({
      rotateEnabled: false,
      flipEnabled: false,
      keepRatio: false,
      ignoreStroke: true,
      anchorSize: 8,
      anchorStroke: this.colors.blue,
      anchorFill: "#ffffff",
      anchorCornerRadius: 1,
      borderStroke: this.colors.blue,
      borderStrokeWidth: 1,
      enabledAnchors: ["top-left", "top-center", "top-right", "middle-right",
        "bottom-right", "bottom-center", "bottom-left", "middle-left"],
      // Keep the resized box inside the image (clamp each edge, so it stops at the
      // border instead of freezing) and at least 1 image px. Konva gives absolute
      // (screen) coordinates here, so convert with the current view.
      boundBoxFunc: (oldBox, newBox) => {
        const tl = g.clampPoint(g.toImage({ x: newBox.x, y: newBox.y }, this.view), this.W, this.H);
        const br = g.clampPoint(g.toImage({ x: newBox.x + newBox.width, y: newBox.y + newBox.height }, this.view),
          this.W, this.H);
        if (br.x - tl.x < 1 || br.y - tl.y < 1) return oldBox;
        const a = g.toScreen(tl, this.view), b = g.toScreen(br, this.view);
        return { ...newBox, x: a.x, y: a.y, width: b.x - a.x, height: b.y - a.y };
      },
    });
    this.boxLayer.add(this.transformer);

    // The box being drawn: dark dashes over a solid white outline (DESIGN.md section 6,
    // "Drawing"). Light/dark contrast, not hue, so it shows on any board colour and for
    // colour-blind users (the first version, 1px blue dashes, was hard to see on green).
    this.preview = new Konva.Group({ visible: false, listening: false });
    this.previewHalo = new Konva.Rect({ stroke: "#ffffff", strokeWidth: HALO, strokeScaleEnabled: false });
    this.previewLine = new Konva.Rect({
      stroke: this.colors.primary, strokeWidth: STROKE, strokeScaleEnabled: false, dash: [6, 4],
    });
    this.preview.add(this.previewHalo, this.previewLine);
    this.boxLayer.add(this.preview);

    for (const p of opts.boxes || []) this.addBox(p.name, g.fromApiBox(p.box), { silent: true });

    this.bindDrawing();
    this.bindKeys();
    this.bindZoomPan();
    this.resizeObserver = new ResizeObserver(() => this.resize());
    this.resizeObserver.observe(container);
    this.loadImage(opts.imageUrl);
    // Labels are measured in Geist; re-measure once the font file has loaded.
    document.fonts?.ready.then(() => {
      for (const b of this.boxes.values()) this.placeLabel(b);
      this.boxLayer.batchDraw();
    });
  }

  // --- Image and view ---------------------------------------------------------------------------

  loadImage(url) {
    const img = new Image();
    img.onload = () => {
      this.image.image(img);
      this.fit();
      this.opts.onReady?.();
    };
    img.onerror = () => this.opts.onError?.("Couldn't load the reference photo. Reload the page to try again.");
    img.src = url;
  }

  /** Whole-photo view (also the "Fit" button). */
  fit() {
    const view = g.fitView(this.W, this.H, this.stage.width(), this.stage.height(), FIT_PAD);
    this.fitScale = view.scale;
    this.applyView(view, { fit: true });
  }

  /**
   * Apply a view (stage scale + offset). Zoom and pan only ever change this stage
   * transform; boxes stay in image px, so saved coordinates don't depend on zoom.
   */
  applyView(view, { fit = false } = {}) {
    const offset = g.clampPan(view.offset, view.scale, this.W, this.H, this.stage.width(), this.stage.height());
    this.view = { scale: view.scale, offset };
    this.isFit = fit;
    this.stage.scale({ x: view.scale, y: view.scale });
    this.stage.position(offset);
    for (const b of this.boxes.values()) this.placeLabel(b); // labels stay 1:1 on screen
    this.transformer.forceUpdate();                           // handles are screen-size already
    this.stage.batchDraw();
    this.opts.onView?.(this.view, fit);
  }

  resize() {
    const w = this.container.clientWidth, h = this.container.clientHeight;
    if (w === 0 || h === 0) return; // hidden tab
    if (w === this.stage.width() && h === this.stage.height()) return;
    const wasFit = this.isFit;
    const centre = g.toImage({ x: this.stage.width() / 2, y: this.stage.height() / 2 }, this.view);
    this.stage.size({ width: w, height: h });
    if (wasFit || !this.image.image()) {
      this.fit();
    } else {
      // Zoomed in: keep the zoom and the image point that was in the middle of the panel.
      this.fitScale = g.fitView(this.W, this.H, w, h, FIT_PAD).scale;
      this.applyView({ scale: this.view.scale, offset: { x: w / 2 - centre.x * this.view.scale, y: h / 2 - centre.y * this.view.scale } });
    }
  }

  // --- Zoom and pan (step 6) -------------------------------------------------------------------------

  /** Zoom by `factor` keeping the image point under screen point `at` fixed. */
  zoomAt(at, factor) {
    const scale = g.clampScale(this.view.scale * factor, this.fitScale);
    if (scale === this.view.scale) return;
    this.applyView({ scale, offset: g.zoomOffset(at, this.view, scale) });
  }

  bindZoomPan() {
    // Wheel: zoom centred on the cursor. Non-passive so the page never scrolls
    // while the wheel is over the canvas (Konva's own listener can't promise that).
    this.onWheel = (e) => {
      e.preventDefault();
      if (!this.image.image()) return;
      const rect = this.container.getBoundingClientRect();
      const dy = e.deltaMode === 1 ? e.deltaY * 16 : e.deltaMode === 2 ? e.deltaY * rect.height : e.deltaY;
      this.zoomAt({ x: e.clientX - rect.left, y: e.clientY - rect.top }, Math.exp(-dy * WHEEL_ZOOM));
    };
    this.container.addEventListener("wheel", this.onWheel, { passive: false });

    // Hold Space and drag to pan. While Space is held the boxes stop listening, so a
    // drag that starts on a box pans instead of moving the box.
    this.spaceDown = false;
    this.panning = null;
    this.onSpace = (e) => {
      if (e.code !== "Space") return;
      if (e.type === "keyup" && this.spaceDown) { this.setSpace(false); return; } // always release
      if (isTyping(e.target) || this.container.offsetParent === null) return;
      if (e.target instanceof HTMLButtonElement || e.target.getAttribute?.("role") === "button") return; // Space presses buttons
      e.preventDefault(); // no page scroll
      const down = e.type === "keydown";
      if (down === this.spaceDown) return; // key repeat
      this.setSpace(down);
    };
    window.addEventListener("keydown", this.onSpace);
    window.addEventListener("keyup", this.onSpace);
    this.onBlur = () => this.setSpace(false); // Space released outside the window
    window.addEventListener("blur", this.onBlur);
  }

  setSpace(down) {
    this.spaceDown = down;
    if (down) this.cancelDrawing();
    this.boxLayer.listening(!down);
    if (!down) this.panning = null;
    this.container.style.cursor = down ? (this.panning ? "grabbing" : "grab") : (this.locked ? "default" : "crosshair");
  }

  startPan(e) {
    this.panning = { x: e.evt.clientX, y: e.evt.clientY, offset: { ...this.view.offset } };
    this.container.style.cursor = "grabbing";
  }

  movePan(e) {
    if (!this.panning) return false;
    const p = this.panning;
    this.applyView({ scale: this.view.scale, offset: { x: p.offset.x + e.clientX - p.x, y: p.offset.y + e.clientY - p.y } });
    return true;
  }

  endPan() {
    if (!this.panning) return false;
    this.panning = null;
    this.container.style.cursor = this.spaceDown ? "grab" : "crosshair";
    return true;
  }

  /** Pointer in image px (world coordinates), or null when the pointer is unknown. */
  pointer() {
    return this.stage.getRelativePointerPosition();
  }

  // --- Boxes -------------------------------------------------------------------------------------

  addBox(name, box, { silent = false } = {}) {
    const id = this.nextId++;
    const b = { id, name, box: g.snapBox(box, this.W, this.H) };
    b.halo = new Konva.Rect({ stroke: "#ffffff", strokeWidth: HALO, strokeScaleEnabled: false, listening: false });
    b.rect = new Konva.Rect({
      strokeWidth: STROKE, strokeScaleEnabled: false, draggable: !this.locked, name: "box",
      fill: "rgba(0, 0, 0, 0)", // transparent fill so the whole box is clickable and draggable
    });
    b.tag = new Konva.Tag({ cornerRadius: 2 });
    b.text = new Konva.Text({
      fontFamily: this.colors.font, fontSize: LABEL_FONT, fontStyle: "500", padding: LABEL_PAD,
      fill: this.colors.onDark, wrap: "none", ellipsis: true,
    });
    b.label = new Konva.Label({ listening: false });
    b.label.add(b.tag, b.text);
    this.boxLayer.add(b.halo, b.rect, b.label);
    this.transformer.moveToTop();
    this.boxes.set(id, b);
    this.bindBox(b);
    this.syncBox(b);
    if (!silent) this.changed();
    return id;
  }

  bindBox(b) {
    b.rect.on("pointerdown", (e) => {
      e.cancelBubble = true; // don't start drawing a new box
      this.select(b.id);
    });
    b.rect.on("dragmove", () => {
      const p = g.keepInside({ x: b.rect.x(), y: b.rect.y(), w: b.box.w, h: b.box.h }, this.W, this.H);
      b.rect.position({ x: p.x, y: p.y });
      b.box = { ...b.box, x: p.x, y: p.y };
      this.syncBox(b, { rect: false });
    });
    b.rect.on("dragend", () => {
      b.box = g.snapBox({ x: b.rect.x(), y: b.rect.y(), w: b.box.w, h: b.box.h }, this.W, this.H);
      this.syncBox(b);
      this.changed();
    });
    b.rect.on("transform", () => {
      // Live: follow the transformer with the halo and label (scale is folded at the end).
      const r = b.rect;
      b.box = { x: r.x(), y: r.y(), w: r.width() * r.scaleX(), h: r.height() * r.scaleY() };
      this.syncBox(b, { rect: false });
    });
    b.rect.on("transformend", () => {
      const r = b.rect;
      // Konva's Transformer changes scaleX/scaleY, not width/height: fold the scale
      // into the size and reset it to 1, so the stored box is a plain rectangle.
      b.box = g.foldScale({ x: r.x(), y: r.y(), width: r.width(), height: r.height(),
        scaleX: r.scaleX(), scaleY: r.scaleY() }, this.W, this.H);
      r.scale({ x: 1, y: 1 });
      this.syncBox(b);
      this.changed();
    });
    b.rect.on("mouseenter", () => { if (!this.locked) this.container.style.cursor = "move"; });
    b.rect.on("mouseleave", () => { if (!this.locked) this.container.style.cursor = "crosshair"; });
  }

  /** Push b.box and the selected/annotating style into the Konva nodes. */
  syncBox(b, { rect = true } = {}) {
    const { x, y, w, h } = b.box;
    const sel = this.selected === b.id;
    if (rect) b.rect.setAttrs({ x, y, width: w, height: h, scaleX: 1, scaleY: 1 });
    b.rect.setAttrs({
      stroke: sel ? this.colors.blue : this.colors.primary,
      fill: sel ? "rgba(0, 112, 243, 0.08)" : "rgba(0, 0, 0, 0)",
    });
    b.halo.setAttrs({ x, y, width: w, height: h });
    b.tag.fill(sel ? this.colors.blue : this.colors.primary);
    b.text.text(b.name || "Unnamed");
    b.text.fontStyle(b.name ? "500" : "italic 500");
    this.placeLabel(b);
    this.boxLayer.batchDraw();
  }

  /** Label above the box (inside it if that would leave the image), constant size on screen. */
  placeLabel(b) {
    const s = this.view.scale;
    b.text.width(undefined); // measure the natural width, then cap it
    const natural = b.text.width();
    if (natural > LABEL_MAX_W) b.text.width(LABEL_MAX_W);
    const lh = b.text.height(); // screen px
    const { x, y } = b.box;
    const aboveY = y - lh / s - 2 / s;
    b.label.setAttrs({
      x: Math.max(0, Math.min(x, this.W - b.text.width() / s)),
      y: aboveY < 0 ? y + 2 / s : aboveY,
      scaleX: 1 / s,
      scaleY: 1 / s,
    });
  }

  select(id) {
    if (this.selected === id) return;
    const prev = this.selected;
    this.selected = id;
    for (const pid of [prev, id]) if (pid != null && this.boxes.has(pid)) this.syncBox(this.boxes.get(pid));
    const b = id != null ? this.boxes.get(id) : null;
    if (b) {
      b.halo.moveToTop(); b.rect.moveToTop(); b.label.moveToTop(); // selected box on top of overlaps
      this.transformer.nodes([b.rect]);
      this.transformer.moveToTop();
    } else {
      this.transformer.nodes([]);
    }
    this.boxLayer.batchDraw();
    this.opts.onSelect?.(id);
  }

  remove(id) {
    const b = this.boxes.get(id);
    if (!b || this.locked) return;
    if (this.selected === id) this.select(null);
    b.halo.destroy(); b.rect.destroy(); b.label.destroy();
    this.boxes.delete(id);
    this.boxLayer.batchDraw();
    this.changed();
  }

  rename(id, name) {
    const b = this.boxes.get(id);
    if (!b || b.name === name) return;
    b.name = name;
    this.syncBox(b);
    this.changed();
  }

  /** Boxes in creation order, API format. */
  getBoxes() {
    return [...this.boxes.values()].map((b) => ({ id: b.id, name: b.name, box: g.toApiBox(b.box) }));
  }

  changed() {
    this.opts.onChange?.(this.getBoxes());
  }

  // --- Drawing a new box ----------------------------------------------------------------------------

  bindDrawing() {
    this.container.style.cursor = "crosshair";
    this.stage.on("pointerdown", (e) => {
      if (e.evt.button !== 0) return;
      if (this.spaceDown) { this.startPan(e); return; } // panning works while locked too
      if (this.locked) return;
      if (e.target !== this.stage && e.target !== this.image) return; // on a box or a handle
      const p = this.pointer();
      if (!p) return;
      this.drawing = { start: g.clampPoint(p, this.W, this.H) };
      this.setPreview({ ...this.drawing.start, w: 0, h: 0 });
      this.preview.visible(true);
      this.preview.moveToTop();
    });
    // Window-level move/up: the drag keeps working when the pointer leaves the canvas.
    this.onWinMove = (e) => {
      if (this.movePan(e)) return;
      if (!this.drawing) return;
      this.stage.setPointersPositions(e);
      const p = g.clampPoint(this.pointer(), this.W, this.H);
      const r = g.normRect(this.drawing.start.x, this.drawing.start.y, p.x, p.y);
      this.setPreview(r);
      this.boxLayer.batchDraw();
    };
    this.onWinUp = (e) => {
      if (this.endPan()) return;
      if (!this.drawing) return;
      this.stage.setPointersPositions(e);
      const p = g.clampPoint(this.pointer(), this.W, this.H);
      const r = g.normRect(this.drawing.start.x, this.drawing.start.y, p.x, p.y);
      this.drawing = null;
      this.preview.visible(false);
      if (g.isClick(r.w, r.h, this.view.scale)) {
        this.select(null); // a click on the photo deselects
        this.boxLayer.batchDraw();
        return;
      }
      const id = this.addBox("", r);
      this.select(id);
      this.opts.onAdd?.(id);
    };
    window.addEventListener("pointermove", this.onWinMove);
    window.addEventListener("pointerup", this.onWinUp);
  }

  /** Read-only while the board is being saved/calibrated: no drawing, moving, resizing or deleting. */
  setLocked(locked) {
    this.locked = locked;
    this.cancelDrawing();
    for (const b of this.boxes.values()) b.rect.draggable(!locked);
    this.transformer.resizeEnabled(!locked);
    this.container.style.cursor = locked ? "default" : "crosshair";
    this.container.setAttribute("aria-disabled", String(locked));
    this.boxLayer.batchDraw();
  }

  setPreview(r) {
    const attrs = { x: r.x, y: r.y, width: r.w, height: r.h };
    this.previewHalo.setAttrs(attrs);
    this.previewLine.setAttrs(attrs);
  }

  cancelDrawing() {
    if (!this.drawing) return false;
    this.drawing = null;
    this.preview.visible(false);
    this.boxLayer.batchDraw();
    return true;
  }

  // --- Keyboard ----------------------------------------------------------------------------------------

  bindKeys() {
    this.onKey = (e) => {
      if (isTyping(e.target) || !this.container.isConnected || this.container.offsetParent === null) return;
      if (this.locked) return;
      if ((e.key === "Delete" || e.key === "Backspace") && this.selected != null) {
        e.preventDefault();
        this.remove(this.selected);
      } else if (e.key === "Escape") {
        if (!this.cancelDrawing()) this.select(null);
      }
    };
    window.addEventListener("keydown", this.onKey);
  }

  destroy() {
    window.removeEventListener("pointermove", this.onWinMove);
    window.removeEventListener("pointerup", this.onWinUp);
    window.removeEventListener("keydown", this.onKey);
    window.removeEventListener("keydown", this.onSpace);
    window.removeEventListener("keyup", this.onSpace);
    window.removeEventListener("blur", this.onBlur);
    this.container.removeEventListener("wheel", this.onWheel);
    this.resizeObserver.disconnect();
    this.stage.destroy();
  }
}

/** Keys typed into a field must never delete boxes. */
export function isTyping(el) {
  if (!el) return false;
  const tag = el.tagName;
  return tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || el.isContentEditable;
}
