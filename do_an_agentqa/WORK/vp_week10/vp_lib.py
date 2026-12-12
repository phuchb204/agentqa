import json, urllib.request, os, sys, io
BASE = "http://localhost:2026/api/execute"
ROOT = r"D:\WORK\AgentQA\do_an_agentqa\WORK\vp_week10"
IMG = os.path.join(ROOT, "images")
os.makedirs(IMG, exist_ok=True)

def call(tool, **args):
    data = json.dumps({"toolName": tool, "arguments": args}).encode("utf-8")
    req = urllib.request.Request(BASE, data=data, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=120) as r:
        out = json.loads(r.read().decode("utf-8"))
    if "error" in out:
        raise RuntimeError(f"{tool}: {out['error']}")
    return out.get("result", "")

DEFINED_TYPES = set()

def add_class(d, c):
    pkg = c.get("pkg", "Main")
    r = call("addClass", diagramName=d, className=c["name"], packageName="", packageColor="", stereotype="", isAbstract=False, extendsClass="", implementsInterfaces="", x=c.get("x",0), y=c.get("y",0), modelPackage=pkg)
    print("  ", r)
    if c.get("st"):
        print("  ", call("addStereotypeToClasses", diagramName=d, classNames=c["name"], stereotype=c["st"], robustnessIcon=False))
    skip_members = pkg == "Types" and c["name"] in DEFINED_TYPES
    if pkg == "Types":
        DEFINED_TYPES.add(c["name"])
    if not skip_members:
        for a in c.get("attrs", []):
            print("  ", call("addAttribute", className=c["name"], attributeName=a[0], attributeType=a[1], visibility=a[2] if len(a)>2 else "private", diagramName=d))
        for o in c.get("ops", []):
            print("  ", call("addOperation", className=c["name"], operationName=o[0], returnType=o[1], params=o[2] if len(o)>2 else "", visibility=o[3] if len(o)>3 else "public", isAbstract=False, diagramName=d))

def build_class(d, classes, relations, export=True):
    print("CREATE", d)
    print(call("createClassDiagram", diagramName=d))
    for c in classes: add_class(d, c)
    for r in relations:
        t=r["type"]
        if t=="assoc":
            print("  ", call("addAssociation", diagramName=d, fromClass=r["from"], toClass=r["to"], fromMultiplicity=r.get("fm",""), toMultiplicity=r.get("tm",""), name=r.get("name","")))
        elif t=="composition":
            print("  ", call("addComposition", diagramName=d, fromClass=r["from"], toClass=r["to"], fromMultiplicity=r.get("fm",""), toMultiplicity=r.get("tm","")))
        elif t=="aggregation":
            print("  ", call("addAggregation", diagramName=d, fromClass=r["from"], toClass=r["to"], fromMultiplicity=r.get("fm",""), toMultiplicity=r.get("tm","")))
        elif t=="dependency":
            print("  ", call("addDependency", diagramName=d, fromClass=r["from"], toClass=r["to"]))
        elif t=="generalization":
            print("  ", call("addGeneralization", diagramName=d, fromClass=r["from"], toClass=r["to"]))
        elif t=="realization":
            print("  ", call("addRealization", diagramName=d, fromClass=r["from"], toClass=r["to"]))
    print(call("rerouteConnectors", diagramName=d))
    print(call("layoutConnectorLabels", diagramName=d))
    if export:
        print(call("exportDiagramImage", diagramName=d, filePath=os.path.join(IMG, d+".png")))
        print(call("getDiagramGeometry", diagramName=d))

def build_erd(d, tables, fks):
    print("CREATE ERD", d)
    print(call("createErd", diagramName=d))
    for t in tables:
        print("  ", call("addTable", diagramName=d, tableName=t["name"]))
        for c in t["cols"]:
            print("  ", call("addColumn", diagramName=d, tableName=t["name"], columnName=c[0], columnType=c[1], length=c[2] if len(c)>2 else 0, scale=0, isPrimaryKey=c[3] if len(c)>3 else False, isNullable=c[4] if len(c)>4 else True, isUnique=c[5] if len(c)>5 else False))
    for fk in fks:
        print("  ", call("addForeignKey", diagramName=d, fromTable=fk[0], toTable=fk[1], fromColumn=fk[2], toColumn=fk[3], relationshipName=fk[4]))
    print(call("exportDiagramImage", diagramName=d, filePath=os.path.join(IMG, d+".png")))
    print(call("getDiagramGeometry", diagramName=d))
