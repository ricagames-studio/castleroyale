import {
  BlendMode,
  ClipOp,
  FilterMode,
  MipmapMode,
  PaintStyle,
  Skia,
  StrokeCap,
  TileMode,
  type SkCanvas,
  type SkImage,
} from '@shopify/react-native-skia';

import sprites from '../../../../assets/map/map_sprites.json';
import {
  GROUND_TILES,
  placeNoise,
  spriteRect,
  type Placement,
  type Sprite,
  type SpriteName,
} from './scenery';

const SPRITES: Record<SpriteName, Sprite> = sprites;

/** The field under everything, from edge to edge. It stays put when more map is loaded. */
export function drawField(
  canvas: SkCanvas,
  ground: SkImage,
  map: { width: number; height: number; minX: number; minY: number },
  tileSize: number,
): void {
  const matrix = Skia.Matrix();
  matrix.translate(-(map.minX % GROUND_TILES) * tileSize, -(map.minY % GROUND_TILES) * tileSize);
  const scale = (tileSize * GROUND_TILES) / ground.width();
  matrix.scale(scale, scale);
  const paint = Skia.Paint();
  paint.setShader(
    ground.makeShaderOptions(
      TileMode.Repeat,
      TileMode.Repeat,
      FilterMode.Linear,
      MipmapMode.Linear,
      matrix,
    ),
  );
  canvas.drawRect(Skia.XYWHRect(0, 0, map.width, map.height), paint);
  tintField(canvas, map, tileSize);
}

/** Dry crests, damp hollows and sunlit grass: far wider than one repeat of the picture, which they hide. */
const FIELD_TINTS = [
  { color: '#c9a04a', alpha: 0.2, share: 0.34, salt: 201 },
  { color: '#173d0e', alpha: 0.27, share: 0.3, salt: 211 },
  { color: '#e6cf7c', alpha: 0.17, share: 0.26, salt: 221 },
] as const;

function tintField(
  canvas: SkCanvas,
  map: { width: number; height: number; minX: number; minY: number },
  tileSize: number,
): void {
  const mask = getSoftMask();
  if (!mask) return;
  const source = Skia.XYWHRect(0, 0, 64, 64);
  const [columns, rows] = [map.width / tileSize, map.height / tileSize];
  canvas.save();
  canvas.clipRect(Skia.XYWHRect(0, 0, map.width, map.height), ClipOp.Intersect, false);
  for (const { color, alpha, share, salt } of FIELD_TINTS) {
    const spots = [];
    // By the place on the map, so that it stays put when more map is loaded.
    for (let y = map.minY - 3; y < map.minY + rows + 3; y += 1) {
      for (let x = map.minX - 3; x < map.minX + columns + 3; x += 1) {
        if (placeNoise(x, y, salt) > share) continue;
        const radius = (0.9 + 1.9 * placeNoise(x, y, salt + 1)) * tileSize;
        const atX = (x - map.minX + placeNoise(x, y, salt + 2)) * tileSize;
        const atY = (y - map.minY + placeNoise(x, y, salt + 3)) * tileSize;
        spots.push(Skia.RSXform(radius / 32, 0, atX - radius, atY - radius));
      }
    }
    const tint = Skia.Paint();
    tint.setColorFilter(Skia.ColorFilter.MakeBlend(Skia.Color(color), BlendMode.SrcIn));
    tint.setAlphaf(alpha);
    canvas.drawAtlas(mask, Array(spots.length).fill(source), spots, tint, undefined, undefined, {
      filter: FilterMode.Linear,
      mipmap: MipmapMode.None,
    });
  }
  canvas.restore();
}

// One 16 KiB mask for the whole field, whatever the size of the map.
let softMask: SkImage | undefined;
function getSoftMask() {
  if (softMask) return softMask;
  const surface = Skia.Surface.Make(64, 64);
  if (!surface) return undefined;
  const paint = Skia.Paint();
  paint.setShader(
    Skia.Shader.MakeRadialGradient(
      Skia.Point(32, 32),
      32,
      ['#ffffffff', '#ffffffc0', '#ffffff48', '#ffffff00'].map((color) => Skia.Color(color)),
      [0, 0.35, 0.7, 1],
      TileMode.Clamp,
    ),
  );
  surface.getCanvas().clear(Skia.Color('transparent'));
  surface.getCanvas().drawCircle(32, 32, 32, paint);
  softMask = surface.makeImageSnapshot();
  surface.dispose();
  return softMask;
}

/** The same for the same place, however much map is loaded: only the part inside the tile counts. */
const grainOf = ({ x, y }: Placement, salt: number) =>
  placeNoise(Math.round((x % 1) * 256), Math.round((y % 1) * 256), salt);

