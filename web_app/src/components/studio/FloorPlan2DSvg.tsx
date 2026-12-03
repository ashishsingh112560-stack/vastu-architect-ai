"use client";

import React from "react";
import { FloorPlanData, RoomData } from "../../lib/types";

interface FloorPlan2DSvgProps {
  floorplan: FloorPlanData;
  activeFloor: number;
  selectedRoomId: string | null;
  onSelectRoom: (room: RoomData) => void;
}

const ROOM_FILLS: Record<string, string> = {
  "Living Room": "rgba(181, 130, 37, 0.16)",
  "Master Bedroom": "rgba(184, 74, 39, 0.16)",
  Bedroom: "rgba(184, 74, 39, 0.11)",
  Kitchen: "rgba(217, 107, 39, 0.15)",
  "Puja Room": "rgba(229, 169, 60, 0.25)",
  "Bathroom/WC": "rgba(102, 94, 82, 0.15)",
  Staircase: "rgba(30, 27, 24, 0.12)",
  "Swimming Pool": "rgba(56, 152, 206, 0.28)",
  "Home Movie Theater": "rgba(88, 66, 124, 0.22)",
  Utility: "rgba(181, 130, 37, 0.08)",
};

export default function FloorPlan2DSvg({
  floorplan,
  activeFloor,
  selectedRoomId,
  onSelectRoom,
}: FloorPlan2DSvgProps) {
  const rooms = floorplan.rooms.filter((r) => r.floor === activeFloor);
  const wM = floorplan.plot.width_m || floorplan.plot.plot_width * 0.3048;
  const lM = floorplan.plot.length_m || floorplan.plot.plot_length * 0.3048;

  return (
    <div style={{ width: "100%", display: "flex", flexDirection: "column", gap: 8 }}>
      <svg
        viewBox={`-0.6 -0.6 ${wM + 1.2} ${lM + 1.2}`}
        style={{
          width: "100%",
          height: 360,
          background: "var(--bg)",
          borderRadius: 10,
          border: "1px solid var(--hairline)",
        }}
      >
        <rect
          x={0}
          y={0}
          width={wM}
          height={lM}
          fill="none"
          stroke="var(--muted)"
          strokeWidth={0.08}
          strokeDasharray="0.25 0.18"
        />

        {rooms.map((r) => {
          const isSel = r.id === selectedRoomId;
          const svgY = lM - (r.y + r.length);
          const wFt = (r.width * 3.28084).toFixed(1);
          const lFt = (r.length * 3.28084).toFixed(1);

          return (
            <g
              key={r.id}
              onClick={() => onSelectRoom(r)}
              style={{ cursor: "pointer" }}
            >
              <rect
                x={r.x}
                y={svgY}
                width={r.width}
                height={r.length}
                fill={isSel ? "rgba(181, 130, 37, 0.34)" : ROOM_FILLS[r.room_type] || "rgba(246, 241, 227, 0.6)"}
                stroke={isSel ? "#B58225" : "#1E1B18"}
                strokeWidth={isSel ? 0.14 : 0.07}
              />
              <text
                x={r.x + r.width / 2}
                y={svgY + r.length / 2 - 0.12}
                textAnchor="middle"
                fontSize={Math.min(0.36, r.width * 0.11)}
                fontWeight="700"
                fill="#1E1B18"
              >
                {r.name.length > 16 ? r.name.slice(0, 15) + "…" : r.name}
              </text>
              <text
                x={r.x + r.width / 2}
                y={svgY + r.length / 2 + 0.25}
                textAnchor="middle"
                fontSize={Math.min(0.28, r.width * 0.09)}
                fill="#665E52"
              >
                {wFt}&apos;×{lFt}&apos;
              </text>
            </g>
          );
        })}

        <text x={wM / 2} y={-0.18} textAnchor="middle" fontSize={0.34} fontWeight="700" fill="#B84A27">
          {floorplan.plot.facing.toUpperCase()} FACING • FLOOR {activeFloor}
        </text>
      </svg>
    </div>
  );
}
