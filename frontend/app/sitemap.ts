import type { MetadataRoute } from "next";

export const dynamic = "force-static";

const siteUrl = "https://soumyamahapatra2007-png.github.io/krowdly";

export default function sitemap(): MetadataRoute.Sitemap {
  return [
    {
      url: siteUrl,
      changeFrequency: "daily",
      priority: 1,
    },
    {
      url: `${siteUrl}/dashboard`,
      changeFrequency: "hourly",
      priority: 0.9,
    },
  ];
}
