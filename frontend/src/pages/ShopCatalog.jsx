import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, LoaderCircle, MapPin, Search, ShoppingBag } from "lucide-react";

import api from "@/api/axios";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

const PAGE_SIZE = 50;
const money = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
});

function getErrorMessage(error) {
  const detail = error?.response?.data?.detail;
  if (typeof detail === "string") return detail;
  return "The product catalog is temporarily unavailable. Please try again.";
}

export default function ShopCatalog() {
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [categories, setCategories] = useState([]);
  const [products, setProducts] = useState([]);
  const [offset, setOffset] = useState(0);
  const [hasMore, setHasMore] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchProducts = useCallback(async ({ query, selectedCategory, nextOffset, append }) => {
    setLoading(true);
    setError("");
    try {
      const params = { limit: PAGE_SIZE, offset: nextOffset };
      if (query.trim()) params.q = query.trim();
      if (selectedCategory) params.category = selectedCategory;
      const response = await api.get("/catalog/products", { params });
      setProducts((current) => append ? [...current, ...response.data] : response.data);
      setOffset(nextOffset);
      setHasMore(response.data.length === PAGE_SIZE);
    } catch (requestError) {
      setError(getErrorMessage(requestError));
      if (!append) setProducts([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    api.get("/catalog/categories")
      .then(({ data }) => setCategories(data))
      .catch(() => setCategories([]));
    const startupTimer = window.setTimeout(() => {
      fetchProducts({ query: "", selectedCategory: "", nextOffset: 0, append: false });
    }, 0);
    return () => window.clearTimeout(startupTimer);
  }, [fetchProducts]);

  function submitSearch(event) {
    event.preventDefault();
    fetchProducts({ query: search, selectedCategory: category, nextOffset: 0, append: false });
  }

  function resetSearch() {
    setSearch("");
    setCategory("");
    fetchProducts({ query: "", selectedCategory: "", nextOffset: 0, append: false });
  }

  function loadMore() {
    fetchProducts({
      query: search,
      selectedCategory: category,
      nextOffset: offset + PAGE_SIZE,
      append: true,
    });
  }

  return (
    <main className="min-h-screen bg-background">
      <header className="border-b bg-card">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-4 sm:px-6 lg:px-8">
          <Link to="/shop" className="flex items-center gap-3 rounded-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">
            <span className="flex size-10 items-center justify-center rounded-xl bg-primary text-primary-foreground">
              <ShoppingBag className="size-5" />
            </span>
            <span>
              <span className="block font-semibold">SmartRetailAI</span>
              <span className="block text-xs text-muted-foreground">Store catalog</span>
            </span>
          </Link>
          <Link to="/login" className="inline-flex items-center gap-2 text-sm font-medium hover:underline">
            Staff and customer sign in <ArrowRight className="size-4" />
          </Link>
        </div>
      </header>

      <div className="mx-auto max-w-7xl space-y-8 px-4 py-8 sm:px-6 lg:px-8 lg:py-12">
        <section className="grid gap-8 lg:grid-cols-[1fr_0.8fr] lg:items-end">
          <div className="space-y-3">
            <Badge variant="secondary">Shopper catalog</Badge>
            <h1 className="max-w-2xl text-4xl font-semibold tracking-tight sm:text-5xl">
              Find what you need in store.
            </h1>
            <p className="max-w-xl text-muted-foreground">
              Search the current store catalog for product details, availability, and aisle location. No account is needed to browse.
            </p>
          </div>

          <form onSubmit={submitSearch} className="grid gap-3 rounded-2xl border bg-card p-4 sm:grid-cols-[1fr_0.7fr_auto] sm:items-end">
            <label className="grid gap-1.5 text-sm font-medium">
              Product name or keyword
              <span className="relative">
                <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
                <Input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Try cereal or tea" className="h-10 pl-9" maxLength={160} />
              </span>
            </label>
            <label className="grid gap-1.5 text-sm font-medium">
              Category
              <select value={category} onChange={(event) => setCategory(event.target.value)} className="h-10 rounded-lg border border-input bg-background px-3 text-sm">
                <option value="">All categories</option>
                {categories.map((item) => <option key={item} value={item}>{item}</option>)}
              </select>
            </label>
            <div className="flex gap-2 sm:flex-col">
              <Button type="submit" className="h-10 flex-1">Search</Button>
              <Button type="button" variant="ghost" className="h-10" onClick={resetSearch}>Reset</Button>
            </div>
          </form>
        </section>

        {error && (
          <Card className="border-destructive/30">
            <CardContent className="flex flex-wrap items-center justify-between gap-3 p-5">
              <p role="alert" className="text-sm text-destructive">{error}</p>
              <Button variant="outline" size="sm" onClick={() => fetchProducts({ query: search, selectedCategory: category, nextOffset: 0, append: false })}>Retry</Button>
            </CardContent>
          </Card>
        )}

        <section className="space-y-4">
          <div className="flex items-end justify-between gap-3">
            <div>
              <h2 className="text-xl font-semibold">Store products</h2>
              <p className="text-sm text-muted-foreground">Availability is based on the latest staff stock update.</p>
            </div>
            {!loading && <span className="text-sm text-muted-foreground">{products.length}{hasMore ? "+" : ""} shown</span>}
          </div>

          {loading && products.length === 0 ? (
            <Card className="p-12 text-center text-sm text-muted-foreground">
              <LoaderCircle className="mx-auto mb-3 size-6 animate-spin" /> Loading products…
            </Card>
          ) : products.length === 0 && !error ? (
            <Card className="p-10 text-center">
              <ShoppingBag className="mx-auto size-9 text-muted-foreground" />
              <p className="mt-3 font-medium">No products match your search</p>
              <p className="mt-1 text-sm text-muted-foreground">Try another term or browse all categories.</p>
            </Card>
          ) : (
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
              {products.map((product) => (
                <Card key={product.id} className="overflow-hidden">
                  <div className="relative flex aspect-[16/10] items-center justify-center bg-muted/50">
                    {product.image_url ? (
                      <>
                        <div className="absolute inset-0 grid place-items-center">
                          <ShoppingBag className="size-10 text-muted-foreground/50" />
                        </div>
                        <img
                          src={product.image_url}
                          alt={product.name}
                          loading="lazy"
                          className="relative z-10 size-full object-cover"
                          onError={(event) => event.currentTarget.remove()}
                        />
                      </>
                    ) : (
                      <ShoppingBag className="size-10 text-muted-foreground/50" />
                    )}
                    <Badge variant={product.in_stock ? "secondary" : "outline"} className="absolute right-3 top-3 bg-background/90">
                      {product.in_stock ? "In stock" : "Currently unavailable"}
                    </Badge>
                  </div>
                  <CardContent className="space-y-3 p-5">
                    <div>
                      <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">{product.category}</p>
                      <h3 className="mt-1 text-lg font-semibold">{product.name}</h3>
                      <p className="mt-1 text-sm text-muted-foreground">SKU {product.sku}</p>
                    </div>
                    {product.description && <p className="line-clamp-2 text-sm text-muted-foreground">{product.description}</p>}
                    <div className="flex items-end justify-between gap-3 border-t pt-3">
                      <p className="font-semibold">{money.format(Number(product.price))}</p>
                      <p className="flex items-center gap-1 text-right text-sm text-muted-foreground">
                        <MapPin className="size-4 shrink-0" /> {product.location}
                      </p>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}

          {hasMore && (
            <div className="flex justify-center">
              <Button variant="outline" onClick={loadMore} disabled={loading}>
                {loading && <LoaderCircle className="animate-spin" />} Load more products
              </Button>
            </div>
          )}
        </section>

        <footer className="border-t pt-5 text-center text-xs text-muted-foreground">
          Product availability reflects manually recorded store inventory and may change.
        </footer>
      </div>
    </main>
  );
}
