
import React from "react";

export interface CardProps {
  className?: string;
  children: React.ReactNode;
  style?: React.CSSProperties;
}

export const Card = ({ className = "", children, style }: CardProps) => (
  <div
    className={`crowdcheck-card rounded-xl border border-border bg-card p-6 shadow-sm ${className}`}
    style={style}
  >
    {children}
  </div>
);
