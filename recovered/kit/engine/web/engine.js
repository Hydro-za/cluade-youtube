// WebGL2 toon engine: shadow pass -> G pass (colour + normal + packed depth, MRT)
// -> ink + grade pass -> depth-of-field pass to the canvas.
// Cards (2D characters) are camera-facing alpha-tested billboards that cast shadows,
// get fog + light tint, and are never inked by the world pass (they carry their own outline).
import { M, V } from './math.js';

const FAR = 1000;
const SHADOW_RES = 2048;

const VS_MESH = `#version 300 es
in vec3 aPos;in vec3 aNrm;in vec2 aUV;
uniform mat4 uModel;uniform mat3 uNrm;uniform mat4 uVP;uniform mat4 uSVP;
out vec3 vN;out vec2 vUV;out vec3 vW;out vec4 vS;
void main(){vec4 w=uModel*vec4(aPos,1.);vec3 n=normalize(uNrm*aNrm);vW=w.xyz;vN=n;vUV=aUV;
vS=uSVP*vec4(w.xyz+n*0.06,1.);gl_Position=uVP*w;}`;

const FS_MESH = `#version 300 es
precision highp float;
in vec3 vN;in vec2 vUV;in vec3 vW;in vec4 vS;
uniform sampler2D uTex;uniform sampler2D uShadow;
uniform vec3 uColor;uniform float uHasTex;uniform vec2 uUvScale;uniform float uEmit;
uniform vec3 uSunDir,uSunCol,uSkyAmb,uGndAmb,uFogCol,uCam;
uniform float uFogNear,uFogFar,uShadowOn,uSteps;
layout(location=0)out vec4 oCol;layout(location=1)out vec4 oNrm;layout(location=2)out vec4 oDep;
float shadowAt(vec4 s){vec3 p=s.xyz/s.w*0.5+0.5;if(p.x<0.||p.x>1.||p.y<0.||p.y>1.||p.z>1.)return 1.;
 float sum=0.;float tx=1./${SHADOW_RES}.;
 for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){float d=texture(uShadow,p.xy+vec2(float(i),float(j))*tx).r;sum+=(p.z-0.0005>d)?0.:1.;}
 return sum/9.;}
float band(float x){float b=smoothstep(0.0,0.06,x);if(uSteps>2.5)b=0.5*smoothstep(0.0,0.05,x)+0.5*smoothstep(0.45,0.5,x);return b;}
void main(){
 vec3 n=normalize(vN);
 vec3 alb=uColor;if(uHasTex>0.5)alb*=texture(uTex,vUV*uUvScale).rgb;
 float ndl=dot(n,uSunDir);
 float sh=uShadowOn>0.5?shadowAt(vS):1.;
 float lit=band(ndl)*sh;
 vec3 amb=mix(uGndAmb,uSkyAmb,n.y*0.5+0.5);
 vec3 col=alb*(amb+uSunCol*lit);
 col=mix(col,alb,uEmit);
 float fd=length(vW-uCam);col=mix(col,uFogCol,smoothstep(uFogNear,uFogFar,fd));
 float d=clamp(fd/${FAR}.,0.,1.);
 oCol=vec4(col,1.);oNrm=vec4(n*0.5+0.5,0.);oDep=vec4(floor(d*255.)/255.,fract(d*255.),0.,1.);
}`;

const VS_CARD = `#version 300 es
in vec2 aC;uniform mat4 uVP;uniform vec3 uBase;uniform vec2 uSize;uniform vec3 uRight;uniform float uFlip;
out vec2 vUV;out vec3 vW;
void main(){vec3 p=uBase+uRight*(aC.x*uSize.x)+vec3(0.,aC.y*uSize.y,0.);vW=p;float u=aC.x+0.5;
vUV=vec2(uFlip>0.5?1.-u:u,aC.y);gl_Position=uVP*vec4(p,1.);}`;

