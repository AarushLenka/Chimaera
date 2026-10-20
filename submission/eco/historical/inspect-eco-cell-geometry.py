from pathlib import Path
import odb
db=odb.dbDatabase.create()
odb.read_db(db,'/home/aarushlenka/GitRepos/Chimaera/runs/cmos5l-load-isolation-v3-20261017/prepared/unlegalized.odb')
b=db.getChip().getBlock()
for name in ['sg13cmos5l_buf_1','sg13cmos5l_buf_4','sg13cmos5l_decap_4','sg13cmos5l_decap_8','sg13cmos5l_fill_1']:
    m=db.findMaster(name)
    print('MASTER',name,m.getWidth(),m.getHeight(),m.getType(),m.getSite().getName(),flush=True)
for i in b.getInsts():
    if i.getMaster().getName() in ['sg13cmos5l_decap_8','sg13cmos5l_decap_4']:
        r=i.getBBox()
        print('INSTANCE',i.getName(),i.getMaster().getName(),i.getOrient(),i.getOrigin(),r.xMin(),r.yMin(),r.xMax(),r.yMax(),flush=True)
        if i.getMaster().getName()=='sg13cmos5l_decap_8':
            break
for r in list(b.getRows())[:3]:
    a=r.getBBox()
    print('ROW',r.getOrigin(),r.getOrient(),r.getSite().getWidth(),r.getSite().getHeight(),a.xMin(),a.yMin(),a.xMax(),a.yMax())
