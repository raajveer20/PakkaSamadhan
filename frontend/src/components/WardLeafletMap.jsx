import React, { useEffect, useRef } from "react";
import PropTypes from "prop-types";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { WardHotspotShape } from "../constants/propTypes";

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
      const size = Math.max(44, Math.min(54, 34 + Math.round(w.total_complaints / 10)));
      const heatClass =
        w.severity === "high"
          ? "heat-4"
          : w.severity === "medium"
            ? "heat-2"
            : "heat-1";
      const isSelected = selectedWard === w.ward;

      // Build button safely with DOM APIs (prevents HTML injection & enables keyboard focus)
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `leaflet-ward-marker ${heatClass}${isSelected ? " selected" : ""}`;
      btn.style.width = `${size}px`;
      btn.style.height = `${size}px`;
      btn.textContent = String(w.ward).replace("Ward ", "W");
      btn.setAttribute(
        "aria-label",
        `${w.ward}, ${w.zone}: ${w.total_complaints} complaints, ${w.repeat_rate}% repeat rate, ${w.severity} severity`
      );
      btn.setAttribute("aria-pressed", String(isSelected));
      btn.addEventListener("click", (ev) => {
        ev.stopPropagation();
        if (onSelectWard) onSelectWard(w);
      });

      const icon = L.divIcon({
        className: "leaflet-ward-icon-wrapper",
        iconSize: [size, size],
        iconAnchor: [size / 2, size / 2],
        html: btn,
      });

      const tooltipEl = document.createElement("span");
      tooltipEl.textContent = `${w.ward} (${w.zone}) — ${w.total_complaints} complaints | ${w.repeat_rate}% repeat`;

      const marker = L.marker([w.lat, w.lng], { icon, keyboard: false });
      marker.bindTooltip(tooltipEl, { direction: "top" });
      marker.addTo(layerRef.current);
    });
  }, [wards, selectedWard, onSelectWard]);

  return (
    <div
      ref={containerRef}
      className="leaflet-container-box"
      role="region"
      aria-label="Interactive spatial map of municipal ward repeat-complaint hotspots"
    />
  );
}

WardLeafletMap.propTypes = {
  wards: PropTypes.arrayOf(WardHotspotShape),
  selectedWard: PropTypes.string,
  onSelectWard: PropTypes.func,
};
