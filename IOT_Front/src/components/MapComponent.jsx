"use client";

import React, { useEffect } from "react";
import { MapContainer, TileLayer, Marker, Popup, useMap } from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
});

export default function MapComponent({ workers }) {
  const center = workers.length > 0 && workers[0].gps_lat 
    ? [workers[0].gps_lat, workers[0].gps_lng] 
    : [37.5665, 126.9780];

  return (
    <div className="w-full h-[600px] rounded-2xl overflow-hidden shadow-sm border border-slate-200 relative z-0">
      <MapContainer center={center} zoom={15} style={{ height: "100%", width: "100%" }}>
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        {workers.map((worker) => {
          if (!worker.gps_lat || !worker.gps_lng) return null;

          const isWarning =
            worker.overall_status_code === 'not_wearing' ||
            worker.overall_status_code === 'high_temperature';
          const statusLabel =
            worker.overall_status_code === 'not_wearing'
              ? '안전모 미착용'
              : worker.overall_status_code === 'high_temperature'
                ? '고온 위험'
                : worker.overall_status_code === 'waiting'
                  ? '센서 대기'
                  : '정상';
          
          return (
            <Marker key={worker.id} position={[worker.gps_lat, worker.gps_lng]}>
              <Popup>
                <div className="font-sans min-w-[150px]">
                  <h3 className="font-bold text-sm mb-1">{worker.name}</h3>
                  <p className="text-xs text-slate-600 mb-1">ID: {worker.id}</p>
                  <div className={`text-xs font-bold px-2 py-1 rounded inline-block ${
                    isWarning ? 'bg-amber-100 text-amber-700' : 'bg-emerald-100 text-emerald-700'
                  }`}>
                    {statusLabel}
                  </div>
                </div>
              </Popup>
            </Marker>
          );
        })}
      </MapContainer>
    </div>
  );
}
