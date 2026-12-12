import cv2, numpy as np
from scipy.spatial import cKDTree
im = cv2.imread('ai_lineart.png', 0)
H, W = im.shape                      # 1024x1536 -> 300 x 450 mm => 3.41 px/mm
PXMM = W/300
b = (cv2.GaussianBlur(im,(0,0),0.8) < 140).astype(np.uint8)
# frame (9 mm) ; art cropped to inside it
fw = int(9*PXMM)
frame = np.ones((H,W),np.uint8); frame[fw:H-fw, fw:W-fw] = 0
b[:fw,:]=0; b[-fw:,:]=0; b[:,:fw]=0; b[:,-fw:]=0
# thicken thin strokes to reach ~1.5 mm min (5 px)
k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(3,3))
b = cv2.dilate(b, k3)
# close sub-kerf white gaps (<~0.6mm) and fill tiny holes
b = cv2.morphologyEx(b, cv2.MORPH_CLOSE, k3)
inv = 1-b
n,lab,st,_ = cv2.connectedComponentsWithStats(inv, connectivity=4)
small = np.zeros(n,bool); small[1:] = st[1:,cv2.CC_STAT_AREA] < 30
b[small[lab]] = 1
b |= frame
# drop specks
n,lab,st,_ = cv2.connectedComponentsWithStats(b, connectivity=8)
keep = np.zeros(n,bool); keep[1:] = st[1:,cv2.CC_STAT_AREA] >= 60
b = keep[lab].astype(np.uint8)
# connect floating islands to the main piece with short bridges (5 px = 1.5 mm)
dropped=bridged=0
for _ in range(10):
    n,lab,st,_ = cv2.connectedComponentsWithStats(b, connectivity=8)
    main = lab[0,0]
    others = [i for i in range(1,n) if i!=main]
    if not others: break
    ys,xs = np.nonzero(lab==main)
    tree = cKDTree(np.c_[ys,xs])
    for i in sorted(others, key=lambda i:-st[i,cv2.CC_STAT_AREA]):
        oy,ox = np.nonzero(lab==i)
        d,j = tree.query(np.c_[oy,ox]); q=d.argmin()
        if d[q] <= 100 and st[i,cv2.CC_STAT_AREA]>=90:
            cv2.line(b,(int(ox[q]),int(oy[q])),(int(xs[j[q]]),int(ys[j[q]])),1,5); bridged+=1
        else:
            b[lab==i]=0; dropped+=1
n,_,_,_ = cv2.connectedComponentsWithStats(b, connectivity=8)
print('components',n-1,'bridged',bridged,'dropped',dropped)
prev = np.full((H,W,3),255,np.uint8); prev[b==1]=(20,20,20)
# rounded-looking preview on light wall color
cv2.imwrite('preview_cut.png', prev)
cv2.imwrite('mask_cut.png', (1-b)*255)
