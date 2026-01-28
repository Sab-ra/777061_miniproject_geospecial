from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional

from pystac_client import Client
from shapely.geometry import box, mapping


@dataclass(frozen=True)
class SelectedItem:
    item_id: str
    datetime: str
    cloud_cover: Optional[float]
    proj_epsg: Optional[int]
    assets: Dict[str, str]
    raw: Dict[str, Any]


def search_best_item(
    *,
    api_url: str,
    collection: str,
    bbox_4326: tuple[float, float, float, float],
    datetime: str,
    max_cloud_cover: float,
) -> SelectedItem:
    """Search STAC and pick the lowest-cloud scene intersecting the AOI."""

    client = Client.open(api_url)

    geom = mapping(box(*bbox_4326))
    search = client.search(
        collections=[collection],
        intersects=geom,
        datetime=datetime,
        query={"eo:cloud_cover": {"lt": max_cloud_cover}},
        max_items=50,
    )

    items = list(search.items())
    if not items:
        raise RuntimeError(
            "No items found. Try increasing date range or max_cloud_cover."
        )

    def cloud(item: Any) -> float:
        val = item.properties.get("eo:cloud_cover")
        return float(val) if val is not None else 1e9

    best = sorted(items, key=cloud)[0]

    assets: Dict[str, str] = {}
    for key in ("red", "nir"):
        if key in best.assets and best.assets[key].href:
            assets[key] = best.assets[key].href

    if "red" not in assets or "nir" not in assets:
        available = ", ".join(sorted(best.assets.keys()))
        raise RuntimeError(
            f"Could not find 'red' and 'nir' assets on item. Available: {available}"
        )

    proj_epsg = best.properties.get("proj:epsg")
    proj_epsg_int = int(proj_epsg) if proj_epsg is not None else None

    return SelectedItem(
        item_id=str(best.id),
        datetime=str(best.datetime) if best.datetime else "",
        cloud_cover=best.properties.get("eo:cloud_cover"),
        proj_epsg=proj_epsg_int,
        assets=assets,
        raw=best.to_dict(),
    )
