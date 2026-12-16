import pandas as pd, numpy as np, glob, warnings; warnings.filterwarnings('ignore')
c = pd.concat([pd.read_parquet(f, columns=['year','sex','race6','nat','age','dur16','arrbin','enr','gq','alloc','n','w'])
               for f in sorted(glob.glob('data/cells/cells_*.parquet'))])
c = c[c.age.between(18,54) & (c.year!=2020) & (c.sex==1)]
c['race3'] = c.race6.map({1:'white',2:'asian'}).fillna('other')
for b,nm in [(1,'pob'),(2,'cit'),(4,'yoe'),(8,'race'),(32,'sch')]: c['a_'+nm]=(c.alloc & b)>0
wm = lambda g,v: (g.w*g[v]).sum()/g.w.sum()*100
pd.set_option('display.width',200)
print('men 18-54, % allocated (weighted), by nat x gq')
for v in ['a_pob','a_cit','a_yoe','a_race','a_sch']:
    print(v); print(c.groupby(['nat','gq']).apply(lambda g: wm(g,v)).unstack().round(1))
print('inst men, foreign-born (nat 4,5): % YOE allocated by period')
c['per']=pd.cut(c.year,[2005,2013,2019,2024],labels=['06-13','14-19','21-24'])
print(c[c.nat.isin([4,5])].groupby(['per','gq']).apply(lambda g: wm(g,'a_yoe')).unstack().round(1))
print('inst men FB: % YOE allocated by race3 x nat')
print(c[c.nat.isin([4,5])&(c.gq==1)].groupby(['race3','nat']).apply(lambda g: wm(g,'a_yoe')).unstack().round(1))
# duration distribution of inst FB: allocated vs reported YOE
fb = c[c.nat.isin([4,5])&(c.gq==1)].copy()
fb['full'] = fb.dur16 == fb.age-16
fb['arr'] = np.where(fb.full, 'arr<=16', 'arr>16')
print('inst FB men: share full-exposure (arrived <=16), by YOE allocated')
print(fb.groupby('a_yoe').apply(lambda g: (g.w*g.full).sum()/g.w.sum()).round(3))
print('HH FB men: share full-exposure, by YOE alloc')
h = c[c.nat.isin([4,5])&(c.gq==0)].copy(); h['full']=h.dur16==h.age-16
print(h.groupby('a_yoe').apply(lambda g: (g.w*g.full).sum()/g.w.sum()).round(3))
print('inst FB men: mean dur16 by a_yoe', fb.groupby('a_yoe').apply(lambda g: np.average(g.dur16, weights=g.w)).round(2).to_dict())
print('inst FB men: share dur16<=1 by a_yoe', fb.groupby('a_yoe').apply(lambda g: np.average(g.dur16<=1, weights=g.w)).round(3).to_dict())