const FS_CARD = `#version 300 es
precision highp float;
in vec2 vUV;in vec3 vW;uniform sampler2D uTex;uniform vec3 uTint,uFogCol,uCam;uniform float uFogNear,uFogFar;
layout(location=0)out vec4 oCol;layout(location=1)out vec4 oNrm;layout(location=2)out vec4 oDep;
void main(){vec4 t=texture(uTex,vUV);if(t.a<0.5)discard;
 float fd=length(vW-uCam);vec3 col=mix(t.rgb*uTint,uFogCol,smoothstep(uFogNear,uFogFar,fd));
 float d=clamp(fd/${FAR}.,0.,1.);
 oCol=vec4(col,1.);oNrm=vec4(.5,.5,1.,1.);oDep=vec4(floor(d*255.)/255.,fract(d*255.),0.,1.);}`;

const VS_SHADOW = `#version 300 es
in vec3 aPos;uniform mat4 uModel;uniform mat4 uVP;void main(){gl_Position=uVP*uModel*vec4(aPos,1.);}`;
const FS_SHADOW = `#version 300 es
precision highp float;void main(){}`;
const FS_CARD_SHADOW = `#version 300 es
precision highp float;in vec2 vUV;in vec3 vW;uniform sampler2D uTex;void main(){if(texture(uTex,vUV).a<0.5)discard;}`;

const VS_DECAL = `#version 300 es
in vec2 aC;uniform mat4 uVP;uniform vec3 uC,uA,uB;out vec2 vUV;
void main(){vec3 p=uC+uA*aC.x+uB*aC.y;vUV=aC*0.5+0.5;gl_Position=uVP*vec4(p,1.);}`;
const FS_DECAL = `#version 300 es
precision highp float;in vec2 vUV;uniform sampler2D uTex;uniform vec3 uTint;uniform float uAlpha;out vec4 o;
void main(){vec4 t=texture(uTex,vUV);o=vec4(t.rgb*uTint,t.a*uAlpha);}`;

const VS_FS = `#version 300 es
out vec2 vUV;void main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));vUV=p;gl_Position=vec4(p*2.-1.,0.,1.);}`;

const FS_SKY = `#version 300 es
precision highp float;in vec2 vUV;
uniform vec3 uFwd,uRight,uUp,uTop,uHor,uSunDir,uSunCol;uniform float uTanH,uAspect;
layout(location=0)out vec4 oCol;layout(location=1)out vec4 oNrm;layout(location=2)out vec4 oDep;
void main(){vec2 nd=vUV*2.-1.;vec3 dir=normalize(uFwd+uRight*nd.x*uTanH*uAspect+uUp*nd.y*uTanH);
 vec3 col=mix(uHor,uTop,smoothstep(0.0,0.55,dir.y));
 float s=max(dot(dir,uSunDir),0.);col+=uSunCol*0.35*pow(s,24.);col=mix(col,uSunCol*1.1+0.2,smoothstep(0.9994,0.9997,s));
 oCol=vec4(col,1.);oNrm=vec4(.5,.5,1.,1.);oDep=vec4(1.,1.,0.,1.);}`;

const FS_INK = `#version 300 es
precision highp float;in vec2 vUV;
uniform sampler2D uCol,uNrm,uDep;uniform vec2 uTexel;uniform float uRadius,uInkNear,uInkFar,uSat,uGain,uLift,uVig,uFlash;uniform vec3 uInkCol;
out vec4 o;
float dist(vec2 uv){vec4 t=texture(uDep,uv);return (t.r+t.g/255.)*${FAR}.;}
void main(){
 vec3 col=texture(uCol,vUV).rgb;vec4 n0=texture(uNrm,vUV);
 if(n0.a<0.5){
  float d0=dist(vUV);vec3 nn0=n0.rgb*2.-1.;float edge=0.;
  const int N=8;
  for(int k=0;k<N;k++){
   float a=float(k)*0.785398;vec2 off=vec2(cos(a),sin(a))*uRadius*uTexel;
   vec2 uv=vUV+off;float dn=dist(uv);vec4 nm=texture(uNrm,uv);
   float jump=dn-d0;
   if(jump>max(0.12,0.03*d0))edge+=1.;
   else if(nm.a<0.5&&abs(jump)<max(0.2,0.02*d0)){vec3 nn=nm.rgb*2.-1.;if(dot(nn0,nn)<0.55)edge+=0.7;}
  }
  edge=clamp(edge/4.,0.,1.);
  float fade=1.-smoothstep(uInkNear,uInkFar,d0);
  col=mix(col,uInkCol,edge*fade);
 }
 float g=dot(col,vec3(.299,.587,.114));col=mix(vec3(g),col,uSat);col=col*uGain+uLift;
 vec2 q=vUV-.5;col*=1.-uVig*pow(length(q)*1.414,2.);col=mix(col,vec3(1.),uFlash);
 o=vec4(clamp(col,0.,1.),1.);}`;

