import odb
for cls in [odb.dbAccessPoint,odb.dbITerm,odb.dbMPin,odb.dbInst,odb.dbWire,odb.dbGuide]:
    print(cls.__name__,[x for x in dir(cls) if not x.startswith('_')])
