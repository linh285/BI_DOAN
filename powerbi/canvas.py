from PIL import Image, ImageDraw, ImageFont
from hashlib import sha1
from model import definitions, finish, report, schema, write
from functools import lru_cache

W, H = 1504, 900
S = 2
ink = "#142F45"
navy = "#092939"
teal = "#007E73"
mint = "#56E4BA"
coral = "#DA604A"
gold = "#F7C95A"
blue = "#3871BE"
muted = "#516D80"
line = "#DDE6EB"
white = "#FFFFFF"
pages = []
resources = []


def key(s):
    return sha1(s.encode()).hexdigest()[:20]


@lru_cache(None)
def font(size, bold):
    return ImageFont.truetype(
        "C:/Windows/Fonts/" + ("segoeuib.ttf" if bold else "segoeui.ttf"), round(size * S)
    )


def box(x, y, w, h, fill=white, rad=14, border=None):
    pen.rounded_rectangle(
        tuple(round(t * S) for t in (x, y, x + w, y + h)),
        radius=rad * S,
        fill=fill,
        outline=border,
        width=S,
    )


def text(x, y, label, size=18, color=ink, bold=False, align="lm", maxw=None):
    label = str(label)
    while maxw and font(size, bold).getlength(label) > maxw * S:
        size -= 0.5
    pen.text((round(x * S), round(y * S)), label, font=font(size, bold), fill=color, anchor=align)


def rule(x, y, x1, y1, color=line, width=1):
    pen.line([(x * S, y * S), (x1 * S, y1 * S)], fill=color, width=round(width * S))


def page(tab, title, tagline, note):
    global image, pen, folder, index, pageid, tabname
    num = len(pages) + 1
    pageid = key("executive" + str(num))
    folder = definitions / "pages" / pageid
    pages.append(pageid)
    tabname = f"{num:02d}  {tab}"
    index = 0
    image = Image.new("RGB", (W * S, H * S), "#EFF3F5")
    pen = ImageDraw.Draw(image)
    box(0, 0, W, 96, navy, 0)
    box(32, 20, 56, 56, gold, 14)
    for i in range(3):
        for j in range(2):
            if (i + j) % 2 == 0:
                box(42 + i * 12, 36 + j * 12, 12, 12, navy, 0)
    text(107, 26, "NYC   /   YELLOW TAXI", 15, gold, True)
    text(105, 59, title, 32, white, True, maxw=768)
    text(1471, 28, tab.upper() + f"      {num:02d}   /   05", 15, mint, True, "rm")
    text(1471, 61, tagline, 18, white, False, "rm", 611)
    box(32, 108, 1440, 56, white, 10, line)
    rule(34, 862, 1470, 862)
    text(34, 880, note, 15, muted, False, maxw=1434)


def panel(x, y, w, h, title, subtitle=""):
    box(x, y, w, h, white, 12, line)
    text(x + 18, y + 25, title, 20, ink, True, maxw=w - 36)
    if subtitle:
        text(x + 18, y + 50, subtitle, 15, muted, False, maxw=w - 34)
    top = 66 if subtitle else 46
    return x + 12, y + top, w - 24, h - top - 10


def kpis(t, items, y=178):
    width = (1440 - 14 * (len(items) - 1)) / len(items)
    for i, (label, metric, places) in enumerate(items):
        x = 32 + i * (width + 14)
        tone = [teal, blue, "#B16B0A", "#674CA6", "#BE503A"][i]
        box(x, y, width, 94, white, 12, line)
        box(x + 15, y + 15, 8, 17, tone, 3)
        text(x + width / 2, y + 23, label, 16, muted, True, "mm", width - 58)
        opts = dict(
            labels=obj(fontSize=21, color=color(ink), labelDisplayUnits=1, precision=places),
            categoryLabels=obj(show=False),
        )
        add(t, "card", (x + 5, y + 35, width - 10, 54), {"Values": "$" + metric}, opts=opts)


def lit(value):
    if isinstance(value, str):
        value = "'" + value.replace("'", "''") + "'"
    elif isinstance(value, bool):
        value = str(value).lower()
    else:
        value = str(value) + "D"
    return {"expr": {"Literal": {"Value": value}}}


