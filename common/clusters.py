"""Public geography of the clusters, for the landing map. Not personal data.

Coordinates are APPROXIMATE town centroids (to about 0.01 degree), good enough to place a
pin on a district-scale map; they are not survey data. A village not listed here is still
counted, but is returned without coordinates.
"""

from __future__ import annotations

CLUSTER_GEO: dict[str, dict] = {
    "channapatna": {
        "district": "Ramanagara",
        "lat": 12.65, "lon": 77.21,
        "villages": {"Channapatna": (12.65, 77.21)},
    },
    "ilkal": {
        "district": "Bagalkot",
        "lat": 15.96, "lon": 76.11,
        "villages": {"Ilkal": (15.96, 76.11)},
    },
}