const FS_DOF = `#version 300 es
precision highp float;in vec2 vUV;
uniform sampler2D uImg,uDep;uniform vec2 uInvSize;uniform float uFocus,uCInf,uSS,uCMax;
out vec4 o;
float dist(vec2 uv){vec4 t=texture(uDep,uv);return (t.r+t.g/255.)*${FAR}.;}
float coc(float d){return min(uCInf*abs(d-uFocus)/max(d,0.1),uCMax)*uSS;}
void main(){
 float dC=dist(vUV);float cC=coc(dC);vec4 base=texture(uImg,vUV);
 if(cC<0.7){o=base;return;}
 vec3 acc=base.rgb;float wsum=1.;
 for(int i=0;i<32;i++){
  float r=sqrt((float(i)+0.5)/32.)*cC;float a=float(i)*2.39996;
  vec2 suv=vUV+vec2(cos(a),sin(a))*r*uInvSize;float dS=dist(suv);float cS=coc(dS);
  float w=(dS<dC)?step(r*0.9,cS):1.;
  acc+=texture(uImg,suv).rgb*w;wsum+=w;}
 o=vec4(acc/wsum,1.);}`;

function compile(gl, type, src, name) {
  const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(`Shader compile failed (${name}): ${gl.getShaderInfoLog(s)}`);
  return s;
}
function program(gl, vs, fs, name, attribs = {}) {
  const p = gl.createProgram();
  gl.attachShader(p, compile(gl, gl.VERTEX_SHADER, vs, name + '.vs')); gl.attachShader(p, compile(gl, gl.FRAGMENT_SHADER, fs, name + '.fs'));
  for (const [k, v] of Object.entries(attribs)) gl.bindAttribLocation(p, v, k);
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(`Program link failed (${name}): ${gl.getProgramInfoLog(p)}`);
  p._u = {}; p._gl = gl;
  return p;
}
function U(p, n) { if (!(n in p._u)) p._u[n] = p._gl.getUniformLocation(p, n); return p._u[n]; }