def color(c):
    return {"solid": {"color": lit(c)}}


def obj(**props):
    return [{"properties": {k: v if isinstance(v, dict) else lit(v) for k, v in props.items()}}]


def field(t, n):
    if "." in n:
        t, n = n.split(".", 1)
    return {
        "Measure" if n.startswith("$") else "Column": {
            "Expression": {"SourceRef": {"Entity": t}},
            "Property": n.lstrip("$"),
        }
    }


def add(t, kind, rect, roles, sort="", descending=False, opts=None):
    global index
    index += 1
    name = key(pageid + str(index))
    x, y, w, h = rect
    state = {}
    for role, fields in roles.items():
        values = []
        for entry in fields.split("|"):
            n, _, label = entry.partition(":")
            owner, col = n.split(".", 1) if "." in n else (t, n)
            item0 = dict(
                field=field(t, n),
                queryRef=owner + "." + col.lstrip("$"),
                nativeQueryRef=label or col.lstrip("$"),
            )
            if label:
                item0["displayName"] = label
            values.append(item0)
        state[role] = dict(projections=values)
    query = dict(queryState=state)
    if sort:
        query["sortDefinition"] = dict(
            sort=[dict(field=field(t, sort), direction="Descending" if descending else "Ascending")]
        )
    objects = opts or {}
    container = dict(
        title=obj(show=False),
        background=obj(show=False, transparency=100),
        border=obj(show=False),
        dropShadow=obj(show=False),
    )
    visual = dict(
        visualType=kind,
        query=query,
        visualContainerObjects=container,
        objects=objects,
        drillFilterOtherVisuals=True,
    )
    write(
        folder / "visuals" / name / "visual.json",
        {
            "$schema": schema + "visualContainer/2.1.0/schema.json",
            "name": name,
            "position": dict(x=x, y=y, z=index * 1000, height=h, width=w, tabOrder=index * 1000),
            "visual": visual,
        },
    )


def chart(t, kind, rect, category, y, series="", sort="", desc=False, labels=False, col=None):
    roles = {"Category": category, "Y": y}
    if series:
        roles["Series"] = series
    opts = dict(
        categoryAxis=obj(
            show=True, showAxisTitle=False, fontSize=10, labelColor=color(muted), axisType="Categorical"
        ),
        valueAxis=obj(
            show=True,
            showAxisTitle=False,
            fontSize=10,
            labelColor=color(muted),
            gridlineColor=color(line),
        ),
        legend=obj(show=bool(series or "|" in y), position="Top", fontSize=10, showTitle=False),
        labels=obj(show=labels, fontSize=10, color=color(ink)),
    )
    if kind == "barChart":
        opts["labels"] = obj(
            show=True,
            fontSize=11,
            displayUnits=1,
            labelDisplayUnits=1,
            precision=0,
            labelPrecision=0,
            color=color(ink),
        )
    if kind == "hundredPercentStackedBarChart":
        opts["categoryAxis"][0]["properties"]["minCategoryThickness"] = lit(16)
    if col:
        opts["dataPoint"] = obj(defaultColor=color(col))
    add(t, kind, rect, roles, sort or category.split(":")[0], desc, opts)


def grid(t, rect, fields, sort="", desc=False, size=11):
    opts = dict(
        grid=obj(
            gridVertical=False,
            gridHorizontal=True,
            gridHorizontalColor=color(line),
            rowPadding=1 if t == "Tariffs" else 3,
        ),
        columnHeaders=obj(
            fontSize=size, fontColor=color(white), backColor=color("#184258"), bold=True, wordWrap=False
        ),
        values=obj(
            fontSize=size,
            wordWrap=False,
            fontColorPrimary=color(ink),
            backColorSecondary=color("#F1F7F7"),
        ),
        total=obj(totals=False),
    )
    add(t, "tableEx", rect, {"Values": fields}, sort, desc, opts)


