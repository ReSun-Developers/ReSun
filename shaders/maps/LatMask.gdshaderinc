// Reusable mask between the LATs of neighbouring cells. For any point on the grid it
// gives the share of each cell of the surrounding 3x3 block. A new LAT needs nothing here.
//
// Rules:
// - A cell holds the edge towards the cells below it (lower key), inside itself.
//   Nothing spills onto lower cells, so the ground around a patch stays full.
// - The layers are stacked from the lowest to the highest at the point itself. The
//   result depends only on distances, which do not jump at a cell border, so both
//   sides of every border agree, whatever number of LATs meet there.
//
// test/lat_shader_runner.gd translates this file to GDScript to test it without a GPU.
// Keep to the constructs used here: one statement per line, braces on every block.

const int LAT_MAX_TYPES = 32;
// Deepest cut of the ragged line into the cell, and width of the soft edge behind it,
// both in cells. The sum must stay below 1/3: then a strip of one cell keeps a solid
// middle, and cells outside the 3x3 block have no share.
const float LAT_RAGGED = 0.18;
const float LAT_SOFT = 0.15;

// One texel per cell: x = land type index, y + z * 256 = layer, w = 0 outside the map.
// Never filtered: a mix of two indices would be a wrong third one.
uniform sampler2D lat_cells : filter_nearest, repeat_disable;
// Bit b of entry a: the land types a and b join without an edge.
uniform int lat_joins[LAT_MAX_TYPES];

// Order of a cell: layer first, then land type, so two different LATs never tie.
// -1 outside the map.
int lat_cell_key(ivec2 cell) {
	ivec2 size = textureSize(lat_cells, 0);
	if (cell.x < 0 || cell.y < 0 || cell.x >= size.x || cell.y >= size.y) {
		return -1;
	}
	ivec4 texel = ivec4(round(texelFetch(lat_cells, cell, 0) * 255.0));
	if (texel.w == 0) {
		return -1;
	}
	return (texel.y + texel.z * 256) * LAT_MAX_TYPES + texel.x;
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

// How far the edge is cut into the cell at this point, in cells. Comes from the position
// on the grid, not from the cell, so it runs on across cell borders.
float lat_ragged(vec2 grid) {
	float n = 0.65 * lat_noise(grid * 2.7) + 0.35 * lat_noise(grid * 7.3);
	return LAT_RAGGED * smoothstep(0.15, 0.85, n);
}

// Distance along one axis from a point inside a cell to the neighbour on that side.
float lat_gap(float position, int side) {
	if (side < 0) {
		return position;
	}
	if (side > 0) {
		return 1.0 - position;
	}
	return 0.0;
}

// Share of each cell of the 3x3 block around `grid` (in cells). Entry i is the cell at
// the offset (i % 3 - 1, i / 3 - 1). The shares add up to 1.
void lat_weights(vec2 grid, out float weights[9], out int keys[9]) {
	vec2 cell = floor(grid);
	vec2 f = grid - cell;
	float dist[9];
	bool uniform_block = true;
	int own = lat_cell_key(ivec2(cell));
	for (int i = 0; i < 9; i++) {
		int x = i % 3 - 1;
		int y = i / 3 - 1;
		weights[i] = 0.0;
		keys[i] = lat_cell_key(ivec2(cell) + ivec2(x, y));
		float dx = lat_gap(f.x, x);
		float dy = lat_gap(f.y, y);
		dist[i] = sqrt(dx * dx + dy * dy);
		if (keys[i] >= 0 && keys[i] < own) {
			uniform_block = false;
		}
	}
	if (uniform_block) {
		weights[4] = 1.0;
		return;
	}
	float ragged = lat_ragged(grid);
	int done = -1;
	for (int pass_index = 0; pass_index < 9; pass_index++) {
		// The next layer up. Layers above the own cell never reach into it.
		int key = own + 1;
		for (int i = 0; i < 9; i++) {
			if (keys[i] > done && keys[i] < key) {
				key = keys[i];
			}
		}
		if (key > own) {
			break;
		}
		int nearest = 4;
		float d = 2.0;
		float below = 1.0;
		float edge = 1.0;
		for (int i = 0; i < 9; i++) {
			if (keys[i] == key) {
				if (dist[i] < d) {
					d = dist[i];
					nearest = i;
				}
			} else if (keys[i] >= 0 && keys[i] < key) {
				below = min(below, dist[i]);
				if (!lat_joined(keys[i], key)) {
					edge = min(edge, dist[i]);
				}
			}
		}
		// Second factor: under the edge of a higher cell the nearer of the lower cells shows.
		float cover = smoothstep(ragged, ragged + LAT_SOFT, edge);
		cover *= smoothstep(0.3, 0.5, below / max(below + d, 0.0001));
		for (int i = 0; i < 9; i++) {
			weights[i] *= 1.0 - cover;
		}
		weights[nearest] += cover;
		done = key;
	}
}
