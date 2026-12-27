"""Draw abc_section.png from the generated STEP files (cadquery + matplotlib)."""
import pathlib
import cadquery as cq
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
d=str(pathlib.Path(__file__).resolve().parent)+'/'
col={'diffuser':'#2a78d6','spray_ring':'#1baf7a','gutter':'#e34948','liner':'#eda100','shell':'#4a3aa7','throat_ring_88':'#008300','insulation':'#9a9a9a'}
lab={'diffuser':'Diffuser','spray_ring':'Fuel ring and bars','gutter':'Flameholder','liner':'Liner','shell':'Shell','throat_ring_88':'Throat ring','insulation':'Insulation'}
fig,ax=plt.subplots(3,1,figsize=(13,10.4),gridspec_kw={'height_ratios':[1,1.7,1]})
face=cq.Face.makePlane(400,4000,(0,0,0),(0,1,0))
for n,c in col.items():
    s=cq.importers.importStep(d+f'abc_{n}.step').val()
    if n=='gutter': s=s.rotate(cq.Vector(0,0,0),cq.Vector(0,0,1),45)
    sec=s.intersect(face)
    first=True
    for f in sec.Faces():
        for a in ax:
            t=f.tessellate(.05)
            V=t[0]
            for tr in t[1]:
                xs=[V[i].z for i in tr]; ys=[V[i].x for i in tr]
                a.fill(xs,ys,color=c,lw=.6,ec=c,label=lab[n] if first and a is ax[0] else None); first=False if a is ax[0] else first
for a in ax: a.set_aspect('equal'); a.set_ylabel('Radius, mm')
ax[0].set_xlim(-10,985); ax[1].set_xlim(-8,200); ax[1].set_ylim(-68,68); ax[0].set_ylim(-75,75)
ax[1].set_xlabel('Distance aft of the engine flange, mm')
ax[0].set_title('110 mm afterburner candidate, lengthwise section (gas flows left to right)',loc='left')
ax[1].set_title('Front end enlarged',loc='left')
ax[2].set_xlim(895,970); ax[2].set_ylim(42,52); ax[2].set_title('Slip joint at the throat ring, cold (top half)',loc='left')
ax[2].set_xlabel('Distance aft of the engine flange, mm')
ax[0].legend(ncol=7,loc='upper center',bbox_to_anchor=(.5,-.12),frameon=False,fontsize=9)
fig.tight_layout(); fig.savefig(d+'abc_section.png',dpi=110)
