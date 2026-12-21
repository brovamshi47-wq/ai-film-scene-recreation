"""Deterministic texture assets. All outputs are packed in the project."""
from pathlib import Path
import numpy as np
import cv2
from mpl_toolkits import basemap_data


def create(folder: Path):
    rng = np.random.default_rng(401)
    h, w = 1024, 2048
    def turbulence():
        result = np.zeros((h, w), np.float32)
        for i in range(8):
            a = 2 ** i
            field = rng.normal(size=(6*a, 12*a)).astype(np.float32)
            result += cv2.resize(field, (w,h), interpolation=cv2.INTER_CUBIC) * (.82**i)
        return result
    photo = cv2.imread(str(Path(next(iter(basemap_data.__path__))) / 'bmng.jpg'))
    photo = cv2.resize(photo,(w,h),interpolation=cv2.INTER_AREA).astype(float)
    photo = photo * [1.2,1.13,1.05] + [58,22,7]
    y,x = np.mgrid[0:h,0:w].astype(np.float32)
    clouds = cv2.remap(turbulence(), x + 43*np.sin(y*.034)+12*turbulence(),
                       y + 8*turbulence(), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    alpha = np.clip((clouds+.24)*.37,0,.92)[:,:,None]
    earth = np.clip(photo*(1-alpha)+alpha*245,0,255).astype('uint8')
    if not cv2.imwrite(str(folder/'earth.png'),earth):
        raise IOError('Failed to write planet texture')
    sky = (np.clip((turbulence()+2)/5,0,1)[:,:,None] *
           np.exp(-((y-.54*h-.3*(x-w/2))/235)**2)[:,:,None]*[39,18,7]+[15,6,3])
    for i in range(5400):
        p,q = rng.integers(2,w-2),rng.integers(2,h-2)
        z = rng.random()
        sky[q,p] = np.array([255,235,205])*(.4+3*z**4)
        if z>.975:
            sky[q-1:q+2,p-1:p+2] += [105,77,62]
    sky += cv2.GaussianBlur(sky,(13,13),2)*.45
    if not cv2.imwrite(str(folder/'sky.png'),np.clip(sky,0,255).astype('uint8')):
        raise IOError('Failed to write sky')
