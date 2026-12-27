shader_type spatial;

// TeamColor for a unit that is leaving a factory. Units have it only on their way
// out, because a shader with `discard` costs more.
#define EXIT_CLIP
#include "TeamColor.gdshaderinc"
