import { useEffect, useRef } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

export default function FincaMap({ fincaGeojson, parcelasGeojson }) {
  const containerRef = useRef(null);
  const mapRef = useRef(null);
  const layersRef = useRef(null);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = L.map(containerRef.current).setView([40.2, -3.7], 6);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 19,
    }).addTo(map);

    const group = L.featureGroup().addTo(map);
    mapRef.current = map;
    layersRef.current = group;

    return () => {
      map.remove();
      mapRef.current = null;
      layersRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    const group = layersRef.current;
    if (!map || !group) return;

    group.clearLayers();

    if (parcelasGeojson?.features?.length) {
      const parcelasLayer = L.geoJSON(parcelasGeojson, {
        style: {
          color: "#d97706",
          weight: 2,
          fillColor: "#f59e0b",
          fillOpacity: 0.25,
        },
        onEachFeature: (feature, layer) => {
          const p = feature.properties || {};
          layer.bindPopup(
            `<strong>Ref. Catastral:</strong> ${p.refcat ?? "-"}<br/>` +
              `<strong>Ha dentro:</strong> ${p.ha_dentro ?? "-"} ha<br/>` +
              `<strong>% Finca:</strong> ${p.pct_finca ?? "-"}%<br/>` +
              `<strong>% Parcela:</strong> ${p.pct_parcela ?? "-"}%`
          );
        },
      });
      group.addLayer(parcelasLayer);
    }

    if (fincaGeojson?.geometry) {
      const fincaLayer = L.geoJSON(fincaGeojson, {
        style: {
          color: "#15803d",
          weight: 3,
          fillColor: "#22c55e",
          fillOpacity: 0.12,
        },
      });
      group.addLayer(fincaLayer);
    }

    if (group.getLayers().length > 0) {
      const bounds = group.getBounds();
      if (bounds.isValid()) {
        map.fitBounds(bounds, { padding: [24, 24] });
      }
    }
  }, [fincaGeojson, parcelasGeojson]);

  return <div ref={containerRef} className="map-box" />;
}