"""《守夜 · 神徽》五镜的银发防闪烁、调色、缩制与母版编码。
用法见 docs/production.md。输入为 Blender 导出的原生 16 位 RGB PNG。
"""
from pathlib import Path
from functools import lru_cache
import argparse, json, math, os, struct, subprocess
import numpy as np
import cv2 as cv

Q=Path(__file__).resolve().parent
U=Q/'原生4K'
ff=os.environ.get('SANCT_FFMPEG','ffmpeg')
def pth(d,i):return d/('E_%04d.png'%i)
def write(path,x):
    q=np.clip(np.rint(x*257.),0,65535).astype('uint16')
    ok,b=cv.imencode('.png',q,[cv.IMWRITE_PNG_COMPRESSION,2])
    assert ok
    tmp=path.with_suffix('.part')
    b.tofile(tmp)
    os.replace(tmp,path)
def y709(x):return cv.transform(x,np.array([[.0722,.7152,.2126]],'f'))
def blur(x,s):return cv.GaussianBlur(x,(0,0),s,borderType=cv.BORDER_REFLECT_101)
def smooth(x):
    t=np.clip(x,0,1);return t*t*(3.-2.*t)
def ramp(e,f):return 1./(1.+(e/f)**2)
def rem(x,p,cubic=False):
    return cv.remap(x,p,None,cv.INTER_CUBIC if cubic else cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT_101)
# The camera is fixed to the original animation. Each optical field is estimated from actual neighbouring shots.
hh,ww=1080,1920
Y,X=np.indices((hh,ww),np.float32);GRID=np.dstack([X,Y])
solver=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
solver.setFinestScale(0);solver.setPatchSize(10);solver.setPatchStride(4)
solver.setGradientDescentIterations(18);solver.setVariationalRefinementIterations(5)
solver.setUseMeanNormalization(True);solver.setUseSpatialPropagation(True)
cuts=[(1,68),(69,123),(124,200),(201,274),(275,360)]
picks={52:'入殿',116:'闻声',161:'守望',215:'合眸',246:'仰光',314:'归寂'}
def boundaries(f):
    return next((a,b) for a,b in cuts if a<=f<=b)
def master(d,i):
    data=cv.imdecode(np.fromfile(pth(d,i),'uint8'),cv.IMREAD_UNCHANGED)
    assert data is not None and data.shape==(2160,3840,3) and data.dtype==np.uint16,(d,i)
    return data.astype('f')*(1./257.)
def fcurve(x,y):
    # Monotone hermite; a fine lookup table is computed once.
    x=np.array(x,dtype=float);y=np.array(y,dtype=float);ds=np.diff(y)/np.diff(x)
    m=np.r_[ds[0],2.*ds[1:]*ds[:-1]/(ds[1:]+ds[:-1]),ds[-1]]
    z=np.arange(65536)/257.;s=np.clip(np.searchsorted(x,z)-1,0,len(x)-2);h=x[s+1]-x[s];t=(z-x[s])/h
    return ((1+2*t)*(1-t)**2*y[s]+t*(1-t)**2*h*m[s]+t**2*(3-2*t)*y[s+1]+t**2*(t-1)*h*m[s+1]).astype('f')
tone=fcurve([0,6,14,28,47,70,108,148,181,207,231,245,255],
            [3.1,6.95,13.64,26.6,45.2,69.8,111.9,153.35,186.7,211.9,232.8,244.4,251.35])
@lru_cache(maxsize=3)
def falloff(w,h,portrait):
    # Centred near the royal chair, very gradual falloff. No contact with the matte.
    ar=np.linspace(0,1,w,dtype='f')[None,:];ah=np.linspace(0,1,h,dtype='f')[:,None]
    cx=.536 if portrait else .548
    d=((ar-cx)/.716)**2+((ah-.478)/.86)**2
    return (1.-.067*smooth((d-.041)/1.07)).astype('f')
