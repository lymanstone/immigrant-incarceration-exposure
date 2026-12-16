import pandas as pd, numpy as np, glob
c = pd.concat([pd.read_parquet(f, columns=['year','sex','race6','nat','age','dur16','arrbin','enr','gq','alloc','n','w'])
               for f in sorted(glob.glob('data/cells/cells_*.parquet'))])
c = c[c.age.between(18,54)]
c['race3'] = c.race6.map({1:'white',2:'asian'}).fillna('other')
c['inst'] = (c.gq==1)
pd.set_option('display.width',200)
# 1. allocation of citizenship/YOEP among inst vs household, by nat
c['a_nat'] = (c.alloc & 1)>0; c['a_race']=(c.alloc&2)>0; c['a_age']=(c.alloc&4)>0; c['a_sch']=(c.alloc&8)>0
print('== weighted % allocated, ages 18-54, by GQ status (pooled 2006-24) ==')
for v in ['a_nat','a_race','a_age','a_sch']:
    t = c.groupby('gq').apply(lambda g: (g.w*g[v]).sum()/g.w.sum()*100)
    print(v, t.round(1).to_dict())
print('\n== % cit/YOEP allocated among inst, by year ==')
print(c[c.inst].groupby('year').apply(lambda g:(g.w*g.a_nat).sum()/g.w.sum()*100).round(1).to_dict())
print('\n== % cit/YOEP allocated among inst by nat ==')
print(c[c.inst].groupby('nat').apply(lambda g:(g.w*g.a_nat).sum()/g.w.sum()*100).round(1).to_dict())
# 2. enrollment among inst
print('\n== % enrolled by gq ==', c.groupby('gq').apply(lambda g:(g.w*g.enr).sum()/g.w.sum()*100).round(1).to_dict())
print('== % enrolled among inst by race3 x nat ==')
print(c[c.inst & c.nat.isin([1,4,5])].groupby(['race3','nat']).apply(lambda g:(g.w*g.enr).sum()/g.w.sum()*100).round(1).unstack())
print('== % enrolled among household+noninst by race3 x nat (men) ==')
print(c[~c.inst & c.nat.isin([1,4,5])].groupby(['race3','nat']).apply(lambda g:(g.w*g.enr).sum()/g.w.sum()*100).round(1).unstack())
# 3. crude inst rate 18-54 by sex x race3 x nat, universe not enrolled vs all, excl 2020
d = c[c.year!=2020]
for uni, dd in [('not_enrolled', d[d.enr==0]), ('all', d)]:
    t = dd.groupby(['sex','race3','nat']).apply(lambda g: pd.Series({'rate%': (g.w*g.inst).sum()/g.w.sum()*100, 'n_inst': g.n[g.inst].sum(), 'n': g.n.sum()}))
    print('\n== crude inst % 18-54,', uni, '=='); print(t.unstack('nat')['rate%'].round(3)); print(t.unstack('nat')['n_inst'])
# 4. by year
print('\n== inst % men 18-54 not enrolled by year, race3=all, nat ==')
dm = c[(c.sex==1)&(c.enr==0)&c.nat.isin([1,4,5])]
print(dm.groupby(['year','nat']).apply(lambda g:(g.w*g.inst).sum()/g.w.sum()*100).round(2).unstack())
