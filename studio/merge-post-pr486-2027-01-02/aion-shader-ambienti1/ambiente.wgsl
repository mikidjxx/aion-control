
// AION ambiente arena - WGSL (WebGPU PC Mirko)
fn hash(p: vec2f) -> f32 { return fract(sin(dot(p, vec2f(127.1, 311.7))) * 43758.5453); }
fn noise(p: vec2f) -> f32 { let i = floor(p); var f = fract(p); f = f*f*(3.0-2.0*f);
  return mix(mix(hash(i), hash(i+vec2f(1.,0.)), f.x),
             mix(hash(i+vec2f(0.,1.)), hash(i+vec2f(1.,1.)), f.x), f.y); }
