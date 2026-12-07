import { BusinessDetailsClient } from "./BusinessDetailsClient";

export function generateStaticParams() {
  return [{ id: "1" }];
}

export default function BusinessDetailsPage() {
  return <BusinessDetailsClient />;
}
