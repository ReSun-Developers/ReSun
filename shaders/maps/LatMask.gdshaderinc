// Reusable mask between the LATs of neighbouring cells. For any point on the grid it
// gives the share of each of the four cells around the nearest cell corner. A new LAT
// needs nothing here.
//
// Rules:
// - The edge between two LATs lies on the border of their cells and reaches equally far
//   to both sides. The cell on top (higher key) decides its course; the lower cell draws
//   the part that spills over, because a cell cannot draw outside itself.
// - The layers are stacked from the lowest to the highest at the point itself. The
//   result depends only on distances, which do not jump at a cell border, so both
//   sides of every border agree, whatever number of LATs meet there.
// - Where a cliff stands on a border, the ground is torn: the cells do not see each other
//   across it, only around its end, where the ground is whole again.
//
// test/lat_shader_runner.gd translates this file to GDScript to test it without a GPU.
// Keep to the constructs used here: one statement per line, braces on every block.

const int LAT_MAX_TYPES = 32;
// How far the ragged line runs off the cell border to either side, and width of the soft
// edge around the line, both in cells.
const float LAT_RAGGED = 0.09;
const float LAT_SOFT = 0.15;
// Farther from a border than this every cell is full. Must stay below 1/2: then the middle
// of a cell is solid, and only the cells around the nearest corner matter.
const float LAT_REACH = LAT_RAGGED + 0.5 * LAT_SOFT;
// Bits of a cell in the alpha of `lat_cells`.
const int LAT_ON_MAP = 1;
const int LAT_CLIFF_EAST = 2;
const int LAT_CLIFF_SOUTH = 4;

// One texel per cell: x = land type index, y + z * 256 = layer, w = the bits above,
// 0 outside the map.
// Never filtered: a mix of two indices would be a wrong third one.
uniform sampler2D lat_cells : filter_nearest, repeat_disable;
// Bit b of entry a: the land types a and b join without an edge.
uniform int lat_joins[LAT_MAX_TYPES];

// x: order of a cell, layer first, then land type, so two different LATs never tie.
// -1 outside the map. y: its bits.
ivec2 lat_cell(ivec2 cell) {
	ivec2 size = textureSize(lat_cells, 0);
	if (cell.x < 0 || cell.y < 0 || cell.x >= size.x || cell.y >= size.y) {
		return ivec2(-1, 0);
	}
	ivec4 texel = ivec4(round(texelFetch(lat_cells, cell, 0) * 255.0));
	if (texel.w == 0) {
		return ivec2(-1, 0);
	}
	return ivec2((texel.y + texel.z * 256) * LAT_MAX_TYPES + texel.x, texel.w);
}

bool lat_joined(int key_a, int key_b) {
	int a = key_a % LAT_MAX_TYPES;
	int b = key_b % LAT_MAX_TYPES;
	return a == b || ((lat_joins[a] >> b) & 1) == 1;
}

// Integer hash, so every GPU gives the same edges.
float lat_hash(int x, int y) {
	int h = (x * 1619 + y * 31337) & 32767;
	h = (h * ((h * 157 + 7919) & 32767) + y * 71) & 1073741823;
	h = ((h >> 7) * 131 + x * 389) & 32767;
	h = (h * ((h * 73 + 4271) & 32767)) & 1073741823;
	return float((h >> 9) & 1023) / 1023.0;
}

float lat_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = p - i;
	vec2 u = f * f * (vec2(3.0, 3.0) - 2.0 * f);
	int x = int(i.x);
	int y = int(i.y);
	float top = mix(lat_hash(x, y), lat_hash(x + 1, y), u.x);
	float bottom = mix(lat_hash(x, y + 1), lat_hash(x + 1, y + 1), u.x);
	return mix(top, bottom, u.y);
}

// Where the ragged line runs at this point: distance from the cell border in cells,
// positive = into the cell on top. Comes from the position on the grid, not from the cell,
// so it runs on across cell borders.
float lat_ragged(vec2 grid) {
	float n = 0.65 * lat_noise(grid * 2.7) + 0.35 * lat_noise(grid * 7.3);
	return LAT_RAGGED * (2.0 * smoothstep(0.15, 0.85, n) - 1.0);
}

