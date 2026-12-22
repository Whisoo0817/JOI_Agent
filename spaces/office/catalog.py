"""Agent-facing catalog. Only accepts static, already authorized workplace definitions."""

from collections import defaultdict

ROLES = {"light": "primary", "light_strip": "decorative", "indicator": "indicator"}


def index(rows):
    data = {row["id"]: row for row in rows}
    if len(data) != len(rows):
        raise ValueError("Duplicate catalog ID")
    return data


def ancestry(places):
    result = {}
    for start in places:
        path = []
        current = start
        while current is not None and current not in result:
            if current not in places or current in path:
                raise ValueError(f"Invalid place hierarchy at {current}")
            path.append(current)
            current = places[current].get("parent")
        while path:
            key = path.pop()
            result[key] = [key, *result.get(current, [])]
            current = key
    return result


def compile_catalog(files):
    places = index(files["places"])
    parents = ancestry(places)
    locations = {
        key: {**p, "deviceIds": [], "lighting": {r: [] for r in ROLES.values()}}
        for key, p in places.items()
    }
    devices, details = [], []
    names = defaultdict(list)
    for key, d in index(files["devices"]).items():
        # Edges are lookup candidates, not permission or measured coverage.
        links = [d["place"], *d.get("areas", []), *d.get("serves", [])]
        scope = list(dict.fromkeys(pid for ref in links for pid in parents[ref]))
        role = d.get("role") or ROLES.get(d["kind"])
        device = {
            k: d[k]
            for k in ("id", "name", "kind", "aliases", "online", "controls", "skills")
            if k in d
        }
        device.update(spaceIds=scope, installedAt=d["place"])
        if role:
            device["role"] = role
        devices.append(device)
        details.append({"id": key, **{k: v for k, v in d.items() if k not in device}})
        names[d["name"]].append(key)
        for pid in scope:
            p = locations[pid]
            p["deviceIds"].append(key)
            if role in p["lighting"]:
                p["lighting"][role].append(key)

    sensors = []
    for rule in files.get("sensors", []):
        pid = rule["space"]
        # Keep all exact matches, including unresolved and ambiguous source names.
        choices = [
            [k for k in names[n] if k in locations[pid]["deviceIds"]]
            for n in rule["sensors"]
        ]
        sensors.append({**rule, "sensorIdsByPriority": choices})

    scene_rows = []
    for key, scene in index(files.get("scenarios", [])).items():
        external = scene.get("room_id")
        matches = [
            pid
            for pid, p in places.items()
            if external
            and (pid == external or external in p.get("systems", {}).values())
        ]
        scene_rows.append({**scene, "spaceIds": matches})
        for pid in dict.fromkeys(a for m in matches for a in parents[m]):
            locations[pid].setdefault("sceneIds", []).append(key)

    return {
        "places": list(locations.values()),
        "devices": devices,
        "details": details,
        "sensors": sensors,
        "scenarios": scene_rows,
        "people": files.get("people", []),
        "channels": [{"id": name, "name": name} for name in files.get("channels", [])],
        "relations": files.get("relations", []),
    }