export class Engine {
  constructor(canvas, { width = 1080, height = 1920, ss = 1 } = {}) {
    this.W = width; this.H = height; this.ss = ss; this.RW = Math.round(width * ss); this.RH = Math.round(height * ss);
    canvas.width = width; canvas.height = height;
    const gl = this.gl = canvas.getContext('webgl2', { antialias: false, preserveDrawingBuffer: true, alpha: false });
    if (!gl) throw new Error('WebGL2 is not available in this browser. Launch Chromium with --use-angle=swiftshader --enable-unsafe-swiftshader (CPU) or enable GPU.');
    this.roots = []; this.all = [];
    this.pMesh = program(gl, VS_MESH, FS_MESH, 'mesh', { aPos: 0, aNrm: 1, aUV: 2 });
    this.pCard = program(gl, VS_CARD, FS_CARD, 'card', { aC: 0 });
    this.pCardShadow = program(gl, VS_CARD, FS_CARD_SHADOW, 'cardShadow', { aC: 0 });
    this.pShadow = program(gl, VS_SHADOW, FS_SHADOW, 'shadow', { aPos: 0 });
    this.pDecal = program(gl, VS_DECAL, FS_DECAL, 'decal', { aC: 0 });
    this.pSky = program(gl, VS_FS, FS_SKY, 'sky');
    this.pInk = program(gl, VS_FS, FS_INK, 'ink');
    this.pDof = program(gl, VS_FS, FS_DOF, 'dof');
    this.emptyVAO = gl.createVertexArray();
    // card + decal quads
    const mk = (verts) => { const vao = gl.createVertexArray(); gl.bindVertexArray(vao); const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(verts), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); const ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array([0, 1, 2, 0, 2, 3]), gl.STATIC_DRAW); gl.bindVertexArray(null); return vao; };
    this.cardVAO = mk([-0.5, 0, 0.5, 0, 0.5, 1, -0.5, 1]);
    this.decalVAO = mk([-1, -1, 1, -1, 1, 1, -1, 1]);
    // render targets
    const tex = (w, h, filter) => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, filter); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filter); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); return t; };
    this.tCol = tex(this.RW, this.RH, gl.LINEAR); this.tNrm = tex(this.RW, this.RH, gl.NEAREST); this.tDep = tex(this.RW, this.RH, gl.NEAREST); this.tImg = tex(this.RW, this.RH, gl.LINEAR);
    const rb = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, rb); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, this.RW, this.RH);
    this.fG = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, this.fG);
    [this.tCol, this.tNrm, this.tDep].forEach((t, i) => gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, gl.TEXTURE_2D, t, 0));
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, rb);
    if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) throw new Error('G-buffer framebuffer incomplete (MRT unsupported?)');
    this.fImg = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, this.fImg); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, this.tImg, 0);
    // shadow map
    this.tShadow = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, this.tShadow);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.DEPTH_COMPONENT24, SHADOW_RES, SHADOW_RES, 0, gl.DEPTH_COMPONENT, gl.UNSIGNED_INT, null);
    for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.NEAREST], [gl.TEXTURE_MAG_FILTER, gl.NEAREST], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
    this.fS = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, this.fS); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, this.tShadow, 0);
    gl.drawBuffers([gl.NONE]); gl.readBuffer(gl.NONE);
    if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) throw new Error('Shadow framebuffer incomplete');
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    this.white = this.makeTexture(Object.assign(document.createElement('canvas'), { width: 4, height: 4 }), {});
  }

  makeMesh(g) {
    const gl = this.gl, vao = gl.createVertexArray(); gl.bindVertexArray(vao);
    const buf = (data, loc, size) => { const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, size, gl.FLOAT, false, 0, 0); };
    buf(g.p, 0, 3); buf(g.n, 1, 3); buf(g.uv, 2, 2);
    const ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, g.i, gl.STATIC_DRAW);
    gl.bindVertexArray(null);
    return { vao, count: g.i.length };
  }
  makeTexture(canvas, { repeat = true, mip = true, nearest = false } = {}) {
    const gl = this.gl, t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, canvas);
    if (mip) gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : (nearest ? gl.NEAREST : gl.LINEAR));
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, nearest ? gl.NEAREST : gl.LINEAR);
    const w = repeat ? gl.REPEAT : gl.CLAMP_TO_EDGE;
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, w); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, w);
    return t;
  }
  updateTexture(t, canvas, mip = true) {
    const gl = this.gl; gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, canvas); if (mip) gl.generateMipmap(gl.TEXTURE_2D);
  }
  add(node, parent = null) {
    node.pos ||= [0, 0, 0]; node.rot ||= [0, 0, 0]; node.scale ||= [1, 1, 1]; node.children ||= [];
    if (node.visible === undefined) node.visible = true;
    node.parent = parent; (parent ? parent.children : this.roots).push(node); this.all.push(node);
    return node;
  }
  _update(n, pw) {
    const d = Math.PI / 180;
    n.local = M.trs(n.pos, [n.rot[0] * d, n.rot[1] * d, n.rot[2] * d], n.scale);
    n.world = pw ? M.mul(pw, n.local) : n.local;
    n.vis = n.visible !== false && (n.parent ? n.parent.vis : true);
    if (n.mesh) n.nmat = M.normalMat(n.world);
    for (const c of n.children) this._update(c, n.world);
  }

  _setLight(p, L, cam) {
    const gl = this.gl;
    gl.uniform3fv(U(p, 'uSunDir'), L.sunDir); gl.uniform3fv(U(p, 'uSunCol'), L.sun); gl.uniform3fv(U(p, 'uSkyAmb'), L.sky); gl.uniform3fv(U(p, 'uGndAmb'), L.gnd);
    gl.uniform3fv(U(p, 'uFogCol'), L.fog); gl.uniform3fv(U(p, 'uCam'), cam.pos); gl.uniform1f(U(p, 'uFogNear'), L.fogNear); gl.uniform1f(U(p, 'uFogFar'), L.fogFar);
  }

  // frame = { cam:{pos,look,fov,roll}, light, dof:{focus,cInf}, cards:[], decals:[], flash }
  render(frame) {
    const gl = this.gl, { cam, light: L } = frame;
    for (const r of this.roots) this._update(r, null);
    const aspect = this.W / this.H, d2r = Math.PI / 180;
    const fwd = V.norm(V.sub(cam.look, cam.pos));
    let up = [0, 1, 0]; const roll = (cam.roll || 0) * d2r;
    let right0 = V.norm(V.cross(fwd, up)); if (V.len(V.cross(fwd, up)) < 1e-4) right0 = [1, 0, 0];
    const up0 = V.cross(right0, fwd);
    up = V.add(V.mul(up0, Math.cos(roll)), V.mul(right0, Math.sin(roll)));
    const view = M.lookAt(cam.pos, cam.look, up), proj = M.persp(cam.fov * d2r, aspect, 0.1, FAR), VP = M.mul(proj, view);
    const rightV = V.norm(V.cross(fwd, up)), upV = V.cross(rightV, fwd);
    const az = L.az * d2r, el = L.el * d2r; L.sunDir = [Math.cos(el) * Math.sin(az), Math.sin(el), Math.cos(el) * Math.cos(az)];
    // card right axis: yaw-only billboard
    let fx = fwd[0], fz = fwd[2]; const fl = Math.hypot(fx, fz); if (fl < 1e-3) { fx = 0; fz = -1; } else { fx /= fl; fz /= fl; }
    const cardRight = [-fz, 0, fx];
    // shadow camera
    const sc = frame.shadowCenter || [cam.look[0], 0, cam.look[2]], ss = L.shadowSize || 14;
    const sView = M.lookAt(V.add(sc, V.mul(L.sunDir, 60)), sc, Math.abs(L.sunDir[1]) > 0.98 ? [0, 0, 1] : [0, 1, 0]);
    const SVP = M.mul(M.ortho(-ss, ss, -ss, ss, 1, 140), sView);
    const shadowOn = L.shadows !== false;

    gl.disable(gl.CULL_FACE); gl.disable(gl.BLEND); gl.depthFunc(gl.LEQUAL);
    // ---- shadow pass
    if (shadowOn) {
      gl.bindFramebuffer(gl.FRAMEBUFFER, this.fS); gl.viewport(0, 0, SHADOW_RES, SHADOW_RES);
      gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.clearDepth(1); gl.clear(gl.DEPTH_BUFFER_BIT);
      gl.useProgram(this.pShadow); gl.uniformMatrix4fv(U(this.pShadow, 'uVP'), false, SVP);
      for (const n of this.all) if (n.mesh && n.vis && n.cast !== false) { gl.uniformMatrix4fv(U(this.pShadow, 'uModel'), false, n.world); gl.bindVertexArray(n.mesh.vao); gl.drawElements(gl.TRIANGLES, n.mesh.count, gl.UNSIGNED_INT, 0); }
      gl.useProgram(this.pCardShadow); gl.uniformMatrix4fv(U(this.pCardShadow, 'uVP'), false, SVP); gl.bindVertexArray(this.cardVAO);
      for (const c of frame.cards) { if (c.cast === false) continue; gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, c.tex); gl.uniform1i(U(this.pCardShadow, 'uTex'), 0); gl.uniform3fv(U(this.pCardShadow, 'uBase'), c.base); gl.uniform2fv(U(this.pCardShadow, 'uSize'), c.size); gl.uniform3fv(U(this.pCardShadow, 'uRight'), cardRight); gl.uniform1f(U(this.pCardShadow, 'uFlip'), c.flip ? 1 : 0); gl.drawElements(gl.TRIANGLES, 6, gl.UNSIGNED_SHORT, 0); }
    }
    // ---- G pass
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.fG); gl.viewport(0, 0, this.RW, this.RH);
    gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.COLOR_ATTACHMENT1, gl.COLOR_ATTACHMENT2]);
    gl.depthMask(true); gl.clearBufferfv(gl.DEPTH, 0, [1]);
    gl.disable(gl.DEPTH_TEST); gl.depthMask(false);
    gl.useProgram(this.pSky); gl.bindVertexArray(this.emptyVAO);
    const ps = this.pSky;
    gl.uniform3fv(U(ps, 'uFwd'), fwd); gl.uniform3fv(U(ps, 'uRight'), rightV); gl.uniform3fv(U(ps, 'uUp'), upV);
    gl.uniform3fv(U(ps, 'uTop'), L.top); gl.uniform3fv(U(ps, 'uHor'), L.hor); gl.uniform3fv(U(ps, 'uSunDir'), L.sunDir); gl.uniform3fv(U(ps, 'uSunCol'), L.sun);
    gl.uniform1f(U(ps, 'uTanH'), Math.tan(cam.fov * d2r / 2)); gl.uniform1f(U(ps, 'uAspect'), aspect);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.enable(gl.DEPTH_TEST); gl.depthMask(true);
    // meshes
    const pm = this.pMesh; gl.useProgram(pm);
    gl.uniformMatrix4fv(U(pm, 'uVP'), false, VP); gl.uniformMatrix4fv(U(pm, 'uSVP'), false, SVP); this._setLight(pm, L, cam);
    gl.uniform1f(U(pm, 'uShadowOn'), shadowOn ? 1 : 0); gl.uniform1f(U(pm, 'uSteps'), L.steps || 2);
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, this.tShadow); gl.uniform1i(U(pm, 'uShadow'), 1);
    gl.uniform1i(U(pm, 'uTex'), 0);
    for (const n of this.all) {
      if (!n.mesh || !n.vis) continue;
      const m = n.mat || {};
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, m.tex || this.white);
      gl.uniform3fv(U(pm, 'uColor'), m.color || [1, 1, 1]); gl.uniform1f(U(pm, 'uHasTex'), m.tex ? 1 : 0);
      gl.uniform2fv(U(pm, 'uUvScale'), m.uvScale || [1, 1]); gl.uniform1f(U(pm, 'uEmit'), m.emit || 0);
      gl.uniformMatrix4fv(U(pm, 'uModel'), false, n.world); gl.uniformMatrix3fv(U(pm, 'uNrm'), false, n.nmat);
      gl.bindVertexArray(n.mesh.vao); gl.drawElements(gl.TRIANGLES, n.mesh.count, gl.UNSIGNED_INT, 0);
    }
    // cards
    const pc = this.pCard; gl.useProgram(pc); gl.bindVertexArray(this.cardVAO);
    gl.uniformMatrix4fv(U(pc, 'uVP'), false, VP); gl.uniform3fv(U(pc, 'uFogCol'), L.fog); gl.uniform3fv(U(pc, 'uCam'), cam.pos);
    gl.uniform1f(U(pc, 'uFogNear'), L.fogNear); gl.uniform1f(U(pc, 'uFogFar'), L.fogFar); gl.uniform1i(U(pc, 'uTex'), 0);
    for (const c of frame.cards) {
      gl.bindTexture(gl.TEXTURE_2D, c.tex); gl.uniform3fv(U(pc, 'uTint'), c.tint || L.tint || [1, 1, 1]);
      gl.uniform3fv(U(pc, 'uBase'), c.base); gl.uniform2fv(U(pc, 'uSize'), c.size); gl.uniform3fv(U(pc, 'uRight'), cardRight); gl.uniform1f(U(pc, 'uFlip'), c.flip ? 1 : 0);
      gl.drawElements(gl.TRIANGLES, 6, gl.UNSIGNED_SHORT, 0);
    }
    // decals (contact blobs, fx): colour attachment only, alpha blended, depth-tested, no depth write
    gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.NONE, gl.NONE]);
    gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false);
    const pd = this.pDecal; gl.useProgram(pd); gl.bindVertexArray(this.decalVAO); gl.uniformMatrix4fv(U(pd, 'uVP'), false, VP); gl.uniform1i(U(pd, 'uTex'), 0);
    for (const dc of frame.decals) {
      const bill = dc.billboard; const A = bill ? V.mul(rightV, dc.size[0]) : [dc.size[0], 0, 0]; const B = bill ? V.mul(upV, dc.size[1]) : [0, 0, dc.size[1]];
      gl.bindTexture(gl.TEXTURE_2D, dc.tex); gl.uniform3fv(U(pd, 'uC'), dc.c); gl.uniform3fv(U(pd, 'uA'), A); gl.uniform3fv(U(pd, 'uB'), B);
      gl.uniform3fv(U(pd, 'uTint'), dc.tint || [1, 1, 1]); gl.uniform1f(U(pd, 'uAlpha'), dc.alpha ?? 1); gl.drawElements(gl.TRIANGLES, 6, gl.UNSIGNED_SHORT, 0);
    }
    gl.disable(gl.BLEND); gl.depthMask(true);
    // ---- ink + grade
    const G = L.grade || {};
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.fImg); gl.viewport(0, 0, this.RW, this.RH); gl.disable(gl.DEPTH_TEST);
    gl.drawBuffers([gl.COLOR_ATTACHMENT0]);
    const pi = this.pInk; gl.useProgram(pi); gl.bindVertexArray(this.emptyVAO);
    [[this.tCol, 'uCol'], [this.tNrm, 'uNrm'], [this.tDep, 'uDep']].forEach(([t, n], i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); gl.uniform1i(U(pi, n), i); });
    gl.uniform2f(U(pi, 'uTexel'), 1 / this.RW, 1 / this.RH); gl.uniform1f(U(pi, 'uRadius'), (L.inkPx ?? 2.5) * (this.RH / 1920) * 1.0);
    gl.uniform1f(U(pi, 'uInkNear'), 140); gl.uniform1f(U(pi, 'uInkFar'), 520); gl.uniform3fv(U(pi, 'uInkCol'), L.inkCol || [0.05, 0.03, 0.08]);
    gl.uniform1f(U(pi, 'uSat'), G.sat ?? 1.1); gl.uniform1f(U(pi, 'uGain'), G.gain ?? 1); gl.uniform1f(U(pi, 'uLift'), G.lift ?? 0); gl.uniform1f(U(pi, 'uVig'), G.vig ?? 0.15); gl.uniform1f(U(pi, 'uFlash'), frame.flash || 0);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    // ---- DOF to canvas
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, this.W, this.H);
    const pf = this.pDof; gl.useProgram(pf);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.tImg); gl.uniform1i(U(pf, 'uImg'), 0);
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, this.tDep); gl.uniform1i(U(pf, 'uDep'), 1);
    gl.uniform2f(U(pf, 'uInvSize'), 1 / this.RW, 1 / this.RH);
    const dof = frame.dof || { focus: 10, cInf: 0 };
    gl.uniform1f(U(pf, 'uFocus'), dof.focus); gl.uniform1f(U(pf, 'uCInf'), dof.cInf * (this.RH / 1920) / this.ss * this.ss); gl.uniform1f(U(pf, 'uSS'), 1); gl.uniform1f(U(pf, 'uCMax'), 22 * (this.RH / 1920));
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.finish();
    return { VP, cardRight };
  }
}
