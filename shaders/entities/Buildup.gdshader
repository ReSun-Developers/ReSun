shader_type spatial;

// One material per clip instance. The playhead also runs backwards during a sale.
uniform float buildup_progress;
uniform float noise_strength;
uniform float grain_size;
uniform float color_start;
uniform float color_end;

float grain_cell(vec2 cell) {
    vec3 h = fract(cell.xyx * vec3(0.1031, 0.1030, 0.0973));
    h += dot(h, h.yzx + 33.33);
    return fract((h.x + h.y) * h.z);
}

void shade_buildup(vec2 uv, inout vec3 albedo, inout float ao, inout float depth,
                   inout float roughness_value, inout float metal, inout vec3 emission) {
    float p = buildup_progress;
    if (p >= color_end) {
        return;
    }

    // Sample in texture space so the grain follows each moving part.
    vec2 cell = uv / grain_size;
    float grain = 0.70 * (grain_cell(floor(cell * 418.0)) - 0.5)
                + 0.30 * (grain_cell(floor(cell * 730.0) + 71.0) - 0.5);
    // Panel relief emerges before the paint, even while the surface is grey.
    float detail_end = min(0.65, color_end);
    float details = smoothstep(min(0.025, detail_end * 0.5), detail_end, p);
    float value = dot(albedo, vec3(0.27, 0.65, 0.08));
    float grey = mix(0.185, 0.076 + 1.07 * value, details) * (1.0 + grain * noise_strength);
    float color = clamp((p - color_start) / max(color_end - color_start, 0.0001), 0.0, 1.0);
    albedo = mix(vec3(grey) * vec3(1.047, 1.015, 0.935), albedo, color);
    ao = mix(1.0, ao, 0.065 + details * 0.935);
    depth *= details;
    roughness_value = mix(0.85, roughness_value, details);
    metal = mix(0.04, metal, color);
    emission *= color;
}

#define BUILDUP
#include "TeamColor.gdshaderinc"
