import json
import zipfile
from io import BytesIO
from model import cache, definitions, relationships, report, root, tables
from copy import deepcopy


def pack(x):
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"))


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def legacy_visual(file):
    data = read(file)
    vis = data["visual"]
    maps = {}
    members = []
    groups = {}

    def transform(f):
        expr = deepcopy(f)
        field = list(expr.values())[0]
        obj = field["Expression"]["SourceRef"]
        t = obj.pop("Entity")
        if t not in maps:
            maps[t] = "t" + str(len(maps))
        obj["Source"] = maps[t]
        return expr

    for role, values in vis["query"]["queryState"].items():
        groups[role] = []
        for projection in values["projections"]:
            ref = projection["queryRef"]
            groups[role].append({"queryRef": ref})
            entry = transform(projection["field"])
            entry["Name"] = ref
            entry["NativeReferenceName"] = projection["nativeQueryRef"]
            members.append(entry)
    query = {
        "Version": 2,
        "From": [{"Name": a, "Entity": n, "Type": 0} for n, a in maps.items()],
        "Select": members,
    }
    for s in vis["query"].get("sortDefinition", {}).get("sort", []):
        query["OrderBy"] = [
            {"Direction": 2 if s["direction"] == "Descending" else 1, "Expression": transform(s["field"])}
        ]
    sv = {
        "visualType": vis["visualType"],
        "projections": groups,
        "prototypeQuery": query,
        "drillFilterOtherVisuals": True,
        "objects": vis.get("objects", {}),
        "vcObjects": vis["visualContainerObjects"],
    }
    sv["columnProperties"] = {m["Name"]: {"displayName": m["NativeReferenceName"]} for m in members}
    if len(groups.get("Y", [])) == 2:
        sv["objects"]["dataPoint"] = [
            {
                "properties": {
                    "fill": {"solid": {"color": {"expr": {"Literal": {"Value": "'" + code + "'"}}}}}
                },
                "selector": {"metadata": projection["queryRef"]},
            }
            for projection, code in zip(groups["Y"], ["#047970", "#EA714B"])
        ]
    pos = data["position"]
    config = {"name": data["name"], "layouts": [{"id": 0, "position": pos}], "singleVisual": sv}
    return {**pos, "config": pack(config), "filters": "[]"}


def template():
    report_info = read(definitions / "report.json")
    blank = zipfile.ZipFile(BytesIO((root / "NYC.pbit").read_bytes()))
    layout = json.loads(blank.read("Report/Layout").decode("utf-16le"))
    packages = [
        p for p in layout["resourcePackages"] if p["resourcePackage"]["name"] == "SharedResources"
    ]
    pkg = report_info["resourcePackages"][0]
    pkg["type"] = 1
    pkg["disabled"] = False
    pkg["items"] = [
        dict(name=i["name"], path=i["path"], type=100) for i in pkg["items"] if i["type"] == "Image"
    ]
    packages.append(dict(resourcePackage=pkg))
    sections = []
    for i, p in enumerate(read(definitions / "pages/pages.json")["pageOrder"]):
        folder = definitions / "pages" / p
        page = read(folder / "page.json")
        visuals = [legacy_visual(q) for q in sorted((folder / "visuals").glob("*/visual.json"))]
        sections.append(
            dict(
                id=i,
                name="ReportSection" + p,
                displayName=page["displayName"],
                filters="[]",
                ordinal=i,
                displayOption=1,
                width=page["width"],
                height=page["height"],
                visualContainers=visuals,
                config=pack(dict(objects=page["objects"])),
            )
        )
    config = json.loads(layout["config"])
    layout = dict(
        id=0, resourcePackages=packages, sections=sections, config=pack(config), layoutOptimization=0
    )
    db = json.loads(blank.read("DataModelSchema").decode("utf-16le"))
    db["model"]["tables"] = tables
    db["model"]["relationships"] = relationships
    db["model"]["annotations"] = [dict(name="__PBI_TimeIntelligenceEnabled", value="0")]
    ct = blank.read("[Content_Types].xml").decode("utf-8-sig")
    target = cache / "NYC.next.pbit"
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("Version", blank.read("Version"))
        z.writestr("[Content_Types].xml", ct.encode("utf-8-sig"))
        z.writestr("DataModelSchema", pack(db).encode("utf-16le"))
        z.writestr("Report/Layout", pack(layout).encode("utf-16le"))
        for name in blank.namelist():
            if name in ["Settings", "Metadata"] or name.startswith(
                "Report/StaticResources/SharedResources/"
            ):
                z.writestr(name, blank.read(name))
        for f in (report / "StaticResources" / "RegisteredResources").glob("*.png"):
            z.write(f, "Report/StaticResources/RegisteredResources/" + f.name)
    target.replace(root / "NYC.pbit")
