"use client";

import { Camera, Hand } from "lucide-react";
import { useRef, useState } from "react";

type Rotation = {
  x: number;
  y: number;
};

export function InteractiveGlobe() {
  const [rotation, setRotation] = useState<Rotation>({ x: -12, y: -24 });
  const [isDragging, setIsDragging] = useState(false);
  const startRef = useRef({ x: 0, y: 0, rotationX: -12, rotationY: -24 });

  function handlePointerDown(event: React.PointerEvent<HTMLDivElement>) {
    event.currentTarget.setPointerCapture(event.pointerId);
    startRef.current = {
      x: event.clientX,
      y: event.clientY,
      rotationX: rotation.x,
      rotationY: rotation.y,
    };
    setIsDragging(true);
  }

  function handlePointerMove(event: React.PointerEvent<HTMLDivElement>) {
    if (!isDragging) {
      return;
    }

    const deltaX = event.clientX - startRef.current.x;
    const deltaY = event.clientY - startRef.current.y;
    setRotation({
      x: Math.max(-28, Math.min(28, startRef.current.rotationX - deltaY * 0.22)),
      y: startRef.current.rotationY + deltaX * 0.35,
    });
  }

  function handlePointerUp(event: React.PointerEvent<HTMLDivElement>) {
    event.currentTarget.releasePointerCapture(event.pointerId);
    setIsDragging(false);
  }

  const cameraTransform = `translate3d(${rotation.y * 0.08}px, ${
    rotation.x * -0.2
  }px, 0) rotateX(${rotation.x * 0.35}deg) rotateY(${rotation.y * 0.28}deg)`;

  return (
    <div
      className={`crowdcheck-globe-stage ${isDragging ? "is-dragging" : ""}`}
      onPointerDown={handlePointerDown}
      onPointerMove={handlePointerMove}
      onPointerUp={handlePointerUp}
      onPointerCancel={handlePointerUp}
      role="img"
      aria-label="Interactive globe showing Krowdly location monitoring"
    >
      <div className="crowdcheck-globe-stars" aria-hidden="true" />
      <div className="crowdcheck-orbit-ring crowdcheck-orbit-ring-one" aria-hidden="true" />
      <div className="crowdcheck-orbit-ring crowdcheck-orbit-ring-two" aria-hidden="true" />

      <div
        className="crowdcheck-globe"
        style={{ transform: `rotateX(${rotation.x}deg) rotateY(${rotation.y}deg)` }}
        aria-hidden="true"
      >
        <span className="crowdcheck-globe-land crowdcheck-globe-land-one" />
        <span className="crowdcheck-globe-land crowdcheck-globe-land-two" />
        <span className="crowdcheck-globe-land crowdcheck-globe-land-three" />
        <span className="crowdcheck-globe-marker marker-one" />
        <span className="crowdcheck-globe-marker marker-two" />
        <span className="crowdcheck-globe-marker marker-three" />
      </div>

      <div
        className="crowdcheck-camera-3d"
        style={{ transform: cameraTransform }}
        aria-hidden="true"
      >
        <Camera className="h-5 w-5" />
        <span className="crowdcheck-camera-lens" />
        <span className="crowdcheck-camera-signal" />
      </div>

      <div className="crowdcheck-globe-hint">
        <Hand className="h-3.5 w-3.5" />
        <span>Touch and drag to scan</span>
      </div>
    </div>
  );
}
