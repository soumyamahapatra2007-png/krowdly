import type { MetadataRoute } from "next";

export const dynamic = "force-static";

const siteUrl = "https://soumyamahapatra2007-png.github.io/krowdly";

export default function robots(): MetadataRoute.Robots {
  return {
    rules: {
      userAgent: "*",
      allow: ["/", "/dashboard", "/business/"],
      disallow: ["/auth", "/owner/"],
    },
    sitemap: `${siteUrl}/sitemap.xml`,
  };
}