/** A flat stamp about its middle, turned by the place it is on, so that no edge repeats along the way. */
function stamp(point: Placement, sprite: Sprite, size: number, tileSize: number) {
  const angle = 6.283 * grainOf(point, 31);
  const scale = size / sprite.width;
  const [cos, sin] = [scale * Math.cos(angle), scale * Math.sin(angle)];
  const [w, h] = [sprite.width / 2, sprite.height / 2];
  return Skia.RSXform(
    cos,
    sin,
    point.x * tileSize - cos * w + sin * h,
    point.y * tileSize - sin * w - cos * h,
  );
}

// One CPU-backed 16 KiB mask, independent of map size and camera scale.
let channelMask: SkImage | undefined;
function getChannelMask() {
  if (channelMask) return channelMask;
  const surface = Skia.Surface.Make(64, 64);
  if (!surface) return undefined;
  const depth = Skia.Paint();
  depth.setShader(
    Skia.Shader.MakeRadialGradient(
      Skia.Point(32, 32),
      32,
      [Skia.Color('#0b2a3050'), Skia.Color('#0f353a34'), Skia.Color('#14404400')],
      [0, 0.55, 1],
      TileMode.Clamp,
    ),
  );
  surface.getCanvas().clear(Skia.Color('transparent'));
  surface.getCanvas().drawCircle(32, 32, 32, depth);
  channelMask = surface.makeImageSnapshot();
  surface.dispose();
  return channelMask;
}

/** Steps of a tile between the points that are asked how far the bank is. */
const DEPTH_STEPS = 4;
const DEEP_SIDES = [
  [2, 0],
  [-2, 0],
  [0, 2],
  [0, -2],
  [1, 1],
  [-1, 1],
  [1, -1],
  [-1, -1],
] as const;

/** Stamps over the water that has no bank within half a tile: none in a river one tile wide. */
export function deepWater(points: readonly Placement[]): Placement[] {
  const wet = new Map<number, readonly [column: number, row: number]>();
  const keyOf = (column: number, row: number) => (row + 64) * 65536 + column + 64;
  for (const { x, y, scale = 1 } of points) {
    const reach = 0.44 * scale * DEPTH_STEPS;
    const [atX, atY] = [x * DEPTH_STEPS, y * DEPTH_STEPS];
    for (let row = Math.ceil(atY - reach); row <= atY + reach; row += 1) {
      for (let column = Math.ceil(atX - reach); column <= atX + reach; column += 1) {
        if (Math.hypot(column - atX, row - atY) <= reach)
          wet.set(keyOf(column, row), [column, row]);
      }
    }
  }
  const deep: Placement[] = [];
  for (const [column, row] of wet.values()) {
    if (DEEP_SIDES.every(([dx, dy]) => wet.has(keyOf(column + dx, row + dy)))) {
      deep.push({ sprite: 'water', x: column / DEPTH_STEPS, y: row / DEPTH_STEPS });
    }
  }
  return deep;
}

/** Batch dry sand separately from the damp strip aligned to the actual waterline. */
function drawRiverLayer(
  canvas: SkCanvas,
  atlas: SkImage,
  layer: 'shore' | 'water',
  placements: readonly Placement[],
  start: number,
  end: number,
  tileSize: number,
  paint: ReturnType<typeof Skia.Paint>,
): void {
  const sprite = SPRITES[layer];
  const source = Skia.XYWHRect(sprite.x, sprite.y, sprite.width, sprite.height);
  const linear = { filter: FilterMode.Linear, mipmap: MipmapMode.Linear };
  const points = placements.slice(start, end);
  /** Every stamp at `share` of its size, in one call. */
  const lay = (share: number, ink: ReturnType<typeof Skia.Paint>, stamps = points) =>
    canvas.drawAtlas(
      atlas,
      Array(stamps.length).fill(source),
      stamps.map((point) =>
        stamp(point, sprite, share * sprite.tiles * (point.scale ?? 1) * tileSize, tileSize),
      ),
      ink,
      undefined,
      undefined,
      linear,
    );
  const tinted = (color: string) => {
    const ink = Skia.Paint();
    ink.setColorFilter(Skia.ColorFilter.MakeBlend(Skia.Color(color), BlendMode.SrcATop));
    return ink;
  };
  if (layer === 'shore') {
    // Trodden, darker grass before the gravel starts.
    lay(1.16, tinted('#4d5426b8'));
    lay(1.04, paint);
    return;
  }
  // Wet earth, then the shallows over the gravel, then the channel.
  lay(1.1, tinted('#4a3a28e0'));
  lay(1.0, tinted('#98905ab0'));
  lay(0.9, tinted('#647f66a8'));
  // Where the water is wide the stamps are far apart, and no shallows may show between them.
  const deep = [...points, ...deepWater(points)];
  lay(0.78, paint, deep);
  const mask = getChannelMask();
  if (mask) {
    const rect = Skia.XYWHRect(0, 0, 64, 64);
    const channel = deep.map(({ x, y, scale = 1 }) => {
      const r = scale * tileSize * 0.43;
      return Skia.RSXform(r / 32, 0, x * tileSize - r, y * tileSize - r);
    });
    canvas.drawAtlas(mask, Array(channel.length).fill(rect), channel, paint);
  }
  drawRipples(canvas, points, tileSize);
}

