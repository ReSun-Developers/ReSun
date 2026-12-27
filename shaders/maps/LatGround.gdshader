// Ground surfaces of the terrain tiles, textured by the LAT of each cell. The texture and
// the mask are looked up by world position, so one material serves flat cells and slopes
// without a seam. Set up by scripts/core/LatGround.gd.
shader_type spatial;
// Burley as in every imported material, so the ground is lit like the cliffs and roads in it.
render_mode cull_disabled, diffuse_burley;

#include "res://shaders/maps/LatMask.gdshaderinc"
#include "res://shaders/maps/SlopeShade.gdshaderinc"

uniform float cell_size = 2.0;
// Grid coordinate of the world origin, in cells.
uniform float grid_center = 0.0;
// Land type index -> layer of the texture arrays. -1: no texture, show the tile's own art.
uniform int lat_slots[LAT_MAX_TYPES];
// Texture layer -> size of one repeat in metres.
uniform float lat_tile_size[LAT_MAX_TYPES];
uniform sampler2DArray lat_albedo : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray lat_normal : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray lat_roughness : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
// The tile's own art, as in its imported material.
uniform sampler2D own_albedo : source_color, hint_default_white, filter_linear_mipmap, repeat_enable;
uniform vec4 own_color : source_color = vec4(1.0);
uniform float own_roughness = 1.0;
// TheaterData.slope_shading.
uniform float slope_shading = 0.0;

varying vec3 world;
// Fall of the ground per metre to the east and to the south.
varying vec2 slope;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	// Tangent space of the top-down projection: texture u is world x, texture v is world z.
	vec3 normal = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	// A model may have its normals upside down; the slope is the same.
	slope = normal.xz * sign(normal.y) / max(abs(normal.y), 0.1);
	vec3 tangent = normalize(vec3(1.0, 0.0, 0.0) - normal * normal.x);
	mat3 to_model = transpose(mat3(MODEL_MATRIX));
	TANGENT = to_model * tangent;
	BINORMAL = to_model * cross(tangent, -normal);
}

void fragment() {
	float weights[4];
	int keys[4];
	vec2 grid = world.xz / cell_size + vec2(grid_center);
	lat_weights(grid, weights, keys);

	// Metres from the corner of the grid, so slabs and other patterns line up with the cells.
	vec2 ground = grid * cell_size;
	// Explicit gradients: the texture reads below sit in branches.
	vec2 ground_dx = dFdx(ground);
	vec2 ground_dy = dFdy(ground);
	vec2 uv_dx = dFdx(UV);
	vec2 uv_dy = dFdy(UV);
	vec3 albedo = vec3(0.0);
	vec2 normal = vec2(0.0);
	float roughness = 0.0;
	for (int i = 0; i < 4; i++) {
		if (weights[i] <= 0.0) {
			continue;
		}
		int slot = lat_slots[max(keys[i], 0) % LAT_MAX_TYPES];
		float weight = weights[i];
		// One read for all cells that show the same texture.
		for (int j = i + 1; j < 4; j++) {
			if (weights[j] > 0.0 && lat_slots[max(keys[j], 0) % LAT_MAX_TYPES] == slot) {
				weight += weights[j];
				weights[j] = 0.0;
			}
		}
		if (slot < 0) {
			albedo += weight * own_color.rgb * textureGrad(own_albedo, UV, uv_dx, uv_dy).rgb;
			normal += weight * vec2(0.5);
			roughness += weight * own_roughness;
		} else {
			float scale = 1.0 / lat_tile_size[slot];
			vec3 uv = vec3(ground * scale, float(slot));
			albedo += weight * textureGrad(lat_albedo, uv, ground_dx * scale, ground_dy * scale).rgb;
			normal += weight * textureGrad(lat_normal, uv, ground_dx * scale, ground_dy * scale).rg;
			roughness += weight * textureGrad(lat_roughness, uv, ground_dx * scale, ground_dy * scale).r;
		}
	}
	ALBEDO = albedo * slope_shade(slope, slope_shading);
	NORMAL_MAP = vec3(normal, 1.0);
	ROUGHNESS = roughness;
}
