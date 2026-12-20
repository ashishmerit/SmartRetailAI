import { useNavigate, useLocation } from "react-router-dom"
import { LogOut } from "lucide-react"

import { useAuth } from "@/auth/useAuth"
import { Button } from "@/components/ui/button"
import { SidebarTrigger } from "@/components/ui/sidebar"
import { Separator } from "@/components/ui/separator"

const pageTitles = {
  "/admin/dashboard": "Overview",
  "/admin/catalog": "Catalog & Inventory",
  "/admin/customers": "Customers",
  "/enrollment": "Customer enrollment",
  "/recognition": "Face recognition",
  "/products": "Product recognition",
  "/visits": "Visits",
  "/reviews": "Reviews & sentiment",
  "/analytics": "Analytics",
  "/settings": "Settings",
}

export function AppHeader() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const title = pageTitles[pathname] ?? "SmartRetailAI"

  const handleLogout = () => {
    logout()
    navigate("/login", { replace: true })
  }

  return (
    <header className="flex h-16 shrink-0 items-center gap-3 border-b bg-background px-4 md:px-6">
      <SidebarTrigger />
      <Separator orientation="vertical" className="h-5" />

      <div className="min-w-0 flex-1">
        <p className="truncate text-sm font-semibold">{title}</p>
        <p className="hidden text-xs text-muted-foreground sm:block">
          Store operations workspace
        </p>
      </div>

      <div className="hidden text-right sm:block">
        <p className="max-w-48 truncate text-sm font-medium">
          {user?.email ?? "Admin"}
        </p>
        <p className="text-xs text-muted-foreground">Administrator</p>
      </div>

      <Button variant="outline" size="sm" onClick={handleLogout}>
        <LogOut className="size-4" />
        <span className="hidden sm:inline">Sign out</span>
      </Button>
    </header>
  )
}