// Share of each of the four cells around the corner nearest to `grid` (in cells):
// 0 north-west, 1 north-east, 2 south-west, 3 south-east. The shares add up to 1.
void lat_weights(vec2 grid, out float weights[4], out int keys[4]) {
	vec2 corner = floor(grid + vec2(0.5, 0.5));
	vec2 r = grid - corner;
	ivec2 first = ivec2(corner) - ivec2(1, 1);
	int own = 0;
	if (r.x >= 0.0) {
		own += 1;
	}
	if (r.y >= 0.0) {
		own += 2;
	}
	for (int i = 0; i < 4; i++) {
		weights[i] = 0.0;
		keys[i] = -1;
	}
	weights[own] = 1.0;
	if (min(abs(r.x), abs(r.y)) >= LAT_REACH) {
		keys[own] = lat_cell(first + ivec2(own % 2, own / 2)).x;
		return;
	}
	float dist[4];
	int bits[4];
	int cliffs = 0;
	for (int i = 0; i < 4; i++) {
		ivec2 cell = lat_cell(first + ivec2(i % 2, i / 2));
		keys[i] = cell.x;
		bits[i] = cell.y;
		float dx = max(r.x * float(1 - 2 * (i % 2)), 0.0);
		float dy = max(r.y * float(1 - 2 * (i / 2)), 0.0);
		dist[i] = sqrt(dx * dx + dy * dy);
		cliffs += cell.y & (LAT_CLIFF_EAST + LAT_CLIFF_SOUTH);
	}
	if (cliffs > 0) {
		// The four cells form a ring around the corner. A cell across a cliff counts only
		// if the rest of the ring is whole, and then from the corner on.
		int side = own ^ 1;
		int front = own ^ 2;
		int across = own ^ 3;
		int row = own - own % 2;
		int column = own % 2;
		bool cut_side = (bits[row] & LAT_CLIFF_EAST) != 0;
		bool cut_front = (bits[column] & LAT_CLIFF_SOUTH) != 0;
		bool far_side = (bits[2 - row] & LAT_CLIFF_EAST) != 0 || keys[front] < 0 || keys[across] < 0;
		bool far_front = (bits[1 - column] & LAT_CLIFF_SOUTH) != 0 || keys[side] < 0 || keys[across] < 0;
		if (cut_side) {
			dist[side] = length(r);
			if (cut_front || far_side || far_front) {
				keys[side] = -1;
			}
		}
		if (cut_front) {
			dist[front] = length(r);
			if (cut_side || far_side || far_front) {
				keys[front] = -1;
			}
		}
		if ((cut_side || far_front) && (cut_front || far_side)) {
			keys[across] = -1;
		}
	}
	int own_type = keys[own] % LAT_MAX_TYPES;
	bool plain = true;
	for (int i = 0; i < 4; i++) {
		if (keys[i] >= 0 && keys[i] % LAT_MAX_TYPES != own_type && dist[i] < LAT_REACH) {
			plain = false;
		}
	}
	if (plain || keys[own] < 0) {
		return;
	}
	weights[own] = 0.0;
	float line = lat_ragged(grid);
	int done = -1;
	for (int pass_index = 0; pass_index < 4; pass_index++) {
		// The next layer up.
		int key = 2147483647;
		for (int i = 0; i < 4; i++) {
			if (keys[i] > done) {
				key = min(key, keys[i]);
			}
		}
		if (key == 2147483647) {
			break;
		}
		int type = key % LAT_MAX_TYPES;
		int nearest = own;
		float d = 2.0;
		float below = 2.0;
		float joined = 2.0;
		float same = 0.0;
		for (int i = 0; i < 4; i++) {
			if (keys[i] == key) {
				if (dist[i] < d) {
					d = dist[i];
					nearest = i;
				}
			} else if (keys[i] >= 0 && keys[i] < key) {
				if (keys[i] % LAT_MAX_TYPES == type) {
					same += weights[i];
				} else if (lat_joined(keys[i], key)) {
					joined = min(joined, dist[i]);
				} else {
					below = min(below, dist[i]);
				}
			}
		}
		// `below - d` is the distance from the border with the lower cells: positive in this
		// layer, negative on them. On higher cells it goes on, so that under their edge the
		// nearer of the lower cells shows.
		float cover = smoothstep(line - 0.5 * LAT_SOFT, line + 0.5 * LAT_SOFT, below - d);
		// Joined land types meet on the border without an edge.
		cover *= smoothstep(0.3, 0.5, joined / max(joined + d, 0.0001));
		if (done < 0) {
			cover = 1.0;
		}
		// Cells of the same LAT on different layers are one patch: its share grows to the
		// larger of both instead of adding up.
		if (cover > same) {
			float rest = (1.0 - cover) / (1.0 - same);
			for (int i = 0; i < 4; i++) {
				if (keys[i] >= 0 && keys[i] % LAT_MAX_TYPES != type) {
					weights[i] *= rest;
				}
			}
			weights[nearest] += cover - same;
		}
		done = key;
	}
}
