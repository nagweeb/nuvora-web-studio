/**
 * The blue light answers the pointer. A transparent layer over the film adds light where the picture is already blue, most of it
 * near the pointer, and lets a little fall on the metal around it. The two glints on the button turn toward the pointer.
 */
const VERTEX = 'attribute vec2 p;varying vec2 v;void main(){v=p*.5+.5;gl_Position=vec4(p,0.,1.);}';
const FRAGMENT = `precision mediump float;varying vec2 v;uniform sampler2D film;uniform vec2 at;uniform vec2 on;uniform float wide;
float blue(vec2 q){vec3 c=texture2D(film,q).rgb;return smoothstep(.16,.55,c.b-max(c.r,c.g));}
void main(){
  vec2 q=vec2(v.x,1.-v.y);vec3 c=texture2D(film,q).rgb;
  float d=length((q-at)*vec2(wide,1.));float near=exp(-d*d*13.)*on.x;float lift=.22*on.x+near;
  float glow=0.;
  for(int i=0;i<10;i++){float a=float(i)*.6283;vec2 r=vec2(cos(a)/wide,sin(a));glow+=blue(q+r*.013)*.06+blue(q+r*.034)*.035;}
  float grey=max(c.r,max(c.g,c.b));
  vec3 light=vec3(.10,.24,1.)*(blue(q)*.55+glow*.62)*lift+vec3(.30,.42,1.)*blue(q)*near*.45+vec3(.05,.11,.5)*grey*grey*near*.42;
  gl_FragColor=vec4(light,0.);
}`;

export function glint(hero: HTMLElement, current: () => HTMLVideoElement | null) {
  const canvas = hero.querySelector<HTMLCanvasElement>('[data-light]')!;
  const box = hero.querySelector<HTMLElement>('[data-box]')!;
  const start = hero.querySelector<HTMLElement>('[data-start]')!;
  const picture = hero.querySelector<HTMLImageElement>('[data-last]')!;
  const gl = canvas.getContext('webgl', { alpha: true, premultipliedAlpha: true, antialias: false, depth: false, powerPreference: 'low-power' });
  let draw: ((x: number, y: number, on: number) => void) | null = null;
  if (gl) {
    const make = (type: number, text: string) => { const shader = gl.createShader(type)!; gl.shaderSource(shader, text); gl.compileShader(shader); return shader; };
    const program = gl.createProgram()!;
    gl.attachShader(program, make(gl.VERTEX_SHADER, VERTEX));
    gl.attachShader(program, make(gl.FRAGMENT_SHADER, FRAGMENT));
    gl.linkProgram(program);
    if (gl.getProgramParameter(program, gl.LINK_STATUS)) {
      gl.useProgram(program);
      gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0);
      gl.bindAttribLocation(program, 0, 'p');
      gl.vertexAttribPointer(gl.getAttribLocation(program, 'p'), 2, gl.FLOAT, false, 0, 0);
      gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
      for (const [name, value] of [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR]] as const) gl.texParameteri(gl.TEXTURE_2D, name, value);
      const [at, on, wide] = ['at', 'on', 'wide'].map((name) => gl.getUniformLocation(program, name));
      let drawn: unknown = null, stamp = -1;
      draw = (x, y, level) => {
        const video = current();
        const from = video && video.readyState >= 2 ? video : hero.dataset.state === 'done' && picture.complete && picture.naturalWidth ? picture : null;
        if (!from) return;
        const now = from === video ? video!.currentTime : 0;
        if (from !== drawn || now !== stamp) { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, from); drawn = from; stamp = now; }
        // Soft light needs few pixels.
        const width = Math.min(1260, Math.round(box.clientWidth * 0.6)), height = Math.round((width * box.clientHeight) / box.clientWidth);
        if (canvas.width !== width || canvas.height !== height) { canvas.width = width; canvas.height = height; gl.viewport(0, 0, width, height); }
        gl.uniform2f(at!, x, y); gl.uniform2f(on!, level, 0); gl.uniform1f(wide!, width / height);
        gl.drawArrays(gl.TRIANGLES, 0, 3);
      };
    }
    canvas.addEventListener('webglcontextlost', () => { draw = null; });
  }

  let inside = false, level = 0, frame = 0, before = 0, seen = true;
  const goal = { x: 0, y: 0 }, now = { x: 0, y: 0 };
  // Where the glint sits when nobody is pointing: the upper left end, with its twin opposite.
  let turn = -2.6;
  // The gallery gives way a little to the pointer, the near websites more than the far ones, once they stand.
  const sites = hero.querySelector<HTMLElement>('.sites')!;
  let mx = 0, my = 0;
  const tick = (time: number) => {
    const dt = Math.min(0.05, (time - before) / 1000 || 0.016); before = time;
    const k = 1 - Math.exp(-dt * 9);
    now.x += (goal.x - now.x) * k; now.y += (goal.y - now.y) * k;
    level += ((inside ? 1 : 0) - level) * (1 - Math.exp(-dt * (inside ? 6 : 2.6)));
    const { left, top, width, height } = box.getBoundingClientRect();
    draw?.((now.x - left) / width, (now.y - top) / height, level);
    const near = 1 - Math.exp(-dt * 4), at = hero.getBoundingClientRect(), still = !/resting|done/.test(hero.dataset.state!);
    mx += ((inside && !still ? ((goal.x - at.left) / at.width) * 2 - 1 : 0) - mx) * near; my += ((inside && !still ? ((goal.y - at.top) / at.height) * 2 - 1 : 0) - my) * near;
    sites.style.setProperty('--mx', mx.toFixed(3)); sites.style.setProperty('--my', my.toFixed(3));
    const b = start.getBoundingClientRect();
    const aim = inside ? Math.atan2((now.y - (b.top + b.height / 2)) * (b.width / b.height), now.x - (b.left + b.width / 2)) : -2.6;
    turn += Math.atan2(Math.sin(aim - turn), Math.cos(aim - turn)) * k;
    const [cx, cy] = [Math.cos(turn), Math.sin(turn)], out = 1 / Math.max(Math.abs(cx), Math.abs(cy));
    start.style.setProperty('--gx', `${(50 + cx * out * 50).toFixed(1)}%`);
    start.style.setProperty('--gy', `${(50 + cy * out * 50).toFixed(1)}%`);
    frame = seen && (inside || level > 0.004 || Math.abs(mx) + Math.abs(my) > 0.004) ? requestAnimationFrame(tick) : 0;
    if (!frame) before = 0;
  };
  const wake = () => { if (seen) frame ||= requestAnimationFrame(tick); };
  hero.addEventListener('pointermove', (event) => {
    if (event.pointerType === 'touch') return;
    goal.x = event.clientX; goal.y = event.clientY;
    if (!inside && level < 0.05) Object.assign(now, goal);
    inside = true;
    wake();
  });
  hero.addEventListener('pointerleave', () => { inside = false; });
  new IntersectionObserver(([entry]) => { seen = entry!.isIntersecting; if (seen) wake(); }).observe(hero);
  hero.dataset.lit = '';
}
