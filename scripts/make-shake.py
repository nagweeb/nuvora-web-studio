"""Grades the milkshake frames and encodes the clip. Its last frame is cut from the still, so the two meet without a jump."""
import numpy as np, subprocess, imageio_ffmpeg, os
from PIL import Image
def grade(a):
    a=a.astype(np.float32)/255; a=a*np.array([1.05,1.01,.95]); a=np.clip(a,0,1); g=a.mean(-1,keepdims=True); a=g+(a-g)*1.12; a=np.clip(a,0,1); return (np.clip(a*.88+.17*a*a*(3-2*a),0,1)*255+.5).astype(np.uint8)
S=np.asarray(Image.open('art/out/shake/still.png').convert('RGB')); one=Image.open('art/out/shake/091.png').convert('RGB'); w,h=one.size
f=np.asarray(one).astype(int); best=min(range(1390,1412),key=lambda x:np.abs(S[:,x:x+w].astype(int)-f)[::8,::8].mean()); print('box',best,w,h,'of',S.shape)
G=grade(S); Image.fromarray(G).save('src/assets/princess/shake.png',optimize=True); W=w-w%2
frames=[grade(np.asarray(Image.open(f'art/out/shake/{i:03d}.png').convert('RGB'))) for i in range(92)]; end=G[:,best:best+w]
fade=np.minimum(1,np.minimum(np.arange(w),np.arange(w)[::-1])/14)[None,:,None]
os.makedirs('public/princess',exist_ok=True)
p=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{h}','-r','24','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-color_range','tv','-c:v','libx264','-preset','slow','-crf','20','-an','-movflags','+faststart','public/princess/pour.mp4'],stdin=subprocess.PIPE)
for i,q in enumerate(frames):
    k=max(0,(i-87)/4); m=q*(1-k)+end*k; m=m*fade+end*(1-fade); p.stdin.write(np.clip(m+.5,0,255).astype(np.uint8)[:,:W].tobytes())
p.stdin.close(); p.wait(); print(os.path.getsize('public/princess/pour.mp4')//1024,'KB', 'left',best/2400,'width',W/2400)
