import React, { useEffect } from "react";
import L from "leaflet";
import {
  Circle,
  MapContainer,
  Marker,
  Polyline,
  Popup,
  TileLayer,
  useMap,
  useMapEvents,
} from "react-leaflet";
import type { NearbyAssistanceItem } from "../../types/nirvaa";

import iconUrl from "leaflet/dist/images/marker-icon.png";
import iconRetinaUrl from "leaflet/dist/images/marker-icon-2x.png";
import shadowUrl from "leaflet/dist/images/marker-shadow.png";

L.Icon.Default.mergeOptions({
  iconUrl,
  iconRetinaUrl,
  shadowUrl,
});

function createBadgeIcon(color: string, label: string): L.DivIcon {
  return L.divIcon({
    className: "nirvaa-map-marker",
    html: `<div style="background:${color};color:#fff;border:2px solid #fff;border-radius:9999px;width:28px;height:28px;display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:700;box-shadow:0 2px 8px rgba(0,0,0,0.45);">${label}</div>`,
    iconSize: [28, 28],
    iconAnchor: [14, 14],
  });
}

const ORIGIN_ICON = createBadgeIcon("#16D9D2", "A");
const DEST_ICON = createBadgeIcon("#8875FF", "B");
const CURRENT_ICON = createBadgeIcon("#16D9D2", "YOU");
const SIM_ICON = createBadgeIcon("#f59e0b", "SIM");
const POLICE_ICON = createBadgeIcon("#2563eb", "P");
const HOSPITAL_ICON = createBadgeIcon("#e11d48", "H");
const TRANSIT_ICON = createBadgeIcon("#0891b2", "T");

function MapCenterUpdater({ center }: { center: [number, number] }) {
  const map = useMap();
  useEffect(() => {
    map.setView(center);
  }, [center, map]);
  return null;
}

function ClickHandler({ onMapClick }: { onMapClick?: (lat: number, lng: number) => void }) {
  useMapEvents({
    click(e) {
      if (onMapClick) {
        onMapClick(Number(e.latlng.lat.toFixed(6)), Number(e.latlng.lng.toFixed(6)));
      }
    },
  });
  return null;
}

interface SafetyMapProps {
  center: [number, number];
  origin?: [number, number] | null;
  destination?: [number, number] | null;
  plannedRoute?: [number, number][];
  trail?: [number, number][];
  currentLocation?: [number, number] | null;
  isSimulated?: boolean;
  accuracyMeters?: number | null;
  assistanceItems?: NearbyAssistanceItem[];
  onMapClick?: (lat: number, lng: number) => void;
  heightClass?: string;
}

export const SafetyMap: React.FC<SafetyMapProps> = ({
  center,
  origin,
  destination,
  plannedRoute = [],
  trail = [],
  currentLocation,
  isSimulated = true,
  accuracyMeters,
  assistanceItems = [],
  onMapClick,
  heightClass = "h-80",
}) => {
  return (
    <div className={`relative w-full overflow-hidden rounded-xl border border-cyan-500/20 ${heightClass}`}>
      <MapContainer center={center} zoom={14} className="h-full w-full">
        <MapCenterUpdater center={center} />
        <ClickHandler onMapClick={onMapClick} />
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        {plannedRoute.length >= 2 && (
          <Polyline
            positions={plannedRoute}
            pathOptions={{ color: "#16D9D2", weight: 4, dashArray: "8 6", opacity: 0.85 }}
          />
        )}

        {trail.length >= 2 && (
          <Polyline
            positions={trail}
            pathOptions={{ color: "#8875FF", weight: 4, opacity: 0.9 }}
          />
        )}

        {origin && (
          <Marker position={origin} icon={ORIGIN_ICON}>
            <Popup>Origin</Popup>
          </Marker>
        )}

        {destination && (
          <Marker position={destination} icon={DEST_ICON}>
            <Popup>Destination</Popup>
          </Marker>
        )}

        {currentLocation && (
          <>
            <Marker position={currentLocation} icon={isSimulated ? SIM_ICON : CURRENT_ICON}>
              <Popup>
                <div className="text-xs">
                  <strong>{isSimulated ? "Simulated GPS Position" : "Device Position"}</strong>
                  <div>
                    {currentLocation[0].toFixed(5)}, {currentLocation[1].toFixed(5)}
                  </div>
                  {accuracyMeters !== null && accuracyMeters !== undefined && (
                    <div>Accuracy: ±{accuracyMeters.toFixed(0)} m</div>
                  )}
                </div>
              </Popup>
            </Marker>
            {accuracyMeters && accuracyMeters > 0 && (
              <Circle
                center={currentLocation}
                radius={Math.min(accuracyMeters, 800)}
                pathOptions={{
                  color: isSimulated ? "#f59e0b" : "#06b6d4",
                  fillColor: isSimulated ? "#f59e0b" : "#06b6d4",
                  fillOpacity: 0.12,
                  weight: 1,
                }}
              />
            )}
          </>
        )}

        {assistanceItems.map((item) => {
          const icon =
            item.category === "police"
              ? POLICE_ICON
              : item.category === "hospital"
              ? HOSPITAL_ICON
              : TRANSIT_ICON;
          return (
            <Marker key={item.id} position={[item.latitude, item.longitude]} icon={icon}>
              <Popup>
                <div className="max-w-xs text-xs">
                  <div className="font-semibold">{item.name}</div>
                  <div className="text-slate-600">
                    {item.category.toUpperCase()} • {item.distance_m}m away
                  </div>
                  <div className="mt-1 text-slate-600">{item.address}</div>
                  <div className="mt-1 text-[10px] text-amber-700">
                    Source: {item.data_source}
                  </div>
                </div>
              </Popup>
            </Marker>
          );
        })}
      </MapContainer>
    </div>
  );
};
