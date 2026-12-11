"""Original CPU mesh rasterizer: animated 3D lamp and sunrise, no image inputs.

A technical smoke and first held devotional scene. Depth-sorted projected
triangles, real world-space object transformations, perspective and lighting.
Not a photorealistic human rig or evidence of cultural approval.
"""
import argparse
import math
from pathlib import Path
import subprocess
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
FPS = 30


def lathe(profile, n=24):
    vertices = np.array([(r*math.cos(2*math.pi*j/n), y, r*math.sin(2*math.pi*j/n))
                         for r,y in profile for j in range(n)])
    faces = []
    for i in range(len(profile)-1):
        for j in range(n):
            a,b = i*n+j, i*n+(j+1)%n
            c,d = a+n,b+n
            faces.extend([(a,b,d),(a,d,c)])
    return vertices, np.array(faces)


def transform(mesh, loc, angle=0, scale=1):
    v, f = mesh
    c,s = math.cos(angle),math.sin(angle)
    rot = np.array([[c,-s,0],[s,c,0],[0,0,1]])
    return (v*scale)@rot.T+np.array(loc),f


def draw_frame(frame, count):
    t = frame/FPS
    img = np.empty((H,W,3), np.uint8)
    for y in range(H):
        k = y/H
        img[y,:,:] = (int(42+32*k), int(43+26*k), int(82+35*k))
    # A genuine sun disk built from 3D lathed geometry, and sculpted brass lamp.
    sun = lathe([(0,-1),(.72,-.72),(1,0),(.72,.72),(0,1)],32)
    lamp = lathe([(0,-.82),(.55,-.82),(.62,-.72),(.19,-.6),(.15,-.05),
                  (.22,.02),(.83,.25),(.93,.4),(.84,.52),(.42,.39),(.12,.3)],32)
    flame = lathe([(0,0),(.24,.12),(.27,.35),(.15,.67),(0,1)],20)
    meshes = [(transform(sun,(0,1.8+.25*math.sin(t/8),2.8),scale=.8),(73,174,244)),
              (transform(lamp,(0,-.45,0),.035*math.sin(t)),(37,155,220)),
              (transform(flame,(0,.05,0),.15*math.sin(3*t),scale=.9+.08*math.sin(5*t)),(52,204,255))]
    for i in range(10):
        a = i*math.tau/10 + t*.2
        petal = lathe([(0,-.3),(.23,-.1),(.22,.18),(0,.55)],12)
        meshes.append((transform(petal,(1.1*math.cos(a),-1.28,1.1*math.sin(a)),a,.65),(108,80,199)))
    eye = np.array([3.0*math.sin(.25+t*.10),.85,-7.5])
    target = np.array([0,.25,0])
    forward = target-eye; forward /= np.linalg.norm(forward)
    right = np.cross(forward,[0,1,0]); right /= np.linalg.norm(right)
    up = np.cross(right,forward)
    camera = np.stack([right,up,forward],axis=1)
    light = np.array([-.4,.8,-.5]); light /= np.linalg.norm(light)
    triangles = []
    for (v,f),color in meshes:
        p = (v-eye)@camera
        if np.min(p[:,2]) <= 0:
            raise ValueError("Mesh behind camera")
        screen = np.column_stack([W/2+2350*p[:,0]/p[:,2], H*.48-2350*p[:,1]/p[:,2]])
        for face in f:
            a,b,c = v[face]
            normal = np.cross(b-a,c-a)
            size = np.linalg.norm(normal)
            if size < 1e-8:
                continue
            shade = .44+.56*max(0,float(np.dot(normal/size,light)))
            triangles.append((float(p[face,2].mean()),np.rint(screen[face]).astype(np.int32),
                              tuple(int(x*shade) for x in color)))
    for _,poly,color in sorted(triangles,key=lambda r:r[0],reverse=True):
        cv2.fillConvexPoly(img,poly,color,lineType=cv2.LINE_AA)
    return img


def overlay(text):
    if not text:
        return None
    font = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",47)
    panel = Image.new("RGBA",(W,290),(14,15,30,220))
    d = ImageDraw.Draw(panel)
    for i,line in enumerate(text):
        if d.textlength(line,font=font) > W-90:
            raise ValueError("Scripture line too wide")
        d.text((W/2,50+i*80),line,font=font,anchor="mt",fill=(255,239,194,255))
    return np.asarray(panel)


def render(path, frames, text=()):
    panel = overlay(text)
    cmd = ["ffmpeg","-nostdin","-v","error","-n","-f","rawvideo","-pix_fmt","bgr24",
           "-s",f"{W}x{H}","-r",str(FPS),"-i","-","-an","-c:v","libx264",
           "-threads","2","-preset","veryfast","-crf","21","-pix_fmt","yuv420p",str(path)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for i in range(frames):
            image = draw_frame(i,frames)
            if panel is not None:
                roi = image[H-340:H-50]
                a = panel[:,:,3:4].astype(np.float32)/255
                roi[:] = (roi*(1-a)+panel[:,:,:3][:,:,::-1]*a).astype(np.uint8)
            proc.stdin.write(image.tobytes())
        proc.stdin.close()
        if proc.wait(timeout=120):
            raise RuntimeError("3D video encode failed")


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    p.add_argument("--frames",type=int,default=150)
    a=p.parse_args()
    render(a.output,a.frames)
