import React, { useEffect, useRef } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

export default function WardLeafletMap({ wards = [], selectedWard, onSelectWard }) {
  const containerRef = useRef(null);
  const mapRef = useRef(null);
  const layerRef = useRef(null);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = L.map(containerRef.current, {
      center: [28.615, 77.212],
      zoom: 12,
      scrollWheelZoom: false,
    });

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
    }).addTo(map);

    const tilePane = map.getPane("tilePane");
    if (tilePane) {
      tilePane.style.filter = "grayscale(100%) contrast(0.95) brightness(1.03)";
    }

    layerRef.current = L.layerGroup().addTo(map);
    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
      layerRef.current = null;
    };
  }, []);

  useEffect(() => {
    if (!mapRef.current || !layerRef.current) return;
    layerRef.current.clearLayers();

    wards.forEach((w) => {
      const size = Math.max(30, Math.min(52, 24 + Math.round(w.total_complaints / 8)));
      const heatClass =
        w.severity === "high"
          ? "heat-4"
          : w.severity === "medium"
            ? "heat-2"
            : "heat-1";
      const selectedOutline = selectedWard === w.ward ? "outline: 2px solid var(--accent-primary); outline-offset: 2px;" : "";

      const icon = L.divIcon({
        className: "",
        iconSize: [size, size],
        iconAnchor: [size / 2, size / 2],
        html: `<div class="leaflet-ward-marker ${heatClass}" style="width:${size}px;height:${size}px;${selectedOutline}">${w.ward.replace("Ward ", "W")}</div>`,
      });

      const marker = L.marker([w.lat, w.lng], { icon });
      marker.bindTooltip(
        `${w.ward} (${w.zone}) — ${w.total_complaints} complaints | ${w.repeat_rate}% repeat`,
        { direction: "top" }
      );
      marker.on("click", () => {
        if (onSelectWard) onSelectWard(w);
      });
      marker.addTo(layerRef.current);
    });
  }, [wards, selectedWard, onSelectWard]);

  return <div ref={containerRef} className="leaflet-container-box" />;
}

