export type CrowdLevel = "Low" | "Moderate" | "Busy" | "Very Busy";

interface CrowdLevelBadgeProps {
  level: CrowdLevel;
  className?: string;
}

export const CrowdLevelBadge = ({
  level,
  className,
}: CrowdLevelBadgeProps) => {
  const colors = {
    Low: "bg-green-100 text-green-800",
    Moderate: "bg-yellow-100 text-yellow-800",
    Busy: "bg-orange-100 text-orange-800",
    "Very Busy": "bg-red-100 text-red-800",
  };

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium ${colors[level]} ${className}`}
    >
      <span className="crowdcheck-live-dot h-1.5 w-1.5 rounded-full bg-current" />
      {level}
    </span>
  );
};
