import { useCallback, useEffect, useState } from "react";
import {
  Archive,
  Boxes,
  CircleAlert,
  ClipboardList,
  LoaderCircle,
  PackagePlus,
  Pencil,
  Plus,
  RotateCcw,
  X,
} from "lucide-react";

import api from "@/api/axios";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

const emptyProduct = {
  sku: "",
  name: "",
  category: "",
  description: "",
  price: "",
  image_url: "",
  location: "",
  quantity: "0",
  low_stock_threshold: "0",
  is_active: true,
};

const money = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
});
const timestamp = new Intl.DateTimeFormat("en-IN", {
  dateStyle: "medium",
  timeStyle: "short",
});

function getErrorMessage(error, fallback) {
  const detail = error?.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) return detail.map((item) => item.msg).join(" ");
  return fallback;
}

function Field({ label, children, className = "" }) {
  return (
    <label className={`grid gap-1.5 text-sm font-medium ${className}`}>
      {label}
      {children}
    </label>
  );
}

export default function AdminCatalog() {
  const [products, setProducts] = useState([]);
  const [lowStock, setLowStock] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [formOpen, setFormOpen] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [productForm, setProductForm] = useState(emptyProduct);
  const [stockProduct, setStockProduct] = useState(null);
  const [movementType, setMovementType] = useState("received");
  const [movementQuantity, setMovementQuantity] = useState("");
  const [movementNote, setMovementNote] = useState("");
  const [historyProductId, setHistoryProductId] = useState(null);
  const [movements, setMovements] = useState([]);

  const loadCatalog = useCallback(async () => {
    setError("");
    try {
      const [productsResponse, lowStockResponse] = await Promise.all([
        api.get("/catalog/admin/products"),
        api.get("/catalog/admin/low-stock"),
      ]);
      setProducts(productsResponse.data);
      setLowStock(lowStockResponse.data);
    } catch (loadError) {
      setError(getErrorMessage(loadError, "Unable to load the catalog."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const startupTimer = window.setTimeout(() => loadCatalog(), 0);
    return () => window.clearTimeout(startupTimer);
  }, [loadCatalog]);

  function updateProductField(event) {
    const { name, value, type, checked } = event.target;
    setProductForm((current) => ({
      ...current,
      [name]: type === "checkbox" ? checked : value,
    }));
  }

  function startCreate() {
    setEditingId(null);
    setProductForm(emptyProduct);
    setFormOpen(true);
    setNotice("");
  }

  function startEdit(product) {
    setEditingId(product.id);
    setProductForm({
      sku: product.sku,
      name: product.name,
      category: product.category,
      description: product.description ?? "",
      price: String(product.price),
      image_url: product.image_url ?? "",
      location: product.location,
      quantity: String(product.quantity),
      low_stock_threshold: String(product.low_stock_threshold),
      is_active: product.is_active,
    });
    setFormOpen(true);
    setNotice("");
  }

  async function saveProduct(event) {
    event.preventDefault();
    setSaving(true);
    setError("");
    setNotice("");

    const payload = {
      sku: productForm.sku,
      name: productForm.name,
      category: productForm.category,
      description: productForm.description || null,
      price: productForm.price,
      image_url: productForm.image_url || null,
      location: productForm.location,
      low_stock_threshold: Number(productForm.low_stock_threshold),
    };

    if (editingId) {
      payload.is_active = productForm.is_active;
    } else {
      payload.quantity = Number(productForm.quantity);
    }

    try {
      if (editingId) {
        await api.patch(`/catalog/admin/products/${editingId}`, payload);
        setNotice("Product details updated.");
      } else {
        await api.post("/catalog/admin/products", payload);
        setNotice("Product added to the catalog.");
      }
      setFormOpen(false);
      setEditingId(null);
      setProductForm(emptyProduct);
      await loadCatalog();
    } catch (saveError) {
      setError(getErrorMessage(saveError, "Unable to save this product."));
    } finally {
      setSaving(false);
    }
  }

  function startStockUpdate(product) {
    setStockProduct(product);
    setMovementType("received");
    setMovementQuantity("");
    setMovementNote("");
    setError("");
  }

  async function saveStockMovement(event) {
    event.preventDefault();
    if (!stockProduct) return;

    setSaving(true);
    setError("");
    setNotice("");
    try {
      await api.post(
        `/catalog/admin/products/${stockProduct.id}/stock-movements`,
        {
          movement_type: movementType,
          quantity: Number(movementQuantity),
          note: movementNote || null,
        },
      );
      setNotice(`Stock updated for ${stockProduct.name}.`);
      setStockProduct(null);
      await loadCatalog();
      if (historyProductId === stockProduct.id) {
        await loadMovementHistory(stockProduct.id);
      }
    } catch (movementError) {
      setError(getErrorMessage(movementError, "Unable to update stock."));
    } finally {
      setSaving(false);
    }
  }

  async function loadMovementHistory(productId) {
    setError("");
    try {
      const response = await api.get(
        `/catalog/admin/products/${productId}/stock-movements`,
      );
      setMovements(response.data);
      setHistoryProductId(productId);
    } catch (historyError) {
      setError(getErrorMessage(historyError, "Unable to load stock history."));
    }
  }

  const activeCount = products.filter((product) => product.is_active).length;
  const totalUnits = products.reduce(
    (total, product) => total + (product.is_active ? product.quantity : 0),
    0,
  );

  return (
    <div className="space-y-6">
      <section className="flex flex-wrap items-end justify-between gap-4">
        <div className="space-y-2">
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="text-3xl font-semibold tracking-tight">Catalog & inventory</h1>
            <Badge variant="secondary">One store</Badge>
          </div>
          <p className="max-w-2xl text-sm text-muted-foreground">
            Maintain product details and record every manual stock change.
          </p>
        </div>
        <Button onClick={startCreate}>
          <Plus /> Add product
        </Button>
      </section>

      {error && (
        <Card className="border-destructive/30">
          <CardContent className="flex items-start gap-2 p-4 text-sm text-destructive">
            <CircleAlert className="mt-0.5 size-4 shrink-0" />
            <p role="alert">{error}</p>
          </CardContent>
        </Card>
      )}
      {notice && <p role="status" className="text-sm text-primary">{notice}</p>}

      <section className="grid gap-4 sm:grid-cols-3">
        <Card className="p-5">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-muted-foreground">Active products</p>
              <p className="mt-2 text-2xl font-semibold">{activeCount}</p>
            </div>
            <Boxes className="size-5 text-muted-foreground" />
          </div>
        </Card>
        <Card className="p-5">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-muted-foreground">Units on hand</p>
              <p className="mt-2 text-2xl font-semibold">{totalUnits}</p>
            </div>
            <Archive className="size-5 text-muted-foreground" />
          </div>
        </Card>
        <Card className="p-5">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-muted-foreground">Needs attention</p>
              <p className="mt-2 text-2xl font-semibold">{lowStock.length}</p>
            </div>
            <CircleAlert className="size-5 text-muted-foreground" />
          </div>
        </Card>
      </section>

      {formOpen && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>{editingId ? "Edit product" : "Add a product"}</CardTitle>
            <Button
              type="button"
              variant="ghost"
              size="icon"
              aria-label="Close product form"
              onClick={() => setFormOpen(false)}
            >
              <X />
            </Button>
          </CardHeader>
          <CardContent>
            <form onSubmit={saveProduct} className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
              <Field label="SKU">
                <Input name="sku" value={productForm.sku} onChange={updateProductField} required maxLength={64} />
              </Field>
              <Field label="Product name">
                <Input name="name" value={productForm.name} onChange={updateProductField} required maxLength={160} />
              </Field>
              <Field label="Category">
                <Input name="category" value={productForm.category} onChange={updateProductField} required maxLength={100} />
              </Field>
              <Field label="Price (INR)">
                <Input name="price" type="number" min="0" step="0.01" value={productForm.price} onChange={updateProductField} required />
              </Field>
              <Field label="Aisle or shelf location">
                <Input name="location" value={productForm.location} onChange={updateProductField} required maxLength={160} />
              </Field>
              <Field label={editingId ? "Low-stock threshold" : "Low-stock threshold (units)"}>
                <Input name="low_stock_threshold" type="number" min="0" step="1" value={productForm.low_stock_threshold} onChange={updateProductField} required />
              </Field>
              {!editingId && (
                <Field label="Opening stock (units)">
                  <Input name="quantity" type="number" min="0" step="1" value={productForm.quantity} onChange={updateProductField} required />
                </Field>
              )}
              <Field label="Product image URL (optional)" className="sm:col-span-2">
                <Input name="image_url" type="url" value={productForm.image_url} onChange={updateProductField} />
              </Field>
              <Field label="Description (optional)" className="sm:col-span-2 xl:col-span-3">
                <textarea
                  name="description"
                  value={productForm.description}
                  onChange={updateProductField}
                  rows={3}
                  className="w-full rounded-lg border border-input bg-background px-3 py-2 text-sm outline-none focus-visible:ring-3 focus-visible:ring-ring/50"
                />
              </Field>
              {editingId && (
                <label className="flex items-center gap-2 text-sm sm:col-span-2">
                  <input name="is_active" type="checkbox" checked={productForm.is_active} onChange={updateProductField} />
                  Product is available to shoppers
                </label>
              )}
              <div className="flex gap-2 sm:col-span-2 xl:col-span-3">
                <Button type="submit" disabled={saving}>
                  {saving && <LoaderCircle className="animate-spin" />}
                  {editingId ? "Save details" : "Create product"}
                </Button>
                <Button type="button" variant="outline" onClick={() => setFormOpen(false)}>
                  Cancel
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      )}

      {stockProduct && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Update stock · {stockProduct.name}</CardTitle>
            <Button type="button" variant="ghost" size="icon" aria-label="Close stock form" onClick={() => setStockProduct(null)}>
              <X />
            </Button>
          </CardHeader>
          <CardContent>
            <form onSubmit={saveStockMovement} className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <Field label="Movement">
                <select
                  value={movementType}
                  onChange={(event) => setMovementType(event.target.value)}
                  className="h-9 rounded-lg border border-input bg-background px-3 text-sm"
                >
                  <option value="received">Receive units</option>
                  <option value="adjusted">Set counted stock</option>
                  <option value="damaged">Record damaged units</option>
                </select>
              </Field>
              <Field label={movementType === "adjusted" ? "New on-hand total" : "Units"}>
                <Input
                  type="number"
                  min={movementType === "adjusted" ? 0 : 1}
                  step="1"
                  value={movementQuantity}
                  onChange={(event) => setMovementQuantity(event.target.value)}
                  required
                />
              </Field>
              <Field label="Note (optional)" className="sm:col-span-2">
                <Input value={movementNote} onChange={(event) => setMovementNote(event.target.value)} maxLength={500} placeholder="Delivery, count check, damage note..." />
              </Field>
              <div className="flex items-center gap-2 sm:col-span-2 xl:col-span-4">
                <Button type="submit" disabled={saving}>
                  <PackagePlus /> Save stock change
                </Button>
                <p className="text-xs text-muted-foreground">
                  Current on hand: {stockProduct.quantity}. Changes are recorded in the movement history.
                </p>
              </div>
            </form>
          </CardContent>
        </Card>
      )}

      <section className="space-y-3">
        <div className="flex items-center justify-between gap-3">
          <div>
            <h2 className="text-xl font-semibold">Products</h2>
            <p className="text-sm text-muted-foreground">Opening stock, receipts, damage, and counts are recorded separately from product details.</p>
          </div>
          <Button variant="outline" size="sm" onClick={loadCatalog} disabled={loading}>
            <RotateCcw /> Refresh
          </Button>
        </div>

        {loading ? (
          <Card className="p-8 text-center text-sm text-muted-foreground">
            <LoaderCircle className="mx-auto mb-2 size-5 animate-spin" /> Loading catalog…
          </Card>
        ) : products.length === 0 ? (
          <Card className="p-8 text-center">
            <Boxes className="mx-auto size-8 text-muted-foreground" />
            <p className="mt-3 font-medium">No products yet</p>
            <p className="mt-1 text-sm text-muted-foreground">Add the store’s first item to make it searchable by shoppers.</p>
          </Card>
        ) : (
          products.map((product) => {
            const isLow = product.is_active && product.quantity <= product.low_stock_threshold;
            const showingHistory = historyProductId === product.id;
            return (
              <Card key={product.id}>
                <CardContent className="space-y-4 p-5">
                  <div className="flex flex-wrap items-start justify-between gap-4">
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <h3 className="font-semibold">{product.name}</h3>
                        {isLow && <Badge variant="destructive">Low stock</Badge>}
                        {!product.is_active && <Badge variant="outline">Inactive</Badge>}
                      </div>
                      <p className="mt-1 text-sm text-muted-foreground">{product.sku} · {product.category} · {money.format(Number(product.price))}</p>
                      <p className="mt-1 text-sm text-muted-foreground">{product.location || "Location not set"}</p>
                    </div>
                    <div className="flex flex-wrap gap-2">
                      <Button variant="outline" size="sm" onClick={() => startEdit(product)}>
                        <Pencil /> Edit
                      </Button>
                      <Button variant="outline" size="sm" onClick={() => startStockUpdate(product)}>
                        <PackagePlus /> Update stock
                      </Button>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => showingHistory ? setHistoryProductId(null) : loadMovementHistory(product.id)}
                      >
                        <ClipboardList /> {showingHistory ? "Hide history" : "History"}
                      </Button>
                    </div>
                  </div>

                  <div className="grid gap-3 rounded-lg bg-muted/40 p-3 text-sm sm:grid-cols-3">
                    <p><span className="text-muted-foreground">On hand: </span><strong>{product.quantity}</strong></p>
                    <p><span className="text-muted-foreground">Low-stock threshold: </span><strong>{product.low_stock_threshold}</strong></p>
                    <p><span className="text-muted-foreground">Shopper availability: </span><strong>{product.quantity > 0 && product.is_active ? "Available" : "Unavailable"}</strong></p>
                  </div>

                  {showingHistory && (
                    <div className="space-y-2 border-t pt-3">
                      <h4 className="text-sm font-medium">Stock movement history</h4>
                      {movements.length === 0 ? (
                        <p className="text-sm text-muted-foreground">No stock changes recorded.</p>
                      ) : (
                        movements.map((movement) => (
                          <div key={movement.id} className="flex flex-wrap justify-between gap-2 border-b pb-2 text-sm last:border-0 last:pb-0">
                            <div>
                              <p className="capitalize">{movement.movement_type} · {movement.quantity_change > 0 ? "+" : ""}{movement.quantity_change} units</p>
                              <p className="text-xs text-muted-foreground">
                                {timestamp.format(new Date(movement.created_at))} · Admin account {movement.actor_user_id}
                                {movement.note ? ` · ${movement.note}` : ""}
                              </p>
                            </div>
                            <span className="text-muted-foreground">{movement.quantity_before} → {movement.quantity_after}</span>
                          </div>
                        ))
                      )}
                    </div>
                  )}
                </CardContent>
              </Card>
            );
          })
        )}
      </section>
    </div>
  );
}
