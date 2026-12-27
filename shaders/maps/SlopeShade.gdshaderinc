// Lightens or darkens slopes by the side they face, on top of the light of the scene. The
// sun alone leaves some sides as bright as flat ground, and slopes cannot be built on, so
// they have to stand out. How strong it is comes from `TheaterData.slope_shading`.
//
// test/lat_shader_runner.gd translates this file, see LatMask.gdshaderinc.

// Where the light comes from, seen from above (x = east, y = south). Close to the sun of the
// game, so that both agree, but turned 22.5 degrees off the grid: slopes face one of eight
// sides, and none of them is square to it and would look like flat ground.
const vec2 SLOPE_LIGHT = vec2(-0.383, 0.924);

// Factor for the colour of the ground. `slope` is how far the ground falls per metre to the
// east and to the south. It depends on nothing else, so one slope over many cells has
// one shade, and flat ground keeps its colour exactly.
float slope_shade(vec2 slope, float strength) {
	return pow(2.0, strength * dot(slope, SLOPE_LIGHT));
}
