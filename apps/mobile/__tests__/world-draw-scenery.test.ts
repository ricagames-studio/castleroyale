import type { SkCanvas, SkImage } from '@shopify/react-native-skia';

import { deepWater, drawField, drawPlacements } from '../src/features/world/rendering/drawScenery';
import type { Placement } from '../src/features/world/rendering/scenery';

type Spot = { scos: number; ssin: number; tx: number; ty: number };

jest.mock('@shopify/react-native-skia', () => {
  const paint = () => ({
    setShader: jest.fn(),
    setColorFilter: jest.fn(),
    setAlphaf: jest.fn(),
    setStyle: jest.fn(),
    setStrokeCap: jest.fn(),
    setStrokeWidth: jest.fn(),
    setColor: jest.fn(),
    setAntiAlias: jest.fn(),
  });
  const path = () => ({ moveTo: jest.fn(), lineTo: jest.fn(), quadTo: jest.fn() });
  return {
    BlendMode: {},
    ClipOp: {},
    FilterMode: {},
    MipmapMode: {},
    PaintStyle: {},
    StrokeCap: {},
    TileMode: {},
    Skia: {
      Color: (color: string) => color,
      ColorFilter: { MakeBlend: jest.fn() },
      Matrix: () => ({ translate: jest.fn(), scale: jest.fn() }),
      Paint: paint,
      Path: { Make: path },
      Point: (x: number, y: number) => ({ x, y }),
      RSXform: (scos: number, ssin: number, tx: number, ty: number) => ({ scos, ssin, tx, ty }),
      Shader: { MakeRadialGradient: jest.fn() },
      Surface: {
        Make: () => ({
          getCanvas: () => ({ clear: jest.fn(), drawCircle: jest.fn() }),
          makeImageSnapshot: () => ({}),
          dispose: jest.fn(),
        }),
      },
      XYWHRect: (x: number, y: number, width: number, height: number) => ({ x, y, width, height }),
    },
  };
});

const TILE = 40;
const picture = { width: () => 1024, makeShaderOptions: jest.fn() } as unknown as SkImage;

function record(draw: (canvas: SkCanvas) => void) {
  const canvas = {
    clipRect: jest.fn(),
    drawAtlas: jest.fn(),
    drawImageRectOptions: jest.fn(),
    drawPath: jest.fn(),
    drawRect: jest.fn(),
    restore: jest.fn(),
    save: jest.fn(),
  };
  draw(canvas as unknown as SkCanvas);
  return canvas;
}

/** The spots of the wide tints, in tiles of the world. */
function tints(minX: number, minY: number, columns: number, rows: number): string[] {
  const map = { width: columns * TILE, height: rows * TILE, minX, minY };
  const canvas = record((to) => drawField(to, picture, map, TILE));
  return canvas.drawAtlas.mock.calls.flatMap((call, tint) =>
    (call[2] as Spot[]).map(({ scos, tx, ty }) =>
      [tint, scos, tx / TILE + minX, ty / TILE + minY].map((part) => part.toFixed(3)).join(' '),
    ),
  );
}

const line = (sprite: 'road' | 'water' | 'shore', count: number): Placement[] =>
  Array.from({ length: count }, (_, step) => ({ sprite, x: 1.5 + step / 12, y: 2.5 }));

describe('how the scenery is drawn', () => {
  it('keeps the tints of the field in place when more map is loaded around it', () => {
    const before = tints(20, 14, 9, 9);
    const after = new Set(tints(17, 12, 15, 14));
    expect(before.length).toBeGreaterThan(20);
    expect(before.filter((spot) => !after.has(spot))).toEqual([]);
  });

  it.each(['road', 'water', 'shore'] as const)(
    'draws a long stretch of %s in as many calls as a short one',
    (sprite) => {
      const calls = (count: number) => {
        const canvas = record((to) => drawPlacements(to, picture, line(sprite, count), TILE));
        expect(canvas.drawImageRectOptions).not.toHaveBeenCalled();
        return canvas.drawAtlas.mock.calls.length + canvas.drawPath.mock.calls.length;
      };
      expect(calls(200)).toBe(calls(12));
    },
  );

  it('fills the middle of a lake, and leaves a river one tile wide as it is', () => {
    expect(deepWater(line('water', 40))).toEqual([]);
    const lake = [0, 0.5, 1, 1.5, 2].flatMap((down) =>
      line('water', 30).map((stamp) => ({ ...stamp, y: stamp.y + down })),
    );
    const deep = deepWater(lake);
    expect(deep.some(({ x, y }) => x === 2.75 && y === 3.5)).toBe(true);
    expect(deep.every(({ y }) => y > 2.4 && y < 4.6)).toBe(true);
  });
});
