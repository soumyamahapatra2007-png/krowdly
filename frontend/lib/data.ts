
import type { LucideIcon } from "lucide-react";
import {
  Scissors,
  Utensils,
  Coffee,
  Dumbbell,
  Stethoscope,
  ShoppingBag,
} from "lucide-react";

export type CrowdLevel = "Low" | "Moderate" | "Busy" | "Very Busy";

export type Category = {
  id: string;
  name: string;
  icon: LucideIcon;
  count: number;
};

export type Business = {
  id: string;
  name: string;
  category: string;
  address: string;
  rating: number;
  distance: string;
  status: "Open" | "Closed";
  crowdLevel: CrowdLevel;
  peopleCount: number;
  capacity: number;
  waitingTime: string;
  priceRange: string;
  services: { name: string; price: string }[];
  hours: string;
  historicalData: number[];
};

export const categories: Category[] = [
  { id: "1", name: "Salons", icon: Scissors, count: 12 },
  { id: "2", name: "Restaurants", icon: Utensils, count: 45 },
  { id: "3", name: "Cafes", icon: Coffee, count: 31 },
  { id: "4", name: "Gyms", icon: Dumbbell, count: 18 },
  { id: "5", name: "Clinics", icon: Stethoscope, count: 9 },
  { id: "6", name: "Shops", icon: ShoppingBag, count: 27 },
];

// ALL DATA BELOW IS DEMO/PLACEHOLDER.
// NO REAL-TIME AI OR CAMERA FEEDS.

export const demoBusinesses: Business[] = [
  {
    id: "b1",
    name: "Gloss Salon",
    category: "Salons",
    address: "123 Style St, Downtown",
    rating: 4.8,
    distance: "0.3 km",
    status: "Open",
    crowdLevel: "Moderate",
    peopleCount: 12,
    capacity: 25,
    waitingTime: "15 min",
    priceRange: "$30–$80",
    services: [
      { name: "Haircut", price: "$45" },
      { name: "Color Treatment", price: "$75" },
    ],
    hours: "Mon–Fri 9AM–7PM, Sat 10AM–5PM",
    historicalData: [8, 15, 22, 19, 30, 25, 18],
  },
  {
    id: "b2",
    name: "Spice Route Indian",
    category: "Restaurants",
    address: "456 Curry Ave, Uptown",
    rating: 4.5,
    distance: "1.2 km",
    status: "Open",
    crowdLevel: "Busy",
    peopleCount: 34,
    capacity: 50,
    waitingTime: "25 min",
    priceRange: "$15–$40",
    services: [
      { name: "Thali Platter", price: "$22" },
      { name: "Butter Naan", price: "$6" },
    ],
    hours: "Daily 12PM–11PM",
    historicalData: [20, 30, 45, 55, 60, 40, 30],
  },
  {
    id: "b3",
    name: "Brew Cafe",
    category: "Cafes",
    address: "789 Bean St, Midtown",
    rating: 4.3,
    distance: "0.8 km",
    status: "Open",
    crowdLevel: "Low",
    peopleCount: 5,
    capacity: 30,
    waitingTime: "0 min",
    priceRange: "$5–$15",
    services: [
      { name: "Latte", price: "$6" },
      { name: "Avocado Toast", price: "$12" },
    ],
    hours: "Daily 7AM–6PM",
    historicalData: [3, 7, 12, 15, 10, 6, 4],
  },
  {
    id: "b4",
    name: "Iron Temple Gym",
    category: "Gyms",
    address: "321 Iron Rd, Suburb",
    rating: 4.7,
    distance: "2.1 km",
    status: "Open",
    crowdLevel: "Very Busy",
    peopleCount: 48,
    capacity: 60,
    waitingTime: "10 min wait for squat rack",
    priceRange: "$50–$120/mo",
    services: [
      { name: "Monthly Membership", price: "$89" },
      { name: "Personal Training", price: "$65/session" },
    ],
    hours: "Mon–Fri 5AM–11PM, Sat–Sun 7AM–10PM",
    historicalData: [40, 55, 65, 70, 50, 45, 35],
  },
  {
    id: "b5",
    name: "Wellness Clinic",
    category: "Clinics",
    address: "654 Health Ln, Lakeside",
    rating: 4.9,
    distance: "1.5 km",
    status: "Closed",
    crowdLevel: "Low",
    peopleCount: 0,
    capacity: 15,
    waitingTime: "—",
    priceRange: "$20–$120",
    services: [
      { name: "Consultation", price: "$80" },
      { name: "Therapy Session", price: "$120" },
    ],
    hours: "Mon–Fri 8AM–5PM",
    historicalData: [2, 5, 8, 3, 6, 4, 1],
  },
  {
    id: "b6",
    name: "Urban Chic Boutique",
    category: "Shops",
    address: "987 Trend Blvd, Arts District",
    rating: 4.4,
    distance: "0.5 km",
    status: "Open",
    crowdLevel: "Moderate",
    peopleCount: 18,
    capacity: 40,
    waitingTime: "—",
    priceRange: "$25–$150",
    services: [
      { name: "Winter Coat", price: "$180" },
      { name: "Designer Dress", price: "$220" },
    ],
    hours: "Tue–Sun 11AM–8PM",
    historicalData: [10, 22, 35, 28, 40, 25, 15],
  },
];
