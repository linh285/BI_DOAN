import json
import math

levels = [1000, 10000, 50000, 200000, 1000000, 3000000]
palette = ["D9E7ED", "A4D4CC", "5DBBA7", "188B80", "115569", "F6B74A", "D85530"]


def simplify(points, tolerance):
    if len(points) <= 2:
        return points
    ax, ay = points[0]
    bx, by = points[-1]
    dx = bx - ax
    dy = by - ay
    norm = dx * dx + dy * dy
    largest, split = 0, 0
    for index, (x, y) in enumerate(points[1:-1], 1):
        projection = ((x - ax) * dx + (y - ay) * dy) / norm if norm else 0
        ratio = max(0, min(1, projection))
        distance = math.hypot(x - ax - dx * ratio, y - ay - dy * ratio)
        if distance > largest:
            largest = distance
            split = index
    if largest <= tolerance:
        return [points[0], points[-1]]
    return simplify(points[: split + 1], tolerance)[:-1] + simplify(points[split:], tolerance)


def zone_path(zone):
    if zone["zone_kind"] != "regular":
        return ""
    shape = json.loads(zone["boundary_geojson"])
    polygons = shape["coordinates"] if shape["type"] == "MultiPolygon" else [shape["coordinates"]]
    parts = []
    for polygon in polygons:
        for ring in polygon:
            points = [((lon + 74.267) * 1670, (40.925 - lat) * 2170) for lon, lat, *_ in ring]
            line = simplify(points, 1.3)
            if len(line) > 3:
                parts.append("M" + " ".join(f"{round(x)},{round(y)}" for x, y in line[:-1]) + "Z")
    result = "".join(parts)
    if not result or len(result) > 32000:
        raise ValueError(zone["zone_name"])
    return result


def region_image(measure):
    colors = ", ".join(f'events < {n}, "{color}"' for n, color in zip(levels, palette))
    instructions = f"""
    VAR polygons = FILTER(ALL('TaxiAreas'), NOT ISBLANK('TaxiAreas'[Outline]))
    VAR selectedTaxiAreas = VALUES('TaxiAreas'[ZoneID])
    VAR markup = CONCATENATEX(polygons,
        VAR events = [{measure}]
        VAR paint = SWITCH(TRUE(), NOT ('TaxiAreas'[ZoneID] IN selectedTaxiAreas), "EFF2F4",
            {colors}, "{palette[-1]}")
        RETURN "<path fill='%23" & paint & "' d='" & 'TaxiAreas'[Outline] & "'/>", "")
    RETURN "data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='1000' height='1000' viewBox='0 0 1000 1000'><g stroke='white' stroke-width='1.8' fill-rule='evenodd'>" & markup & "</g></svg>"
    """
    return " ".join(instructions.split()), "image"