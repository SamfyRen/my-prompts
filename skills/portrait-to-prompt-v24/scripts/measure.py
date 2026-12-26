"""Measure a single portrait offline. Only explicitly selected landmarks are saved."""
import argparse
import json
from pathlib import Path
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import numpy as np
from PIL import Image, ImageOps

# All directions are image-relative. Lids run from visible left to right.
lines = {
    "top_l": [33,246,161,160,159,158,157,173,133],
    "low_l": [33,7,163,144,145,153,154,155,133],
    "top_r": [362,398,384,385,386,387,388,466,263],
    "low_r": [362,382,381,380,374,373,390,249,263],
    "nose": [48,64,98,97,2,326,327,294,278],
    "lip": [61,185,40,39,37,0,267,269,270,409,291],
    "lower": [61,146,91,181,84,17,314,405,321,375,291],
    "seam": [78,191,80,81,82,13,312,311,310,415,308],
    "jaw": [234,93,132,58,172,136,150,149,176,148,152,377,400,378,379,365,397,288,361,323,454]
}
def chord(points):
    """Coordinates normalized by the chord, positive Y points down."""
    u=points[-1]-points[0]
    den=u@u
    if den<1e-6: raise ValueError("Degenerate contour")
    return (points-points[0])@np.array([[u[0],-u[1]],[u[1],u[0]]])/den

def metrics(p):
    def d(i,j): return float(np.linalg.norm(p[i]-p[j]))
    eye=(d(33,133)+d(362,263))/2
    out=dict(gap_eye=d(133,362)/eye,nose_gap=d(98,327)/d(133,362),
        mouth_nose=d(61,291)/d(98,327),mouth_gap=d(61,291)/d(133,362),
        eye_open=(d(159,145)+d(386,374))/2/eye,lip_height=d(0,17)/d(61,291),
        lower_lip_chin=d(17,152)/d(2,0),mouth_eye=d(61,291)/eye)
    for side,iris in [('l',468),('r',473)]:
        upper=chord(p[lines['top_'+side]])
        lower=chord(p[lines['low_'+side]])
        a,b=lines['top_'+side][::8]
        out['iris_'+side]=chord(p[[a,iris,b]])[1,0]
        out['upper_'+side]=-upper[:,1].min()
        out['lower_'+side]=lower[:,1].max()
        out['peak_'+side]=upper[upper[:,1].argmin(),0]
        out['open_'+side]=max(np.interp(t,lower[:,0],lower[:,1])-np.interp(t,upper[:,0],upper[:,1]) for t in np.linspace(.2,.8,31))
    out["upper_arc"]=(out["upper_l"]+out["upper_r"])/2
    out["lower_arc"]=(out["lower_l"]+out["lower_r"])/2
    out["gaze"]=(out["iris_l"]+out["iris_r"])/2
    out["nose_drop"]=chord(p[[98,2,327]])[1,1]
    out["seam_depth"]=chord(p[lines['seam']])[5,1]
    out["lip_bow"]=chord(p[lines['lip']])[5,1] - chord(p[lines['lip']])[[4,6],1].mean()
    # Frame normal to line between eye centers. Never use pupil line to orient a side glance.
    axis=(p[263]+p[362]-p[33]-p[133])/2
    ux,uy=axis/np.linalg.norm(axis)
    q=(p-p[152])@np.array([[ux,-uy],[uy,ux]])
    left,right=q[lines['jaw'][:11]],q[lines['jaw'][10:][::-1]]
    def width(y):
        if y<max(left[0,1],right[0,1]) or y>0: raise ValueError("Unreliable view for jaw measurement")
        def xat(points):
            order=np.argsort(points[:,1])
            return np.interp(y,points[order,1],points[order,0])
        return xat(right)-xat(left)
    mouth_y=q[[61,291],1].mean()
    out["jaw_mouth"]=width(mouth_y)/d(234,454)
    out["jaw_half"]=width(mouth_y*.5)/width(mouth_y)
    out["jaw_low"]=width(mouth_y*.2)/width(mouth_y)
    out["corner_offset"]=(q[291,1]-q[61,1])/d(61,291)
    return {k:float(v) for k,v in out.items()}

def detect(det,img,bounds):
    x,y,w,h=bounds
    sub=mp.Image(image_format=mp.ImageFormat.SRGB,data=np.ascontiguousarray(img[y:y+h,x:x+w]))
    result=det.detect(sub)
    if len(result.face_landmarks)>1: raise ValueError("Please specify a single face")
    if not result.face_landmarks:return None
    return np.array([[pt.x*w+x,pt.y*h+y] for pt in result.face_landmarks[0]])

def analyze(det,fn):
    with Image.open(fn) as f: img=np.asarray(ImageOps.exif_transpose(f).convert('RGB'))
    h,w=img.shape[:2]
    first=detect(det,img,(0,0,w,h))
    if first is None:first=detect(det,img,(0,0,w,min(w,h)))
    if first is None:raise ValueError(f"No reliable detection in {fn}")
    points=[first]
    center=(first.min(axis=0)+first.max(axis=0))/2
    size=max(np.ptp(first,axis=0))
    seen={(0,0,w,h)}
    for k in (1.22,1.38,1.60,1.90,2.15):
        x,y=np.maximum(0,center-size*k/2).astype(int)
        x2,y2=np.minimum([w,h],center+size*k/2).astype(int)
        box=(int(x),int(y),int(x2-x),int(y2-y))
        if box in seen:continue
        seen.add(box)
        p=detect(det,img,box)
        if p is not None and np.linalg.norm(p[1]-first[1])<size*.1:points.append(p)
    pts=np.median(points,axis=0)
    samples=[metrics(v) for v in points]
    ids=sorted({468,473,4,14,1,168}|{i for row in lines.values() for i in row})
    return dict(width=w,height=h,points={str(i):pts[i].round(1).tolist() for i in ids},
        metrics={key:round(val,4) for key,val in metrics(pts).items()},
        spread={key:[round(min(m[key] for m in samples),4),round(max(m[key] for m in samples),4)] for key in samples[0]},runs=len(points),lines=lines)

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("model",type=Path)
    cli.add_argument("images",type=Path,nargs="+")
    cli.add_argument("--out",type=Path,default=Path.cwd())
    args=cli.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    cfg=vision.FaceLandmarkerOptions(base_options=python.BaseOptions(model_asset_buffer=args.model.read_bytes()),num_faces=2,min_face_detection_confidence=.45)
    with vision.FaceLandmarker.create_from_options(cfg) as det:
        for fn in args.images:
            info=analyze(det,fn)
            dest=args.out/(fn.stem+'.measure.json')
            with dest.open("x",encoding="utf-8") as stream: json.dump(info,stream,ensure_ascii=False,indent=2,allow_nan=False)
            print(dest,info["runs"],info["metrics"])
if __name__=="__main__":main()
