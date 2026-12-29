"""renders the game's own models as plain colour, normal and depth pictures; maps.py turns them into pen drawings"""
import sys; sys.dont_write_bytecode=True
import os; os.environ['NOSEAT']='1'
from filmkit import *; from pipload import Model
from load_dump import Scene
from PIL import Image
OUT=W0+'/maps/views/'; os.makedirs(OUT,exist_ok=True)
import OpenImageIO as oi
def rd(f): return np.asarray(oi.ImageBuf(f).get_pixels(oi.FLOAT))
def avgcol(path,uv):
    im=np.asarray(Image.open(path).convert('RGB'),'f4')/255; h,w=im.shape[:2]; return im[np.clip((uv[...,1]*h).astype(int),0,h-1),np.clip((uv[...,0]*w).astype(int),0,w-1)]
def model_parts(id,clip=None):
    M=Model(MODELS+id); c=clip or list(M.M['clips'])[0]; out=[]
    for p in M.frame(c,0):
        if p['mat']['blending']=='Additive': continue
        out.append((p['tri'],p['uv'],MODELS+id+'/'+p['mat']['albedo'] if p['mat']['albedo'] else None,p['col'],p['mat'].get('color')))
    return out
def level_parts(lv,pred,box):
    D=Scene(DUMP+lv); out=[]; lo,hi=np.array(box[0]),np.array(box[1])
    for m in D.meshes():
        if m['kind'] in('water','shader') or m['material']['additive'] or not pred(m): continue
        I=D.instances(m); A=m['attrs']
        for M in (I if I is not None else [np.eye(4)]):
            t=(m['P']@M[:3,:3].T+M[:3,3])[m['T']]; c=t.mean(1); q=((c>lo)&(c<hi)).all(1)
            if not q.any(): continue
            uv=None; tex=None
            if m.get('bake'): uv=D.arr(m['bake']['uv']).reshape(-1,3,2)[q].copy(); uv[...,1]=1-uv[...,1]; tex=D.dir+'/textures/'+m['bake']['albedo']
            elif m['material'].get('map') is not None and 'uv' in A:
                uv=A['uv'][m['T']][q].copy(); mt=m['material']; tex=D.texfile(mt['map'])
                if D.j['textures'][mt['map']]['flipY']: uv[...,1]=1-uv[...,1]
            out.append((t[q],uv,tex,A['color'][m['T']][q][...,:3] if 'color' in A else None,None))
    return out
sc=None
def shoot(name,parts,yaw=.55,pitch=.42,H=1400,cull=True):
    if os.path.exists(OUT+name+'.npz'): return
    bpy.ops.wm.read_factory_settings(use_empty=True); c=bpy.context.scene; c.render.engine='CYCLES'; c.cycles.samples=4; c.cycles.use_denoising=False; c.render.film_transparent=True; c.view_settings.view_transform='Raw'
    f=np.array([np.sin(yaw)*np.cos(pitch),np.sin(pitch),np.cos(yaw)*np.cos(pitch)]); x=np.cross([0,1,0],f); x/=np.linalg.norm(x); y=np.cross(f,x); R=np.array([x,y,f])
    allp=np.concatenate([p[0].reshape(-1,3) for p in parts])@R.T; lo,hi=allp.min(0),allp.max(0); h=(hi[1]-lo[1])*1.04; w=(hi[0]-lo[0])*1.04; k=H/max(h,w); rw,rh=int(w*k)//2*2,int(h*k)//2*2
    ms=[]
    def mk(kind,tex,col):
        m=bpy.data.materials.new(kind); m.use_nodes=True; N=Nodes(m.node_tree); m.node_tree.nodes.clear()
        if kind=='nor': g=N('ShaderNodeNewGeometry').outputs['Normal']; c_=N.vmath('ADD',N.vmath('SCALE',g,Scale=.5),(.5,.5,.5))
        elif kind=='dep': z=N.xyz(N('ShaderNodeNewGeometry').outputs['Position'])[2]; c_=N.vec(z,z,z)
        elif tex: im=bpy.data.images.load(tex,check_existing=True); im.colorspace_settings.name='Non-Color'; c_=N('ShaderNodeTexImage',0,_image=im,Vector=N('ShaderNodeUVMap',0))
        else: c_=N.attr('color','Color')
        N('ShaderNodeOutputMaterial',i0=N('ShaderNodeEmission',0,Color=c_)); return m
    objs=[]
    for tri,uv,tex,col,cc in parts:
        P=(tri.reshape(-1,3)@R.T).astype('f4'); n=len(P)//3; m=bpy.data.meshes.new('m'); m.vertices.add(len(P)); m.vertices.foreach_set('co',P.ravel()); m.loops.add(len(P)); m.loops.foreach_set('vertex_index',np.arange(len(P),dtype='i4')); m.polygons.add(n); m.polygons.foreach_set('loop_start',np.arange(0,len(P),3,dtype='i4'))
        if uv is not None: l=m.uv_layers.new(name='uv'); q=uv.reshape(-1,2).astype('f4').copy(); q[:,1]=1-q[:,1]; l.data.foreach_set('uv',q.ravel())
        else:
            a=m.attributes.new('color','FLOAT_COLOR','POINT'); q=np.ones((len(P),4),'f4'); q[:,:3]=(np.clip(col.reshape(-1,col.shape[-1])[:,:3],0,1)**.45) if col is not None else (cc if cc is not None else (.6,.6,.6)); a.data.foreach_set('color',q.ravel())
        m.update(calc_edges=True); o=bpy.data.objects.new('o',m); c.collection.objects.link(o); objs.append((o,tex,uv is not None))
    ca=bpy.data.cameras.new('c'); ca.type='ORTHO'; ca.ortho_scale=max(w,h); o=bpy.data.objects.new('c',ca); c.collection.objects.link(o); c.camera=o; ctr=(lo+hi)/2; o.location=(ctr[0],ctr[1],hi[2]+50); ca.clip_end=1e5
    im=c.render.image_settings; im.file_format='OPEN_EXR'; im.color_mode='RGBA'; im.color_depth='32'; c.render.resolution_x,c.render.resolution_y=rw,rh; R_={}
    for kind in('alb','nor','dep'):
        for o_,tex,hu in objs: o_.data.materials.clear(); o_.data.materials.append(mk(kind,tex if hu else None,None))
        c.render.filepath=OUT+'tmp_'+name; bpy.ops.render.render(write_still=True); R_[kind]=rd(OUT+'tmp_'+name+'.exr')
    os.remove(OUT+'tmp_'+name+'.exr')
    a=R_['alb'][...,3]; q=np.maximum(a,1e-3)[...,None]
    zero=np.array([0,0,0.])@R.T; ox=(zero[0]-ctr[0])*k+rw/2
    np.savez_compressed(OUT+name,alb=(np.clip(R_['alb'][...,:3]/q,0,1)*255).astype('u1'),nor=((R_['nor'][...,:3]/q-.5)*2).astype('f2'),dep=(R_['dep'][...,0]/q[...,0]).astype('f4'),a=(a*255).astype('u1'),ppm=k,span=(hi-lo)); print(name,rw,rh,flush=True)