/** The sky on the water: short strokes, many faint and a few bright, in two calls. */
function drawRipples(canvas: SkCanvas, points: readonly Placement[], tileSize: number): void {
  const layers = [
    { color: '#a9c4bd', alpha: 0.11, width: 0.018, share: 0.26, salt: 41 },
    { color: '#f3ead0', alpha: 0.2, width: 0.01, share: 0.07, salt: 51 },
  ];
  for (const { color, alpha, width, share, salt } of layers) {
    const path = Skia.Path.Make();
    for (const point of points) {
      if (grainOf(point, salt) > share) continue;
      const reach = 0.27 * (point.scale ?? 1);
      const x = point.x + (grainOf(point, salt + 1) * 2 - 1) * reach;
      const y = point.y + (grainOf(point, salt + 2) * 2 - 1) * reach;
      const half = 0.025 + 0.055 * grainOf(point, salt + 3);
      path.moveTo((x - half) * tileSize, y * tileSize);
      path.quadTo(
        x * tileSize,
        (y - 0.014) * tileSize,
        (x + half) * tileSize,
        (y + 0.006) * tileSize,
      );
    }
    const ink = Skia.Paint();
    ink.setStyle(PaintStyle.Stroke);
    ink.setStrokeCap(StrokeCap.Round);
    ink.setStrokeWidth(width * tileSize);
    ink.setColor(Skia.Color(color));
    ink.setAlphaf(alpha);
    ink.setAntiAlias(true);
    canvas.drawPath(path, ink);
  }
}

