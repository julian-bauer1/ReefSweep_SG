import csv,glob,itertools,sys
hits=[]
for file in sorted(glob.glob(sys.argv[1]+'/*.csv')):
    with open(file) as stream:
        for i,rs in itertools.groupby(csv.DictReader(stream,delimiter=';'),lambda r:r['run']):
            rows=list(rs)
            if int(rows[0]['delta'])>=0 or int(rows[0]['pps'])!=1200:continue
            vals=[(int(r['first']),int(r['last']),int(r['sg'])) for r in rows if int(r['settled'])]
            floor=min(x[2] for x in vals if x[0]<2800)
            f,z,v=next(x for x in vals if x[2]<=(28 if x[0]>=2800 and floor>=36 else 2*int(rows[0]["t"])))
            print(file.split('/')[-1],i,rows[0]['stop'],z,v,min(x[2] for x in vals if x[0]<2800))
            hits.append(z)
            assert f>=2800 and z<3040
print(len(hits),min(hits),max(hits))