if __name__=='__main__':
    for id,yaw in [('windmill',.45),('cottage',.5),('belfry',.6),('belfry_sunk',.6),('watermill',.35),('oak',.3),('pine',.3),('willow',.4),('birch',.3),('coconutpalm',.4),('leaningpalm',.9),('youngpalm',.4),('hibiscusbush',.3),('banana',.4),('bush',.3),('fern',.3),('rootback',.8),('ruin_tower',.6),('ruin_oak',.4),('ruin_gate',.4),('ruin_stump',.5),('ruin_wall',.4),('ruin_breach',.4),('clam',.5),('conchpost',.5),('drawbridge',.6),('archbridge',.35),('well',.5),('haystack',.3),('shellback',.9),('heron',.8),('frogstone',.5),('treasureChest',.6),('surveypin',.4),('scarecrow',.4),('raft',.6),('buoy',.4),('cattails',.3),('lilypad',.3),('rock',.3),('boulder',.3),('bounceMushroom',.3),('puffcap',.6),('ruin_shrooms',.4),('jetty',.7),('glimmerwing',.6),('signpost',.4),('fennimore',.6),('callisto',.6),('odo',.6),('thornbug',.7),('bramblehog',.8),('snapclaw',.5),('conchhorn',.5),('spyglass',.8),('starCompass',.5),('glowcapLantern',.4),('bucketlift',.4),('laundry',.4),('sluice',.4),('turnips',.4),('wheelbarrow',.7),('europa',.6),('vellum',.5),('mosslug',.7),('galeFeather',.4),('mooring',.4)]:
        try: shoot(id,model_parts(id),yaw)
        except Exception as e: print(id,'FAIL',repr(e)[:200],flush=True)
    shoot('greatarch',level_parts('conch-cove-1',lambda m:m['name'] in('arch','vines'),((80,20,-5),(136,70,24))),.15,.25)
    shoot('ambertree',level_parts('amberfall',lambda m:m['kind']!='ground' and not m['who'],((112,20,35),(188,95,105))),.3,.22)
    shoot('ambertrunk',level_parts('amberfall',lambda m:m['kind']!='ground' and not m['who'],((60,20,78),(92,90,112))),.3,.25)
    shoot('vault',level_parts('lantern-deep',lambda m:not m['who'] and m['kind']!='ground' ,((108,2,48),(144,30,71))),.12,.2)
    shoot('glowcaps',level_parts('lantern-deep',lambda m:not m['who'] and m['kind']!='ground' ,((66,-2,107),(82,12,123))),.3,.3)
    shoot('crystals',level_parts('lantern-deep',lambda m:not m['who'] and m['kind']!='ground' ,((205,10,130),(234,30,155))),.3,.3)
    shoot('echo',level_parts('lantern-deep',lambda m:not m['who'] and m['kind']!='ground' ,((190,20,18),(236,45,60))),.2,.3)
