/**
 * The wordmark as brushed titanium, shaded live from a surface map: the slope of every edge, the grain of the
 * brushing, and the outline. A softbox travels along it, so the reflections run across the real contours.
 */
import surface from '../data/wordmark-surface.json';

const vertex = `attribute vec2 p;varying vec2 v;void main(){v=vec2(p.x*.5+.5,.5-p.y*.5);gl_Position=vec4(p,0.,1.);}`;
const fragment = `precision highp float;varying vec2 v;
uniform sampler2D map;uniform vec2 edge[7];uniform float rise[7];
uniform float lift,base,lamp,power,level,tilt,on,aspect,chosen,focus;
void main(){
  float slot=0.,up=1.;
  for(int i=0;i<7;i++){if(v.x>=edge[i].x-.0016&&v.x<edge[i].y+.0016){slot=float(i);up=rise[i];}}
  vec2 u=vec2(v.x,v.y-(1.-up)*lift);
  float under=step(v.y,base+.02+up);
  vec2 top=vec2(u.x,clamp(u.y,.012,.988)*.5);
  float cover=texture2D(map,top+vec2(0.,.5)).r*under*smoothstep(0.,.5,up);
  if(cover<.003){gl_FragColor=vec4(0.);return;}
  vec3 m=texture2D(map,top).rgb;
  vec2 slope=(m.rg-.502)*2.;
  float grain=m.b-.5;
  vec2 p=vec2(u.x*aspect,u.y);
  // Each letter is its own cut of metal, turned a few degrees from the next.
  float along=p.x+(p.y-.5)*.62+sin(slot*2.4)*.17+grain*.16;
  float d=along-lamp;
  float key=exp(-d*d/.20)+.55*exp(-pow(d-1.62,2.)/.10)+.42*exp(-pow(d+1.45,2.)/.16);
  float wide=exp(-d*d/3.4);
  float face=level*(.105+.075*(1.-u.y))+power*(key*.62+wide*.085);
  face*=1.+grain*.62;
  // While projects take turns, the letter of the one on show is lit and the others step back.
  float hit=1.-smoothstep(0.,1.,abs(slot-chosen));
  face*=mix(1.,.76+.32*hit,focus);
  vec2 to=normalize(vec2((p.x-lamp)*.34+tilt,.8));
  float facing=dot(slope,to);
  float rim=smoothstep(.18,.95,facing),shade=smoothstep(.1,.9,-facing);
  float near=.34+.66*wide;
  vec3 titanium=mix(vec3(.80,.785,.755),vec3(.985,.98,.97),clamp(face*1.25,0.,1.));
  vec3 c=titanium*face*(1.-shade*.72)+vec3(1.,.99,.97)*rim*near*(.16*level+.62*power);
  if(slot>5.5){
    vec3 glass=vec3(.004,.022,.98);
    float body=(.62+.38*(1.-u.y)*2.)*mix(1.,.68+.57*hit,focus);
    c=mix(c*.55,glass*body*(1.-shade*.55)+vec3(.30,.42,1.)*rim*.55+vec3(.05,.10,.5)*key*.5,on);
  }
  c=mix(c*12.92,1.055*pow(max(c,vec3(0.)),vec3(1./2.4))-.055,step(.0031308,c));
  gl_FragColor=vec4(min(c,1.)*cover,cover);
}`;

export interface MetalFrame { rise: number[]; lamp: number; power: number; level: number; tilt: number; on: number; chosen: number; focus: number }
/** The state the poster was photographed in. */
export const rested: MetalFrame = { rise: [1, 1, 1, 1, 1, 1, 1], lamp: 0.92, power: 1, level: 1, tilt: 0, on: 1, chosen: 0, focus: 0 };
/** Where the light stands to fall on one letter. Seven characters, the dot included. */
export const over = (letter: number) => {
  const [from, to] = surface.edges[letter]!;
  return ((from! + to!) / 2) * (surface.width / surface.height) + Math.sin(letter * 2.4) * 0.17;
};
/** Left and width of each letter, as a share of the picture. */
export const slots = surface.edges;

export async function metal(canvas: HTMLCanvasElement, source: string) {
  const image = new Image();
  image.src = source;
  await image.decode();
  const gl = canvas.getContext('webgl', { alpha: true, premultipliedAlpha: true, antialias: false, preserveDrawingBuffer: import.meta.env.DEV });
  if (!gl || gl.getShaderPrecisionFormat(gl.FRAGMENT_SHADER, gl.HIGH_FLOAT)!.precision < 20) throw new Error('No WebGL');
  const program = gl.createProgram()!;
  for (const [type, code] of [[gl.VERTEX_SHADER, vertex], [gl.FRAGMENT_SHADER, fragment]] as const) {
    const shader = gl.createShader(type)!;
    gl.shaderSource(shader, code);
    gl.compileShader(shader);
    gl.attachShader(program, shader);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program) || 'Shader');
  gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(gl.getAttribLocation(program, 'p'), 2, gl.FLOAT, false, 0, 0);
  gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
  for (const wrap of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, wrap, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  const u = (name: string) => gl.getUniformLocation(program, name);
  const at = { rise: u('rise'), lift: u('lift'), lamp: u('lamp'), power: u('power'), level: u('level'), tilt: u('tilt'), on: u('on'), chosen: u('chosen'), focus: u('focus') };
  gl.uniform2fv(u('edge'), surface.edges.flat());
  gl.uniform1f(u('base'), surface.baseline);
  gl.uniform1f(u('aspect'), surface.width / surface.height);

  // The browser scales the map to the size it is shown at, which keeps thin edges clean on a phone.
  const sheet = document.createElement('canvas');
  let size = 0;
  const fit = () => {
    const width = Math.min(surface.width, Math.round(canvas.clientWidth * Math.min(devicePixelRatio, 2)));
    if (!width || width === size) return;
    size = width;
    const height = Math.round((width * surface.height) / surface.width);
    canvas.width = sheet.width = width;
    canvas.height = height;
    sheet.height = height * 2;
    const pen = sheet.getContext('2d')!;
    pen.imageSmoothingQuality = 'high';
    pen.drawImage(image, 0, 0, width, height * 2);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, sheet);
    gl.viewport(0, 0, width, height);
    gl.uniform1f(at.lift, 18 / canvas.clientHeight);
  };
  return {
    draw(frame: MetalFrame) {
      fit();
      gl.uniform1fv(at.rise, frame.rise);
      for (const name of ['lamp', 'power', 'level', 'tilt', 'on', 'chosen', 'focus'] as const) gl.uniform1f(at[name], frame[name]);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    },
  };
}
