import zipfile, io, sys
paths = {y: f'acs_marital_asfr/raw/{y}/csv_pus.zip' for y in range(2008, 2015)}
paths.update({y: f'remote_work_fertility/raw/pums/{y}/csv_pus.zip' for y in range(2015, 2025)})
want = ['SERIALNO','SPORDER','PWGTP','AGEP','SEX','RAC1P','HISP','CIT','YOEP','SCH','RELP','RELSHIPP','POBP','NATIVITY',
        'FCITP','FYOEP','FHISP','FRACP','FAGEP','FSCHP','FRELP','FCITWP','FSEXP','CITWP','ST','DIS','MIL','WAOB','FPOBP','FDISP','ENG','JWMNP']
for y, p in sorted(paths.items()):
    z = zipfile.ZipFile(p)
    names = [n for n in z.namelist() if n.lower().endswith('.csv')]
    with z.open(names[0]) as f:
        hdr = f.readline().decode().strip().split(',')
    have = [w for w in want if w in hdr]
    miss = [w for w in want if w not in hdr]
    print(y, names, len(hdr), 'MISSING:', miss)