/** Trodden verge, beaten earth and the ruts of the carts. */
function drawRoad(
  canvas: SkCanvas,
  atlas: SkImage,
  points: readonly Placement[],
  tileSize: number,
  paint: ReturnType<typeof Skia.Paint>,
): void {
  const sprite = SPRITES.road;
  const sources = Array(points.length).fill(
    Skia.XYWHRect(sprite.x, sprite.y, sprite.width, sprite.height),
  );
  const lay = (share: (point: Placement) => number, ink: ReturnType<typeof Skia.Paint>) =>
    canvas.drawAtlas(
      atlas,
      sources,
      points.map((point) =>
        stamp(point, sprite, share(point) * sprite.tiles * (point.scale ?? 1) * tileSize, tileSize),
      ),
      ink,
      undefined,
      undefined,
      { filter: FilterMode.Linear, mipmap: MipmapMode.Linear },
    );
  const verge = Skia.Paint();
  verge.setColorFilter(Skia.ColorFilter.MakeBlend(Skia.Color('#5e5528c8'), BlendMode.SrcATop));
  verge.setAlphaf(0.62);
  lay((point) => 1.22 + 0.3 * grainOf(point, 61), verge);
  lay((point) => 0.84 + 0.24 * grainOf(point, 62), paint);

  // Where roads meet the wheels go every way, and the drive of a city is too short to be worn.
  const cellOf = ({ x, y }: Placement) => Math.floor(y * 4) * 65536 + Math.floor(x * 4);
  const crowd = new Map<number, number>();
  for (const point of points) crowd.set(cellOf(point), (crowd.get(cellOf(point)) ?? 0) + 1);
  const isWorn = (point: Placement) => (point.scale ?? 1) > 0.9 && crowd.get(cellOf(point))! < 5;
  /** From 0 to 1, slowly along the road. */
  const drift = (index: number, salt: number) => {
    const near = points.slice(Math.max(0, index - 3), index + 4);
    const mean = near.reduce((sum, point) => sum + grainOf(point, salt), 0) / near.length;
    return Math.min(1, Math.max(0, 0.5 + 1.8 * (mean - 0.5)));
  };

  const ruts = Skia.Path.Make();
  const link = (start: number, end: number) => {
    const [from, to] = [points[start]!, points[end]!];
    if (!isWorn(from) || !isWorn(to)) return;
    const [dx, dy] = [to.x - from.x, to.y - from.y];
    const length = Math.hypot(dx, dy);
    if (length < 0.01) return;
    // Both ways of walking the road, so that the ruts of two stretches meet on the same side.
    const turn = dy < 0 || (dy === 0 && dx < 0) ? -1 : 1;
    const [sideX, sideY] = [(-dy / length) * turn, (dx / length) * turn];
    for (const side of [-1, 1]) {
      // Each wheel leaves its own track, and loses it on hard ground.
      const salt = side < 0 ? 63 : 65;
      if (drift(start, salt) < 0.45) continue;
      const [a, b] = [start, end].map((at) => side * (0.032 + 0.045 * drift(at, salt + 1))) as [
        number,
        number,
      ];
      ruts.moveTo((from.x + sideX * a) * tileSize, (from.y + sideY * a) * tileSize);
      ruts.lineTo((to.x + sideX * b) * tileSize, (to.y + sideY * b) * tileSize);
    }
  };
  // The stamps of a stretch follow one another. Where one ends, the next stretch starts beside it.
  const ends: number[] = [];
  points.forEach((point, index) => {
    const [before, after] = [points[index - 1], points[index + 1]];
    const follows = (other: Placement | undefined) =>
      other !== undefined && Math.hypot(other.x - point.x, other.y - point.y) < 0.13;
    if (follows(after)) link(index, index + 1);
    if (!follows(before) || !follows(after)) ends.push(index);
  });
  ends.forEach((start, index) => {
    const from = points[start]!;
    for (const end of ends.slice(index + 1)) {
      const to = points[end]!;
      if (Math.hypot(to.x - from.x, to.y - from.y) < 0.13) link(start, end);
    }
  });
  const ink = Skia.Paint();
  ink.setStyle(PaintStyle.Stroke);
  ink.setStrokeCap(StrokeCap.Round);
  ink.setAntiAlias(true);
  ink.setColor(Skia.Color('#4a2f17'));
  for (const [width, alpha] of [
    [0.07, 0.09],
    [0.026, 0.13],
  ] as const) {
    ink.setStrokeWidth(width * tileSize);
    ink.setAlphaf(alpha);
    canvas.drawPath(ruts, ink);
  }
}

export function drawPlacements(
  canvas: SkCanvas,
  atlas: SkImage,
  placements: readonly Placement[],
  tileSize: number,
): void {
  const paint = Skia.Paint();
  let shade: ReturnType<typeof Skia.Paint> | undefined;
  for (let index = 0; index < placements.length; index++) {
    const placement = placements[index]!;
    if (placement.sprite === 'water' || placement.sprite === 'shore') {
      const start = index;
      while (placements[index + 1]?.sprite === placement.sprite) index++;
      drawRiverLayer(
        canvas,
        atlas,
        placement.sprite,
        placements,
        start,
        index + 1,
        tileSize,
        paint,
      );
      continue;
    }
    if (placement.sprite === 'road') {
      const start = index;
      while (placements[index + 1]?.sprite === 'road') index++;
      drawRoad(canvas, atlas, placements.slice(start, index + 1), tileSize, paint);
      continue;
    }
    const sprite = SPRITES[placement.sprite];
    const { x, y, width, height } = spriteRect(placement, sprite);
    if (placement.sprite.startsWith('bridge_')) {
      if (!shade) {
        shade = Skia.Paint();
        shade.setShader(
          Skia.Shader.MakeRadialGradient(
            Skia.Point(0, 0),
            1,
            [Skia.Color('#06191ed9'), Skia.Color('#07212b99'), Skia.Color('#08222b00')],
            [0, 0.56, 1],
            TileMode.Clamp,
          ),
        );
      }
      // Project the deck onto the water, leaving the abutments in sunlight.
      const eastWest = placement.sprite.startsWith('bridge_we');
      canvas.save();
      canvas.translate((placement.x + 0.09) * tileSize, (placement.y + 0.08) * tileSize);
      canvas.scale(tileSize * (eastWest ? 0.61 : 0.49), tileSize * (eastWest ? 0.48 : 0.63));
      canvas.drawCircle(0, 0, 1, shade);
      canvas.restore();
    }
    canvas.drawImageRectOptions(
      atlas,
      Skia.XYWHRect(sprite.x, sprite.y, sprite.width, sprite.height),
      Skia.XYWHRect(x * tileSize, y * tileSize, width * tileSize, height * tileSize),
      FilterMode.Linear,
      MipmapMode.Linear,
      paint,
    );
  }
}
