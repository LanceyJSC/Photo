"""Removes woodland trees that stand where vehicles or soldiers go. Usage: clear_routes.py <tracks file> [write]. The tracks come from: battle tracks 0 40 (Tests/battle)."""
import sys,struct,numpy as np
F=__import__('os').path.join(__import__('os').path.dirname(__file__), '../Unreal/Content/Data/theatre_things.bin'); T=np.loadtxt(sys.argv[1])*2+1; occ=np.zeros((1400,2200),bool); i,j=(T[:,1]/2+700).astype(int),(T[:,0]/2+1100).astype(int); ok=(i>4)&(j>4)&(i<1395)&(j<2195)
for a in range(-3,4):
    for b in range(-3,4):
        if a*a+b*b<=10: occ[i[ok]+a,j[ok]+b]=1
f=open(F,'rb'); n=struct.unpack('<i',f.read(4))[0]; out=[struct.pack('<i',n)]
for _ in range(n):
    name,c,hx,hy=struct.unpack('<16siff',f.read(28)); A=np.frombuffer(f.read(32*c),'<f4').reshape(-1,8)
    if name.startswith(b'Wood_'): a,b=(A[:,1]/200+700).astype(int),(A[:,0]/200+1100).astype(int); q=(a>=0)&(b>=0)&(a<1400)&(b<2200); hit=np.zeros(len(A),bool); hit[q]=occ[a[q],b[q]]; print(name[:6],'trees on a route:',hit.sum()); A=A[~hit]
    out+=[struct.pack('<16siff',name,len(A),hx,hy),A.tobytes()]
f.close(); open(F,'wb').write(b''.join(out)) if len(sys.argv)>2 else 0