def grade(x,f,power=1.):
    if power==0.:return x
    h,w=x.shape[:2];portrait=69<=f<124 or 201<=f<275
    y=y709(x)
    broad=cv.resize(y,(w//4,h//4),interpolation=cv.INTER_AREA)
    mid=cv.resize(blur(broad,3.56*w/3840),(w,h),interpolation=cv.INTER_LINEAR)
    mist=cv.resize(blur(cv.resize(np.maximum(broad-178.,0.),(w//16,h//16),interpolation=cv.INTER_AREA),2.85*w/3840),(w,h),interpolation=cv.INTER_CUBIC)
    # Small local separation across embroidery, stone and scales, suppressed across contrast edges.
    clarity=(y-mid)*(.055 if portrait else .091)*ramp(y-mid,22.)
    sheen=(y-blur(y,1.52*w/3840))*(.056 if portrait else .072)
    t=tone[np.clip(np.rint(y*257.),0,65535).astype('uint16')]
    t+=clarity+sheen
    t+=(mist*.053)*(1.-smooth((y-194.)/53.))
    t*=falloff(w,h,portrait)
    # Split the slate shadows and warm ivory. Protect skin and saturated red/amber practicals.
    b,g,r=cv.split(x)
    cool_base=smooth((b-r+6.)/22.)
    night=(1.-smooth((y-27.)/85.))*smooth((y+4.)/28.)*(.52+.48*cool_base)
    warm=smooth((y-77.)/91.)*(1.-smooth((y-215.)/46.))*(1.-.79*cool_base)
    chroma=(1.023+.06*cool_base-.061*smooth((y-185.)/59.))*(1.-.1*(1.-smooth(y/28.)))
    b=t+(b-y)*chroma+night*2.87-warm*1.21
    g=t+(g-y)*chroma+night*.88+warm*.13
    r=t+(r-y)*chroma-night*.73+warm*1.46
    out=cv.merge((b,g,r))
    if power!=1.:out=cv.addWeighted(x,1.-power,out,power,0.)
    return np.clip(out,0.,255.,out=out)
def shrink(x):
    # A normalized, separable twofold reduction. 32-bit floating point until final quantization.
    assert x.shape[:2]==(2160,3840)
    q=np.arange(-5.5,6.)*.5
    f=np.sinc(q)*np.sinc(q/3.)
    f=(f/f.sum()).astype('f')
    y=cv.sepFilter2D(x,-1,f,f,anchor=(5,5),borderType=cv.BORDER_REFLECT_101)[::2,::2].copy()
    return np.clip(y,0.,255.,out=y)

track={o['frame']:o for o in json.loads((Q/'placement_uhd.json').read_text(encoding='utf8'))}
assert len(track)==360
lo,hi=1,360
cv.setNumThreads(4)
@lru_cache(maxsize=5)
def rgb4(f):return master(U,f)
@lru_cache(maxsize=6)
def rgb(f):return shrink(rgb4(f))
@lru_cache(maxsize=7)
def luma(f):return y709(rgb(f))
@lru_cache(maxsize=7)
def gray(f):
    # Suppress subpixel sampling variation in the flow solve, never in the colour image.
    return cv.convertScaleAbs(blur(luma(f),.92))
@lru_cache(maxsize=12)
def flow(i,j):
    v=solver.calc(gray(i),gray(j),None)
    return blur(v,.96)
def circle(cx,cy,w,h,e=.25):
    return smooth((1.-((X-cx)/w)**2-((Y-cy)/h)**2)/e)
def placement(f):
    t=track[f]
    return t['center'][0],t['center'][1],.5*(t['diameter'][0]/110.+t['diameter'][1]/116.)
def zones(f):
    # QC windows follow the centre of the badge. The brow and eyes are inspected separately.
    x,y,sc=placement(f)
    def c(dx,dy,w,h):return circle(x+dx*sc,y+dy*sc,w*sc,h*sc,.22)
    top=c(-257,-118,106,50)
    fringe=c(-290,4,29,75)
    sidel=c(-445,124,28,125)
    sider=c(-57,196,35,86)
    brow=np.maximum(c(-353,76,45,10),c(-192,71,62,12))
    eye=np.maximum(c(-349,138,65,32),c(-191,132,65,30))
    gem=c(0,0,60,60)
    clean=c(-720,131,102,112)
    return {'hair':np.maximum.reduce([top,fringe,sidel,sider]),'forelock':fringe,'top':top,'side':np.maximum(sidel,sider),'eyes':eye,'brows':brow,'badge':gem,'wall':clean}
def detail(f):
    x,y,sc=placement(f)
    def c(dx,dy,w,h):return circle(x+dx*sc,y+dy*sc,w*sc,h*sc,.52)
    # Lens movement is small. Use stricter gates on the brow, eyelid, mouth and hard metal contour.
    skin=c(-275,202,185,232)
    hair=np.maximum.reduce((c(-238,-53,238,154),c(-272,42,66,111),
        c(-425,258,103,441),c(-66,299,99,395)))
    ornament=c(0,4,88,92)
    eyelid=np.maximum(c(-353,137,102,66),c(-189,131,101,68))
    brow=np.maximum(c(-353,77,65,31),c(-195,72,85,29))
    scale=(.77+.31*hair)*(1-.53*ornament)*(1-.33*skin)*(1-.42*brow)*(1-.40*eyelid)
    if 207<=f<=224 or 98<=f<=113:scale*=1.-c(-265,132,260,99)
    return scale,hair
def matched(f,j):
    # Bidirectional consistency and disocclusion rejection across one/two original time steps.
    step=(1 if j>f else -1)
    p=GRID
    for k in range(f,j,step):
        fv=flow(k,k+step)
        p=p+(fv if k==f else rem(fv,p))
    q=p
    for k in range(j,f,-step):q=q+rem(flow(k,k-step),q)
    travel=cv.magnitude(p[:,:,0]-X,p[:,:,1]-Y)
    back=cv.magnitude(q[:,:,0]-X,q[:,:,1]-Y)
    fb=ramp((back/(.625+.068*travel))**2,1.)
    edge=np.minimum.reduce((p[:,:,0],ww-1.-p[:,:,0],p[:,:,1],hh-1.-p[:,:,1]))
    return p,fb*np.clip(edge,0.,1.)

ww4,hh4=3840,2160
XX=np.arange(ww4,dtype='f')[None,:]
YY=np.arange(hh4,dtype='f')[:,None]
def up(x):return cv.resize(x,(ww4,hh4),interpolation=cv.INTER_LINEAR)
def half(x):return cv.resize(x,(ww,hh),interpolation=cv.INTER_AREA)
def residual(f,j,base,confidence,hair,travel=1.):
    assert boundaries(f)==boundaries(j)
    p,fb=matched(f,j)
    # Flows are pixel offsets, never absolute locations, when scaling to 4K.
    p4=up(p-GRID);p4*=2.;p4[:,:,0]+=XX;p4[:,:,1]+=YY
    d=rem(rgb4(j),p4,True)
    np.subtract(d,base,out=d)
    del p4,p
    y=y709(d);a=half(y)
    bias=blur(a,1.53);mse=blur(half(y*y),1.25)
    reliable=ramp((bias/(4.06+3.49*hair))**2,1.)*ramp(mse,60.+133.*hair)
    w=up(fb*confidence*reliable*travel)
    # Pixels that change colour or luminance too much receive little to no temporal mixing.
    sad=np.maximum(np.abs(d[:,:,0]),np.abs(d[:,:,1]))
    np.maximum(sad,np.abs(d[:,:,2]),out=sad)
    sad/=up(9.8+10.1*hair)
    sad*=sad;sad*=sad;w/=(1.+sad)
    d*=w[:,:,None]
    return d,w
def filtered4(f,a,b,strength=1.,neighbors=2):
    assert 1<=a<=f<=b<=360 and boundaries(a)==boundaries(b)
    base=rgb4(f);Y0=luma(f)
    if 69<=f<124 or 201<=f<275:scale,hair=detail(f)
    else:
        x,y,sc=placement(f)
        hair=circle(x-242*sc,y+68*sc,285*sc,245*sc,.65)
        scale=.76+.14*hair-.58*circle(x-266*sc,y+144*sc,198*sc,95*sc,.47)
        if f<=68 or f>=275:scale*=.96
    portrait=69<=f<124 or 201<=f<275
    if portrait:
        # Prefer neutral, bright silver. Reject the iris, stone and richly coloured metals.
        regions=rgb(f);b0,g0,r0=cv.split(regions)
        sat=np.maximum(np.maximum(b0,g0),r0)-np.minimum(np.minimum(b0,g0),r0)
        mask=hair*smooth((scale-.26)/.54)*smooth((Y0-33.)/61.)*(1.-.72*smooth((sat-11.)/24.))
        mask=blur(mask,1.75)
        scale=scale*(1.+.28*mask)
        hair=.18*hair+.82*mask
    else:hair*=.44
    edge=cv.magnitude(cv.Sobel(Y0,cv.CV_32F,1,0,scale=.125),cv.Sobel(Y0,cv.CV_32F,0,1,scale=.125))
    confidence=(.53+.47*ramp(edge,11.5))*scale*strength
    num=np.zeros_like(base);den=np.ones((hh4,ww4),'f')
    for dist in range(1,neighbors+1):
        for j in [f-dist,f+dist]:
            if j<a or j>b:continue
            d,w=residual(f,j,base,confidence,hair,1.04 if dist==1 else .614)
            num+=d;den+=w
            del d,w
    lim=up(3.14+hair*5.53)
    num/=den[:,:,None]
    np.clip(num,-lim[:,:,None],lim[:,:,None],out=num)
    av=float(cv.mean(np.abs(y709(num)))[0]);md=float(np.max(np.abs(num)))
    mix=float(np.mean(1.-1./den))
    num+=base
    if portrait:
        l=y709(num)
        detailband=l-blur(l,2.23)
        accent=detailband*up(.082*mask)*ramp(detailband,14.)
        num+=accent[:,:,None]
    return num,(av,md,mix)
def png_ok(path,width):
    if not path.is_file() or path.stat().st_size<500000:return False
    with path.open('rb') as q:
        head=q.read(29);q.seek(-12,2);end=q.read()
    return head[:8]==bytes([137,80,78,71,13,10,26,10]) and struct.unpack('>IIBB',head[16:26])==(width,width*9//16,16,2) and end[4:8]==b'IEND'
def shotgrade(f):return 1.14

def encoding(folder,a,b,path,width,quality,threads=8):
    for f in range(a,b+1):assert png_ok(pth(folder,f),width),str(f)
    path.parent.mkdir(exist_ok=True,parents=True)
    tmp=path
    inter=path.suffix=='.mov'
    pix='yuv422p10le' if inter else 'yuv420p'
    args=['-nostdin','-n','-threads','4','-framerate','24','-start_number',a,'-i',folder/'E_%04d.png','-frames:v',b-a+1,
          '-map','0:v:0','-an','-noautoscale','-filter_threads','4',
          '-vf','format=gbrp16le,zscale=matrixin=gbr:matrix=709:rangein=full:range=limited:primaries=709:primariesin=709:transferin=709:transfer=709:dither=ordered:filter=spline36,format='+pix+',setsar=1,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709']
    if inter:
        args+=['-c:v','prores_ks','-profile:v','3','-pix_fmt',pix,'-threads',threads,'-bits_per_mb','900','-vendor','Lavc','-tag:v','apch']
    else:
        big=width==3840
        args+=['-c:v','libx264','-threads',threads,'-preset','slow','-crf',quality,'-profile:v','high','-level:v','5.1' if big else '4.1',
            '-g','96','-keyint_min','1','-sc_threshold','0','-bf','3','-maxrate','166M' if big else '52M','-bufsize','180M' if big else '60M',
            '-x264-params','colorprim=bt709:transfer=bt709:colormatrix=bt709:aq-mode=3:aq-strength=0.86:qcomp=0.7:ref=4:open-gop=0']
        marks=[i-a for i,j in cuts if a<i<=b]
        if marks:args+=['-force_key_frames','expr:'+'+'.join('eq(n,'+str(z)+')' for z in marks)]
    args+=['-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-movflags','+faststart+write_colr','-video_track_timescale','24000',
           '-map_chapters','-1','-map_metadata','-1','-metadata','title=守夜 · 神徽',tmp]
    subprocess.run([ff,'-hide_banner',*map(str,args)],check=True)

def finish_frame(frame, out):
    low,high=boundaries(frame)
    pic,_=filtered4(frame,low,high,1.,2)
    color=grade(pic,frame,shotgrade(frame))
    write(pth(out/'4K',frame),color)
    write(pth(out/'1080p',frame),shrink(color))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path,help='包含 E_0001.png 至 E_0360.png 的原生 4K 序列目录')
    parser.add_argument('destination',type=Path,help='新的输出目录')
    parser.add_argument('--frames-only',action='store_true',help='仅生成调色帧序列')
    args=parser.parse_args()
    U=args.source.resolve()
    out=args.destination.resolve()
    for i in range(1,361):
        if not png_ok(pth(U,i),3840):
            parser.error(f'请检查原始画帧 {pth(U,i)}')
    out.mkdir(parents=True,exist_ok=False)
    for label in ('4K','1080p'):
        (out/label).mkdir()
    for i in range(1,361):
        finish_frame(i,out)
        print(i,'/ 360',flush=True)
    if not args.frames_only:
        encoding(out/'1080p',1,360,out/'守夜_神徽_1080p.mp4',1920,10)
        encoding(out/'4K',1,360,out/'守夜_神徽_4K.mp4',3840,11)
        encoding(out/'4K',1,360,out/'守夜_神徽_4K_ProRes422HQ.mov',3840,0)
