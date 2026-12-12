/**
 * MapLibre cluster map. Lazy-loaded (separate chunk). No tile server: a background layer in the bg
 * token, a faint graticule, and cluster circles in the brand colour. A halo pulses when a cluster's
 * active_mandates changes.
 */
import { useEffect, useRef } from "react";
import type { Feature, FeatureCollection } from "geojson";
import {
  LngLatBounds,
  Map as MapLibreMap,
  Marker,
  NavigationControl,
  setWorkerUrl,
  type GeoJSONSource,
  type StyleSpecification,
} from "maplibre-gl";
import workerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url";
import "maplibre-gl/dist/maplibre-gl.css";
import type { PublicCluster } from "../../api/schemas";
import { prefersReducedMotion } from "../../lib/motion";

// MapLibre 6 is ES modules only: tell it where the bundled worker is (same origin, allowed by the CSP).
setWorkerUrl(workerUrl);

function token(name: string): string {
  return getComputedStyle(document.documentElement).getPropertyValue(`--color-${name}`).trim();
}

function graticule(): FeatureCollection {
  const features: Feature[] = [];
  for (let lon = 66; lon <= 92; lon += 1)
    features.push({
      type: "Feature",
      properties: {},
      geometry: {
        type: "LineString",
        coordinates: [
          [lon, 4],
          [lon, 28],
        ],
      },
    });
  for (let lat = 4; lat <= 28; lat += 1)
    features.push({
      type: "Feature",
      properties: {},
      geometry: {
        type: "LineString",
        coordinates: [
          [66, lat],
          [92, lat],
        ],
      },
    });
  return { type: "FeatureCollection", features };
}

function points(clusters: PublicCluster[]): FeatureCollection {
  return {
    type: "FeatureCollection",
    features: clusters.map((c) => ({
      type: "Feature",
      id: c.id,
      properties: { id: c.id, hidden: c.active_mandates == null ? 1 : 0 },
      geometry: { type: "Point", coordinates: [c.lon, c.lat] },
    })),
  };
}

