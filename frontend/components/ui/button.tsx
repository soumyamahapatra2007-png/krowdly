
import React from "react";

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "default" | "outline" | "ghost";
  size?: "sm" | "md" | "lg";
}

export const Button = ({
  children,
  variant = "default",
  size = "md",
  className = "",
  ...props
}: ButtonProps) => {
  const variants = {
    default: "bg-brand-600 text-white hover:bg-brand-500 disabled:opacity-50",
    outline: "border border-brand-600 text-brand-600 hover:bg-brand-50 disabled:opacity-50",
    ghost: "hover:bg-brand-100 hover:text-brand-600",
  };

  const sizes = {
    sm: "h-8 px-3 text-sm",
    md: "h-10 px-4 text-base",
    lg: "h-12 px-6 text-lg",
  };

  return (
    <button
      type="button"
      className={`rounded-md transition-colors ${variants[variant]} ${sizes[size]} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
};
