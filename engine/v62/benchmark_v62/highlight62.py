"""V6.2 candidate: native VTK visible-prop masks + selective screen-space emphasis.
No physical light emission or ray tracing. Opaque prop IDs only; transparent occlusion
and sub-assembly isolation must be validated per scene. Requires VTK Python pointer API.
"""
import ctypes,re
import numpy as np
import cv2
import vtk
PALETTE={'electric_cyan':(0,224,255),'neon_lime':(165,255,0),'amber':(255,184,0),'hot_magenta':(255,25,204),'electric_blue':(42,98,255),'bright_yellow':(255,245,0)}

def visible_masks(renderer,registry):
    w,h=renderer.GetRenderWindow().GetSize()
    sel=vtk.vtkHardwareSelector();sel.SetRenderer(renderer);sel.SetArea(0,0,w-1,h-1);sel.SetFieldAssociation(vtk.vtkDataObject.FIELD_ASSOCIATION_CELLS)
    try:
        if not sel.CaptureBuffers():raise RuntimeError('VTK selection failed')
        ptr=sel.GetPixelBuffer(sel.ACTOR_PASS)
        match=re.fullmatch(r'_([0-9a-fA-F]+)_p_void',str(ptr))
        if not match:raise RuntimeError('unsupported pixel buffer pointer API')
        # Copy while selector owns buffer; RGB little-endian prop ID + 1.
        buf=np.ctypeslib.as_array((ctypes.c_ubyte*(w*h*3)).from_address(int(match.group(1),16))).reshape(h,w,3)[::-1].copy()
        ids=buf[:,:,0].astype(np.int32)+256*buf[:,:,1].astype(np.int32)+65536*buf[:,:,2].astype(np.int32)
        mapping={int(i):sel.GetPropFromID(int(i)-1) for i in np.unique(ids) if i>0}
        return {k:np.isin(ids,[i for i,p in mapping.items() if p in props]) for k,props in registry.items()}
    finally:sel.ClearBuffers()

def lab(rgb):return cv2.cvtColor(np.asarray(rgb,dtype=np.float32).reshape(-1,1,3)/255,cv2.COLOR_RGB2LAB).reshape(-1,3)
def palette_rank(rgb,mask):
    if not mask.any():raise ValueError('target invisible; reframe before highlighting')
    band=cv2.dilate(mask.astype('uint8'),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(31,31))).astype(bool)&~mask
    src=rgb[mask][::max(1,int(mask.sum())//12000)];near=rgb[band][::max(1,int(band.sum())//12000)] if band.any() else src
    a,b=lab(src),lab(near);results=[]
    for key,col in PALETTE.items():
        p=lab([col])[0];d1=np.linalg.norm(a-p,axis=1);d2=np.linalg.norm(b-p,axis=1)
        score=min(np.percentile(d1,20),np.percentile(d2,20))
        results.append((key,float(score),float(np.median(d1)),float(np.median(d2))))
    return sorted(results,key=lambda x:x[1],reverse=True)

def composite(rgb, masks, active, colors):
    """Preserves geometry and luminance variation, uses explicit screen-space mask.
    `active` maps cue IDs to deterministic weights. Palette locked per cue/shot.
    Effects only apply to visible pixels, with a narrow outside halo by design.
    """
    if not active:return rgb.copy(),{}
    base=rgb.astype(np.float32)/255.;h,w=rgb.shape[:2];weights=np.zeros((h,w),np.float32);tinted=base.copy();edge=np.zeros((h,w),np.float32);edgecolor=np.zeros_like(base);glow=np.zeros_like(base);metrics={};scale=min(w/1080,h/1920);rad=max(1,round(3*scale));kernel=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*rad+1,2*rad+1));maxw=0.
    for name,weight in sorted(active.items(),key=lambda x:x[1],reverse=True):
        m=masks[name];weight=float(np.clip(weight,0,1));m=m & (weights==0)
        if not m.any() or weight<=0:continue
        maxw=max(maxw,weight);col=np.array(PALETTE[colors[name]],np.float32)/255
        # Retain original fine luminance variation and geometry shading, not flat solid paint.
        pix=base[m];lum=pix@np.array([.2126,.7152,.0722],np.float32);med=float(np.median(lum));shade=np.clip(.84+1.12*(lum-med),.36,1.04)
        paint=np.clip(col[None,:]*shade[:,None]+.045*pix,0,1)
        tinted[m]=pix*.09+paint*.91;weights[m]=weight
        mf=m.astype('uint8');inner=m & ~cv2.erode(mf,kernel).astype(bool)
        # Two-tone rim: colored interior, nearly-white thin leading edge; local halo, not physical bloom.
        thin=m & ~cv2.erode(mf,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(3,3))).astype(bool)
        edge[inner]=np.maximum(edge[inner],.77*weight);edgecolor[inner]=.35+.65*col;edgecolor[thin]=.83+.17*col
        halo=cv2.GaussianBlur(mf.astype(np.float32),(0,0),sigmaX=max(1,7*scale));halo*=~m
        glow+=halo[:,:,None]*col[None,None,:]*(.74*weight)
        metrics[name]={'visible_pixels':int(m.sum()),'weight':weight,'palette':colors[name]}
    out=base*(1-.20*maxw);out=tinted*weights[:,:,None]+out*(1-weights[:,:,None])
    # Blend tint once at full hold; maintain smooth fade during transitions.
    out=out*(1-edge[:,:,None])+edgecolor*edge[:,:,None];out=np.clip(out+glow,0,1)
    return np.rint(out*255).astype(np.uint8),metrics