export default function ClusterMap({ clusters, label, onFail }: { clusters: PublicCluster[]; label: string; onFail: () => void }) {
  const el = useRef<HTMLDivElement>(null);
  const map = useRef<MapLibreMap | null>(null);
  const ready = useRef(false);
  const fitted = useRef(false);
  const prev = useRef<Map<string, number | null>>(new Map());
  const markers = useRef<Marker[]>([]);
  const failRef = useRef(onFail);
  failRef.current = onFail;
  const latest = useRef(clusters);
  latest.current = clusters;

  // Create the map once.
  useEffect(() => {
    if (!el.current) return;
    const style: StyleSpecification = {
      version: 8,
      sources: {
        grid: { type: "geojson", data: graticule() },
        clusters: { type: "geojson", data: points([]), promoteId: "id" },
      },
      layers: [
        { id: "bg", type: "background", paint: { "background-color": token("surface-sunken") } },
        { id: "grid", type: "line", source: "grid", paint: { "line-color": token("line"), "line-width": 1, "line-opacity": 0.5 } },
        ...[64, 112, 168].map((r) => ({
          id: `ring-${r}`,
          type: "circle" as const,
          source: "clusters",
          paint: {
            "circle-radius": r,
            "circle-color": token("brand"),
            "circle-opacity": 0.03,
            "circle-stroke-color": token("line-strong"),
            "circle-stroke-width": 1,
            "circle-stroke-opacity": 0.45,
          },
        })),
        {
          id: "halo",
          type: "circle",
          source: "clusters",
          paint: {
            "circle-color": token("brand"),
            "circle-radius": ["+", 10, ["*", 26, ["coalesce", ["feature-state", "pulse"], 0]]],
            "circle-opacity": ["*", 0.35, ["-", 1, ["coalesce", ["feature-state", "pulse"], 1]]],
          },
        },
        {
          id: "dots",
          type: "circle",
          source: "clusters",
          paint: {
            "circle-color": ["case", ["==", ["get", "hidden"], 1], token("surface"), token("brand")],
            "circle-radius": 6,
            "circle-stroke-color": token("brand"),
            "circle-stroke-width": 2,
          },
        },
      ],
    };
    let m: MapLibreMap;
    try {
      m = new MapLibreMap({
        container: el.current,
        style,
        center: [76.6, 14.2],
        zoom: 5.4,
        attributionControl: false,
        scrollZoom: false,
        dragRotate: false,
        pitchWithRotate: false,
        touchZoomRotate: false,
      });
    } catch {
      failRef.current();
      return;
    }
    map.current = m;
    m.addControl(new NavigationControl({ showCompass: false }), "top-right");
    m.on("error", () => {
      /* a missing optional resource must not break the page; the list carries the data */
    });
    // The container's size settles after layout (grid, lazy chunk): keep the canvas in step.
    const ro = new ResizeObserver(() => m.resize());
    ro.observe(el.current);
    m.on("load", () => {
      ready.current = true;
      sync(latest.current, false);
    });
    return () => {
      ro.disconnect();
      ready.current = false;
      markers.current.forEach((mk) => mk.remove());
      markers.current = [];
      m.remove();
      map.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function pulse(id: string) {
    const m = map.current;
    if (!m || prefersReducedMotion()) return;
    const t0 = performance.now();
    const step = (t: number) => {
      if (!map.current) return;
      const k = Math.min(1, (t - t0) / 1400);
      m.setFeatureState({ source: "clusters", id }, { pulse: k });
      if (k < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }

  function sync(cs: PublicCluster[], animate: boolean) {
    const m = map.current;
    if (!m || !ready.current) return;
    (m.getSource("clusters") as GeoJSONSource | undefined)?.setData(points(cs));
    // Name labels as DOM markers: no glyph server needed.
    markers.current.forEach((mk) => mk.remove());
    markers.current = cs.map((c) => {
      const node = document.createElement("button");
      node.type = "button";
      node.className = "group flex min-h-11 min-w-11 cursor-pointer flex-col items-center justify-start bg-transparent pt-8";
      const lab = document.createElement("span");
      lab.className = "whitespace-nowrap rounded-sm bg-surface/90 px-2 py-0.5 text-xs font-semibold text-ink shadow-sm";
      lab.textContent = c.name;
      node.appendChild(lab);
      node.addEventListener("click", () => m.easeTo({ center: [c.lon, c.lat], duration: prefersReducedMotion() ? 0 : 400 }));
      const mk = new Marker({ element: node, anchor: "top", offset: [0, -22] }).setLngLat([c.lon, c.lat]).addTo(m);
      // MapLibre stamps a generic "Map marker" label; the visible name must be the accessible name.
      node.removeAttribute("aria-label");
      return mk;
    });
    if (fitted.current) {
      /* keep the viewer's pan and zoom on refetch */
    } else if (cs.length > 1) {
      const b = new LngLatBounds();
      cs.forEach((c) => b.extend([c.lon, c.lat]));
      m.fitBounds(b, { padding: 72, maxZoom: 8, duration: 0 });
    } else if (cs.length === 1) {
      m.jumpTo({ center: [cs[0].lon, cs[0].lat], zoom: 7 });
    }
    if (cs.length) fitted.current = true;
    for (const c of cs) {
      const before = prev.current.get(c.id);
      if (animate && prev.current.has(c.id) && before !== c.active_mandates) pulse(c.id);
      prev.current.set(c.id, c.active_mandates);
    }
  }

  useEffect(() => {
    sync(clusters, true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [clusters]);

  return (
    <div role="group" aria-label={label} className="h-full min-h-[320px] w-full">
      <div ref={el} className="h-full min-h-[320px] w-full overflow-hidden rounded-lg" />
    </div>
  );
}
