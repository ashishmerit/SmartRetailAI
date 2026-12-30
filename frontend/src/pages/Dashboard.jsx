import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowUpRight,
  Boxes,
  LoaderCircle,
  ScanFace,
  ShoppingBasket,
  Star,
  UserPlus,
  Users,
} from "lucide-react";

import api from "@/api/axios";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

const modules = [
  {
    title: "Catalog & Inventory",
    description: "Maintain product details, stock levels, and low-stock items.",
    icon: Boxes,
    url: "/admin/catalog",
  },
  {
    title: "Customer Enrollment",
    description: "Register a customer and enroll their face profile.",
    icon: UserPlus,
    url: "/enrollment",
  },
  {
    title: "Face Recognition",
    description: "Identify an enrolled customer from a camera image.",
    icon: ScanFace,
    url: "/recognition",
  },
  {
    title: "Product Recognition",
    description: "Run the YOLO detector on a captured product image.",
    icon: ShoppingBasket,
    url: "/products",
  },
  {
    title: "Reviews & Sentiment",
    description: "Review customer feedback and its sentiment classification.",
    icon: Star,
    url: "/reviews",
  },
];

export default function Dashboard() {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    api.get("/analytics/summary")
      .then(({ data }) => {
        if (active) {
          setSummary(data);
          setError("");
        }
      })
      .catch((err) => {
        if (active) {
          setError(err.response?.data?.detail || "Unable to load dashboard analytics.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => { active = false; };
  }, []);

  const stats = [
    { title: "Customers", value: summary?.total_customers, description: "Customer records", icon: Users },
    { title: "Visits Today", value: summary?.visits_today, description: "Recorded today (UTC)", icon: Activity },
    { title: "Total Visits", value: summary?.total_visits, description: "Recorded store visits", icon: Activity },
    { title: "Reviews", value: summary?.total_reviews, description: "Feedback records", icon: Star },
  ];

  return (
    <div className="space-y-8">
      <section className="space-y-2">
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="text-3xl font-semibold tracking-tight">Overview</h1>
          <Badge variant="secondary">Store activity</Badge>
        </div>
        <p className="max-w-2xl text-sm text-muted-foreground">
          A database-backed view of customer activity and feedback.
        </p>
      </section>

      {error && (
        <Card className="border-destructive/30">
          <CardContent className="flex flex-wrap items-center justify-between gap-3 p-5">
            <p role="alert" className="text-sm text-destructive">{error}</p>
            <button className="text-sm font-medium underline" onClick={() => window.location.reload()}>
              Retry
            </button>
          </CardContent>
        </Card>
      )}

      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {stats.map(({ title, value, description, icon: Icon }) => (
          <Card key={title}>
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">{title}</CardTitle>
              <div className="flex size-9 items-center justify-center rounded-lg bg-muted">
                <Icon className="size-4" />
              </div>
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-semibold tracking-tight">
                {loading ? (
                  <LoaderCircle className="size-6 animate-spin text-muted-foreground" />
                ) : value == null ? (
                  "Unavailable"
                ) : (
                  Number(value).toLocaleString()
                )}
              </div>
              <p className="mt-2 text-xs text-muted-foreground">{description}</p>
            </CardContent>
          </Card>
        ))}
      </section>

      {!loading && summary && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Review sentiment</CardTitle>
          </CardHeader>
          <CardContent className="flex gap-8">
            <div>
              <p className="text-2xl font-semibold">{summary.positive_reviews}</p>
              <p className="text-xs text-muted-foreground">Positive</p>
            </div>
            <div>
              <p className="text-2xl font-semibold">{summary.negative_reviews}</p>
              <p className="text-xs text-muted-foreground">Negative</p>
            </div>
          </CardContent>
        </Card>
      )}

      <section className="space-y-4">
        <div>
          <h2 className="text-lg font-semibold">Store tools</h2>
          <p className="text-sm text-muted-foreground">Customer and product tools available to store staff.</p>
        </div>
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {modules.map(({ title, description, icon: Icon, url }) => (
            <Card key={title} className="transition-shadow hover:shadow-md">
              <CardHeader>
                <div className="flex size-10 items-center justify-center rounded-xl bg-muted">
                  <Icon className="size-5" />
                </div>
                <CardTitle className="pt-2">{title}</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-sm leading-6 text-muted-foreground">{description}</p>
                <Link to={url} className="mt-4 inline-flex items-center gap-1 text-sm font-medium hover:underline">
                  Open tool <ArrowUpRight className="size-4" />
                </Link>
              </CardContent>
            </Card>
          ))}
        </div>
      </section>
    </div>
  );
}