def selector(t, entry, x, y, width, initial=None, single=False, caption=92):
    col, label = entry.split(":")
    text(x + 13, y + 27, label, 15, teal, True, maxw=caption - 15)
    settings = dict(
        data=obj(mode="Dropdown"),
        header=obj(show=False),
        items=obj(textSize=11),
        selection=obj(
            singleSelect=single, strictSingleSelect=single, selectAllCheckboxEnabled=not single
        ),
    )
    if initial is not None:
        column = {"Column": {"Expression": {"SourceRef": {"Source": "c"}}, "Property": col}}
        value = "'" + initial + "'" if isinstance(initial, str) else str(initial) + "L"
        condition = {"In": {"Expressions": [column], "Values": [[{"Literal": {"Value": value}}]]}}
        base = {
            "Version": 2,
            "From": [{"Name": "c", "Entity": t, "Type": 0}],
            "Where": [{"Condition": condition}],
        }
        settings["general"] = obj(filter={"filter": base})
    add(t, "slicer", (x + caption, y + 4, width - caption - 9, 48), {"Values": entry}, opts=settings)


def filters(t, items):
    x = 32
    for item in items:
        field, width, caption, *choice = item
        table, col = field.split(".", 1) if "." in field else (t, field)
        if x > 32:
            rule(x, 119, x, 153)
        selector(table, col, x, 108, width, *choice, caption=caption)
        x += width
    assert x == 1472, x


def region_map(x, title, measure):
    panel(x, 178, 375, 375, title)
    opts = dict(
        grid=obj(
            imageHeight=298,
            imageWidth=298,
            gridVertical=False,
            gridHorizontal=False,
            rowPadding=0,
            outlineColor=color(white),
        ),
        columnHeaders=obj(fontSize=8, fontColor=color(white), backColor=color(white), wordWrap=False),
        values=obj(fontSize=8),
        total=obj(totals=False),
    )
    add("Flow", "tableEx", (x + 32, 211, 330, 340), {"Values": "$" + measure + ":Vùng"}, opts=opts)


def endpage():
    filename = pageid + ".png"
    loc = report / "StaticResources" / "RegisteredResources" / filename
    loc.parent.mkdir(exist_ok=True, parents=True)
    image.save(loc, optimize=True)
    resources.append(dict(name=filename, path=filename, type="Image"))
    picture = dict(
        image=dict(
            name=lit(filename),
            url=dict(
                expr=dict(
                    ResourcePackageItem=dict(
                        PackageName="RegisteredResources", PackageType=1, ItemName=filename
                    )
                )
            ),
            scaling=lit("Fit"),
        )
    )
    data = {
        "$schema": schema + "page/2.0.0/schema.json",
        "name": pageid,
        "displayName": tabname,
        "displayOption": "FitToPage",
        "height": H,
        "width": W,
        "objects": {"background": obj(image=picture, transparency=0)},
    }
    write(folder / "page.json", data)


def save():
    write(
        definitions / "pages" / "pages.json",
        {
            "$schema": schema + "pagesMetadata/1.0.0/schema.json",
            "pageOrder": pages,
            "activePageName": pages[0],
        },
    )
    theme = {
        "name": "NYC Transit",
        "dataColors": [teal, coral, blue, "#EBAE36", "#745FBE", "#64AEC5", "#B45487", "#7F96A2"],
        "background": white,
        "foreground": ink,
        "tableAccent": teal,
    }
    write(report / "StaticResources" / "RegisteredResources" / "transit.json", theme)
    resources.append(dict(name="transit.json", path="transit.json", type="CustomTheme"))
    version = "5.55"
    info = dict(
        baseTheme=dict(name="CY24SU06", reportVersionAtImport=version, type="SharedResources"),
        customTheme=dict(name="transit.json", reportVersionAtImport=version, type="RegisteredResources"),
    )
    write(
        definitions / "report.json",
        {
            "$schema": schema + "report/2.0.0/schema.json",
            "themeCollection": info,
            "resourcePackages": [
                dict(name="RegisteredResources", type="RegisteredResources", items=resources)
            ],
            "settings": dict(
                useStylableVisualContainerHeader=True,
                exportDataMode="AllowSummarized",
                defaultDrillFilterOtherVisuals=True,
            ),
        },
    )
    finish()
